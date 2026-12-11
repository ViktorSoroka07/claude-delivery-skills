#!/usr/bin/env python3
"""PostToolUse hook (Bash): say once per phase that polling a run costs a turn per check.

Every turn re-reads the whole context, so a session that asks a CI run or a
request's checks whether they are done, one call at a time, pays a turn of its
whole transcript for each answer that says not yet, where one blocking wait
pays one. A skill sentence would not reach that moment - budgeting-agentic-work,
where it would sit, is not loaded while a session polls - so the hook speaks at
it instead: the third answer in a row from the same forge query that still
names a pending state.

A poll is re-typed between checks - another --jq filter, a 2>&1, a sleep in
front - so the query is its leading words up to the first flag, which carry the
run or request number. And only a forge CLI's answer is read for a pending
state: code and documents other commands print name "pending" with nothing
waiting. The tool's own wait is the blocking call the line recommends, never a
check, though its output repeats the pending rows it printed while waiting.
For a pull request on github.com the wait named is the bundled watcher, since
`gh pr checks --watch` sleeps through a review comment that lands while checks
run; another server keeps the tool's own wait, which the watcher refuses. The
server is read from the command and the environment, never from the clone's
remote, so a bare number in a clone of another server still gets the watcher's
line, which the watcher refuses.

Only this conversation's own line is read, anchored on the records the
transcript keeps under the call's prompt id: a transcript holds every branch
of its session, and another branch's checks or line are not this one's. A
call that names no prompt is read in file order.

Fails open: any error emits nothing.
"""
import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import argument_at, blank  # noqa: E402
from transcript import phase, told, with_results  # noqa: E402

CHECKS = 3
FORGES = ("gh", "az", "glab")

PENDING = re.compile(
    r"\b(?:in_progress|IN_PROGRESS|inProgress|queued|QUEUED|notStarted|PENDING"
    r"|pending(?![ \t]+[A-Za-z]))\b"
)
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SETUP = re.compile(r"\s*(?:(?:command\s+)?sleep\b|cd\b|export\b|[A-Za-z_]\w*=)[^;&|\n]*(?:;|&&|\n)")
SEPARATOR = re.compile(r"[;&|\n]")
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*=")
WAIT_FLAGS = ("--watch", "--live")
DURATION = re.compile(r"\d+(?:\.\d+)?[smhd]?$")

HOST_ASSIGNMENT = re.compile(r"(?:^|[\s;&|(])(?:export\s+)?GH_HOST=")
PR_URL = re.compile(r"https?://([^/]+)/[^/]+/[^/]+/pull/\d+", re.I)
WATCHER_URL = re.compile(r"^https?://[^/]+/[^/]+/[^/]+/pull/[0-9]+(?:[/?#].*)?\Z")
NUMBER = re.compile(r"[0-9]+\Z")
REPO_URL = re.compile(r"^https?://([^/]+)/([^/]+)/([^/]+?)(?:\.git)?/?$", re.I)
OWNER_NAME = re.compile(r"[^/\s$`{}*?@:]+/[^/\s$`{}*?@:]+\Z")
WATCHER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "skills", "addressing-review-feedback", "watch-pr.py")

MARK = "each check costs a whole-context turn"

LINE = (
    "delivery-skills poll watch: `%s` has answered %s three times running. Every turn "
    "re-reads the whole context, so " + MARK + ", while one blocking wait costs a "
    "single turn however long the run takes: "
)
TOOL_WAIT = (
    "the tool's own wait (`gh run watch <id>`, `gh pr checks <n> --watch`), a loop with a "
    "timeout in one call where the tool has none, or either run in the background, whose "
    "completion notice wakes the session once."
)
PR_WAIT = (
    "for this pull request, the bundled watcher `%s`, run in the background so that its "
    "exit wakes the session once. It ends on the first comment or review by another author, "
    "failed check, head move, close, removal from the merge queue or every check finishing, "
    "and at once on a review thread or a blocked merge already waiting, where "
    "`gh pr checks %s --watch` ends only when the checks do. It reads github.com alone; "
    "for a request on another server, that `--watch` is the wait."
)


def query(command):
    """The forge query a command runs, as its leading words up to the first flag
    or redirection, whether it is the tool's own wait, and the words of the
    command it heads, or None for any other
    command - a wait loop among them, whose first word is the loop's. Setup in
    front of it (a sleep, a cd, an assignment, a timeout) is skipped, and quoted
    spans and heredoc bodies are read as text. The wait is read from the command,
    never from its answer: `-w` waits only on `gh pr checks`, being
    `--workflow` on `gh run list`."""
    unfenced, stripped = blank(command)
    start = 0
    while True:
        m = SETUP.match(stripped, start)
        if not m:
            break
        start = m.end()
    end = SEPARATOR.search(stripped, start)
    first = unfenced[start:end.start() if end else len(unfenced)]
    try:
        words = shlex.split(first)
    except ValueError:
        words = first.split()
    while words and ASSIGNMENT.match(words[0]):
        words.pop(0)
    if words and words[0] == "timeout":
        words.pop(0)
        while words and (words[0].startswith("-") or DURATION.match(words[0])):
            words.pop(0)
    lead = []
    for word in words:
        if word.startswith("-") or "<" in word or ">" in word:
            break
        lead.append(word)
    if not lead or lead[0] not in FORGES:
        return None
    wait = ("watch" in lead or any(w in WAIT_FLAGS or w.split("=")[0] in WAIT_FLAGS for w in words)
            or (lead[:3] == ["gh", "pr", "checks"] and "-w" in words))
    return " ".join(lead), wait, words


def watcher(command, words):
    """The bundled watcher's command for a `gh pr` query of a github.com
    request, or None for any other query, a request on another server or a
    repository the watcher cannot read. The server is read where gh reads it: a
    GH_HOST the command sets, else the one this hook inherits, then a request
    URL's host and a `--repo` given as OWNER/NAME, HOST/OWNER/NAME or a URL; the
    clone's remote is not read, so a bare number in a clone of another server
    still gets the watcher's line, which the watcher refuses. A request the
    query leaves to the current branch, or names by anything but a number or a
    pull request URL - a branch, a variable - stays a placeholder in the
    watcher's command, since the watcher needs a number or URL; the `--watch` it
    is compared with keeps the word as typed."""
    if words[:2] != ["gh", "pr"]:
        return None
    unfenced, stripped = blank(command)
    hosts = [os.environ.get("GH_HOST") or "github.com"]
    for m in HOST_ASSIGNMENT.finditer(stripped):
        valued = unfenced[m.end():m.end() + 1].strip()
        hosts[0] = (argument_at(unfenced, m.end()) if valued else "") or "github.com"
    typed, repo = None, None
    for i, word in enumerate(words[3:], 3):
        if word in ("-R", "--repo") and i + 1 < len(words):
            repo = words[i + 1]
        elif word.startswith(("--repo=", "-R")) and word not in ("-R", "--repo"):
            repo = word.split("=", 1)[1] if word.startswith("--repo=") else word[2:].removeprefix("=")
        elif i == 3 and not word.startswith("-"):
            typed = word
    url = PR_URL.match(typed or "")
    if url:
        hosts.append(url.group(1))
    if repo:
        named = REPO_URL.match(repo)
        if named:
            hosts.append(named.group(1))
            repo = "%s/%s" % named.group(2, 3)
        elif repo.count("/") == 2:
            hosts.append(repo.split("/")[0])
            repo = repo.split("/", 1)[1]
    if any(host.lower() != "github.com" for host in hosts):
        return None
    if repo and not OWNER_NAME.match(repo):
        return None
    ready = typed is not None and (NUMBER.match(typed) or WATCHER_URL.match(typed))
    command = "python3 %s %s%s --timeout 1800" % (
        shlex.quote(WATCHER), shlex.quote(typed) if ready else "<number or URL>",
        " --repo " + shlex.quote(repo) if repo else "")
    return PR_WAIT % (command, "<number or URL>" if typed is None
                      else typed if "$" in typed else shlex.quote(typed))


def pending(answer):
    """The pending state an answer names, or None."""
    m = PENDING.search(ANSI.sub("", answer or ""))
    return m.group(0) if m else None


def result_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text") or "" for b in content if isinstance(b, dict))
    return ""


def earlier_pending(events, key, current_id):
    """How many answers in a row, just before this call and in this phase, the
    same query gave that still name a pending state. A failed call neither
    counts nor breaks the run; the tool's own wait on the same query ends it,
    as an answer that is no longer pending does. Only the session's own assistant and user records
    are read: the copy of each API request a transcript also keeps repeats every
    call under the same id, and read as a second check it fires on two."""
    results = {}
    run = 0
    for event in events:
        if event.get("type") not in ("assistant", "user"):
            continue
        content = (event.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in reversed(content):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_result":
                results[block.get("tool_use_id")] = block
            elif block.get("type") == "tool_use" and block.get("name") == "Bash" \
                    and block.get("id") != current_id:
                command = (block.get("input") or {}).get("command")
                seen = query(command) if isinstance(command, str) else None
                if not seen or seen[0] != key:
                    continue
                if seen[1]:
                    return run
                result = results.get(block.get("id"))
                if result is None or result.get("is_error"):
                    continue
                if not pending(result_text(result.get("content"))):
                    return run
                run += 1
    return run


def main():
    payload = json.load(sys.stdin)
    if payload.get("tool_name") != "Bash":
        return
    response = payload.get("tool_response")
    if not isinstance(response, dict) or response.get("interrupted"):
        return
    command = (payload.get("tool_input") or {}).get("command") or ""
    seen = query(command)
    if not seen or seen[1]:
        return
    key = seen[0]
    state = pending("%s\n%s" % (response.get("stdout") or "", response.get("stderr") or ""))
    if not state:
        return
    path = payload.get("transcript_path") or ""
    if not path or not os.path.isfile(path):
        return
    events = list(phase(path))
    prompt_id = payload.get("prompt_id")
    if prompt_id:
        events = with_results(events, lambda event: event.get("promptId") == prompt_id)
    if earlier_pending(events, key, payload.get("tool_use_id")) + 1 < CHECKS \
            or told(path, MARK, events):
        return
    sys.stdout.write(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": LINE % (key, state) + (watcher(command, seen[2]) or TOOL_WAIT),
        }
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
