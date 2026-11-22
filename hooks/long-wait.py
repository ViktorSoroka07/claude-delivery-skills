#!/usr/bin/env python3
"""PostToolUse and PostToolUseFailure hook (Bash): tell a subagent once that a wait outlasted its prompt cache.

A subagent's prompt cache lasts five minutes unless its writes were made for an
hour, and a shell call that runs longer - a test suite, a loop polling a file or
a process - leaves the cache expired when it returns, so the next call re-reads
the whole context at full price where a call inside the window reads it at a
tenth. Over four months of kept runs that was most of what subagents paid in
cold re-reads, and 137 of the 218 cold shell waits came after an earlier wait of
four minutes or more in the same run: an agent that has waited long once waits
long again. A call's command does not say how long it will run (11% of the loops
that poll and 3% of the suite runs reached five minutes), so a stop at the
command would be wrong nineteen times in twenty; the line speaks after the
first long wait, where it cannot be wrong about that call, and asks that further
waits be cut into slices under the lifetime, each of which costs a tenth.

Only a subagent is told: a main session's own return is `cold-return.py`'s, and
its lifetime is an hour. The agent's own transcript, kept in a folder beside
the session's, is the only one read: for the call's record time, its context
size and the lifetime its latest writes were made for, and for whether the line
was already injected.

A call's age is the time since its record was written, so a pause before it ran
counts toward it. The lifetime is read from the latest writes that carried
tokens, and where none is in reach nothing is said. An exclusive marker in the
temp folder, named after the agent's id, keeps two calls that return together from both
speaking before the first line is in the transcript.

Half the agents are held out on purpose: an agent whose id hashes odd is never
told, so a later reading of the kept transcripts has a control that ran under
the same models and tasks, which a before-and-after comparison never has. The
rule is deterministic (the first byte of the id's SHA-256, odd), so a held-out
run needs no trace: its id says which arm it was in. Setting HOLDOUT to False
ends the experiment and tells every agent.

The whole hook is behind an opt-in: unless DELIVERY_SKILLS_LONG_WAIT is set to
1 it reads nothing, writes nothing and leaves no marker, so an installed plugin
changes no session's behaviour until its owner turns the experiment on. The
gate is checked first, before the hold-out, which stays as it is where the gate
is open.

Fails open: any error emits nothing, except a temp folder that refuses the
marker, where the line still goes out and the transcript check alone keeps it
to once per agent.
"""
import itertools
import datetime
import hashlib
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transcript import LOOK, events_last_first  # noqa: E402

MIN_CONTEXT = 100_000
SHORT_LIFETIME = 300
LONG_LIFETIME = 3600
HOLDOUT = True
GATE = "DELIVERY_SKILLS_LONG_WAIT"

MARK = "outlasted its prompt cache"

LINE = (
    "delivery-skills long wait: that call ran %d minutes, which " + MARK + " (%d minutes), so "
    "your next call re-reads your whole context, about %dk tokens, at full price where a call "
    "inside the window reads it at a tenth. Do not hold another call past the lifetime: poll in "
    "slices under it (a loop capped at 240 seconds, run again where the job has not finished), "
    "so each slice costs a tenth of a re-read, and start a job that itself needs longer in the "
    "background rather than cutting it off."
)


def stamp(iso):
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def own_transcript(payload):
    path = payload.get("transcript_path") or ""
    agent = payload.get("agent_id")
    if not (path and agent):
        return ""
    base = path[:-len(".jsonl")] if path.endswith(".jsonl") else path
    return os.path.join(base, "subagents", "agent-%s.jsonl" % agent)


def told(path):
    for event in events_last_first(path):
        attachment = event.get("attachment")
        if isinstance(attachment, dict) and attachment.get("type") == "hook_additional_context":
            content = attachment.get("content")
            if any(MARK in text for text in (content if isinstance(content, list) else [content])
                   if isinstance(text, str)):
                return True
    return False


def usage_of(event):
    u = (event.get("message") or {}).get("usage")
    return u if isinstance(u, dict) else None


def reading(path, call):
    """(issued, context, lifetime) for the call, or None where its record, a usage of its own message or a write
    that dates the lifetime is not among the last records. The usage is the call's own message's: an older record's
    would be the context before a compaction or a smaller one."""
    events = list(itertools.islice(events_last_first(path), LOOK))
    at = next((i for i, event in enumerate(events)
               if any(isinstance(b, dict) and b.get("type") == "tool_use" and b.get("id") == call
                      for b in (event.get("message") or {}).get("content") or []
                      if isinstance((event.get("message") or {}).get("content"), list))), None)
    if at is None:
        return None
    issued = stamp(events[at].get("timestamp") or "")
    message = (events[at].get("message") or {}).get("id")
    own = [usage_of(e) for e in events if e.get("type") == "assistant" and usage_of(e)
           and (e is events[at] or (message and (e.get("message") or {}).get("id") == message))]
    if issued is None or not own:
        return None
    context = sum(own[0].get(k) or 0 for k in
                  ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    lifetime = None
    for e in events:
        written = (usage_of(e) or {}).get("cache_creation") if e.get("type") == "assistant" else None
        if isinstance(written, dict) and (written.get("ephemeral_1h_input_tokens")
                                          or written.get("ephemeral_5m_input_tokens")):
            lifetime = LONG_LIFETIME if written.get("ephemeral_1h_input_tokens") else SHORT_LIFETIME
            break
    return None if lifetime is None else (issued, context, lifetime)


def held_out(agent):
    return HOLDOUT and hashlib.sha256(agent.encode()).digest()[0] & 1 == 1


def first_word(agent):
    """True once per agent: the marker a run leaves in the temp folder is created exclusively, so two calls of
    one parallel batch that return together cannot both speak before either line is written to the transcript."""
    try:
        name = "delivery-skills-long-wait-%s" % "".join(c for c in agent if c.isalnum() or c in "-_")
        os.close(os.open(os.path.join(tempfile.gettempdir(), name), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        return True
    except FileExistsError:
        return False
    except OSError:
        return True


def main():
    if os.environ.get(GATE) != "1":
        return
    payload = json.load(sys.stdin)
    if payload.get("tool_name") != "Bash" or not payload.get("agent_id"):
        return
    if (payload.get("tool_input") or {}).get("run_in_background"):
        return
    path = own_transcript(payload)
    call = payload.get("tool_use_id")
    if not path or not call or not os.path.isfile(path):
        return
    found = reading(path, call)
    if not found:
        return
    issued, context, lifetime = found
    waited = time.time() - issued
    if waited < lifetime or context < MIN_CONTEXT or held_out(payload["agent_id"]) or told(path) or not first_word(payload["agent_id"]):
        return
    sys.stdout.write(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": payload.get("hook_event_name") or "PostToolUse",
            "additionalContext": LINE % (waited // 60, lifetime // 60, context // 1000),
        }
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
