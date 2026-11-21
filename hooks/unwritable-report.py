#!/usr/bin/env python3
"""PreToolUse hook (the dispatch tool under either of its names, Agent or
Task): stop a dispatch once when its brief tells the agent to write a file
the agent will not be able to write.

Nothing checks a brief against the role it is sent to. An agent told to put
its report in a file it cannot write does the work and hands the report back
in its reply, the one way left to it, and a reply is cut where it is long -
which is what the file was asked for to prevent. Two causes are readable in
the call before it is sent:

- the role holds no write tool. Its tools are read from its definition - a
  plugin's, the project's or the user's `agents/` file, as the harness loads
  them - or, for a role the harness builds in, from what that role holds;
- the file is one the harness refuses a subagent. From the version in
  `REFUSES_FROM` on, a subagent's Write to a Markdown file whose name begins
  with one of four words (`REFUSED_NAME`) is answered with "Subagents should
  return findings as text, not write report files", whatever tools the role
  holds. A name that only ends in such a word is written.

Context added here would arrive beside the agent's result, after the work is
spent, so the hook stops the call instead: once per file in a conversation,
with a reason that says what to ask for. The same dispatch sent again passes,
so a session that knows better loses one turn. While the skill gate is about
to stop the same call the hook stands back and reads the dispatch the gate
lets through: the harness hands the session one of two reasons, and the brief
is rewritten once the skill is read anyway.

Under-reports on purpose: a role whose definition is not found or not read
cleanly, one defined on the command line or in managed settings, a file the
brief names without telling the agent to write it, a version it cannot read,
and a write refused by the environment's permissions are all let through.
Fails open on any error, and wherever the stop cannot be recorded: a stop not
remembered repeats on every retry, which is a block.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REFUSES_FROM = (2, 1, 310)
REFUSED_NAME = re.compile(r"(?:report|summary|findings|analysis).*\.md$", re.I)
WRITERS = {"Write", "Edit"}
EVERY_TOOL = None
READ_ONLY = {"Agent", "Edit", "NotebookEdit", "Write"}
BUILT_IN = {
    "general-purpose": (EVERY_TOOL, set()),
    "claude": (EVERY_TOOL, set()),
    "Explore": (EVERY_TOOL, READ_ONLY),
    "Plan": (EVERY_TOOL, READ_ONLY),
    "claude-code-guide": ({"Read", "WebFetch", "WebSearch"}, set()),
    "statusline-setup": ({"Read", "Edit"}, set()),
}
BRIEF_READ = 100000
CLAUSE_READ = 200
FILES_READ = 300
DEFINITION_READ = 8000

PATH = (r"[\"*(]*(?:`(?P<quoted>[^`\n]+)`"
        r"|(?<![\w:/.])(?P<bare>(?:~|\.{1,3})?/?(?:[^\s`'\"<>|;,()*:/]+/)*[^\s`'\"<>|;,()*:/]*\.[A-Za-z0-9]{1,6})(?![\w/]))")
LEAD = (r"(?:^\s*|[^\w\s'`/._-]\s*|[.-]\s+"
        r"|\b(?:and|then|please|also|should|must|will|done|finished|finally|afterwards|end|first|next|lastly),?\s+)")
PLACE = (r":?\s*(?:(?:the|a|this|that)\s+)?(?:(?:exact|following)\s+)?(?:(?:file|path|location)\b[^\n`/]{0,30}?:?\s*)?"
         r"(?:at\s+)?")
NEXT_LINE = r"[^.\n]{0,120}?\b(?:file|path|location)\b[^.\n]{0,80}:[ \t]*\n\s*"
TOLD_TO_WRITE = re.compile(
    LEAD + r"(?:"
    r"(?P<direct>(?:over)?write|save|create)\b(?!-)" + PLACE
    + r"|(?P<verb>(?:over)?write|save|append|prepend)\b(?!-)(?P<what>[^.\n]{0,300}?)\b(?:to|into|as)\b(?:" + PLACE + "|" + NEXT_LINE + ")"
    r"|(?P<noun>(?:(?:final|full)\s+)?report\s+(?:goes\s+)?to\b)" + PLACE
    + r")" + PATH, re.I | re.M)
CLAUSE = re.compile(r"[^.;:!?\n]*$")
REFUSED = re.compile(r"\b(?:do\s+not|don't|never|not|no|instead\s+of)\b|\bread\s+and\s*$", re.I)
NOT_WRITTEN = re.compile(r"\s*(?:nothing|no)\b", re.I)
EXTENSION = re.compile(r"\.([A-Za-z0-9]{1,6})$")
COMMENT = re.compile(r"\s#.*$")
VERSION = re.compile(r"\d+(?:\.\d+)*")


def a_file(path):
    """Whether what the brief names reads as a file: it ends in an extension,
    is no address, and where it has no folder in it the extension is two
    letters or more in one case, which a dotted name in prose is not."""
    extension = EXTENSION.search(path)
    if not extension or "://" in path or (" " in path and "/" not in path):
        return False
    if "/" in path:
        return True
    end = extension.group(1)
    return len(end) >= 2 and (end == end.lower() or end == end.upper())


def files_to_write(brief):
    """The files the brief tells the agent to write, in the order it names
    them: what a writing verb is followed by, at once or after `to`, `into`
    or `as` within its sentence, where that is a file's path and neither the
    verb's clause nor its object refuses the write."""
    brief = brief[:BRIEF_READ]
    found = []
    for told in TOLD_TO_WRITE.finditer(brief):
        start = told.start("verb") if told.group("verb") else told.start("direct") if told.group("direct") else told.start("noun")
        before = CLAUSE.search(brief[max(0, start - CLAUSE_READ):start]).group(0)
        if REFUSED.search(before) or NOT_WRITTEN.match(told.group("what") or ""):
            continue
        path = (told.group("quoted") or told.group("bare")).strip().rstrip(".:")
        if a_file(path) and path not in found:
            found.append(path)
    return found


def listed(raw):
    """The names in a frontmatter value that lists tools: one line or several,
    with or without brackets, quotes, dashes and trailing comments, each
    name cut at the pattern a permission rule adds to it."""
    words = set()
    for line in raw.split("\n"):
        line = COMMENT.sub("", " " + line).strip()
        line = re.sub(r"^-\s*", "", line)
        for word in line.strip("[]").split(","):
            word = word.strip().strip("[]").strip("\"' ").split("(")[0].strip()
            if word:
                words.add(word)
    return words


def definition(path):
    """What an agent's definition file gives the harness: the role's name,
    the tools it lists (EVERY_TOOL where it lists none) and those it bars.
    None where the harness would not load the file - no frontmatter, no name
    or no description - or where its tools cannot be read."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read(DEFINITION_READ)
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    fields, key = {}, None
    for line in text.split("\n")[1:]:
        if line.strip() == "---":
            break
        if line[:1] in " \t-" or not line.strip():
            if key:
                fields[key] += "\n" + line
            continue
        key, colon, value = line.partition(":")
        key = key.strip() if colon else None
        if key:
            fields[key] = value
    else:
        return None
    name = COMMENT.sub("", fields.get("name", "")).strip().strip("\"' ")
    if not name or not fields.get("description", "").strip():
        return None
    tools = EVERY_TOOL
    if fields.get("tools", "").strip():
        tools = listed(fields["tools"])
        if not tools:
            return None
        if "*" in tools:
            tools = EVERY_TOOL
        elif fields.get("memory", "").strip():
            tools |= WRITERS | {"Read"}
    return name, tools, listed(fields.get("disallowedTools", ""))


def defined_in(folders, name, nested):
    read = 0
    for folder in folders:
        for top, dirs, files in os.walk(folder):
            dirs.sort()
            if not nested:
                del dirs[:]
            for file in sorted(files):
                if not file.endswith(".md"):
                    continue
                read += 1
                if read > FILES_READ:
                    return None
                found = definition(os.path.join(top, file))
                if found and found[0] == name:
                    return found[1], found[2]
    return None


def plugin_roots(plugin, config):
    """Where a plugin of that name is installed, the one this hook runs from
    first, then what the harness's own list of installed plugins names."""
    roots = []
    own = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(HERE)
    try:
        with open(os.path.join(own, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            if json.load(fh).get("name") == plugin:
                roots.append(own)
    except (OSError, ValueError, AttributeError):
        pass
    try:
        with open(os.path.join(config, "plugins", "installed_plugins.json"), encoding="utf-8") as fh:
            installed = json.load(fh).get("plugins") or {}
        for key in sorted(installed):
            if key.split("@")[0] == plugin:
                roots += [entry.get("installPath") for entry in installed[key]
                          if isinstance(entry, dict) and isinstance(entry.get("installPath"), str)]
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return roots


def tools_of(role, payload):
    """The tools a role holds as (listed, barred, built in or not), listed
    being EVERY_TOOL where the role takes them all; None where the role's
    definition is not found. A plugin's role is `plugin:name`, with the
    folders under its `agents/` between the two; a plain name is the
    project's, looked for from its folder upwards, then the user's, then one
    the harness builds in."""
    if not role:
        return EVERY_TOOL, set(), True
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    parts = role.split(":")
    name = parts[-1]
    if len(parts) > 1:
        folders = [os.path.join(root, "agents", *parts[1:-1]) for root in plugin_roots(parts[0], config)]
        found = defined_in(folders, name, nested=False)
        return found + (False,) if found else None
    folders = []
    folder = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd")
    folder = os.path.abspath(folder) if isinstance(folder, str) and folder else None
    while folder:
        folders.append(os.path.join(folder, ".claude", "agents"))
        folder = os.path.dirname(folder) if os.path.dirname(folder) != folder else None
    folders.append(os.path.join(config, "agents"))
    found = defined_in(folders, name, nested=True)
    if found:
        return found + (False,)
    return BUILT_IN[role] + (True,) if role in BUILT_IN else None


def can_write(tools):
    listed_tools, barred = tools[0], tools[1]
    held = WRITERS - barred
    return bool(held) if listed_tools is EVERY_TOOL else bool(held & listed_tools)


def refuses_named_files(payload):
    """Whether this session's harness refuses a subagent such a file: read
    from the version its transcript's newest records carry, False where none
    carries one."""
    from transcript import LOOK, events_last_first
    path = payload.get("transcript_path") or ""
    try:
        for seen, event in enumerate(events_last_first(path)):
            version = event.get("version")
            if isinstance(version, str) and VERSION.fullmatch(version):
                return tuple(int(part) for part in version.split(".")) >= REFUSES_FROM
            if seen >= LOOK:
                break
    except OSError:
        pass
    return False


def gate_stops(payload):
    """Whether the skill gate is about to stop this same dispatch, read with
    the gate's own functions from the state it keeps: it has not yet stopped
    one and the skill is unread, or the one it stopped is not yet on disk and
    this is its sibling. False where the gate cannot be asked."""
    try:
        spec = importlib.util.spec_from_file_location("skill_gate", os.path.join(HERE, "skill-gate.py"))
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        flag = gate.stand_aside_file(payload, "dispatch")
        transcript = gate.own_transcript(payload)
        if os.path.exists(flag):
            stopped = gate.stopped_call(flag)
            return bool(stopped) and gate.on_disk(transcript, stopped) is False
        return not gate.skill_loaded(transcript, gate.ACTS["dispatch"][0])
    except Exception:
        return False


def reason(payload):
    """Why a file this dispatch asks for will not be written: (the file, the
    words for it), or None."""
    tool_input = payload.get("tool_input")
    if payload.get("tool_name") not in ("Agent", "Task") or not isinstance(tool_input, dict):
        return None
    brief = tool_input.get("prompt")
    if not isinstance(brief, str):
        return None
    files = files_to_write(brief)
    if not files:
        return None
    role = tool_input.get("subagent_type")
    role = role if isinstance(role, str) else ""
    tools = tools_of(role, payload)
    named = [path for path in files if REFUSED_NAME.match(os.path.basename(path))]
    named = named if named and refuses_named_files(payload) else []
    why, file, other_role = [], files[0], ""
    if tools is not None and not can_write(tools):
        held = "" if tools[2] or tools[0] is EVERY_TOOL else " (its definition lists: %s)" % (", ".join(sorted(tools[0] - tools[1])) or "none")
        why.append("`%s` holds no Write or Edit tool%s" % (role, held))
        other_role = ", or send the work to a role that holds a write tool"
    if named:
        file = named[0]
        why.append("the harness refuses a subagent's Write to a Markdown file whose name begins with report, "
                   "summary, findings or analysis (\"Subagents should return findings as text, not write "
                   "report files\")")
        other_role = ""
    if not why:
        return None
    return file, (
        "its brief tells the agent to write `%s`, and %s, so that write will not happen. Change the brief "
        "before sending it again: ask for the full report in the reply, closed by an end line such as "
        "`END OF REPORT` so a cut shows%s. Do not have the agent write the file through the shell instead. "
        "If the agent can write that file after all, send the dispatch again as it is"
        % (file, " and ".join(why), other_role))


def remembered(payload, path):
    """Whether this conversation was already stopped for this file, recording
    the stop where it was not; None where it cannot be recorded."""
    key = "%s\0%s\0%s" % (payload.get("session_id"), payload.get("agent_id") or "main", path)
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-brief",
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


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(payload, dict) or not payload.get("session_id"):
        return 0
    sys.path.insert(0, HERE)
    found = reason(payload)
    if not found or gate_stops(payload):
        return 0
    path, why = found
    if remembered(payload, path) is not False:
        return 0
    sys.stdout.write(json.dumps({
        "systemMessage": (
            "delivery-skills paused a subagent dispatch whose brief asks for a file the agent cannot "
            "write, so the session can ask for the report another way. Claude Code labels every hook "
            "stop a \"hook error\"; nothing failed, and the same dispatch sent again is not paused."
        ),
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "Not an error: delivery-skills stops this dispatch once, because %s." % why,
        }
    }))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
