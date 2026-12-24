#!/usr/bin/env python3
"""Stop hook: hand the model the numbers its list of open items reused or
dropped since the last list it showed.

Companion to tracking-open-asks, the list that closes a message. The requester
answers that list by number, and a reply reaches whatever its number meant in
the list they last read. A list composed anew for each message breaks that in
two ways its writer does not see: a number whose item left is given to a new
question, so "2: yes" approves something that was never asked; and an item
drops out with nothing said, so the requester takes it for settled. The skill's
rule is that a number that leaves stays retired and the message after says
which numbers left and how; this hook makes the comparison that rule rests on.

What counts as the list: the last table of a message whose every row opens with
a number, where at least half the items are questions or half the closing cells
open with the skill's Waits, or with the Taken its older lists used. A numbered
table of findings or of steps is not one. The list before it is the nearest
such table in an earlier message on this stop's own line of the conversation,
compactions crossed, at most PROMPTS of the requester's messages back: a
transcript also holds the branches a rewind or a parallel resume left, and a
list on one of those was never shown ahead of this one. The line is the one
through the records the transcript keeps under the stop's prompt id - the
prompt and its tool results; the final message's own record is not yet in the
file when the hook runs. A stop that names no prompt is read in file order.

An answer the session took itself stands outside that table as a line of its
own, "- **3:** Went ahead with ...; say 3 to change it", and holds its number
all the same. A "went ahead" line is dropped once the requester has written
again, with nothing said, so its number is remembered from any message in reach
and no line's absence is reported - a "will do" line's neither, though the
skill keeps that one until its act is done. A line is known by its own number
at its head and in its closing "say 3 to ...", "say 3 if ...", "say 3 and ..."
or "say 3: ...", since a session seldom opens one in the skill's words. A line
of the message itself is never reported: a row becomes a line under its own
number, and "went ahead with keeping it" names the row in no word of the row's.

Reused: a number whose row here shares no word of four letters or more, compared
by its first STEM letters, and no figure of two digits or more, with the item
the number last held, in the earlier list or on a line; an item last held on a
line is that line's words, less the ones every such line carries, and those of
the row or the lines it came from.
Unsaid: a number in the earlier list and not in this one that no line outside a
table names, in this message or in any since the earlier list, the requester's
included: an item they answered by its number has its address on the page
already. A message with no table is asked neither, since a lone waiting item is
a sentence. A reworded question shares a word, and a number named for any reason
counts as said, so both under-report.

Not read: a line written in another language, so a reuse of its number is
missed. A line the session only quotes from someone else is taken for its own.

The hand-off reaches the model as additional context once per prompt: the stop
that follows it is left alone. Fails open: any error emits nothing.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from message_tables import cells, tables, unfenced  # noqa: E402
from transcript import events_last_first, line  # noqa: E402

PROMPTS = 12
SHOWN = 3
QUOTED = 70
NUMBER = re.compile(r"^\**(?:#|№)?\s*(\d{1,3})[.)]?\**$")
DEFAULT = re.compile(r"^\W*(?:taken|waits)\b", re.I)
OPENS = re.compile(r"^\s*(?:[-*+]\s+)?\**#?(\d{1,3})\**\s*[:.)–—-]\**\s+")
SAY = re.compile(r"\bsay\s[\"'`*#]{0,3}(\d{1,3})(?:[\"'`*]{0,3}\s(?:to|if|and)\b|:)", re.I)
FRAME = re.compile(r"\b(?:went|ahead|will|with|once|because)\b", re.I)
WORD = re.compile(r"\w{4,}|\d{2,}")
RANGE = re.compile(r"(?<![\w.$/])(\d{1,3})\s*(?:-|–|—|to|through)\s*(\d{1,3})(?![\w%/])")
NAMED = re.compile(r"(?<![\w.$/])(\d{1,3})(?![\w%/]|[.,]\d)")
STEM = 5
WIDEST_RANGE = 50

HAND_OFF = (
    "open-asks-drift: the list of open items in the message above does not carry the last list "
    "shown forward.%s%s The requester answers by number, and a reply reaches what its number "
    "meant in the list they last read. A number whose item left stays retired, and a new item "
    "takes a number the list has never used. An item that left is named beside the list by its "
    "number with how it left, the requester's own words quoted where they answered it; an item "
    "still open goes back as its row. Where a number's question was only reworded, say so in a "
    "line and leave it. Send the corrected list now, as a short follow-up that restates nothing "
    "else.")


def open_list(message):
    """The message's list of open items as {number: item}, or None."""
    for table in reversed(tables(message)):
        rows = [cells(row) for row in table[2:]]
        numbers = [NUMBER.match(row[0]) for row in rows]
        if not rows or not all(numbers) or any(len(row) < 2 for row in rows):
            continue
        asked = sum("?" in row[1] or "？" in row[1] for row in rows)
        defaulted = sum(bool(DEFAULT.match(row[-1])) for row in rows)
        if 2 * max(asked, defaulted) >= len(rows):
            return {int(hit.group(1)): row[1] for hit, row in zip(numbers, rows)}
        return None
    return None


def taken_lines(message):
    """The answers the message says the session took, as {number: item}: a line
    whose own number comes back as what to say to change it."""
    taken = {}
    for text in unfenced(message):
        opens = OPENS.match(text)
        for say in SAY.finditer(text, opens.end()) if opens else ():
            if say.group(1) == opens.group(1):
                taken[int(say.group(1))] = text[opens.end():say.start()].rstrip(" ;,.")
                break
    return taken


def stems(item):
    return {word[:STEM] for word in WORD.findall(item.lower())}


def named(message):
    """The numbers the message's lines outside its tables name, a range's two
    ends with every number between."""
    inside = {line for table in tables(message) for line in table}
    text = "\n".join(line for line in message.splitlines() if line not in inside)
    found = {int(n) for n in NAMED.findall(text)}
    for first, last in RANGE.findall(text):
        if 0 < int(last) - int(first) <= WIDEST_RANGE:
            found.update(range(int(first), int(last) + 1))
    return found


def is_prompt(event, content):
    if event.get("isMeta") or event.get("isCompactSummary"):
        return False
    if isinstance(content, list):
        return not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)
    return isinstance(content, str)


def texts_of(content):
    if isinstance(content, str):
        return [content]
    return [block.get("text") or "" for block in content or []
            if isinstance(block, dict) and block.get("type") == "text"]


def prompt_of(event):
    """What the requester said in the record, None where the record is not
    theirs. A message sent while the session works is kept as a queued
    command's attachment and not as a prompt. A task's notice and another
    session's message are kept in both shapes too, and the record's origin
    says whose it is: a prompt with none is the requester's, a queued command
    with none is the harness's own."""
    queued = event.get("attachment")
    if isinstance(queued, dict) and queued.get("type") == "queued_command":
        said = queued.get("prompt")
        theirs = (queued.get("origin") or {}).get("kind") == "human"
    else:
        said = (event.get("message") or {}).get("content")
        theirs = (event.get("type") == "user" and is_prompt(event, said)
                  and (event.get("origin") or {}).get("kind", "human") == "human")
    return "\n".join(texts_of(said)) if theirs else None


def earlier_texts(events, message):
    """(whether the session wrote it, text) for what the main thread said
    before `message`, last first, as far back as PROMPTS of the requester's
    messages."""
    prompts = 0
    for event in events:
        if event.get("isSidechain"):
            continue
        prompt = prompt_of(event)
        if prompt is not None:
            prompts += 1
            if prompts > PROMPTS:
                return
            yield False, prompt
        elif event.get("type") == "assistant":
            for text in reversed(texts_of((event.get("message") or {}).get("content"))):
                if text.strip() and text.strip() not in message:
                    yield True, text


def drift(message, events, prompt_id=None):
    """(reused, unsaid) between the message's list and what its numbers held
    before: [(number, old item, new item)] and [(number, old item)]."""
    now = open_list(message)
    if not now:
        return [], []
    said = named(message)
    if prompt_id is not None:
        events = line(events, lambda event: event.get("promptId") == prompt_id)
    before, held, words, on_a_line = {}, {}, {}, set()
    for own, text in earlier_texts(events, message):
        if own:
            listed = open_list(text) or {}
            for n, item in taken_lines(text).items():
                if n not in held or n in on_a_line:
                    held.setdefault(n, item)
                    words[n] = words.get(n, set()) | stems(FRAME.sub(" ", item))
                    on_a_line.add(n)
            for n, item in listed.items():
                if n in on_a_line or not before and n not in held:
                    held.setdefault(n, item)
                    words[n] = words.get(n, set()) | stems(item)
                    on_a_line.discard(n)
            before = before or listed
        if not before:
            said |= named(text)
    reused = [(n, held[n], now[n]) for n in sorted(now)
              if n in held and not words[n] & stems(now[n])]
    unsaid = [(n, before[n]) for n in sorted(before) if n not in now and n not in said]
    return reused, unsaid


def quoted(item):
    item = " ".join(item.replace("*", "").split())
    return '"%s"' % (item if len(item) <= QUOTED else item[:QUOTED].rstrip() + "...")


def beyond(entries):
    rest = entries[SHOWN:]
    return " And %d more: %s." % (len(rest), ", ".join(str(e[0]) for e in rest)) if rest else ""


def hand_off(reused, unsaid):
    took = "".join(" Number %d held %s and now holds %s." % (n, quoted(old), quoted(new))
                   for n, old, new in reused[:SHOWN]) + beyond(reused)
    lost = "".join(" Number %d (%s) is in neither this list nor a line saying how it left."
                   % (n, quoted(old)) for n, old in unsaid[:SHOWN]) + beyond(unsaid)
    return HAND_OFF % (took, lost)


def main():
    payload = json.load(sys.stdin)
    message = payload.get("last_assistant_message")
    path = payload.get("transcript_path") or ""
    if payload.get("stop_hook_active") or not isinstance(message, str) or not os.path.isfile(path):
        return
    reused, unsaid = drift(message, events_last_first(path), payload.get("prompt_id"))
    if not reused and not unsaid:
        return
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "Stop", "additionalContext": hand_off(reused, unsaid)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
