#!/usr/bin/env python3
"""PreToolUse hook (Write, Bash): stop a new findings file once when it is
headed for a later folder of review-pr's chain while an earlier one is set.

review-pr writes its findings under the folder a chain names:
DELIVERY_SKILLS_REVIEW_DIR, else XDG_STATE_HOME's delivery-skills/review-pr,
else the same under ~/.local/state (`review_findings.chain`). A session that
composes the path from the convention it knows, rather than reading the chain
in order, passes over the variable a user set to move their reviews, and the
file lands in the folder they moved away from, where neither they nor a later
session looks for it. The write's path and the chain resolved in this
process's environment are both readable before the write happens, so the
hook stops it there, naming the folder the chain resolves to.

What it stops: a Write, or a shell redirect, `tee`, `cp`, `mv` or `install`,
creating a findings file (`review_findings.is_findings`: its frontmatter, or
a round's or the fallback's name) inside a later link's folder and outside
the resolved one - once per file in a conversation, the same write sent
again passing, since a path the requester named for the findings wins over
the chain. A file that already exists is an earlier round being rewritten,
and a round copied or moved within that folder an earlier round renamed;
both pass, as does any write outside the chain's folders: the clone-root
fallback, a path the requester named elsewhere.

The environment read is the one Claude Code gives its hooks, which is the one
its shell tool starts from; a variable a session's shell sets for itself, or
exports from a profile only an interactive shell reads, is not seen, and a
link the hook cannot see is never the one it names. A first link set to a
relative path names nothing it can resolve, and the hook says nothing. A
shell path it cannot settle passes: a variable neither the command nor the
environment gives, one the command assigns only under a condition, a folder
a `cd` it cannot follow moves to, and a write inside `sh -c` or an
interpreter. Fails open on any error, and wherever the stop cannot be
recorded: a stop not remembered repeats on every retry, which is a block.
"""
import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from review_findings import is_findings, passed_over, real, shell_writes, within  # noqa: E402

LABEL = {
    "DELIVERY_SKILLS_REVIEW_DIR": "`DELIVERY_SKILLS_REVIEW_DIR`",
    "XDG_STATE_HOME": "`XDG_STATE_HOME`'s `delivery-skills/review-pr`",
    "HOME": "the default `~/.local/state/delivery-skills/review-pr`",
}


def targets(payload):
    """(path, text written where known, the file copied or moved there) for
    each file the call writes."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    if payload.get("tool_name") == "Write":
        path, text = tool_input.get("file_path"), tool_input.get("content")
        return [(path, text if isinstance(text, str) else None, None)] if isinstance(path, str) and os.path.isabs(path) else []
    if payload.get("tool_name") == "Bash":
        command = tool_input.get("command")
        cwd = payload.get("cwd") or os.getcwd()
        return shell_writes(command, cwd) if isinstance(command, str) else []
    return []


def strays(payload):
    """(path, the resolved link, the later link) for each new findings file
    the call writes into a passed-over folder. A round copied or moved from
    the same folder is an earlier round renamed, and passes."""
    for path, text, source in targets(payload):
        if os.path.lexists(path) or not is_findings(path, text):
            continue
        hit = passed_over(path)
        if hit and not (source and os.path.lexists(source) and within(real(source), hit[1][1])):
            yield (path,) + hit


def remembered(payload, path):
    """Whether this conversation was already stopped for this file, recording
    the stop where it was not; None where it cannot be recorded."""
    key = "%s\0%s\0%s" % (payload.get("session_id"), payload.get("agent_id") or "main", real(path))
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-findings-folder",
                        hashlib.sha1(key.encode("utf-8", "replace")).hexdigest())
    if os.path.exists(flag):
        return True
    try:
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "w") as fh:
            fh.write("stopped\n")
    except OSError:
        return None
    return False


def reason(path, resolved, later):
    rest = os.path.relpath(os.path.dirname(real(path)), later[1])
    folder = os.path.normpath(os.path.join(resolved[1], rest))
    return (
        "Not an error: delivery-skills stops this write once, because `%s` is a new findings file in %s "
        "(`%s`), the folder review-pr uses only while every variable before it in its chain is unset, "
        "and %s is set: the chain resolves to `%s`. Write the file in `%s` instead, its round numbered "
        "from the rounds in that folder, and give that path in the hand-off. If the requester named this "
        "path for the findings, send the same write again." % (
            path, LABEL[later[0]], later[1], "`%s`" % resolved[0], resolved[1], folder))


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict) or not payload.get("session_id"):
        return 0
    found = next((hit for hit in strays(payload) if remembered(payload, hit[0]) is False), None)
    if not found:
        return 0
    sys.stdout.write(json.dumps({
        "systemMessage": (
            "delivery-skills paused a review's findings file headed for a folder the review folder's "
            "variable moved away from. Claude Code labels every hook stop a \"hook error\"; nothing "
            "failed, and the same write sent again is not paused."
        ),
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason(*found),
        }
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
