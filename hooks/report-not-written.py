#!/usr/bin/env python3
"""SubagentStop hook: send an agent back, once, when its brief told it to
write its report to a file and it is about to return without having tried.

A brief names a report file so the report survives the trip back: a reply is
cut where it is long, and the cut reads as a finished sentence. An agent that
holds a write tool and is given the path still hands the whole report back in
its reply now and then, and the cut the file exists to prevent arrives with
nothing left to blame it on. The dispatching session cannot be told in time:
a background dispatch's tool result arrives at launch, before the agent has
done anything, and its return reaches the session as a notice no hook reads.
The agent can: blocking its stop keeps it running with the hook's reason as
its next instruction, and what it says after that is what the session gets.

Only a report file counts: a file the brief tells the agent to write (read as
`unwritable-report.py` reads a brief at dispatch) where the sentence asking
for it calls it a report, notes, findings or the like and the file is a prose
one, or where the brief asks for that path in the reply. Code, data and logs a
brief names are the work itself, often scoped out or conditional in ways a
pattern does not read, and asking for them after the fact invites a made-up
one. The sentence must make the write unconditional and must not refuse it.

It sends the agent back only where, beyond that, the role holds a write tool,
the file does not exist, and neither a call the agent made nor its reply names
the file. A call that names it means the agent tried - the harness refuses
some report files to a subagent, a permission may refuse any - and a refused
write is the reply's to carry, so the hook says nothing and never points at
another way to write; a reply that names it has written it elsewhere or says
why not. It also says nothing for a file whose name the harness refuses a
subagent unless the harness is known to be older than that refusal, for a path
holding a placeholder, for an agent that handed its report back through the
harness's hand-back tool, for a reply that is the harness's own error or a
user's interruption, and on a stop that a stop hook has already sent back once.

Fails open on any error, and wherever the stop cannot be recorded.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transcript import openable  # noqa: E402

HAND_BACK = "SubagentHandback"
TRANSCRIPT_READ = 50 << 20
PROSE = re.compile(r"\.(?:md|txt|rst|org|adoc)$", re.I)
REPORT_WORD = re.compile(r"\b(?:report|notes?|findings|answer|review|summary|account|write-?up|verdict|results"
                         r"|analysis|assessment|audit)\b", re.I)
NOT_A_REPORT = re.compile(r"\b(?:progress|logs?|scratch)\b", re.I)
PATH_IN_REPLY = re.compile(r"\b(?:reply|respond|answer|return|end)\b[^.\n]{0,60}\bpath\b", re.I)
CONDITION = re.compile(r"(?<!\bcheck )(?<!\bsee )\bif\b|\bunless\b|\bin case\b|\boptionally\b|\bshould\s+\w+\s+fail",
                       re.I)
REFUSAL_BEFORE = re.compile(r"\b(?:not|never|instead of)\s+(?:in|into|to)\s*[`\"'(\[*]*\Z", re.I)
ASIDE = re.compile(r"\([^()\n]*\)")
PLACEHOLDER = re.compile(r"[$<>{}]|YYYY|\bMM\b|\bDD\b")
INTERRUPTED = re.compile(r"\s*\[Request interrupted")
HARNESS_ERROR = re.compile(r"\s*API Error\b")
QUOTES = "\"'`“”‘’[]()*"


def brief_and_calls(path):
    """The agent's brief, the text of every call it made, whether it handed
    its report back through the hand-back tool, and whether its last turn is
    one the harness marks as its own error; None where the transcript cannot
    be read or holds no brief."""
    brief, calls, handed, erred = None, [], False, False
    with open(openable(path), encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            if brief is None and '"user"' not in raw:
                continue
            if brief is not None and '"assistant"' not in raw:
                continue
            try:
                event = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            content = (event.get("message") or {}).get("content")
            if brief is None:
                if event.get("type") == "user":
                    brief = content if isinstance(content, str) else "\n".join(
                        block.get("text", "") for block in content or []
                        if isinstance(block, dict) and isinstance(block.get("text"), str))
                continue
            if event.get("type") != "assistant":
                continue
            erred = bool(event.get("isApiErrorMessage"))
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    handed = handed or block.get("name") == HAND_BACK
                    calls.append(json.dumps(block.get("input"), ensure_ascii=False))
    return (brief, calls, handed, erred) if brief else None


def sentence_around(brief, at, length):
    """The sentence the file at `at` sits in, split at it, its asides in
    brackets dropped: the words before the file, the words after."""
    stops = (". ", ".\n", "\n\n", "! ", "? ", ";")
    start = max(brief.rfind(stop, 0, at) for stop in stops) + 1
    ends = [found for found in (brief.find(stop, at + length) for stop in stops) if found >= 0]
    end = min(ends or [len(brief)])
    return ASIDE.sub(" ", brief[start:at]), ASIDE.sub(" ", brief[at + length:end])


def report_file(brief, path):
    """Whether the brief asks for `path` as its report, without a condition
    or a refusal in the sentence that asks for it."""
    at = brief.find(path)
    if at < 0:
        return False
    before, after = sentence_around(brief, at, len(path))
    if CONDITION.search(before) or CONDITION.search(after) or REFUSAL_BEFORE.search(brief[max(0, at - 40):at]):
        return False
    if PATH_IN_REPLY.search(brief[at + len(path):at + len(path) + 200]):
        return True
    return bool(PROSE.search(path)) and bool(REPORT_WORD.search(before)) and not NOT_A_REPORT.search(before)


def resolved(path, cwd):
    if PLACEHOLDER.search(path):
        return None
    path = os.path.expanduser(path)
    return path if os.path.isabs(path) else os.path.join(cwd, path) if cwd else None


def named(texts, path):
    """Whether any of the texts names the file by its name: an agent that
    respells the folder - a hyphen for an underscore in a scratchpad path is
    common - still writes the file, under a path the brief does not hold."""
    name = re.split(r"[\\/]", path.rstrip("/"))[-1].strip(QUOTES)
    if not name:
        return True
    spelled = "|".join(re.escape(spelling) for spelling in {name, json.dumps(name)[1:-1]})
    whole = re.compile(r"(?<![\w.-])(?:%s)(?![\w-]|\.\w)" % spelled)
    return any(whole.search(text) for text in texts)


def older_than_refusal(payload, report):
    """Whether this harness is known to predate the refusal of report names
    to a subagent; False where its version cannot be read."""
    from transcript import LOOK, events_last_first
    try:
        for seen, event in enumerate(events_last_first(payload.get("transcript_path") or "")):
            version = event.get("version")
            if isinstance(version, str) and report.VERSION.fullmatch(version):
                return tuple(int(part) for part in version.split(".")) < report.REFUSES_FROM
            if seen >= LOOK:
                break
    except OSError:
        pass
    return False


def recorded(payload):
    """Record this agent's one stop; False where it was recorded already or
    cannot be."""
    key = "%s\0%s" % (payload.get("session_id"), payload.get("agent_id"))
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-return",
                        hashlib.sha1(key.encode("utf-8", "replace")).hexdigest())
    try:
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with open(flag, "x") as fh:
            fh.write("stopped\n")
        return True
    except OSError:
        return False


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict) or payload.get("stop_hook_active"):
        return 0
    if payload.get("hook_event_name") not in (None, "SubagentStop"):
        return 0
    path, reply = payload.get("agent_transcript_path"), payload.get("last_assistant_message")
    if not all(isinstance(value, str) and value.strip() for value in (path, reply, payload.get("session_id"),
                                                                      payload.get("agent_id"))):
        return 0
    if INTERRUPTED.match(reply) or HARNESS_ERROR.match(reply) or os.path.getsize(openable(path)) > TRANSCRIPT_READ:
        return 0
    found = brief_and_calls(path)
    if not found or found[2] or found[3]:
        return 0
    brief, calls, _, _ = found
    spec = importlib.util.spec_from_file_location("unwritable_report", os.path.join(HERE, "unwritable-report.py"))
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    files = [file for file in report.files_to_write(brief) if report_file(brief, file)]
    if not files:
        return 0
    role = payload.get("agent_type")
    tools = report.tools_of(role if isinstance(role, str) else "", payload)
    if tools is None or not report.can_write(tools):
        return 0
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else ""
    missing = []
    for file in files:
        where = resolved(file, cwd)
        if not where or os.path.exists(openable(where)) or named(calls + [reply], file):
            continue
        if report.REFUSED_NAME.match(report.base_name(file)) and not older_than_refusal(payload, report):
            continue
        missing.append(file)
    if not missing or not recorded(payload):
        return 0
    files_named = " and ".join("`%s`" % file for file in missing)
    sys.stdout.write(json.dumps({
        "decision": "block",
        "reason": (
            "delivery-skills: your brief told you to write %s, and %s not there: no call of yours "
            "named %s. Write what the brief asked for there now, in full rather than summarised, with "
            "your write tool, then reply as the brief asked. If that write is refused, reply with the "
            "full report again instead, and do not write it through the shell."
            % (files_named, "it is" if len(missing) == 1 else "they are",
               "it" if len(missing) == 1 else "them")
        ),
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
