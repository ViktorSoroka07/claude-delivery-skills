"""Shared reading of a session transcript for the hooks that look back through one.

One definition, because a compaction keeps every earlier line and a subagent's
turns land in the same file, and two copies of the walk that skips both drift
until one hook reads summarised-away context as the session's own.
"""
import collections
import itertools
import json
import os
import re

TAIL_BYTES = 1 << 20
LOOK = 400
WINDOWS_MAX_PATH = 260


def openable(path):
    """The path in a form that opens at any length: Windows by default refuses
    one of 260 characters and more, unless it is given in its extended form."""
    if os.name != "nt" or len(path) < WINDOWS_MAX_PATH or path.startswith("\\\\?\\"):
        return path
    path = os.path.abspath(path)
    return "\\\\?\\UNC" + path[1:] if path.startswith("\\\\") else "\\\\?\\" + path


def isfile(path):
    return os.path.isfile(openable(path))


def events_last_first(path, whole=True):
    """The transcript's records, last first: what is wanted sits near the end,
    and a transcript runs to megabytes. The last megabyte is read first and
    the rest only if a caller walks past it, the line the seek split rejoined;
    with `whole` false the walk ends with that megabyte."""
    path = openable(path)
    size = os.path.getsize(path)
    start = max(0, size - TAIL_BYTES)
    with open(path, "rb") as fh:
        fh.seek(start)
        lines = fh.read().split(b"\n")
        split = lines.pop(0) if start else b""
        for line in reversed(lines):
            yield from parsed(line)
        if start and whole:
            fh.seek(0)
            head = (fh.read(start) + split).split(b"\n")
            for line in reversed(head):
                yield from parsed(line)


def parsed(line):
    try:
        event = json.loads(line.decode("utf-8", "replace"))
    except Exception:
        return
    if isinstance(event, dict):
        yield event


def line(events, is_anchor):
    """One line of a conversation, last first, out of its transcript's records
    last first. A transcript holds every branch of its session in the order
    written - what a rewind left behind, and each of several resumes of one
    conversation side by side - so the lines above a record are not all its
    past; its parent links are, a compaction's boundary linking on to the
    record before it, and a parent written after its child followed all the
    same. The line is the one through the newest main-thread record of the
    last LOOK that `is_anchor` accepts: what descends from that record, the
    record, and what it descends from. Where none is accepted, file order is
    all there is, and every record is returned."""
    events = iter(events)
    head = list(itertools.islice(events, LOOK))
    at = next((i for i, event in enumerate(head)
               if not event.get("isSidechain") and is_anchor(event)), None)
    if at is None:
        yield from head
        yield from events
        return
    newer, want = head[:at], head[at].get("uuid")
    below = descendants(want, newer)
    yield from (event for event in newer if event.get("uuid") in below)
    later = {event.get("uuid"): event for event in newer}
    for event in itertools.chain(head[at:], events):
        if want is None:
            return
        if event.get("uuid") != want:
            later[event.get("uuid")] = event
            continue
        while event is not None:
            yield event
            want = parent(event)
            event = later.pop(want, None) if want is not None else None


def descendants(uuid, events):
    """The uuids of the records among `events` that descend from record `uuid`."""
    children = collections.defaultdict(list)
    for event in events:
        children[parent(event)].append(event.get("uuid"))
    found, reach = set(), [uuid]
    while reach:
        for child in children.pop(reach.pop(), []):
            if child is not None:
                found.add(child)
                reach.append(child)
    return found


def parent(event):
    return event.get("parentUuid") or event.get("logicalParentUuid")


def with_results(events, is_anchor):
    """`line`, and the calls, tool results and attachments that hang off it,
    in the order given. In a batch of parallel calls each call is a record of
    its own whose result is its child, and the conversation goes on from the
    result written last, so the other calls and results - and the hook
    context written under them - sit off the line though the conversation
    read them. What starts another branch - a prompt, or a turn of the
    model's that says anything - is not followed."""
    events = list(events)
    lined = list(line(events, is_anchor))
    if len(lined) == len(events):
        return events
    on = {event.get("uuid") for event in lined if event.get("uuid")}
    children = collections.defaultdict(list)
    for event in events:
        children[parent(event)].append(event)
    reach = list(on)
    while reach:
        for child in children.pop(reach.pop(), []):
            uuid = child.get("uuid")
            if uuid and uuid not in on and hangs(child):
                on.add(uuid)
                reach.append(uuid)
    return [event for event in events if event.get("uuid") in on]


def hangs(event):
    if isinstance(event.get("attachment"), dict):
        return True
    content = (event.get("message") or {}).get("content")
    block = {"user": "tool_result", "assistant": "tool_use"}.get(event.get("type"))
    return (block is not None and isinstance(content, list) and bool(content)
            and all(isinstance(b, dict) and b.get("type") == block for b in content))


def phase(path, whole=True):
    """This session's main-thread records since its last compaction, last first.
    A compaction keeps every earlier line, so a usage above its summary is the
    context that was summarised away; and a sidechain entry is a subagent's
    window rather than this session's. The records follow the file rather than
    one line of the conversation, every branch of the session among them; a caller that knows a record of its own
    line narrows them with `with_results`."""
    for event in events_last_first(path, whole):
        if event.get("isCompactSummary"):
            return
        if not event.get("isSidechain"):
            yield event


def told(path, mark, events=None):
    """Whether a hook's own line carrying `mark` was injected in this phase,
    or among `events` where given. Only the harness's record of hook context
    counts: a tool result or a file that quotes the line is not the line, and
    read as one it silences the hook for the rest of the phase."""
    for event in phase(path) if events is None else events:
        attachment = event.get("attachment")
        if isinstance(attachment, dict) and attachment.get("type") == "hook_additional_context":
            content = attachment.get("content")
            if any(mark in text for text in (content if isinstance(content, list) else [content])
                   if isinstance(text, str)):
                return True
    return False


SIBLING, READ, UNREAD, UNKNOWN = "sibling", "read", "unread", "unknown"
SIBLING_WINDOW_SECONDS = 300


def stop_outcome(path, call, mark, age, window=SIBLING_WINDOW_SECONDS):
    """What became of call `call`, which a hook stopped `age` seconds ago with
    a reason holding `mark`, seen from the next call that hook meets.

    SIBLING where that next call was sent in the stopped one's message, so its
    input was written before any reason was read; READ where the stopped
    call's result carries `mark`; UNREAD where it carries something else,
    another hook's reason having been shown in place of this one's - two
    hooks denying one call put one reason in front of the session; UNKNOWN
    where the transcript cannot tell.

    A call is a sibling while the stopped call's own line is absent: a
    message's lines can be written after every call in it has passed its
    hooks. Where the harness writes a record of each request to the model,
    before the response that request brings, a message's calls can also be
    written one call and its result at a time, so once the stopped call's
    line is on disk a later request record is what marks a retry; the
    retry's own lines are not on disk yet when its hooks run. On a harness
    that writes no such record, the line on disk marks its message complete.
    Either way a sibling is one only within the window, so a stop whose
    message never shows as complete cannot outlast it."""
    held = re.compile(r'"id"\s*:\s*"%s"' % re.escape(call))
    answered = re.compile(r'"tool_use_id"\s*:\s*"%s"' % re.escape(call))
    on_disk, later, records, result = False, False, False, None
    try:
        with open(openable(path), encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                request = '"api-request"' in raw and requested(raw)
                records = records or request
                if call in raw:
                    if not on_disk and held.search(raw):
                        on_disk = True
                        continue
                    if result is None and answered.search(raw):
                        result = result_text(raw, call)
                later = later or (on_disk and request)
    except OSError:
        return UNKNOWN
    latest = not (later or not records) if on_disk else result is None
    delivered = result is not None and mark in result
    if latest and (delivered or result is None) and 0 <= age < window:
        return SIBLING
    if delivered:
        return READ
    return UNKNOWN if result is None else UNREAD


def requested(raw):
    event = next(parsed(raw.encode("utf-8", "replace")), None)
    return bool(event) and event.get("type") == "api-request"


def result_text(raw, call):
    """The text of call `call`'s result on a transcript line, or "" where the
    line holds none that reads."""
    event = next(parsed(raw.encode("utf-8", "replace")), None)
    content = ((event or {}).get("message") or {}).get("content")
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result" and block.get("tool_use_id") == call:
            inner = block.get("content")
            if isinstance(inner, str):
                return inner
            if isinstance(inner, list):
                return "\n".join(part.get("text") for part in inner
                                 if isinstance(part, dict) and isinstance(part.get("text"), str))
    return ""
