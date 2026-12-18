#!/usr/bin/env python3
"""UserPromptSubmit hook: inject how far this session is into its context window.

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

At the prompt after the first turn that made a call, the hook also says how
much the setup loaded before that turn, when it is over a budget
(`startup_load` has the measure and the rule for when it comes back).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import PR_CREATE, blank, git_verb  # noqa: E402
from transcript import phase, told  # noqa: E402
import startup_load  # noqa: E402

AUTO_WINDOW = 400000
NARROW_WINDOW = 200000
COMPACT_FLOOR = 100000
THRESHOLD = 0.70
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
    "unwritten when the window fills is what no later session can recover."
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


def settings_window(model):
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    try:
        with open(os.path.join(folder, "settings.json"), encoding="utf-8") as fh:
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


def window(model):
    match = SIZE.fullmatch(os.environ.get("DELIVERY_SKILLS_CONTEXT_WINDOW", "").strip())
    if match:
        return int(match.group(1)) * SIZE_UNIT[match.group(2)]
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


def last_call(path):
    for event in phase(path):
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


def main():
    payload = json.load(sys.stdin)
    path = payload.get("transcript_path") or ""
    if not path or not os.path.isfile(path):
        return
    tokens, model = last_call(path)
    limit = window(model)
    if limit == 0:
        context = None
    elif limit is not None and tokens > limit:
        context = MISCALIBRATED % (thousands(tokens), thousands(limit))
    elif limit is not None and tokens >= limit * THRESHOLD:
        context = LINE % (
            round(100.0 * tokens / limit), thousands(tokens), thousands(limit))
    elif tokens >= COST_TOKENS and last_turn_is_a_seam(path) and not told(path, COST_MARK):
        context = COST % thousands(tokens)
    else:
        context = None
    try:
        start = startup_load.report(path)
    except Exception:
        start = None
    said = [text for text in (start, context) if text]
    if not said:
        return
    sys.stdout.write(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "\n\n".join(said),
        }
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
