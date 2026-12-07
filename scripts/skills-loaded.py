#!/usr/bin/env python3
"""Which skills one conversation loaded, read from its transcript.

    python3 scripts/skills-loaded.py [--subagents] [SESSION-ID | PATH.jsonl]

Prints one line per conversation, skills in the order first loaded:

    <id>: loaded <skill>, <skill> (before compaction)
    <id>: loaded none

A load is a Skill tool call that did not fail, a typed slash command that brought a
skill's text in, or a skill preloaded into a subagent. "(before compaction)" marks a skill whose every load precedes the last
compaction, which can cut or drop its text.

A session id is looked up under the projects folder of $CLAUDE_CONFIG_DIR, or of
~/.claude. With no argument the session named by $CLAUDE_CODE_SESSION_ID is read, which
Claude Code sets in its shell. A subagent's shell names its parent's session, so a
subagent finds its own line under --subagents.

--subagents adds a line for each transcript under <id>/subagents/ beside the main one.
Exit 0 when every transcript asked for was read; otherwise one line on stderr, exit 1.
"""
import argparse
import glob
import json
import os
import re
import sys

TYPED = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
SKILL_BODY = "Base directory for this skill"
PRELOADED = "<skill-format>true</skill-format>"


class Unreadable(Exception):
    pass


def projects_dir():
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(config, "projects")


def find(session):
    pattern = os.path.join(glob.escape(projects_dir()), "*", glob.escape(session) + ".jsonl")
    found = sorted({os.path.realpath(p) for p in glob.glob(pattern)})
    if not found:
        raise Unreadable("no transcript for session %s under %s" % (session, projects_dir()))
    if len(found) > 1:
        raise Unreadable("%d transcripts for session %s, give one by path: %s"
                         % (len(found), session, " ".join(found)))
    return found[0]


def resolve(argument):
    if argument is None:
        session = os.environ.get("CLAUDE_CODE_SESSION_ID")
        if not session:
            raise Unreadable("no session to read: give a session id or a transcript path")
        return find(session)
    if os.path.isfile(argument):
        return argument
    if os.sep in argument or argument.endswith(".jsonl"):
        raise Unreadable("no such file: %s" % argument)
    return find(argument)


def records(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().split("\n")
    except OSError as e:
        raise Unreadable("cannot read %s: %s" % (path, e.strerror)) from e
    read = []
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except ValueError:
            record = None
        if not isinstance(record, dict):
            # The piece after the last newline is empty, or a record still being written.
            if number == len(lines) and read:
                break
            if not read:
                raise Unreadable("not a transcript: %s" % path)
            raise Unreadable("cannot read line %d of %s" % (number, path))
        read.append(record)
    if not any(r.get("type") in ("user", "assistant") for r in read):
        raise Unreadable("not a transcript: %s" % path)
    return read


def blocks(record):
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content or [] if isinstance(b, dict)]


def loads_in(read, path):
    """(position, skill) per load in the records read from path, and the position of the last compaction."""
    found, typed, failed, unnamed, compacted = [], {}, set(), [], -1
    for position, record in enumerate(read):
        if record.get("subtype") == "compact_boundary":
            compacted = position
        for block in blocks(record):
            if record.get("type") == "assistant":
                if block.get("type") == "tool_use" and block.get("name") == "Skill":
                    given = block.get("input") or {}
                    if not isinstance(given, dict):
                        unnamed.append((position, block.get("id")))
                    elif given.get("skill"):
                        found.append((position, str(given["skill"]), block.get("id")))
            elif block.get("type") == "tool_result" and block.get("is_error"):
                failed.add(block.get("tool_use_id"))
            elif block.get("type") == "text":
                text = str(block.get("text") or "")
                command = TYPED.search(text)
                if command and text.lstrip().startswith("<command-"):
                    if record.get("isMeta") and PRELOADED in text:
                        found.append((position, command.group(1), None))
                    elif record.get("uuid"):
                        typed[record["uuid"]] = command.group(1)
                elif text.startswith(SKILL_BODY) and record.get("parentUuid") in typed:
                    found.append((position, typed[record["parentUuid"]], None))
    for position, use in unnamed:
        if use not in failed:
            raise Unreadable("cannot read the Skill call on line %d of %s" % (position + 1, path))
    return [(p, s) for p, s, use in found if use is None or use not in failed], compacted


def line_for(path):
    found, compacted = loads_in(records(path), path)
    last = {}
    for position, skill in sorted(found):
        last[skill] = position
    names = [s + (" (before compaction)" if p < compacted else "") for s, p in last.items()]
    return "%s: loaded %s" % (os.path.splitext(os.path.basename(path))[0], ", ".join(names) or "none")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", nargs="?", help="a session id or a transcript path")
    parser.add_argument("--subagents", action="store_true", help="add a line per subagent transcript")
    args = parser.parse_args(argv)
    try:
        path = resolve(args.session)
        paths = [path]
        if args.subagents:
            under = os.path.join(glob.escape(os.path.splitext(path)[0]), "subagents", "**", "*.jsonl")
            paths += sorted(glob.glob(under, recursive=True))
        out = [line_for(p) for p in paths]
    except Unreadable as e:
        print("skills-loaded: %s" % e, file=sys.stderr)
        return 1
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
