#!/usr/bin/env python3
"""UserPromptSubmit hook: stop the person's prompt once when it would wake a
large session whose prompt cache has expired.

Every turn re-reads the whole context. While the cache is warm that costs a
tenth of the input price; once it has expired the whole context is written
back at the cache-write rate, so the first prompt after a long pause costs as
much as a dozen or twenty warm turns, and every later turn carries the context
again. A fresh session started from the work's hand-over on disk carries a
fraction of it. The stop is the one moment the choice is still open: the hook
cannot shrink the context, only give the person the price before it is paid.

The last touch of the cache and the lifetime it was written with come from
the session's own transcript: each main-thread request is recorded with the
lifetime it asked for, each answer with what it read and wrote. A request
that left no answer still read the cache, unless the API refused it, so the
last answer or unrefused request is the last touch.

The stop happens once per pause, and anything sent after it passes, so going
on costs one more send. A prompt nobody typed passes: a background task's
notice or another session's message has no one to send it again. A slash
command passes, since the person chose it, and a headless run passes, since
a stop would end it.

Fails open: any error emits nothing and the prompt goes through.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transcript import phase  # noqa: E402

DEFAULT_TOKENS = 150000
HOUR = 3600
FIVE_MINUTES = 300
WARM_RATE = 0.1
WRITE_RATE = {HOUR: 2.0, FIVE_MINUTES: 1.25}
LIFETIME_WORDS = {HOUR: "hour", FIVE_MINUTES: "five minutes"}
NOT_TYPED = ("<", "[", "Another Claude session sent a message", "I hit my usage limit",
             "This session is being continued")
COMMAND = re.compile(r"/[A-Za-z][\w:.-]*(\s|$)")
DAY = 24 * HOUR

REMINDERS = re.compile(r"(?:\s*<system-reminder>.*?</system-reminder>)*\s*", re.S)

STOP = (
    "delivery-skills: this session carries %s tokens of context and has been idle for %s, past "
    "the %s its prompt cache lasts. This prompt would write all of it back to the cache, about %d times "
    "what a turn cost while the cache was warm, and every later turn carries it again. Where this "
    "work has a hand-over on disk, a fresh session started from it carries a fraction of that. "
    "To go on here, send the prompt again: it goes through. DELIVERY_SKILLS_COLD_RETURN_TOKENS "
    "sets the size this stops at, and 0 turns it off."
)


def threshold():
    try:
        return max(int(os.environ["DELIVERY_SKILLS_COLD_RETURN_TOKENS"]), 0)
    except Exception:
        return DEFAULT_TOKENS


def typed(prompt):
    """Whether the prompt is the person's own. The app puts its reminders
    ahead of whatever it carries, so they are read past first; what a program
    sends opens on a tag or a bracket, a command on a slash and a word, and a
    path the person typed on a slash is still the person's."""
    text = REMINDERS.sub("", prompt or "", count=1)
    return bool(text) and not text.startswith(NOT_TYPED) and not COMMAND.match(text)


def seconds(stamp):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def requested_lifetime(event):
    """The lifetime a request asked for; none named is the five-minute
    default. A request names one lifetime on all its marks."""
    marks = event.get("cacheControl") or []
    if not marks:
        return None
    return HOUR if any((m.get("value") or {}).get("ttl") == "1h" for m in marks) else FIVE_MINUTES


def written_lifetime(usage):
    parts = usage.get("cache_creation") or {}
    if parts.get("ephemeral_1h_input_tokens"):
        return HOUR
    if parts.get("ephemeral_5m_input_tokens"):
        return FIVE_MINUTES
    return None


def cache_state(path):
    """(tokens, last touch, lifetime, entrypoint) of this phase's main thread,
    each None until a record shows it."""
    tokens = touch = lifetime = entry = None
    refused = False
    for event in phase(path):
        entry = entry or event.get("entrypoint")
        usage = (event.get("message") or {}).get("usage") if event.get("type") == "assistant" else None
        if event.get("subtype") == "api_error" or event.get("isApiErrorMessage"):
            refused = True
        elif event.get("type") == "api-request":
            if not refused:
                touch = touch or event.get("timestamp")
                lifetime = lifetime or requested_lifetime(event)
            refused = False
        elif isinstance(usage, dict):
            total = sum(usage.get(k) or 0 for k in (
                "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            if total:
                tokens = tokens or total
                touch = touch or event.get("timestamp")
                lifetime = lifetime or written_lifetime(usage)
        if tokens and touch and lifetime and entry:
            break
    return tokens, touch, lifetime, entry


def stopped_before(session, touch):
    """Whether this pause was already stopped, recording the stop where it was
    not; None where it cannot be recorded, since a stop nothing remembers
    would stop the prompt sent again too."""
    key = "%s\0%s" % (session, touch)
    flag = os.path.join(tempfile.gettempdir(), "delivery-skills-cold",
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


def spoken(span):
    days, rest = divmod(int(span), DAY)
    hours, rest = divmod(rest, HOUR)
    minutes = rest // 60
    if days:
        return "%dd %dh" % (days, hours)
    return "%dh %dm" % (hours, minutes) if hours else "%dm" % minutes


def main():
    payload = json.load(sys.stdin)
    limit = threshold()
    path = payload.get("transcript_path") or ""
    if (not limit or payload.get("agent_id") or not payload.get("session_id")
            or not typed(payload.get("prompt")) or not os.path.isfile(path)):
        return
    tokens, touch, lifetime, entry = cache_state(path)
    headless = (entry or "").startswith("sdk") or os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk")
    if not tokens or tokens < limit or not touch or headless:
        return
    lifetime = lifetime or FIVE_MINUTES
    idle = time.time() - seconds(touch)
    if idle <= lifetime or stopped_before(payload["session_id"], touch) is not False:
        return
    sys.stdout.write(json.dumps({"decision": "block", "reason": STOP % (
        "%dk" % round(tokens / 1000.0), spoken(idle), LIFETIME_WORDS[lifetime],
        round(WRITE_RATE[lifetime] / WARM_RATE))}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
