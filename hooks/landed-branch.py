#!/usr/bin/env python3
"""PostToolUse hook (Bash): warn when a command lands a branch on its target.

Companion to the landing-merged-work skill: the skill owns the close-out, this
fires at the moment the work lands, whichever way it happened - a merge through
one of the three forge CLIs, or a local merge run from the default branch. The
moment has no other trigger: the finishing skill hands off while the request is
still open, and the landing usually happens in a later session.

Warn-only by design, and fails open on any error - a broken backstop must not
disturb a merge that already succeeded.
"""
import itertools
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import CD_ANCHOR, blank, git_verb, target_dir  # noqa: E402
from transcript import LOOK, events_last_first  # noqa: E402

# Matched against the command with quoted spans and heredoc bodies blanked:
# both carry message text, and message text names merges without running
# them. The trailing guard on `merge` keeps the plumbing commands
# (merge-base, merge-tree) out.
FORGE_MERGE = re.compile(
    r"\bgh\b[^|;&]*\bpr\b[^|;&]*\bmerge(?![-\w])"
    r"|\bglab\b[^|;&]*\bmr\b[^|;&]*\bmerge(?![-\w])"
    r"|\baz\b[^|;&]*\brepos\b[^|;&]*\bpr\b[^|;&]*--status\s+completed\b"
)
LOCAL_MERGE = git_verb("merge")
INERT = re.compile(r"--(abort|continue|quit|help|dry-run)\b|\s-h\b")
MOVES = re.compile(r"(?<![\w./-])(?:cd|pushd|popd)(?![\w./-])")

ADVICE = (
    "landing-merged-work backstop: this command lands a branch on its target, and the "
    "close-out has no other trigger. Run it now rather than at the end of the session: "
    "confirm the local tip is contained in the request's recorded head (ancestry commands "
    "report every squash-merge as unmerged), sweep the branch and any worktree this tooling "
    "created - announcing each deleted tip SHA with the command that restores it - prune the "
    "memory entries and plan docs that name the branch, and close the tracker item where it "
    "is yours, asking for any effort figures rather than inferring them. Call the Skill tool "
    "with landing-merged-work for the full procedure.\n"
)


def git(args, cwd):
    try:
        out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=5)
    except Exception:
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def on_default_branch(repo):
    """HEAD sits on the branch the repo integrates into. A merge run from there
    lands work; the same command on a feature branch syncs the target in."""
    head = git(["symbolic-ref", "--short", "HEAD"], repo)
    if not head:
        return False
    ref = git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], repo)
    default = ref.split("/", 1)[1] if "/" in ref else ""
    return head == default if default else head in ("main", "master")


def started_in(payload):
    """The directory a command that changes directory started in, None where
    the transcript does not say. The hook runs after the command, in whatever
    directory the command left the shell. The record of the call carries the
    directory its message began in, which is the call's own unless an earlier
    call of the same message moved the shell; that call's result, written after
    the record, carries where it left it. A subagent's calls are recorded in its
    own file beside the session's."""
    try:
        path = payload["transcript_path"]
        if payload.get("agent_id"):
            path = os.path.join(os.path.splitext(path)[0], "subagents", "agent-%s.jsonl" % payload["agent_id"])
        call = payload["tool_use_id"]
        earlier = None
        for event in itertools.islice(events_last_first(path), LOOK):
            content = (event.get("message") or {}).get("content")
            items = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
            if any(c.get("id") == call for c in items):
                return earlier or event.get("cwd") or None
            if earlier is None and any(c.get("type") == "tool_result" and c.get("tool_use_id") != call for c in items):
                earlier = event.get("cwd")
    except Exception:
        pass
    return None


def merged_in(command, stripped, merge, start):
    """The repository a local merge ran in, None where it cannot be told. A
    directory change the shared reader does not follow (a subshell's, pushd's)
    could have taken the merge anywhere; a relative path is read from the
    directory the command started in, which is the hook's own only when nothing
    in the command changed directory."""
    before = stripped[: merge.start()]
    if len(MOVES.findall(before)) > len(CD_ANCHOR.findall(before)):
        return None
    if start is not None:
        os.chdir(start)
    where = target_dir(command, stripped, merge)
    if where == "" or (start is None and not (where and os.path.isabs(where))):
        return None
    return where or os.getcwd()


def lands_locally(command, stripped, payload):
    merges = list(LOCAL_MERGE.finditer(stripped))
    if not merges:
        return False
    start = started_in(payload) if MOVES.search(stripped) else os.getcwd()
    if start is not None and not os.path.isdir(start):
        start = None
    for merge in merges:
        repo = merged_in(command, stripped, merge, start)
        if repo and on_default_branch(repo):
            return True
    return False


def failed(payload):
    response = payload.get("tool_response")
    if not isinstance(response, dict):
        return False
    return bool(response.get("is_error") or response.get("interrupted"))


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if payload.get("tool_name") != "Bash" or failed(payload):
        return 0
    command = (payload.get("tool_input", {}) or {}).get("command", "") or ""
    _, stripped = blank(command)
    if INERT.search(stripped):
        return 0
    try:
        landed = FORGE_MERGE.search(stripped) or lands_locally(command, stripped, payload)
    except Exception:
        return 0
    if not landed:
        return 0
    sys.stderr.write(ADVICE)
    return 2  # PostToolUse: exit 2 surfaces stderr to the model, non-blocking


if __name__ == "__main__":
    sys.exit(main())
