#!/usr/bin/env python3
"""UserPromptSubmit hook (PostToolUse, PreCompact and SessionStart too):
inject how far this session is into its context window, and tell the person
when it is filling or was just compacted.

A session cannot see its own meter, so a rule asking it to name a seam before
the window fills has nothing to act on - two wordings of that rule failed for
that reason, and the measurement is what was missing. The size comes from the
usage the last main-thread API call recorded in the transcript, not from an
estimate of the file's length.

Fails open: any error emits nothing and the prompt goes through unannotated.

The window itself cannot be read from the transcript - the same model id runs
with different windows - so it is resolved as Claude Code resolves the size it
compacts at: the hook's own variable, else `CLAUDE_CODE_AUTO_COMPACT_WINDOW`
(which a runner that loads no user settings still sets for its sessions), else
a number in the user settings for the counted call's model or for every model,
else the size Claude Code compacts that model at by default;
`CLAUDE_CODE_DISABLE_1M_CONTEXT` holds all but the hook's own variable to 200k.
With no variable or setting giving a size, a model it does not know gets no
window line: a window guessed too small shows
itself once the session passes it, one guessed too big never does. The
resolution is checked: a session that has passed the size is not running
inside it, whether the window is larger or the compaction has not come. Past
that point the percentage is meaningless, and saying so is the only honest
thing the hook can do; telling such a session to wind down is a false alarm on
every prompt it sends.

Below the wind-down band, or with no window known, a session past a fixed size
whose last turn pushed, handed a push over or opened a request is told once per
phase what each turn now costs: every turn re-reads the whole context, and that
turn is the point where the work is durable enough to write a brief and compact.

`DELIVERY_SKILLS_CONTEXT_WINDOW=0` turns off the window lines and the cost line,
for sessions no person reads a hand-over from; the start-up line has its own
switch.

The person gets a line of their own, a `systemMessage` no model reads: once per
phase past 70% of the window and once past 85%, at a prompt or after a Bash
call, and after every automatic compaction. A long turn passes from 70% to the
compaction with no prompt, so the Bash call whose line goes out also hands the
session the same measurement. Not every surface draws a `systemMessage`, so the
session is asked to say the line itself: once per band at a prompt, whether or
not a Bash call already gave the person that band's line, and after an automatic
compaction. At a prompt a session that can start another one says that it hands
the work over itself, or offers to, since only the session knows its tools and
the person's instructions. After a Bash call it is asked for nothing: what a session says in the
middle of a turn is not in the message the person reads.

What a Bash call said is kept as files in a folder of this user's own in the
temp folder, created exclusively, because parallel calls return together before
any line is in the transcript. A prompt reads the transcript instead: another
hook can stop the prompt, and a stopped one leaves no record, so the prompt sent
again carries what the first one lost. Where the files cannot be kept, none of
this goes out.
Until the compaction's boundary is on disk the transcript still gives the size
before it, so the size read as the compaction ends is kept too and never
reported again.

At the prompt after the first turn that made a call, the hook also says how
much the setup loaded before that turn, when it is over a budget
(`startup_load` has the measure and the rule for when it comes back).
"""
import json
import os
import re
import stat
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import PR_CREATE, blank, git_verb  # noqa: E402
from transcript import isfile, phase, told  # noqa: E402
import startup_load  # noqa: E402

AUTO_WINDOW = 400000
NARROW_WINDOW = 200000
COMPACT_FLOOR = 100000
THRESHOLD = 0.70
NEARLY_FULL = 0.85
MANUAL_SECONDS = 600
COST_TOKENS = 300000

HANDED = re.compile(r"!\s*git push\b")
GIT_PUSH = git_verb("push")
MODEL_ID = re.compile(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?")
SIZE = re.compile(r"(\d+)(k|M)?")
SIZE_UNIT = {None: 1, "k": 1000, "M": 1000000}
TRUTHY = ("1", "true", "yes", "on")

MISCALIBRATED = (
    "delivery-skills context meter: this session has passed %s tokens while the meter "
    "measures against %s, so it is not running inside that size - its window is bigger "
    "than the meter assumes, or a compaction is due and has not come - and the meter "
    "cannot say how much room is left. Read no percentage into it here; if the window "
    "is the bigger one, setting DELIVERY_SKILLS_CONTEXT_WINDOW to the size this session "
    "really runs to before it compacts makes the meter work again."
)

LINE = (
    "delivery-skills context meter: this session is at %d%% of its context window "
    "(%s of %s tokens). Reach the next seam rather than the next task - finish and "
    "commit the step in hand, then write the hand-over a fresh session would need "
    "(the maintaining-project-memory skill owns it) and say what is left. What is "
    "unwritten when the window fills is what no later session can recover. Where a "
    "person reads this chat and you have a tool that starts another session: if your "
    "successor is already started, start no second one, even where it missed work done here "
    "since - name its chat, and send it what changed or give the person that text to paste "
    "there. If none is started and their instructions have sessions hand over by themselves, "
    "do it between about 75%% of the window and 85%%, once all that their last message asked "
    "is done, or at a seam before that only where the rest will not fit under 85%%: commit, "
    "write the note, start the successor on your own model named in the call, release it from "
    "you (the coordinating-sessions skill holds the moves), and print no prompt for them to "
    "paste. If their instructions do not say so, offer it when asked to say the person's line "
    "and start nothing before their yes."
)

FILLING_MARK = "When it fills, its earlier part is replaced"

FILLING = (
    "This chat is about %d%% full. " + FILLING_MARK + " by a short "
    "summary and details can be lost. After the current step, ask Claude to \"write a summary "
    "for a new chat\" and continue there."
)

ALMOST_MARK = "full and will soon be shortened automatically"

ALMOST = (
    "This chat is about %d%% " + ALMOST_MARK + ". Ask Claude now to "
    "\"write a summary for a new chat\" and continue there."
)

REPLACED = (
    "The earlier part of this chat was just replaced automatically by a short summary; details "
    "may be gone. If Claude forgets something, say it again, or ask for \"a summary for a new "
    "chat\"."
)

UNREAD = " If nobody reads your output (a worker, a scripted run), say nothing of it."

RELAY_AT_PROMPT = (
    "If a person reads this chat, begin your reply with one plain sentence in their language "
    "saying this: \"%s\". If you have a tool that starts another session, keep the figure and "
    "replace the advice: where your successor is already started, name its chat and say that the "
    "work goes on there; where none is, say when you will hand this work over to a new chat "
    "yourself, if their instructions have sessions do that, or else that you can, once they say "
    "yes." + UNREAD
)

RELAY_REPLACED = (
    "If a person reads this chat, begin your reply with one plain sentence in their language "
    "saying this: \"%s\", then continue." + UNREAD
)

COST_MARK = "each turn from here costs the whole transcript"

COST = (
    "delivery-skills context meter: this session carries %s tokens of context and "
    "every turn re-reads all of it, so " + COST_MARK + ". The last turn pushed, "
    "handed a push over or opened a request, so the work in hand is durable and this "
    "is a seam: write the brief the next phase needs (the maintaining-project-memory "
    "skill owns it), then compact here or go on in a fresh session, rather than "
    "carrying this phase into every later turn."
)


def compact_window():
    match = SIZE.fullmatch(os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "").strip())
    size = int(match.group(1)) * SIZE_UNIT[match.group(2)] if match else 0
    return max(size, COMPACT_FLOOR) if size > 0 else None


def user_settings():
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(folder, "settings.json")


def project_names_window():
    """Whether the project's own settings give a compaction size, which `window` does not read."""
    project = os.environ.get("CLAUDE_PROJECT_DIR")
    if not project or own_window() is not None or compact_window():
        return False
    for name in ("settings.json", "settings.local.json"):
        path = os.path.join(project, ".claude", name)
        try:
            with open(path, encoding="utf-8") as fh:
                if "autoCompactWindow" in fh.read() and os.path.realpath(path) != os.path.realpath(user_settings()):
                    return True
        except (OSError, ValueError):
            pass
    return False


def settings_window(model):
    try:
        with open(user_settings(), encoding="utf-8") as fh:
            settings = json.load(fh)
    except Exception:
        return None
    if not isinstance(settings, dict):
        return None
    per_model = settings.get("modelSettings")
    own = per_model.get(model) if isinstance(per_model, dict) and isinstance(model, str) else None
    for scope in (own, settings):
        size = scope.get("autoCompactWindow") if isinstance(scope, dict) else None
        if size == "auto":
            return None
        if isinstance(size, int) and not isinstance(size, bool) and size > 0:
            return size
    return None


def family_window(model):
    match = MODEL_ID.fullmatch(model) if isinstance(model, str) else None
    if not match:
        return None
    family, version = match.group(1), (int(match.group(2)), int(match.group(3) or 0))
    if (family == "fable" or (family == "sonnet" and version >= (5, 0))
            or (family == "opus" and version >= (4, 7)) or (family, version) == ("haiku", (5, 5))):
        return AUTO_WINDOW
    if family in ("opus", "sonnet") and version == (4, 6):
        return NARROW_WINDOW
    return None


def own_window():
    match = SIZE.fullmatch(os.environ.get("DELIVERY_SKILLS_CONTEXT_WINDOW", "").strip())
    return int(match.group(1)) * SIZE_UNIT[match.group(2)] if match else None


def window(model):
    own = own_window()
    if own is not None:
        return own
    size = compact_window() or settings_window(model) or family_window(model)
    if size and os.environ.get("CLAUDE_CODE_DISABLE_1M_CONTEXT", "").strip().lower() in TRUTHY:
        return min(size, NARROW_WINDOW)
    return size


INPUT_COUNTERS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def call_tokens(call):
    counted = [call.get(k) for k in INPUT_COUNTERS if call.get(k) is not None]
    if not counted or any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in counted):
        return None
    return sum(counted)


def window_tokens(usage):
    # The record's totals sum the main model's calls before and after an advisor consult: they read about double.
    calls = usage.get("iterations")
    mains = [c for c in calls if isinstance(c, dict) and c.get("type") == "message"] if isinstance(calls, list) else []
    tokens = call_tokens(mains[-1]) if mains else None
    return sum(usage.get(k) or 0 for k in INPUT_COUNTERS) if tokens is None else tokens


def last_call(path, whole=True):
    for event in phase(path, whole):
        message = event.get("message") or {}
        usage = message.get("usage")
        # The placeholder an API error leaves reads zero: reporting it silences the meter at the prompt after the error.
        tokens = window_tokens(usage) if isinstance(usage, dict) else 0
        if tokens:
            return tokens, message.get("model")
    return 0, None


def is_prompt(event):
    if event.get("type") != "user" or event.get("isMeta"):
        return False
    content = (event.get("message") or {}).get("content")
    if not isinstance(content, list):
        return True
    return not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)


def opens_a_seam(content):
    """A push handed over as the harness's own `! <command>` line, or a push or
    a request create the turn ran itself; a sentence that only names the
    command is neither, nor is a heredoc's or a quoted span's text."""
    for block in content if isinstance(content, list) else [content]:
        if isinstance(block, str):
            block = {"type": "text", "text": block}
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and HANDED.search(block.get("text") or ""):
            return True
        command = (block.get("input") or {}).get("command") if block.get("type") == "tool_use" else None
        if isinstance(command, str):
            _, stripped = blank(command)
            if GIT_PUSH.search(stripped) or PR_CREATE.search(stripped):
                return True
    return False


def last_turn_is_a_seam(path):
    said = False
    for event in phase(path):
        if event.get("type") == "assistant":
            said = True
            if opens_a_seam((event.get("message") or {}).get("content")):
                return True
        elif said and is_prompt(event):
            return False
    return False


def thousands(n):
    return "%dk" % round(n / 1000.0)


def marker_folder():
    """This user's own folder for the markers, made where missing; None where the name is taken by a link or another
    user's folder. A platform with no user id gives each user a temp folder of their own."""
    uid = getattr(os, "getuid", lambda: None)()
    path = os.path.join(tempfile.gettempdir(), "delivery-skills-window-%s" % ("u" if uid is None else uid))
    try:
        os.makedirs(path, mode=0o700, exist_ok=True)
        found = os.lstat(path)
    except OSError:
        return None
    return path if stat.S_ISDIR(found.st_mode) and uid in (None, found.st_uid) else None


def marker(payload, kind):
    """The session's marker file of one kind, or None where no session is named or no marker can be kept."""
    session = "".join(c for c in str(payload.get("session_id") or "") if c.isalnum() or c in "-_")
    folder = marker_folder() if session else None
    return os.path.join(folder, "%s.%s" % (session, kind)) if folder else None


def claim(path):
    """True for the one caller that creates the marker, and for none where it cannot be kept."""
    if not path:
        return False
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        return True
    except OSError:
        return False


def open_marker(path, flags):
    """A descriptor for a regular file under one name; OSError for a link, a pipe or a file with a second name."""
    fd = os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600)
    found = os.fstat(fd)
    if stat.S_ISREG(found.st_mode) and found.st_nlink == 1:
        return fd
    os.close(fd)
    raise OSError("not a marker: %s" % path)


def keep(path, record):
    try:
        with open(open_marker(path, os.O_CREAT | os.O_WRONLY), "w", encoding="utf-8") as fh:
            fh.truncate(0)
            json.dump(record, fh)
        return True
    except OSError:
        return False


def kept(path):
    if not path:
        return {}
    try:
        with open(open_marker(path, os.O_RDONLY), encoding="utf-8") as fh:
            record = json.load(fh)
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def is_stale(payload, tokens):
    return tokens == kept(marker(payload, "compact")).get("size")


def asked_for(record):
    """Whether the person asked for the compaction that ends now; a cancelled one's record is too old to say so."""
    at = record.get("at")
    return record.get("trigger") == "manual" and isinstance(at, (int, float)) and time.time() - at < MANUAL_SECONDS


def window_line(tokens, limit):
    return LINE % (round(100.0 * tokens / limit), thousands(tokens), thousands(limit))


def claim_band(payload, nearly):
    """True for the one call a phase that wins the band's marker; the higher band spends the lower one's too."""
    won = claim(marker(payload, "85" if nearly else "70"))
    if nearly:
        claim(marker(payload, "70"))
    return won


def band_line(tokens, limit):
    return (ALMOST if tokens >= limit * NEARLY_FULL else FILLING) % round(100.0 * tokens / limit)


def said_in_phase(path, marks):
    """(asked, shown): whether the transcript holds a request to say a line with one of `marks`, and whether it
    holds that line shown to the person. A prompt another hook stopped leaves neither, so the next one says both."""
    shown = False
    for event in phase(path):
        if any(told(path, mark, [event]) for mark in marks):
            return True, shown
        attachment = event.get("attachment")
        if isinstance(attachment, dict) and attachment.get("type") == "hook_system_message":
            shown = shown or any(mark in str(attachment.get("content")) for mark in marks)
    return False, shown


def can_tell_stale(payload):
    """False where a compaction's size could not be kept, since the size read next may be the one before it."""
    path = marker(payload, "compact")
    return bool(path) and (bool(kept(path)) or not os.path.lexists(path))


def lines_at_prompt(payload, path, tokens, limit):
    """(the person's line, the request to say it), each None where the phase has had it or the figure may be wrong."""
    if project_names_window() or not can_tell_stale(payload):
        return None, None
    nearly = tokens >= limit * NEARLY_FULL
    asked, shown = said_in_phase(path, (ALMOST_MARK,) if nearly else (FILLING_MARK, ALMOST_MARK))
    if asked:
        return None, None
    claim_band(payload, nearly)
    line = band_line(tokens, limit)
    return None if shown else line, RELAY_AT_PROMPT % line


def before_compaction(payload):
    path = marker(payload, "compact")
    if path:
        keep(path, {"trigger": payload.get("trigger"), "at": time.time()})


def after_compaction(payload, path):
    compact = marker(payload, "compact")
    if not compact:
        return
    before = kept(compact)
    remembered = keep(compact, {"size": last_call(path)[0]})
    if not remembered:
        return
    for band in ("70", "85"):
        try:
            os.remove(marker(payload, band))
        except OSError:
            pass
    if not asked_for(before):
        emit("SessionStart", [RELAY_REPLACED % REPLACED], REPLACED)


def after_bash(payload, path):
    tokens, model = last_call(path, whole=False)
    limit = window(model)
    if limit is None or not limit * THRESHOLD <= tokens <= limit or is_stale(payload, tokens):
        return
    if not project_names_window() and claim_band(payload, tokens >= limit * NEARLY_FULL):
        emit("PostToolUse", [window_line(tokens, limit)], band_line(tokens, limit))


def at_prompt(payload, path):
    tokens, model = last_call(path)
    limit = window(model)
    context = person = relay = None
    if limit == 0 or is_stale(payload, tokens):
        pass
    elif limit is not None and tokens > limit:
        context = MISCALIBRATED % (thousands(tokens), thousands(limit))
    elif limit is not None and tokens >= limit * THRESHOLD:
        context = window_line(tokens, limit)
        person, relay = lines_at_prompt(payload, path, tokens, limit)
    elif tokens >= COST_TOKENS and last_turn_is_a_seam(path) and not told(path, COST_MARK):
        context = COST % thousands(tokens)
    try:
        start = startup_load.report(path)
    except Exception:
        start = None
    emit("UserPromptSubmit", [text for text in (start, context, relay) if text], person)


def emit(event, model, person):
    out = {}
    if person:
        out["systemMessage"] = person
    if model:
        out["hookSpecificOutput"] = {"hookEventName": event, "additionalContext": "\n\n".join(model)}
    if out:
        sys.stdout.write(json.dumps(out))


def main():
    payload = json.load(sys.stdin)
    event = payload.get("hook_event_name")
    if payload.get("agent_id") or (event != "UserPromptSubmit" and own_window() == 0):
        return
    if event == "PreCompact":
        before_compaction(payload)
        return
    path = payload.get("transcript_path") or ""
    if not path or not isfile(path):
        return
    if event == "UserPromptSubmit":
        at_prompt(payload, path)
    elif event == "PostToolUse":
        after_bash(payload, path)
    elif event == "SessionStart" and payload.get("source") == "compact":
        after_compaction(payload, path)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
