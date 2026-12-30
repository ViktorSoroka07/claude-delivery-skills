#!/usr/bin/env python3
"""PreToolUse hook (Bash, a terminal multiplexer's script tool, and the desktop
app's session-start tool): refuse a call that starts another Claude Code
session without naming its model.

A session started with no model runs on its starter's, and a coordinator runs
on the dearest one, so a build meant for a smaller model runs on the largest
and only the bill says so; a child started that way starts its own children
the same way. The rule that a start names its model lives in
coordinating-sessions, which nothing makes a coordinator load, and a gate on
loading it does not move the act, so the check sits on the act. The refusal
gives a successor that goes on with a filling session's own work that session's
model, since asking a reviewer about it can end the turn a start is allowed on. For any
other session it asks for the requester's model; with none named, for the one a configured
stronger reviewer picks; with no reviewer, for a child that writes code, runs a
bed or reviews a diff, one tier below the session's own. It gives no model id:
the hook cannot know the session's tier, and ids change.

Two routes are read. The desktop app's start tool, bar four shapes, which pass
as its own schema words them: a proposal's start, which carries the proposal's
id and otherwise only a wake flag or, after an offer card, the brief; an offer
card, which carries a title alone; a fork, for which `model` is marked "fresh"
only; and a cloud session, for which `model` does not apply. And a terminal
multiplexer, from a shell or through its script tool, as session_starts.py
reads a start: what the hook cannot read passes, a model a variable holds or a
launcher of the user's own, since how it names a model is its own.

A subagent dispatch is left out: its model comes from its agent definition,
which delegating-to-subagents owns.

Fails open on any error: a refusal this hook cannot justify blocks real work
in every session on the machine.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_text  # noqa: E402
import session_starts  # noqa: E402
from stop_notice import NOTHING_NEEDED  # noqa: E402

START_TOOL = "mcp__ccd_session__start_session"
FIELD, FLAG = "the call's `model` field", "`--model <id>` on the command line"
TYPED = "`--model <id>` after `claude`, inside the text the call types or runs"
AGENT = {"new": "`-m claude/<model>` on the `cmux agent new` command",
         "start": "`--model <id>` behind the `--` of the `cmux agent start` command", "chat new": FLAG}


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def tool_starts_unnamed(tool_input):
    if filled(tool_input.get("proposal_id")) or tool_input.get("initiation") == "offer":
        return False
    if tool_input.get("context") == "fork" or tool_input.get("target") == "cloud":
        return False
    return not filled(tool_input.get("model"))


def command_unnamed(command):
    """Where the first start a command leaves without a model would name one."""
    for start in session_starts.in_command(command):
        if start.unnamed:
            return AGENT.get(start.verb, TYPED)
    return None


def script_unnamed(script):
    """Where the first start a script leaves without a model would name one."""
    for found in session_starts.in_script(script_text.read(script)):
        if found.start.unnamed:
            return FIELD if found.call.verb == session_starts.CHAT else TYPED
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict):
        return 0
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0
    where = None
    if tool == START_TOOL:
        where = FIELD if tool_starts_unnamed(tool_input) else None
    elif tool == "Bash" and isinstance(tool_input.get("command"), str):
        where = command_unnamed(tool_input["command"])
    elif session_starts.SCRIPT_TOOL.fullmatch(str(tool)) and isinstance(tool_input.get("script"), str):
        where = script_unnamed(tool_input["script"])
    if not where:
        return 0
    sys.stdout.write(json.dumps({
        "systemMessage": (
            "delivery-skills refused a session start that named no model, which would have run "
            "the new session on this session's model; the session names one and starts it again. "
            "%s" % NOTHING_NEEDED
        ),
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": (
                "Not an error: delivery-skills refuses a start of another session that names no "
                "model, because the new session then runs on yours, the dearest choice, made "
                "silently. A successor that goes on with your own work because your window is filling, "
                "its hand-over note written and you stopping once it starts, runs on your own model "
                "unless the requester named another: name that one and ask no reviewer. For any other "
                "session, one that lands your children's work or builds what you planned included, "
                "name the model the requester named for this work, or, where none was "
                "named, the model the work needs: ask the stronger reviewer model, where one is "
                "configured for the session; a model above your own needs that reviewer's word or "
                "the requester's. Where no reviewer is configured and the child writes code, runs "
                "a bed or reviews a diff, one tier below yours. Put it in %s and send the call "
                "again. Say which model and why in the line that announces the start, and for a "
                "model above your own whose word it is, so the requester can overrule "
                "it before the new session spends anything (`delivery-skills:coordinating-sessions` "
                "holds the rule)." % where
            ),
        }
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
