"""What starts another agent session through a terminal multiplexer: the one
definition the start gate, the stop check and the reach count share, because
three copies drift until a start one of them refuses is one another never saw.

Three routes are read:

- text typed into a terminal, or run in a new one, whose command is `claude`
  - on its own, behind a `cd`, by path, with variables or `exec` in front - or
  a launcher the caller names. From a shell it is a `cmux send`, `send-panel`,
  `terminal <terminal> send` or `--command`, a `send <session> <prompt>` aside,
  since that prompts a session that runs; from the script tool it is the text of a
  `terminal_input_write`, or the `shell` or `argv` of a new workspace. A new
  workspace or tab is no start by itself: it runs a server as often;
- the multiplexer's own agent commands, `cmux agent new`, `cmux agent start`
  and `cmux agents chat new`;
- its script tool's `agents_chat_new`.

Help, version, headless, one-reply and subcommand runs start no session.

A start is `unnamed` where it runs Claude Code with no model and everything
that could name one is readable: a word a variable may expand to flags, the
program's own model variable, a preset, an agent or settings of the start's
own, a session whose settings are copied, another harness and a launcher of
the user's own are not. What it `reports` is TOLD where `cmux agent new` tells the
session whom to report to, REPLIES where it stays for a sub-session's turn and
prints the reply, and None for any other start, one that may not stay among them.
"""
import os
import re
import shlex
from collections import namedtuple

from shell_text import HEREDOC, blank_body, erased, spans, unquoted

SCRIPT_TOOL = re.compile(r"mcp__.+__cmux_exec")
OBJECT = "cmux"
CHAT, TYPE, PANES = "agents_chat_new", "terminal_input_write", ("workspace_create", "tab_create_terminal")

SEPARATOR = re.compile(r"(?<!>)\||(?<![<>])&(?!>)|[;\n]")
CHAIN = re.compile(r"&&|\|\||[;\n]")
WHOLE = re.compile(r"(?!)")
LEFT_BEHIND = re.compile(r"(?<![<>&])&(?![>&])|\b(?:nohup|setsid|disown)\s")
BOUNDED = re.compile(r"\bg?timeout[\s=]")
CMUX = re.compile(r"(?:^|[\s(`])((?:[^\s(`]*/)?cmux)\s")
SEND = ("send", "send-panel")
SEND_VALUED = ("--workspace", "--surface", "--window", "--panel")
GLOBAL_VALUED = SEND_VALUED + ("--session", "--socket", "--machine", "--app-socket", "--idempotency-key",
                               "--id-format", "--password")
GLOBAL_PLAIN = ("--json", "--jsonl", "--quiet", "--all-sessions", "-h", "--help")
TERMINAL = ("terminal", "term")
SESSION_FLAGS = {"-q", "--quiet", "--wait", "--no-wait", "--steer", "--no-steer", "--timeout", "--on-permission", "--stall",
                 "--prompt-id", "--from", "--supersede", "--class", "--pr", "--thread", "--attach", "--notice", "--severity",
                 "--title", "--sender", "--link", "--gather", "--within", "--tag"}
REDIRECT = re.compile(r"&?\d*[<>]")
LINE_BREAK = re.compile(r"\\[nr]|\r")
TALKS = re.compile(r"\s*(?:(?:if|then|elif|else|while|until|do|!|\{)\s+|\(\s*)*(?:echo|printf|man|which|type|grep|rg)\s[^$`]*")
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*=")
SUBCOMMAND = re.compile(r"[a-z][a-z-]*")
NO_SESSION = {"-h", "--help", "-v", "--version", "-p", "--print"}
UNREADABLE = re.compile(r"[$`]")
NAMES_MODEL = re.compile(r"ANTHROPIC_MODEL[\"']?\s*[:=]")
MODEL_HOLDERS = ("--agent", "--settings")
ONE_WORD = re.compile(r"\$(?!\w*(?:model|flag|opt|arg))[A-Za-z_]\w*|\$\{(?!\w*(?:model|flag|opt|arg))[A-Za-z_]\w*\}"
                      r"|\$\((?:cat\s|<)", re.I)
HELD = re.compile(r"\$\(cat <<-?\s*([\"']?)(\w+)\1\n(.*?)\n\s*\2\s*\)", re.S)
REMARKS = re.compile(r"(?:\s*#(?!#)[^\n]*(?:\n|$))+")
SAYS = re.compile(r"(?:echo|printf)\s")
WHOLE_WORD = {ord("$"): "\ue000", ord("`"): "\ue001"}
WRITTEN = {0xE000: "$", 0xE001: "`"}
OPENS_PROSE = re.compile(r"\[(?!\[?\s)|[#>]|\*|-\s|\d+[.)]\s|[A-Z][^\s=/]*(?:\s|$)")
SENTENCE = re.compile(r"\w[,.:?!][\"')*]*(?=\s|$)")
WORDS = re.compile(r"(?<![\w.])[A-Za-z]+(?: [a-z]+){2}\b")
LONGEST = 50000

AGENT_VALUED = {"-n", "--name", "-m", "--model", "--harness", "-p", "--preset", "--harness-from", "--cwd", "--policy",
                "--mode", "-e", "--effort", "--tag", "--timeout", "--on-permission", "--retries", "--stall", "--prompt-id",
                "--worktree", "--prompt-file", "--report-to", "--parent", "--group", "--machine", "--workspace", "--pane",
                "--attach", "--on", "--cmd", "--split"}
ONE_REPLY = {"-h", "--help", "-q", "--quiet", "--wait", "--ephemeral"}

Start = namedtuple("Start", "name unnamed verb reports", defaults=(None, None))
TOLD, REPLIES = "told", "replies"
Scripted = namedtuple("Scripted", "start call turn")


def written(word):
    """A word split() gave, as it was written."""
    return word.translate(WRITTEN)


def split(raw):
    """The shell words of `raw`. A `$` inside quotes that stands for a text -
    a variable no flag's name is in, a file's words - is marked apart from one
    that may expand to a flag or to words of its own; written() gives it back."""
    marked, at = [], 0
    for start, end, _ in spans(raw):
        if not UNREADABLE.search(ONE_WORD.sub("", raw[start:end])):
            marked += [raw[at:start], raw[start:end].translate(WHOLE_WORD)]
            at = end
    return shlex.split("".join(marked) + raw[at:])


def runs(command, separator):
    """Each simple command of a shell text: its raw words and the same stretch
    with its quotes and heredoc bodies blanked, both without their comments. A
    quoted separator parts nothing, and a line's end behind a backslash
    neither. A `#` behind a paren may be a glob's, which spans() cannot tell,
    so what follows it is kept: blanking it could hide a start."""
    command = command.replace("\\\n", "  ")
    unfenced = HEREDOC.sub(blank_body, command)
    found = list(spans(unfenced))
    comments = [span for span in found if span[2] and unfenced[span[0] - 1:span[0]] != "("]
    stripped = erased(unfenced, comments + [span for span in found if not span[2]])
    command = erased(command, comments)
    start = 0
    for m in separator.finditer(stripped):
        yield command[start:m.start()], stripped[start:m.start()]
        start = m.end()
    yield command[start:], stripped[start:]


def program_words(words):
    """The words from the program on, past the variables, `exec`, `command` and
    `env` in front."""
    while words and (ASSIGNMENT.match(words[0]) or words[0] in ("exec", "command", "env", "-u")):
        words = words[2 if words[0] == "-u" else 1:]
    return words


def name_of(args):
    """The name a start gives its session (-n, --name), or None."""
    for i, arg in enumerate(map(written, args)):
        if arg in ("-n", "--name") and i + 1 < len(args):
            return written(args[i + 1]).rstrip(")")
        if arg.startswith("--name="):
            return arg.split("=", 1)[1].rstrip(")")
    return None


def command_start(words, launchers=()):
    """The session a typed command's words start, or None. A start whose words
    a variable or substitution holds is still a start."""
    words = program_words(words)
    if not words:
        return None
    program, args = os.path.basename(words[0]), words[1:]
    if program in launchers:
        return Start(name_of(args), False)
    if program != "claude" or NO_SESSION.intersection(args) or (args and SUBCOMMAND.fullmatch(args[0])):
        return None
    named = any(UNREADABLE.search(a) and args[i - 1:i] not in (["-n"], ["--name"]) for i, a in enumerate(args)) \
        or any(a.partition("=")[0] in MODEL_HOLDERS for a in args) \
        or any(a == "--model" and i + 1 < len(args) and args[i + 1].strip() for i, a in enumerate(args)) \
        or any(a.startswith("--model=") and a[len("--model="):].strip() for a in args)
    return Start(name_of(args), not named)


def text_starts(text, launchers=()):
    """The sessions the commands of a typed text start."""
    found = []
    for raw, _ in runs(LINE_BREAK.sub("\n", text), CHAIN) if text else ():
        if len(raw) > LONGEST:
            continue
        try:
            found.append(command_start(split(raw), launchers))
        except ValueError:
            continue
    return [start for start in found if start]


def prose(text):
    """Whether a typed text is a message to whoever runs in the terminal, not a
    command: its first command opens as a sentence, a heading or a list does,
    or holds a sentence's punctuation outside quotes."""
    text = LINE_BREAK.sub("\n", text)
    text = text[REMARKS.match(text).end() if REMARKS.match(text) else 0:].strip()
    first = CHAIN.split(erased(text, spans(text)), maxsplit=1)[0]
    if len(text.split()) < 4 or SAYS.match(first) or os.path.basename((first.split() or [""])[0]) == "claude":
        return False
    return bool(OPENS_PROSE.match(text) or SENTENCE.search(first))


def message(text):
    """Whether a typed text is prose that says something to do: a query or a
    program whose name opens with a capital has no sentence in it."""
    bare = unquoted(text)
    return prose(text) and bool(SENTENCE.search(bare) or WORDS.search(bare))


def to_session(text, words):
    """Whether a `cmux send` that names no terminal is the form that prompts a
    session, `send <session> <prompt>`, and `text` the session's name: `words`,
    all that follows `send`, hold a flag only that form takes, or a prompt."""
    if not text or re.search(r"\s", text):
        return False
    after = words[words.index(text) + 1:][:1]
    return any(word.partition("=")[0] in SESSION_FLAGS for word in words) \
        or any(word == "-" or word[0:1] not in ("-", ")") and not REDIRECT.match(word) for word in after)


def typed_text(words):
    """The text a cmux call types into a terminal: that of `send`, `send-panel`
    or `terminal <terminal> send --text`, None for any other call."""
    i = 1
    while i < len(words) and words[i].startswith(("-", "$", "`")):
        unknown = words[i].startswith("-") and "=" not in words[i] and words[i] not in GLOBAL_PLAIN
        valued = unknown and words[i + 1:i + 2] and words[i + 1] not in SEND + TERMINAL \
            and words[i + 2:i + 3] and words[i + 2] in SEND + TERMINAL
        i += 2 if words[i] in GLOBAL_VALUED or valued else 1
    if i < len(words) and words[i] in TERMINAL:
        at = next((at for at in range(i + 1, len(words)) if words[at].partition("=")[0] == "--text"), i)
        if "send" not in words[i + 1:at]:
            return None
        return words[at].partition("=")[2] or "".join(words[at + 1:at + 2])
    if i >= len(words) or words[i] not in SEND:
        return None
    sent = i = i + 1
    while i < len(words) and words[i] != "--" and words[i].startswith("-"):
        i += 2 if words[i] in SEND_VALUED else 1
    i += words[i:i + 1] == ["--"]
    if i >= len(words):
        return None
    aimed = any(word.partition("=")[0] in SEND_VALUED for word in words)
    return None if not aimed and to_session(words[i], words[sent:]) else words[i]


def sent_texts(words):
    """The texts a cmux call types or runs as commands: every --command value,
    and the text of a send that is no message."""
    texts = []
    for i, word in enumerate(words):
        if word == "--command" and i + 1 < len(words):
            texts.append(words[i + 1])
        elif word.startswith("--command="):
            texts.append(word.split("=", 1)[1])
    text = typed_text(words)
    if text is not None:
        held = HELD.fullmatch(text)
        text = held.group(3) if held else text
        texts += [] if prose(text) else [text]
    return texts


def agent_verb(words):
    """The words of `cmux agent <verb> …` past the verb, with the verb, a chat's
    as `chat <verb>`; None for any other cmux command. `words` start at cmux."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 1
    if i + 1 >= len(words) or words[i] not in ("agent", "agents"):
        return None
    if words[i + 1] == "chat" and i + 2 < len(words):
        return "chat " + words[i + 2], words[i + 3:]
    return words[i + 1], words[i + 2:]


def agent_start(words, whole=True, launchers=()):
    """The session an agent command starts, or None. Where `whole` is false the
    words were cut before the prompt, so what names a model may stand past the
    cut."""
    verb, args = agent_verb(words) or (None, [])
    if verb not in ("new", "start", "chat new"):
        return None
    given, plain, detached, i = {}, [], False, 0
    while i < len(args) and args[i] != "--":
        flag, _, value = args[i].partition("=")
        if flag in ONE_REPLY:
            return None
        if flag in AGENT_VALUED and "=" in args[i]:
            given[flag] = value
        elif flag in AGENT_VALUED:
            i += 1
            given[flag] = args[i] if i < len(args) else ""
        elif args[i].startswith(("$", "`")):
            whole = False
        elif not flag.startswith("-"):
            plain.append(args[i])
        detached = detached or flag == "--detach" or bool(re.match(r"-[a-z]*d", flag))
        i += 1
    name = given.get("--name") or given.get("-n") or (plain[0] if plain and verb != "chat new" else None)
    if verb == "start":
        launcher = command_start(written(given.get("--cmd", "")).split() + args[i + 1:], launchers)
        return Start(written(name) if name else None, bool(whole and launcher and launcher.unnamed), verb)
    model = given.get("--model", given.get("-m", ""))
    harness = given.get("--harness", "")
    if verb == "new":
        harness, _, model = (model or harness).partition("/")
    elsewhere = given.get("--preset") or given.get("-p") or given.get("--harness-from")
    told, parent = (given.get(flag, "")[:1] not in ("", "-") for flag in ("--report-to", "--parent"))
    reports = None if verb != "new" else TOLD if told else REPLIES if parent and whole and not detached else None
    unnamed = whole and not elsewhere and not model.strip() and harness in ("", "claude")
    return Start(written(name).rstrip(")") if name else None, bool(unnamed), verb, reports)


def cmux_segments(command):
    """Each cmux call of a shell command from its `cmux` on: its words, as
    split() gives them, and whether all of them could be read. One whose quotes
    the split cut, or too long to split in time, is read up to its first quote.
    A call inside quotes of another command, in a comment, in a heredoc or
    among the words of an `echo` is run by nobody and is not given."""
    for raw, bare in runs(command, SEPARATOR):
        found = CMUX.search(bare)
        if not found or TALKS.fullmatch(bare, 0, found.start(1)):
            continue
        raw = raw[found.start(1):]
        try:
            whole = len(raw) <= LONGEST
            words = split(raw) if whole else None
        except ValueError:
            whole = False
        yield (words if whole else re.split(r"[\"']", raw, maxsplit=1)[0].split()), whole


def may_not_stay(command):
    """Whether a command may end before what it runs does and still succeed: it
    leaves something behind, or bounds it by time with more words around it
    that can hide the bound's exit code."""
    bare = next(runs(command.strip(), WHOLE))[1]
    return bool(LEFT_BEHIND.search(bare) or BOUNDED.search(bare) and SEPARATOR.search(bare))


def in_command(command, launchers=()):
    """The sessions a Bash command starts."""
    found = []
    for words, whole in cmux_segments(command):
        agent = agent_start(words, whole, launchers)
        if agent:
            found.append(agent)
        elif whole:
            for text in sent_texts([written(word) for word in words]):
                found.extend(text_starts(text, launchers))
    if any(start.reports == REPLIES for start in found) and may_not_stay(command):
        found = [start._replace(reports=None) if start.reports == REPLIES else start for start in found]
    return [start._replace(unnamed=start.unnamed and not NAMES_MODEL.search(command)) for start in found]


def in_script(script, launchers=()):
    """The sessions a script the multiplexer's tool runs starts, each with its
    call and the turn of the loop around it. `script` is what script_text.read
    gave."""
    found = []
    for call in script.calls(OBJECT) if script else ():
        if call.verb == CHAT:
            names = script.texts(call, "name")
            models, harnesses = script.texts(call, "model"), script.texts(call, "harness")
            for turn, name in enumerate(names):
                unnamed = not call.open and models[turn] in (None, "") and harnesses[turn] in (None, "", "claude")
                found.append(Scripted(Start(name, unnamed), call, turn))
        elif call.verb == TYPE:
            for turn, text in enumerate(script.texts(call, "text")):
                if text and not prose(text):
                    found.extend(Scripted(start, call, turn) for start in text_starts(text, launchers))
        elif call.verb in PANES:
            names, shells = script.texts(call, "name"), script.texts(call, "shell")
            argv = script.items(call, "argv")
            for turn, name in enumerate(names):
                starts = text_starts(shells[turn], launchers) if shells[turn] else \
                    [command_start(argv, launchers)] if argv else []
                found.extend(Scripted(start._replace(name=start.name or name), call, turn) for start in starts if start)
    if script and NAMES_MODEL.search(script.text):
        found = [one._replace(start=one.start._replace(unnamed=False)) for one in found]
    return found
