#!/usr/bin/env python3
"""Stop hook: hand a review back once when its findings file holds a major
finding and no second reader ran.

review-pr's Pass 2 skips its fresh-eyes verifier only when two things hold:
the diff was small enough to review inline, and Pass 1 produced no major
finding. Runs take the skip on the first alone - the diff was small - and
the finding most worth a second read reaches the author on one reader's
word. Both halves of the trace are in the session: the findings file
records its majors, and a dispatch is a tool call.

What it reads, in a conversation that loaded review-pr: a findings file
(`review_findings.is_findings`) the Write tool or the shell wrote in this
stop's turn, read as it stands now, holding a major - in its frontmatter's
count or graded in its Pass 1 section, so a major the session downgraded
on its own still counts; for a later round (`kind: delta-review`) only
Pass 1's, since an earlier round's finding still present was verified in
its own round. Against it, the dispatches of that review: those whose brief
names the file's reviewed commit or its path, wherever they sit, and those
naming neither between the last write to another findings file before it
and the first one after it, or the stop. A dispatch counts as the second
reader when its role is `refute-verifier` under any plugin's name, or when a
role other than the axis reviewer and the mutation tester is briefed to
refute, disprove or act as a skeptic against findings or claims; one a hook
refused, or one sent to the background that reported failed, killed or
stopped, is not one.

Silent where no verifier is owed or the review is not finished: no major
recorded, a second reader running, a review agent of this review still
running in the background, a file only read or edited, a first Write that
updated a file an earlier session wrote (a posting or an apply), and a file
this conversation was already handed back for. Fails open: any error, and a
hand-back it cannot record, emit nothing.
"""
import hashlib
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_findings import (frontmatter, is_findings, majors, pass_one_majors, real,  # noqa: E402
                             shell_writes)
from transcript import events_last_first, with_results  # noqa: E402

VERIFIER_ROLE = re.compile(r"(?:^|:)refute-verifier$")
OTHER_ROLES = re.compile(r"(?:^|:)(?:axis-reviewer|mutation-tester)$")
REVIEW_ROLES = re.compile(r"(?:^|:)(?:axis-reviewer|mutation-tester|refute-verifier)$")
ROLE_NAMES = re.compile(r"[\w:-]*refute-verifier")
STANCE = re.compile(r"\brefut|\bskeptic|\bdisprov|\bfalsif", re.I)
AIM = re.compile(r"\b(?:findings?|draft|claims?)\b", re.I)
LAUNCHED = re.compile(r"agentId:\s*([\w-]+)")
NOTICE = re.compile(r"<task-id>\s*([\w-]+)\s*</task-id>.*?<status>\s*(\w+)\s*</status>", re.S)
ENDED = {"failed", "killed", "stopped"}
REVIEW_SKILL = re.compile(r'"skill"\s*:\s*"(?:[\w-]+:)?review-pr"|<command-name>/?(?:[\w-]+:)?review-pr</command-name>')

HAND_BACK = (
    "unverified-major: the findings file `%s` records %d major finding%s, and no second reader "
    "completed in this review: none was dispatched, or the one dispatched failed, was killed or was "
    "stopped. review-pr's Pass 2 skips its verifier only when both hold: the diff was "
    "reviewed inline AND Pass 1 produced no major finding. A small diff alone never skips it, because "
    "a major finding is the one most worth a second read before it reaches the author. %s Merge the "
    "verdicts into the file's Pass 2 and final findings, correct the counts, and tell the requester "
    "what changed. If the requester told you to skip the second reader, say so in one line instead.")
DEFAULT_PASS = (
    "Dispatch `delivery-skills:refute-verifier` now with the draft findings, a read worktree at the "
    "reviewed commit%s (create it again and enter it before dispatching if it was removed) and where "
    "its report goes, prompted to refute each finding and then sweep the diff.")
DEEP_PASS = (
    "This review's file records it as deep, so run deep mode's Pass 2 now, as review-pr's "
    "`references/deep-review.md` says: a blind re-review given none of the draft, "
    "and one skeptic per finding prompted to refute it, each in a read worktree at the reviewed "
    "commit%s (create it again and enter it before dispatching if it was removed).")


def blocks(event, kind):
    content = (event.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict) and b.get("type") == kind] if isinstance(content, list) else []


def text_of(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(text_of(v.get("text") if isinstance(v, dict) else v) for v in value)
    return ""


def is_prompt(event):
    content = (event.get("message") or {}).get("content")
    return (event.get("type") == "user" and not event.get("isMeta") and not event.get("isCompactSummary")
            and (isinstance(content, str) or (isinstance(content, list) and not blocks(event, "tool_result"))))


def on_line(path, prompt_id):
    """The stop's line of the conversation, its calls and results included,
    in the order written: through the records under the stop's prompt, or
    where the stop names none, through the last prompt."""
    events = list(events_last_first(path))
    anchor = (lambda event: event.get("promptId") == prompt_id) if prompt_id is not None else is_prompt
    events = with_results(events, anchor)
    events.reverse()
    return events


def results(events):
    """{tool_use_id: (the record holding its result, the result block)}."""
    found = {}
    for event in events:
        for block in blocks(event, "tool_result"):
            found[block.get("tool_use_id")] = (event, block)
    return found


def this_turn(events, prompt_id, result):
    """Whether a call's result was written under this stop's prompt; with no
    prompt id, whether it follows the last prompt."""
    if prompt_id is not None:
        return result[0].get("promptId") == prompt_id
    last = max((i for i, e in enumerate(events) if is_prompt(e)), default=-1)
    return events.index(result[0]) > last


def review_loaded(events):
    return any(REVIEW_SKILL.search(json.dumps(event)) for event in events
               if event.get("type") in ("assistant", "user") and not event.get("isSidechain"))


def writes(events, done):
    """[(position, real path, text written or None, its result, whether it
    created the file)] for each findings file a successful Write or shell
    command wrote; a shell write is taken as creating."""
    found = []
    for at, event in enumerate(events):
        if event.get("isSidechain") or event.get("type") != "assistant":
            continue
        for use in blocks(event, "tool_use"):
            result = done.get(use.get("id"))
            if result is None or result[1].get("is_error"):
                continue
            tool_input = use.get("input") if isinstance(use.get("input"), dict) else {}
            if use.get("name") == "Write":
                path, text = tool_input.get("file_path"), tool_input.get("content")
                pairs = [(path, text)] if isinstance(path, str) and is_findings(path, text) else []
                created = "has been updated" not in text_of(result[1].get("content"))
            elif use.get("name") == "Bash" and isinstance(tool_input.get("command"), str):
                cwd = event.get("cwd") or os.getcwd()
                pairs = [(p, t) for p, t, _ in shell_writes(tool_input["command"], cwd, unsettled=True) if is_findings(p, t)]
                created = True
            else:
                pairs = []
            for path, text in pairs:
                found.append((at, real(path), text, result, created))
    return found


def notices(events):
    """{agent id: the status its last notice reported}."""
    found = {}
    for event in events:
        said = json.dumps(event)
        if "task-notification" in said:
            for agent, status in NOTICE.findall(said.replace("\\n", "\n")):
                found[agent] = status.lower()
    return found


def dispatches(events, done):
    """[(position, role, brief, state)] for each dispatch the main thread
    sent that no hook refused; state is "done", "running" (sent to the
    background, no notice yet) or "ended" (its notice reported a failure)."""
    reported = notices(events)
    found = []
    for at, event in enumerate(events):
        if event.get("isSidechain") or event.get("type") != "assistant":
            continue
        for use in blocks(event, "tool_use"):
            tool_input = use.get("input")
            if use.get("name") not in ("Agent", "Task") or not isinstance(tool_input, dict):
                continue
            result = done.get(use.get("id"))
            if result is not None and result[1].get("is_error"):
                continue
            state = "done"
            launched = LAUNCHED.search(text_of(result[1].get("content"))) if result else None
            if tool_input.get("run_in_background") and launched:
                status = reported.get(launched.group(1))
                state = "running" if status is None else "ended" if status in ENDED else "done"
            found.append((at, tool_input.get("subagent_type") or "", tool_input.get("prompt") or "", state))
    return found


def second_reader(role, brief):
    if VERIFIER_ROLE.search(role):
        return True
    if OTHER_ROLES.search(role):
        return False
    brief = ROLE_NAMES.sub(" ", brief)
    return bool(STANCE.search(brief) and AIM.search(brief))


def names(brief, marks):
    return any(mark and mark in brief for mark in marks)


def turn_files(events, prompt_id, written):
    """(path, text, frontmatter keys) for each findings file a successful
    write touched in this turn, once each, read as it stands now, where this
    conversation's first write to it created it."""
    checked = set()
    for _, path, _, result, _ in written:
        if path in checked or not this_turn(events, prompt_id, result):
            continue
        checked.add(path)
        if not next(created for _, p, _, _, created in written if p == path):
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                now = fh.read()
        except OSError:
            now = next((t for _, p, t, _, _ in reversed(written) if p == path and t), None)
        if not now or not is_findings(path, now):
            continue
        yield path, now, frontmatter(now)


def review_dispatches(events, written, sent, path, sha):
    """[(role, brief, state)] for the dispatches that belong to the review
    that wrote `path`: those naming its commit or its path, and those naming
    no findings file's commit and not its path between the last write to
    another findings file before it and the first one after it."""
    own = [sha[:7], path]
    others = [frontmatter(t).get("reviewed_sha", "").strip("'\" ")[:7]
              for _, p, t, _, _ in written if t and p != path]
    last = max(a for a, p, _, _, _ in written if p == path)
    start = max((a for a, p, _, _, _ in written if p != path and a < last), default=-1)
    end = min((a for a, p, _, _, _ in written if p != path and a > last), default=len(events))
    return [(role, brief, state) for a, role, brief, state in sent
            if names(brief, own) or (start < a < end and not names(brief, others))]


def owed(events, prompt_id):
    """(path, majors, reviewed commit, depth) for the first findings file
    written in this turn that holds a major and whose review sent no second
    reader, else None."""
    if not review_loaded(events):
        return None
    done = results(events)
    written = writes(events, done)
    sent = dispatches(events, done)
    for path, now, keys in turn_files(events, prompt_id, written):
        sha = keys.get("reviewed_sha", "").strip("'\" ")
        review = review_dispatches(events, written, sent, path, sha)
        if any(state != "ended" and second_reader(role, brief) for role, brief, state in review):
            continue
        if any(state == "running" and (REVIEW_ROLES.search(role) or names(brief, [sha[:7], path]))
               for role, brief, state in review):
            continue
        first = pass_one_majors(now)
        count = first if keys.get("kind", "").strip("'\" ") == "delta-review" else max(majors(now) or 0, first)
        if count:
            return path, count, sha, keys.get("depth", "").strip("'\" ")
    return None


def remembered(payload, path):
    key = "%s\0%s" % (payload.get("session_id"), path)
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-unverified-major",
                        hashlib.sha1(key.encode("utf-8", "replace")).hexdigest())
    if os.path.exists(flag):
        return True
    try:
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "w") as fh:
            fh.write("handed back\n")
    except OSError:
        return None
    return False


def main():
    payload = json.load(sys.stdin)
    path = payload.get("transcript_path") or ""
    if not payload.get("session_id") or not os.path.isfile(path):
        return
    found = owed(on_line(path, payload.get("prompt_id")), payload.get("prompt_id"))
    if not found or remembered(payload, found[0]) is not False:
        return
    file, count, sha, depth = found
    commit = " (`%s`)" % sha if sha else ""
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "Stop",
        "additionalContext": HAND_BACK % (file, count, "" if count == 1 else "s",
                                          (DEEP_PASS if depth == "deep" else DEFAULT_PASS) % commit)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
