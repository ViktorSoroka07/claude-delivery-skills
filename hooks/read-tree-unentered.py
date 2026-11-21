#!/usr/bin/env python3
"""PreToolUse hook (the dispatch tool under either of its names, Agent or
Task): stop a review's dispatch while the session stands outside the worktree
the review reads.

A language server answers for the checkout the session stands in. A review
that reads its pinned worktree from the clone gets answers about the clone's
branch, falls back to text search, and misses the caller that never spells the
name. The skill tells the session to enter the worktree before it dispatches,
and whether it has is a fact the call shows: the session's working directory
is, or is not, the tree its agents are sent to read. An agent dispatched from
outside has every command refused if the session enters afterwards, so the
first dispatch is the last moment the order can be put right, and context
added here would arrive beside the agent's result. The hook stops the call
instead.

It stops only where all of this holds: the dispatch goes to one of the
plugin's review agents, `review-pr` is loaded in the conversation, the brief
names a linked worktree of the session's repository, the session stands in a
tree at another commit, and every tree it could be sent to enter holds the
project configuration the session already runs. Entering a folder loads its
instruction files and hooks, so where a tracked one differs, or the tree holds
one of its own that is uncommitted or ignored, the hook says nothing and the
skill's own rule decides. The check reads those files' paths, not what they import or run.
A session that is itself in a linked worktree can enter only a tree under the
clone's `.claude/worktrees/`, so for any other the hook says nothing too.

Another hook may stop the same call, and the session is then shown one reason
only, the others' stops spent unseen. The skill gate stops a conversation's
first dispatch until its skill is loaded, so this hook stands back from that
one call and stops the next. And its own stop counts only once the stopped
call's result in the transcript carries this hook's words; until then the
next dispatch is stopped again, STOPS times at most.

The calls sent beside a stopped one are stopped with it, their briefs written
before the session entered. Whether the stopped call's result is on disk when
they arrive is not settled: a message's calls have been seen written one at a
time, the result, reason and all, ahead of the next call, and seen reaching
the transcript together after every one had passed its hooks. So a call is a
sibling until the transcript shows a later assistant message has begun, or,
where the stopped call's own line is not written yet, for the length of the
sibling window.

Fails open on any error, and wherever the stop cannot be recorded: a stop not
remembered repeats on every retry, which is a block.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

PLUGIN = "delivery-skills"
REVIEWERS = {"axis-reviewer", "refute-verifier", "mutation-tester"}
MUTATOR = "mutation-tester"
SKILL = "review-pr"
GATE_SKILL = "delegating-to-subagents"
CONFIGURATION = [":(glob,icase)**/.claude/**", ":(glob,icase)**/CLAUDE.md", ":(glob,icase)**/CLAUDE.local.md",
                 ":(glob,icase)**/.mcp.json"]
ENTERABLE_FROM_A_TREE = "/.claude/worktrees/"
MARK = "before the session has entered the worktree its review reads"
STOPS = 3
SIBLING_WINDOW_SECONDS = 300
GIT_BUDGET_SECONDS = float(os.environ.get("DELIVERY_SKILLS_TREE_BUDGET") or 6)
STARTED = time.monotonic()
PATH_IN_BRIEF = re.compile(r"(?<![\w.~-])(?:[A-Za-z]:)?/[^\s`'\"<>|;,()]+")


def git(args, cwd):
    left = GIT_BUDGET_SECONDS - (time.monotonic() - STARTED)
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=max(left, 0.1))


def said(args, cwd):
    out = git(args, cwd)
    return out.stdout.strip() if out.returncode == 0 else ""


def same(path):
    return os.path.normcase(os.path.realpath(path)).replace("\\", "/").rstrip("/")


def worktrees(cwd):
    """The repository's worktrees as (path, head), the main one first; a
    bare one has no head."""
    found = []
    for block in said(["worktree", "list", "--porcelain"], cwd).split("\n\n"):
        fields = dict(line.partition(" ")[::2] for line in block.splitlines())
        if fields.get("worktree"):
            found.append((same(fields["worktree"]), fields.get("HEAD", "")))
    return found


def alike(one, other):
    try:
        return one == other or os.path.samefile(one, other)
    except OSError:
        return False


def named_in(brief, trees):
    """The trees the brief names, in the order it first names them: by a path
    lying in one, however that path is spelled, or by the tree's own path as
    git lists it, whatever punctuation follows."""
    at = {}
    for found in PATH_IN_BRIEF.finditer(brief):
        try:
            path = same(found.group().rstrip(".:!?*_"))
        except ValueError:
            continue
        for tree in trees:
            if path == tree[0] or path.startswith(tree[0] + "/"):
                at.setdefault(tree, found.start())
    for tree in trees:
        found = re.search(r"(?<![\w.~-])%s(?![\w-]|\.\w)" % re.escape(tree[0]), brief)
        if found:
            at[tree] = min(at.get(tree, found.start()), found.start())
    return sorted(at, key=at.get)


def runs_its_configuration(tree, top):
    """Whether entering `tree` loads only project configuration the session's
    own working copy already holds. Both commands run at a tree's top, the
    patterns matching from wherever git is run."""
    if git(["diff", "--quiet", tree[1], "--", *CONFIGURATION], top).returncode != 0:
        return False
    own = git(["status", "--porcelain", "--untracked-files=all", "--ignored", "--", *CONFIGURATION], tree[0])
    return own.returncode == 0 and not own.stdout.strip()


def standing_outside(role, brief, cwd):
    """(the tree the agent is sent into, the tree the review reads or None
    where it cannot be told from its siblings, the session's own tree) where
    the brief sends its agent into a linked worktree while the session stands
    at another commit, and entering loads no configuration it does not run."""
    top = said(["rev-parse", "--show-toplevel"], cwd)
    trees = worktrees(cwd)
    stand = next((tree for tree in trees if top and alike(tree[0], same(top))), None)
    if stand is None or len(trees) < 2:
        return None
    linked = [tree for tree in trees[1:] if tree[1] and os.path.isdir(tree[0])]
    named = named_in(brief, linked)
    if not named or stand[1] in {tree[1] for tree in named}:
        return None
    enter = named
    if role == MUTATOR and len(named) == 1:
        enter = [tree for tree in linked if tree != named[0] and tree[1] == named[0][1]]
    if not enter:
        return None
    if stand != trees[0] and not all(tree[0].startswith(trees[0][0] + ENTERABLE_FROM_A_TREE) for tree in enter):
        return None
    if not all(runs_its_configuration(tree, stand[0]) for tree in {*named, *enter}):
        return None
    return named[0][0], enter[0][0] if len(enter) == 1 else None, stand[0]


def skill_loaded(transcript, skill):
    call = re.compile(r'"skill"\s*:\s*"(?:[\w-]+:)?%s"' % skill)
    slash = re.compile(r"<command-name>/?(?:[\w-]+:)?%s</command-name>" % skill)
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            return any(skill in line and (call.search(line) or slash.search(line)) for line in fh)
    except OSError:
        return False


def line_of(transcript, key, call):
    """The transcript line holding a call under `key`: `id` for the call
    itself, `tool_use_id` for its result; None where there is none yet."""
    held = re.compile(r'"%s"\s*:\s*"%s"' % (key, re.escape(call)))
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            return next((line for line in fh if call in line and held.search(line)), None)
    except OSError:
        return None


def sent_by(line):
    """The id of the assistant message a transcript line belongs to; None for
    any other line."""
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    message = entry.get("message")
    return message.get("id") if isinstance(message, dict) and isinstance(message.get("id"), str) else None


def still_its_message(transcript, call):
    """Whether the assistant message that sent `call` is the latest one: False
    once a later message has begun, None where the call's line is not on disk."""
    held = re.compile(r'"id"\s*:\s*"%s"' % re.escape(call))
    message = None
    try:
        with open(transcript, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if message is None:
                    if call in line and held.search(line):
                        message = sent_by(line) or ""
                elif '"assistant"' in line and sent_by(line) not in (None, message):
                    return False
    except OSError:
        return None
    return None if message is None else True


def flag_file(payload, act):
    key = "%s-main-%s" % (payload.get("session_id"), act)
    return os.path.join(tempfile.gettempdir(), "delivery-skills-gate", re.sub(r"[^\w.-]", "_", key)[:160])


def state(flag):
    """A flag's words and its age in seconds; no words where it cannot be read."""
    try:
        with open(flag, encoding="utf-8") as fh:
            return fh.read().split(), time.time() - os.path.getmtime(flag)
    except OSError:
        return [], 0


def gate_stops(payload, transcript, call, stood_back):
    """Whether the skill gate's own stop lands on this call: a conversation's
    first dispatch with its skill unread. Where the gate has left no flag and
    this hook has stood back for it once already, no gate is running."""
    if skill_loaded(transcript, GATE_SKILL):
        return False
    words, _ = state(flag_file(payload, "dispatch"))
    return words == ["stopped", call] or (not words and not stood_back)


def record(path, state="done"):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(state + "\n")
        return True
    except OSError:
        return False


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict) or not payload.get("session_id") or payload.get("agent_id"):
        return 0
    tool_input = payload.get("tool_input")
    if payload.get("tool_name") not in ("Agent", "Task") or not isinstance(tool_input, dict):
        return 0
    role, brief, cwd = tool_input.get("subagent_type"), tool_input.get("prompt"), payload.get("cwd")
    call = payload.get("tool_use_id")
    if not all(isinstance(value, str) and value for value in (role, brief, cwd, call)):
        return 0
    plugin, _, role = role.rpartition(":")
    if plugin not in ("", PLUGIN) or role not in REVIEWERS or not re.fullmatch(r"\S+", call):
        return 0
    transcript = payload.get("transcript_path") or ""
    flag = flag_file(payload, "read-tree")
    stops, sibling, stood_back = 0, False, False
    if os.path.exists(flag):
        words, age = state(flag)
        stood_back = words == ["stood-back"]
        if not stood_back:
            if len(words) != 3 or words[0] != "stopped" or not words[2].isdigit():
                return 0
            stops, result = int(words[2]), line_of(transcript, "tool_use_id", words[1])
            latest = still_its_message(transcript, words[1])
            if latest is None:
                latest = result is None and 0 <= age < SIBLING_WINDOW_SECONDS
            delivered = bool(result) and MARK in result
            sibling = latest and (delivered or result is None)
            if not sibling and (delivered or stops >= STOPS or result is None):
                record(flag)
                return 0
    if not skill_loaded(transcript, SKILL):
        return 0
    found = standing_outside(role, brief, cwd)
    if not found:
        return 0
    target, read, own = found
    if not sibling and gate_stops(payload, transcript, call, stood_back):
        record(flag, "stood-back")
        return 0
    if sibling:
        why = ("this dispatch too, %s: it was sent in the same message as one stopped for that. Send it "
               "again once the session has entered or the step is skipped, its brief saying which." % MARK)
    elif not record(flag, "stopped %s %d" % (call, stops + 1)):
        return 0
    else:
        why = ("this dispatch %s. It sends an agent into `%s` while the session stands in `%s`: a language "
               "server asked from here answers about this checkout, and an agent dispatched now has every "
               "command refused if the session enters later. Unless the change touches the project "
               "configuration (review-pr step 8.1): restore the change's packages in %s, call "
               "`EnterWorktree` with `path` set to it - through `ToolSearch` "
               "(`select:EnterWorktree,ExitWorktree`) where the tool is deferred, and as a call rather than "
               "a question, since the harness asks the user itself where it needs consent - then dispatch "
               "again, each brief saying the session entered. Where the call is refused or the step is "
               "skipped, dispatch again as it was: this stop is not repeated once it has been read."
               % (MARK, target, own, "the read worktree `%s`" % read if read else "the review's read worktree"))
    sys.stdout.write(json.dumps({
        "systemMessage": (
            "delivery-skills paused this dispatch so the review can move into its read worktree first. "
            "Claude Code labels every hook stop a \"hook error\"; nothing failed."
        ),
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "Not an error: delivery-skills stops " + why,
        }
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
