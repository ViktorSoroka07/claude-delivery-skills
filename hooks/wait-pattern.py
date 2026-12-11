#!/usr/bin/env python3
"""PreToolUse hook (Bash, Monitor): keep a wait on a process from matching itself, and from never ending.

A wait that asks `pgrep -f scripts/run-suite.sh` whether a suite is still
running carries the pattern in its own command line, so it finds itself. Where
pgrep leaves out its ancestors a single wait still ends, but a second wait of
the same pattern, started because the first might not report, finds the first
and is found by it: neither ever ends, the session shows as waiting on its own
background work long after the work has reported, and when one finally ends it
wakes an agent whose whole context is re-read. Where pgrep leaves out only
itself, one wait hangs alone. Bracketing the pattern's first letter,
`[s]cripts/run-suite.sh`, matches the same process and no longer matches the
text of a command holding the brackets.

Check A rewrites each plain pattern of a pgrep or pkill with -f that the
command writes out, without a permission decision, so the user's own rules
decide on the rewritten command. A Monitor is refused instead, with the
bracketed command to run again: the documentation says a rewrite has no effect
on one, and a rewrite some version ignores would leave the loop running under
a line saying it was fixed. A pattern held in a variable or already holding a
bracket is left, since the first is not read here and the second is already
what the rewrite makes.

Check B tells a conversation once that a background loop which sleeps shows no
deadline the hook can read: no `timeout` or `gtimeout` command, by its bare name,
anywhere in the call; no counter the loop's body advances and its condition or
body compares; no clock in the loop's condition written as `$SECONDS`,
`$EPOCHSECONDS` or `date`. A clock limit the body tests before a `break` is not
read, nor is a bare `SECONDS` inside `(( ))`, so such a loop is told too, as is
a `while read` loop that sleeps between items; a `timeout` on any one command of
the call, a probe inside the loop included, silences the check. A Monitor is never told, since one with no timeout_ms ends
at the tool's default and a persistent one is meant to run for the session. It
never blocks; the line gives a counter in the condition, since `timeout` is
missing on stock macOS.

Check B also tells a conversation once, in the same marker, when any other
background Bash command carries no time bound: no timeout or gtimeout prefix,
no `perl alarm`, no timeout flag of the tool's own. A command does not say how
long it will run, so this reminds and never blocks, and it names the act: bound
the command, say when it is due, and read its output then. This second reminder
is held out on purpose: a conversation whose id hashes odd (the first byte of
the SHA-256 of its session and agent ids) is never told, so a later reading of
kept transcripts has a control that ran under the same models and tasks. HOLDOUT
set to False ends the experiment. The loop reminder is not held out.

DELIVERY_SKILLS_WAIT_PATTERN=0 turns both checks off: the hook then reads
nothing and emits nothing.

Fails open: any error emits nothing.
"""
import hashlib
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell_text import blank, erased, spans  # noqa: E402

TOOL = re.compile(r"(?<![\w./-])(?:/usr/bin/|/bin/)?(?P<name>pgrep|pkill)(?=[ \t])")
WORD = re.compile(r"""[ \t]*(?:"(?P<dq>(?:[^"\\]|\\.)*)"|'(?P<sq>[^']*)'|(?P<bare>[^\s;&|()<>`"']+))""")
BARE_PATTERN = re.compile(r"[\w@%+=:,./^-]+")
WRAPPERS = {"!", "if", "then", "else", "elif", "do", "while", "until", "time", "sudo", "nohup",
            "exec", "command", "env", "nice", "timeout", "gtimeout"}
LEADER = re.compile(r"-\S*|\d+(?:\.\d+)?[smhd]?|[A-Za-z_]\w*=\S*")
SIGNAL = re.compile(r"-(?:SIG)?[A-Z][A-Z0-9]+|-\d+")
TAKES_ARGUMENT = "FGMNOPTUdgrstu"
LONG_TAKES_ARGUMENT = {"--signal", "--pidfile", "--parent", "--pgroup", "--session", "--terminal",
                       "--euid", "--uid", "--group", "--ns", "--nslist", "--delimiter", "--runstates",
                       "--older", "--env", "--cgroup"}
PKILL_LONG_TAKES_ARGUMENT = LONG_TAKES_ARGUMENT | {"--queue"}

LOOP = re.compile(r"(?<![\w-])(?:until|while)(?![\w-])")
DO_DONE = re.compile(r"(?<![\w-])(do|done)(?![\w-])")
SLEEP = re.compile(r"(?<![\w-])sleep(?![\w-])")
TIMEOUT = re.compile(r"(?<![\w./-])g?timeout(?=[ \t])")
CLOCK = re.compile(r"\$\{?(?:SECONDS|EPOCHSECONDS)\b|(?<![\w-])date(?![\w-])")
ADVANCES = (
    re.compile(r"(?<![\w$])(\w+)=\$\(\(\s*\$?\{?\1\b"),
    re.compile(r"\(\(\s*(\w+)\s*(?:\+\+|--|\+=|-=)"),
    re.compile(r"\(\(\s*(?:\+\+|--)\s*(\w+)"),
    re.compile(r"(?<![\w-])let\s+(\w+)"),
)

REWRITE = (
    "delivery-skills wait pattern: rewrote this call's pgrep/pkill pattern (%s). A plain pattern also "
    "matches the command line of the wait that carries it, and of any other wait naming it, so it can "
    "answer \"still running\" until the session ends; the bracketed first letter matches the same "
    "process and not the text holding the brackets."
)
DENY = (
    "delivery-skills wait pattern: this monitor's pgrep/pkill pattern (%s) also matches the command line "
    "of the monitor itself and of any other wait naming it, so it can answer \"still running\" until the "
    "session ends; the bracketed first letter matches the same process and not the text holding the "
    "brackets. Run it again as: %s"
)
ADVISE = (
    "delivery-skills wait loop: no deadline was found for this background loop - no `timeout`, no "
    "counter it advances and compares, no clock in its condition - so unless something else ends it, "
    "it runs until the session ends if what it waits for never happens, and the notice that finally "
    "ends it re-reads your whole context. Count in its condition, which works where `timeout` is missing: "
    "`n=0; until <check> || [ $n -ge 120 ]; do sleep 5; n=$((n+1)); done` ends after ten minutes."
)
BOUND_FLAG = re.compile(r"(?<![\w-])--?(?:timeout|max-time|time-limit|deadline|wait-timeout)(?![\w-])")
PERL_ALARM = re.compile(r"(?<![\w./-])perl(?=[ \t])[^;&|\n]*\balarm\b")
SLEEP_ONLY = re.compile(r"\s*sleep\s+\d+(?:\.\d+)?[smhd]?\s*")
HOLDOUT = True
BOUND = (
    "delivery-skills background command: this command runs in the background with no time bound, so if "
    "it hangs nothing ends it and nobody looks until the session does. Bound it and say when it is due: "
    "`timeout 600 <cmd>` (stock macOS has none: use the tool's own timeout flag or "
    "`perl -e 'alarm shift; exec @ARGV' 600 <cmd>`), then look at its output at its expected duration."
)


def bracketed(pattern):
    """The pattern with the first ASCII letter or digit of each alternative in brackets, an escaped
    class letter and a repeat count left alone; the pattern itself where nothing can be bracketed.
    A class holding half of a multibyte character matches one byte in a byte locale."""
    out, fresh, escaped, i = [], True, False, 0
    while i < len(pattern):
        c = pattern[i]
        i += 1
        if escaped:
            escaped = False
        elif c == "\\":
            escaped = True
        elif c == "{" and "}" in pattern[i:]:
            close = pattern.index("}", i)
            out.append(pattern[i - 1:close + 1])
            i = close + 1
            continue
        elif c in "|(":
            fresh = True
        elif c.isascii() and c.isalnum() and fresh:
            out.append("[%s]" % c)
            fresh = False
            continue
        out.append(c)
    return "".join(out)


def at_command(code, start):
    """Whether the word at `start` is where a command's name stands: after a separator, an opening
    paren or backtick, or only keywords, wrappers, options and assignments since the last one."""
    cut = max(code.rfind(c, 0, start) for c in ";&|\n(`{")
    return all(w in WRAPPERS or LEADER.fullmatch(w) for w in code[cut + 1:start].split())


def words_after(text, pos):
    """(kind, text, start, end) for each word of the command whose name ends at `pos`, read from text
    that keeps its quotes; none where a word is glued to a quote or another word, which is not read."""
    out = []
    while True:
        m = WORD.match(text, pos)
        if not m:
            return out
        kind = m.lastgroup
        word = m.group(kind)
        end = m.end()
        if end < len(text) and not text[end].isspace() and text[end] not in ";&|()<>`":
            return []
        out.append((kind, word, m.start(kind) - (kind != "bare"), end))
        pos = end


def option_arguments(words, pkill):
    """(whether -f is given, the pattern word) of a pgrep or pkill's words."""
    takes = TAKES_ARGUMENT + "q" * pkill
    long_takes = PKILL_LONG_TAKES_ARGUMENT if pkill else LONG_TAKES_ARGUMENT
    full, pattern, skip, ended = False, None, False, False
    for kind, text, start, end in words:
        if skip:
            skip = False
        elif ended or not text.startswith("-") or text == "-":
            if pattern is None:
                pattern = (kind, text, start, end)
        elif text == "--":
            ended = True
        elif text == "--full":
            full = True
        elif text.startswith("--"):
            skip = any(name.startswith(text) for name in long_takes)
        elif pkill and SIGNAL.fullmatch(text):
            continue
        else:
            for n, letter in enumerate(text[1:], 2):
                if letter == "f":
                    full = True
                elif letter in takes:
                    skip = n == len(text)
                    break
    return full, pattern


def replacement(kind, text):
    """The word that quotes the bracketed pattern, None where the pattern is not read here."""
    if not text or "[" in text:
        return None
    if kind == "bare" and not BARE_PATTERN.fullmatch(text):
        return None
    if kind == "dq" and (re.search(r"\$(?!\Z|[|)])|`|\\\\", text)):
        return None
    new = bracketed(text)
    if new == text:
        return None
    quote = '"' if kind == "dq" else "'"
    return quote + new + quote


def rewrites(command):
    """[(start, end, written, replaced)] for each plain pattern of a pgrep or pkill -f in the command."""
    unfenced, code = blank(command)
    found = list(spans(unfenced))
    out = []
    for m in TOOL.finditer(unfenced):
        inside = next(((s, e, c) for s, e, c in found if s <= m.start() < e), None)
        if inside:
            if unfenced[inside[0]] != '"' or not unfenced[:m.start()].rstrip().endswith(("$(", "`")):
                continue
        elif not at_command(code, m.start()):
            continue
        full, pattern = option_arguments(words_after(unfenced, m.end()), m.group("name") == "pkill")
        if not full or pattern is None:
            continue
        new = replacement(pattern[0], pattern[1])
        if new:
            out.append((pattern[2], pattern[3], unfenced[pattern[2]:pattern[3]], new))
    return out


def applied(command, found):
    for start, end, _, new in sorted(found, reverse=True):
        command = command[:start] + new + command[end:]
    return command


def deadline_free(command):
    """Whether the command holds a loop that sleeps and ends on nothing but what it waits for."""
    unfenced, _ = blank(command)
    found = list(spans(unfenced))
    code = erased(unfenced, found)
    reading = erased(unfenced, [s for s in found if s[2] or unfenced[s[0]] != '"'])
    if any(at_command(code, m.start()) for m in TIMEOUT.finditer(code)):
        return False
    for opener in LOOP.finditer(code):
        if not at_command(code, opener.start()):
            continue
        do = next((m for m in DO_DONE.finditer(code, opener.end())
                   if m.group(1) == "do"), None)
        if not do:
            continue
        depth, close = 1, None
        for m in DO_DONE.finditer(code, do.end()):
            depth += 1 if m.group(1) == "do" else -1
            if not depth:
                close = m
                break
        end = close.start() if close else len(code)
        if not SLEEP.search(code, opener.end(), end):
            continue
        condition = reading[opener.end():do.start()]
        body = reading[do.end():end]
        if not bounded(condition, body):
            return True
    return False


def unbounded(command):
    """Whether a command carries nothing that ends it: no timeout wrapper, no timeout flag, no perl
    alarm, and no loop that sleeps (such a loop is Check B's loop half, bounded or not)."""
    unfenced, _ = blank(command)
    code = erased(unfenced, list(spans(unfenced)))
    if any(at_command(code, m.start()) for m in TIMEOUT.finditer(code)):
        return False
    if BOUND_FLAG.search(unfenced) or PERL_ALARM.search(unfenced) or SLEEP_ONLY.fullmatch(command):
        return False
    return not any(at_command(code, m.start()) for m in LOOP.finditer(code))


def held_out(payload):
    key = "%s-%s" % (payload.get("session_id") or "", payload.get("agent_id") or "")
    return HOLDOUT and hashlib.sha256(key.encode()).digest()[0] & 1 == 1


def bounded(condition, body):
    """Whether a loop's condition reads the clock, or the loop compares a counter it advances."""
    if CLOCK.search(condition):
        return True
    for pattern in ADVANCES:
        for m in pattern.finditer(body):
            name = re.escape(m.group(1))
            compared = re.compile(
                r"\$\{?%s\}?\"?\s*(?:-lt|-le|-gt|-ge|-eq|-ne|==|<|>)|(?:-lt|-le|-gt|-ge|-eq|-ne)\s*\"?\$\{?%s\b"
                r"|\(\(\s*%s\s*(?:<|>|==|<=|>=)" % (name, name, name))
            if compared.search(condition) or compared.search(body):
                return True
    return False


def first_word(payload):
    """True once per conversation: the marker is created exclusively in the temp folder, keyed by the
    session and the agent, so a subagent hears once apart from its parent."""
    key = "".join(c for c in "%s-%s" % (payload.get("session_id") or "", payload.get("agent_id") or "")
                  if c.isalnum() or c in "-_")
    try:
        path = os.path.join(tempfile.gettempdir(), "delivery-skills-wait-loop-" + key)
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        return True
    except OSError:
        return False


def main():
    if os.environ.get("DELIVERY_SKILLS_WAIT_PATTERN") == "0":
        return
    payload = json.load(sys.stdin)
    tool = payload.get("tool_name")
    given = payload.get("tool_input")
    if tool not in ("Bash", "Monitor"):
        return
    command = given.get("command")
    if not isinstance(command, str):
        return
    background = tool == "Bash" and bool(given.get("run_in_background"))
    if not background and not re.search(r"pgrep|pkill|until|while", command):
        return
    found = rewrites(command)
    lines = []
    if found:
        items = ", ".join("`%s` to `%s`" % (old, new) for _, _, old, new in found)
        command = applied(command, found)
        if tool == "Monitor":
            sys.stdout.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": DENY % (items, command),
            }}))
            return
        lines.append(REWRITE % items)
    if background and deadline_free(command) and first_word(payload):
        lines.append(ADVISE)
    elif background and unbounded(command) and not held_out(payload) and first_word(payload):
        lines.append(BOUND)
    if not lines:
        return
    out = {"hookEventName": "PreToolUse", "additionalContext": "\n".join(lines)}
    if found:
        out["updatedInput"] = {**given, "command": command}
    sys.stdout.write(json.dumps({"hookSpecificOutput": out}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
