"""Shared reading of a shell command for the hooks that look for an act in one.

One definition, because heredoc bodies, quoted spans and comments carry text
that names acts without running them, and two copies of the blanking drift
until one hook reads as an act what its neighbour reads as a message. The same
holds for the arguments and the directory an act runs in: two hooks reading one
commit must settle one repository, or each checks a different one.
"""
import os
import re

HEREDOC = re.compile(
    r"(?<!<)<<-?\s*(?:(?P<q>[\"'])|\\)?"
    r"(?P<tag>(?(q)[^\n]+?|[^\s;&|()<>\"'\\=][^\s;&|()<>\"'\\]*))(?(q)(?P=q))"
    r"[^\n]*\n(?P<body>.*?)(?:\n|(?<=\n))[ \t]*(?P=tag)[ \t]*(?=\n|$)",
    re.DOTALL,
)
FLAT_QUOTE = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"', re.DOTALL)
# Each scan that finds no end reads the whole rest of the command, and a hook
# past its timeout is skipped without a word.
SCANS = 3
ARG = re.compile(r"""\s*(?:"((?:[^"\\]|\\.)*)"|'([^']*)'|([^\s;&|()<>]+))""")
CD_ANCHOR = re.compile(r"(?:^|&&|;|\||\n)\s*cd(?=\s|$)")
C_ANCHOR = re.compile(r"\s-C(?=\s|$)")
ASSIGN = re.compile(r"(?:^|&&|\|\||;|\n)\s*(?:export\s+)?([A-Za-z_]\w*)=(?=\S)")
VAR = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
ENDS_COMMAND = re.compile(r"[ \t]*(?:[;&|\n)]|$)")
PR_CREATE = re.compile(
    r"\bgh\b.*\bpr\s+create(?![-\w])"
    r"|\baz\b.*\brepos\s+pr\s+create(?![-\w])"
)


def git_verb(verb):
    """`git <verb>` behind any global options, and not a longer subcommand that
    starts with the verb (merge-base, commit-tree), nor a config key that
    starts with it (`-c commit.gpgsign=false merge`)."""
    return re.compile(r"\bgit(?:\s+-[\w-]+(?:=\S*)?|\s+-[Cc]\s+\S+)*\s+%s(?![-\w.=])" % verb)


def blank_body(m):
    start = m.start("body") - 1 - m.start()
    return m.group(0)[:start] + " " * (len(m.group(0)) - start)


def starts_word(text, i):
    """Whether the character at `i` begins a shell word. A `(` before it counts
    only where the paren itself begins one or follows `$`: the one in a pattern
    such as `^(#` opens no comment."""
    if i == 0 or text[i - 1] in " \t\n;&|":
        return True
    return text[i - 1] == "(" and (i == 1 or text[i - 2] in " \t\n;&|($")


def comment_end(text, start, in_backticks):
    """The offset the comment at `start` ends at: its line's end, or before it
    the backtick closing the substitution the comment stands in."""
    end = text.find("\n", start)
    end = len(text) if end < 0 else end
    tick = text.find("`", start, end) if in_backticks else -1
    return end if tick < 0 else tick


def ansi_end(text, start):
    """The offset past the quote closing the `$'` string whose quote is at
    `start`, None where nothing does."""
    i = start + 1
    while i < len(text):
        if text[i] == "'":
            return i + 1
        i += 2 if text[i] == "\\" else 1
    return None


def quote_end(text, start):
    """The offset past the quote closing the one at `start`, None where nothing
    does. A `$(…)`, `${…}` or backtick substitution inside double quotes quotes
    on its own, so a quote there closes nothing outside it."""
    if text[start] == "'":
        end = text.find("'", start + 1)
        return None if end < 0 else end + 1
    closers = [text[start]]
    i = start + 1
    while i < len(text):
        c, closer = text[i], closers[-1]
        end = i + 1
        if c == "\\" or text.startswith("$$", i):
            end = i + 2
        elif c == closer:
            closers.pop()
            if not closers:
                return end
        elif text.startswith(("$(", "${"), i):
            closers.append(")" if text[i + 1] == "(" else "}")
            end = i + 2
        elif c in "`\"":
            closers.append(c)
        elif closer in ")`" and text.startswith("$'", i):
            end = ansi_end(text, i + 1)
        elif closer in ")`" and c == "'":
            end = quote_end(text, i)
        elif closer == ")" and c == "(":
            closers.append(")")
        elif closer in ")`" and c == "#" and starts_word(text, i):
            end = comment_end(text, i, closer == "`")
        if end is None:
            return None
        i = end
    return None


def spans(text):
    """(start, end, whether it is a comment) for each quoted string and comment
    of `text`. A backslashed quote opens nothing, and a quote nothing closes is
    none. A double quote whose nesting finds no end is paired with the next
    one."""
    i = braces = failed = 0
    ticked = False
    glued = None  # a `#` here continues the word before it
    while i < len(text):
        c = text[i]
        end = None
        comment = False
        if c == "\\":
            if text[i + 1:i + 2] != "\n" or not starts_word(text, i):
                glued = i + 2
            i += 2
            continue
        if text.startswith("$$", i):
            i += 2
            continue
        if text.startswith("${", i):
            braces += 1
            i += 2
            continue
        if c == "}" and braces:
            braces -= 1
        elif c == "`":
            ticked = not ticked
        elif text.startswith("$'", i):
            i += 1
            end = ansi_end(text, i)
        elif c == "'":
            end = quote_end(text, i)
        elif c == '"':
            end = quote_end(text, i) if failed < SCANS else None
            if end is None:
                failed += 1
                flat = FLAT_QUOTE.match(text, i)
                end = flat.end() if flat else None
        elif c == "#" and not braces and i != glued and starts_word(text, i):
            end, comment = comment_end(text, i, ticked), True
        if end is None:
            i += 1
            continue
        yield i, end, comment
        i = end


def erased(text, found):
    """`text` with each span in `found` blanked, offsets kept."""
    out = list(text)
    for start, end, _ in found:
        out[start:end] = " " * (end - start)
    return "".join(out)


def unquoted(text):
    """`text` with each quoted string and comment blanked."""
    return erased(text, spans(text))


def uncommented(command):
    """`command` with its comments blanked and its quoted strings and heredoc
    bodies kept, for a caller that parses words out of all of them."""
    unfenced = HEREDOC.sub(blank_body, command)
    # Blanking a body takes its line breaks, so a comment on the opening line is
    # cut at the command's own.
    return erased(command, (
        (start, start + len(command[start:end].partition("\n")[0]), comment)
        for start, end, comment in spans(unfenced) if comment))


def blank(command):
    """Heredoc bodies, quoted spans and comments carry text which names acts
    without running them, while the rest of a heredoc's opening line is a
    command. Blanking keeps offsets, so a span found in the blanked text reads
    the same span of the original. Returns the command with its heredoc bodies
    and comments blanked, for parsing words out of, then with its quoted spans
    blanked as well, for finding acts in."""
    unfenced = HEREDOC.sub(blank_body, command)
    found = list(spans(unfenced))
    return erased(unfenced, (s for s in found if s[2])), erased(unfenced, found)


def argument_at(command, pos):
    """The shell word starting at `pos` with its quotes removed, '' for an
    empty quoted one, None where nothing follows."""
    a = ARG.match(command, pos)
    if not a:
        return None
    return next((g for g in a.groups() if g is not None), None)


def expanded(command, stripped, word, pos):
    """`word` with each $NAME the command assigned before `pos` replaced by
    the last such value. A name it never assigned stays as written, which no
    directory matches, so a value the command does not show is never guessed."""
    def value(var):
        name = var.group(1) or var.group(2)
        last = None
        for a in ASSIGN.finditer(stripped, 0, pos):
            if a.group(1) == name and assigned(command, a) is not None:
                last = a
        v = assigned(command, last) if last else None
        return expanded(command, stripped, v, last.start()) if v else var.group(0)
    return VAR.sub(value, word)


def assigned(command, assignment):
    """The value an assignment gives the shell, None for one that prefixes a
    command, which sets it for that command alone."""
    a = ARG.match(command, assignment.end())
    if not a or not ENDS_COMMAND.match(command, a.end()):
        return None
    return next(g for g in a.groups() if g is not None)


def target_dir(command, stripped, match):
    """The directory the matched act runs in, None for the CWD, or '' where a
    directory the command names cannot be resolved here, which means nothing
    may be read on the act's behalf. Anchors are found in the stripped string
    so quoted text cannot fake structure; the argument is then read from the
    original at the same offset, which the length-preserving blanking
    guarantees is the right place."""
    cwd = None
    for cd in CD_ANCHOR.finditer(stripped, 0, match.start()):
        d = argument_at(command, cd.end())
        if not d or stripped[cd.start()] == "|":
            return ""
        d = os.path.expanduser(expanded(command, stripped, d, cd.start()))
        cwd = os.path.normpath(os.path.join(cwd, d) if cwd else d)
    for c in C_ANCHOR.finditer(stripped, match.start(), match.end()):
        d = argument_at(command, c.end())
        if not d:
            return ""
        d = os.path.expanduser(expanded(command, stripped, d, match.start()))
        cwd = os.path.normpath(os.path.join(cwd, d) if cwd else d)
    if cwd is not None and not os.path.isdir(cwd):
        return ""
    return cwd
