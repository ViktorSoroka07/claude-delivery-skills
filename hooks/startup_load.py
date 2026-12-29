"""What a session loads before its first message, for the context meter's
start-up line.

The transcript holds nothing of it at the first prompt: the instruction files,
the skill list and the tool schemas are written with the first call. So the
measure is taken at a later prompt, from what that call carried, while that
call's turn is still the only one to have made one. The total is the call's
own usage. Each part is the characters of what was sent, scaled by that call's
own ratio of tokens to characters. Claude Code's system prompt, built-in tools
and environment lines are a floor that no setting of the user's removes, so
the budget is compared with the rest: what this setup loads. The skill list is
counted whole, the few skills Claude Code bundles among it, since its record
does not tell them apart.

A load over budget stays over budget session after session, and a line in
every one of them is a line nobody reads. So the line comes back only once
the load has grown by a tenth since it was last given, or after a week. The
record of the last one is kept outside every repository.
"""
import json
import os
import re
import time

from transcript import events_last_first, openable, parsed

DEFAULT_BUDGET = 20000
GROWTH = 1.10
WEEK = 7 * 24 * 3600
HEAD_BYTES = 16 << 20
SHOWN = 3
QUOTED_WORDS = 4
QUOTED_CHARS = 40
UNSAFE = re.compile(r"[^A-Za-z0-9_-]")

LINE = (
    "delivery-skills context meter: this session loaded %s tokens of context before its first "
    "message, and %s of them are what this setup adds to Claude Code's own, more than the %s "
    "the meter budgets for it%s. The largest parts: %s. Tell the user in "
    "one sentence at the end of this reply, with these figures; whether to cut any of it is "
    "theirs to decide. DELIVERY_SKILLS_STARTUP_BUDGET sets the budget in tokens, and 0 turns "
    "this line off."
)


def budget():
    try:
        value = int(os.environ["DELIVERY_SKILLS_STARTUP_BUDGET"])
    except Exception:
        return DEFAULT_BUDGET
    return max(value, 0)


def state_path():
    root = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(
        os.path.expanduser("~"), ".local", "state", "delivery-skills")
    return os.path.join(root, "startup-load.json")


def tokens_of(event):
    """The context a main-thread call carried, or 0 where the record is not a
    call: a subagent's turn, or the placeholder an API error leaves, which
    reports no usage."""
    usage = (event.get("message") or {}).get("usage")
    if (event.get("type") != "assistant" or event.get("isSidechain")
            or not isinstance(usage, dict)):
        return 0
    return sum(usage.get(k) or 0 for k in (
        "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def later_turn_called(path):
    """Whether a turn after the first call's has made a call of its own. A
    prompt that made no call - a local command, one interrupted first - is no
    turn here, and this prompt's own record is not yet in the file when the
    hook runs."""
    turn, called = None, False
    for event in events_last_first(path):
        if tokens_of(event):
            called = True
        elif called and event.get("promptId"):
            if turn not in (None, event["promptId"]):
                return True
            turn, called = event["promptId"], False
    return False


def first_turn(path):
    """The records from the top of the transcript through the first call, or
    None where none has been made within the head."""
    seen, read = [], 0
    with open(openable(path), "rb") as fh:
        for line in fh:
            read += len(line)
            if read > HEAD_BYTES:
                return None
            for event in parsed(line):
                seen.append(event)
                if tokens_of(event):
                    return seen
    return None


def rendered(event):
    shown = event.get("rendered")
    if not isinstance(shown, list):
        return 0
    return sum(len(r.get("content") or "") for r in shown if isinstance(r, dict))


def text_of(content):
    """The characters of a message's text; an image's encoded bytes are not
    what it costs in tokens."""
    if isinstance(content, str):
        return len(content)
    return sum(len(b.get("text") or "") for b in content or [] if isinstance(b, dict))


def file_label(entry, cwd, home):
    path = entry.get("path") or "an instruction file"
    if entry.get("type") == "AutoMem":
        return "the memory index (%s)" % os.path.basename(path)
    folder = (cwd or "").rstrip("/")
    if folder and path.startswith(folder + "/"):
        return "./" + path[len(folder) + 1:]
    if home and path.startswith(home + "/"):
        return "~/" + path[len(home) + 1:]
    return path


def opening(text):
    words = " ".join(text.replace("<", " ").replace(">", " ").split()).split(" ")
    return " ".join(words[:QUOTED_WORDS])[:QUOTED_CHARS]


def server(name):
    """An MCP server's key: its tools carry it with every character outside
    letters, digits, `_` and `-` replaced, its instruction block as named."""
    return "MCP server %s" % UNSAFE.sub("_", name)


def is_json(text):
    try:
        json.loads(text)
        return True
    except Exception:
        return False


def measure(events):
    """(tokens loaded before the first message, tokens this setup loads,
    [(part, tokens)] largest first), or None where the first call's request
    shape was not recorded."""
    total = tokens_of(events[-1])
    shapes = [e.get("shape") for e in events if e.get("type") == "api-request-shape"]
    shape = shapes[-1] if shapes else None
    if not total or not isinstance(shape, dict):
        return None
    cwd = next((e.get("cwd") for e in events if e.get("cwd")), "")
    home = os.path.expanduser("~")
    parts = {}
    said = 0
    sent = len(json.dumps(shape.get("system")))

    def add(label, chars):
        parts[label] = parts.get(label, 0) + chars

    for tool in shape.get("tools") or []:
        chars = len(json.dumps(tool))
        sent += chars
        name = (tool.get("name") or "") if isinstance(tool, dict) else ""
        if name.startswith("mcp__") and name.count("__") >= 2:
            add(server(name.split("__")[1]), chars)
    for event in events:
        attachment = event.get("attachment")
        if not isinstance(attachment, dict):
            if event.get("type") == "user":
                said += text_of((event.get("message") or {}).get("content"))
            continue
        sent += rendered(event)
        kind = attachment.get("type")
        if kind == "instructions":
            for entry in attachment.get("files") or []:
                if isinstance(entry, dict):
                    add(file_label(entry, cwd, home), len(entry.get("content") or ""))
        elif kind == "hook_additional_context" and attachment.get("hookEvent") == "SessionStart":
            for text in attachment.get("content") or []:
                if isinstance(text, str):
                    add('SessionStart hook text "%s..."' % opening(text), len(text))
        elif kind == "hook_success" and attachment.get("hookEvent") == "SessionStart":
            text = attachment.get("stdout")
            if isinstance(text, str) and text.strip() and not is_json(text):
                add('SessionStart hook text "%s..."' % opening(text), len(text))
        elif kind == "skill_listing":
            add("the skill list (%s skills)" % attachment.get("skillCount", "?"), rendered(event))
        elif kind == "mcp_instructions_delta":
            for name, block in zip(attachment.get("addedNames") or [], attachment.get("addedBlocks") or []):
                add(server(name), len(block or ""))
        elif kind == "deferred_tools_delta":
            for name, line in zip(attachment.get("addedNames") or [], attachment.get("addedLines") or []):
                if name.startswith("mcp__") and name.count("__") >= 2:
                    add(server(name.split("__")[1]), len(line or ""))
        elif kind == "agent_listing_delta":
            built_in = set(attachment.get("builtInTypes") or [])
            for kind_name, line in zip(attachment.get("addedTypes") or [], attachment.get("addedLines") or []):
                if kind_name not in built_in:
                    add("the agent list", len(line or ""))
        elif kind == "output_style_instructions":
            style = attachment.get("style") or {}
            add("the output style (%s)" % style.get("name", "?"), len(style.get("prompt") or ""))
    if not sent + said:
        return None
    scale = float(total) / (sent + said)
    ranked = sorted(((label, chars * scale) for label, chars in parts.items()), key=lambda p: -p[1])
    return sent * scale, sum(tokens for _, tokens in ranked), ranked


def thousands(n):
    return "%.1fk" % (n / 1000.0) if n < 99950 else "%dk" % round(n / 1000.0)


def read_record(path):
    try:
        with open(path) as fh:
            record = json.load(fh)
        return float(record["tokens"]), float(record["at"])
    except Exception:
        return None


def write_record(path, tokens, now):
    """Whether the record was written; a line whose record cannot be kept
    would come back in every session."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        part = "%s.%d" % (path, os.getpid())
        with open(part, "w") as fh:
            json.dump({"tokens": round(tokens), "at": now}, fh)
        os.replace(part, path)
        return True
    except Exception:
        return False


def report(path, now=None):
    """The start-up line for this prompt, or None."""
    limit = budget()
    if not limit:
        return None
    if later_turn_called(path):
        return None
    head = first_turn(path)
    if not head:
        return None
    measured = measure(head)
    if not measured:
        return None
    start, yours, ranked = measured
    if yours <= limit:
        return None
    now = time.time() if now is None else now
    record_path = state_path()
    record = read_record(record_path)
    grown = record is not None and yours >= record[0] * GROWTH
    if record is not None and not grown and now - record[1] < WEEK:
        return None
    if not write_record(record_path, yours, now):
        return None
    since = ", up from %s when it was last reported" % thousands(record[0]) if grown else ""
    largest = ", ".join("%s %s" % (label, thousands(tokens)) for label, tokens in ranked[:SHOWN])
    return LINE % (thousands(start), thousands(yours), thousands(limit), since, largest)
