"""Shared reading of a shell command for the hooks that look for an act in one.

One definition, because heredoc bodies, quoted spans and comments carry text
that names acts without running them, and two copies of the blanking drift
until one hook reads as an act what its neighbour reads as a message. The same
holds for the arguments and the directory an act runs in: two hooks reading one
commit must settle one repository, or each checks a different one.
"""
import bisect
import os
import re

OPENER = re.compile(
    r"(?<!<)<<-?[ \t]*(?:\"(?P<dq>[^\"\n]+)\"|'(?P<sq>[^'\n]+)'"
    r"|\\?(?P<tag>[^\s;&|()<>\"'\\=`][^\s;&|()<>\"'\\`]*))"
)


class Heredoc:
    """One heredoc: `<<` at start(), the body after its opening line, end()
    at the end of its terminator's line."""

    def __init__(self, text, start, body, body_end, end):
        self.text, self._start, self._body = text, start, body
        self._body_end, self._end = body_end, end

    def start(self, name=None):
        return self._body if name == "body" else self._start

    def end(self):
        return self._end

    def group(self, name=0):
        if name == "body":
            return self.text[self._body:self._body_end]
        return self.text[self._start:self._end]


class Heredocs:
    """The heredocs of a command, found by line rather than by one pattern:
    each opener's terminator is looked up among the lines indexed once, so an
    opener nothing closes costs no scan of the rest of the command, which a
    pattern spends on every one of them, past a hook's limit on a long
    command. An opener takes the first later line holding only its tag, and
    the next opener searched for is past that line; a line's first opener
    that something closes is the one taken."""

    _indexed = (None, None)

    def _lines(self, text):
        """The line starts and the lines by their stripped text, kept for the
        last text indexed: a caller searching one command once per redirect
        would otherwise index it again each time."""
        if self._indexed[0] == text:
            return self._indexed[1]
        starts, at = [0], {}
        for n, line in enumerate(text.split("\n")):
            at.setdefault(line.strip(" \t"), []).append(n)
            starts.append(starts[-1] + len(line) + 1)
        self._indexed = (text, (starts, at))
        return starts, at

    def finditer(self, text, pos=0):
        starts, at = self._lines(text)
        while True:
            m = OPENER.search(text, pos)
            if not m:
                return
            pos = m.end()
            line = bisect.bisect_right(starts, m.start()) - 1
            ends = at.get(m.group("dq") or m.group("sq") or m.group("tag"), ())
            k = bisect.bisect_right(ends, line)
            if k == len(ends) or starts[line + 1] > len(text):
                continue
            term = ends[k]
            body = starts[line + 1]
            close = starts[term + 1] - 1
            yield Heredoc(text, m.start(), body, max(body, starts[term] - 1), close)
            pos = close

    def search(self, text, pos=0):
        return next(self.finditer(text, pos), None)

    def sub(self, repl, text):
        out, at = [], 0
        for doc in self.finditer(text):
            out += [text[at:doc.start()], repl(doc)]
            at = doc.end()
        return "".join(out) + text[at:]


HEREDOC = Heredocs()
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
# Arming auto-merge lands nothing until checks pass, which the CLI reports in
# its output when it merges at once.
FORGE_ARMS = re.compile(r"--(?:auto|disable-auto|auto-merge|when-pipeline-succeeds)\b")


def git_verb(verb):
    """`git <verb>` behind any global options, and not a longer subcommand that
    starts with the verb (merge-base, commit-tree), nor a config key that
    starts with it (`-c commit.gpgsign=false merge`)."""
    return re.compile(r"\bgit(?:\s+-[\w-]+(?:=\S*)?|\s+-[Cc]\s+\S+)*\s+%s(?![-\w.=])" % verb)


def blank_body(m):
    start = m.start("body") - 1 - m.start()
    return m.group(0)[:start] + " " * (len(m.group(0)) - start)


SEPARATORS = "\n;&|("
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "time"}
PATTERN = re.compile(r"(?<=[ \t])=~[ \t]+")


def opens_subshell(text, i):
    """Whether the `(` at `i` opens a subshell or substitution, which a command
    follows, rather than a group inside a word: a glob's `(#i)`, a pattern's
    `^(a|b)`. Only a paren in a command's place opens one."""
    if i and text[i - 1] == "$":
        return True
    j = i
    while j and text[j - 1] in " \t":
        j -= 1
    if not j or text[j - 1] in SEPARATORS + "<>":
        return True
    k = j
    while k and j - k < 5 and text[k - 1] not in SEPARATORS + " \t":
        k -= 1
    return (not k or text[k - 1] in SEPARATORS + " \t") and text[k:j] in KEYWORDS


def starts_word(text, i):
    """Whether the character at `i` begins a shell word. A `(` before it counts
    only where it opens a subshell."""
    if i == 0 or text[i - 1] in " \t\n;&|":
        return True
    return text[i - 1] == "(" and opens_subshell(text, i - 1)


def glues(text, i, glued):
    """Whether the backslash at `i` joins what follows it to the word before
    it, so a `#` there opens no comment. An escape does; a line continuation
    does unless a word starts at it, and one the escape before it glued
    carries that on."""
    return text[i + 1:i + 2] != "\n" or i == glued or not starts_word(text, i)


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
    on its own, so a quote there closes nothing outside it. A group, `G` among
    the closers, is a paren inside a word or an arithmetic expression, where a
    `#` opens no comment."""
    if text[start] == "'":
        end = text.find("'", start + 1)
        return None if end < 0 else end + 1
    closers = [text[start]]
    i = start + 1
    glued = None
    while i < len(text):
        c, closer = text[i], closers[-1]
        end = i + 1
        if c == "\\":
            glued = i + 2 if glues(text, i, glued) else glued
            end = i + 2
        elif text.startswith("$$", i):
            end = i + 2
        elif c == closer or closer == "G" and c == ")":
            closers.pop()
            if not closers:
                return end
        elif text.startswith("$((", i):
            closers += [")", "G"]
            end = i + 3
        elif text.startswith(("$(", "${"), i):
            closers.append(")" if text[i + 1] == "(" else "}")
            end = i + 2
        elif c in "`\"":
            closers.append(c)
        elif closer in ")`G" and text.startswith("$'", i):
            end = ansi_end(text, i + 1)
        elif closer in ")`G" and c == "'":
            end = quote_end(text, i)
        elif closer in ")G" and c == "(":
            if closer == "G" or not opens_subshell(text, i):
                closers.append("G")
            elif text.startswith("((", i):
                closers += [")", "G"]
                end = i + 2
            else:
                closers.append(")")
        elif closer in ")`" and c == "#" and i != glued and starts_word(text, i):
            end = comment_end(text, i, closer == "`")
        if end is None:
            return None
        i = end
    return None


def spans(text):
    """(start, end, whether it is a comment) for each quoted string and comment
    of `text`. A backslashed quote opens nothing, and a quote nothing closes is
    none. A double quote whose nesting finds no end is paired with the next
    one. No `#` opens a comment inside a group (a paren inside a word, or an
    arithmetic expression) nor in the pattern word after `=~`.

    Known limits, each where quotes pair as the shell does not pair them:
    a `case` pattern's `)` inside a substitution inside `${…}` closes the
    substitution, so a `}` after it closes the braces early and a `#` after
    that opens a comment the shell does not see; a regex inside a quoted
    substitution has no pattern word, so a `#` in it opens a comment that
    runs over the quote closing the string; a `'` inside `${…}` inside a
    quoted substitution is a letter, where the shell quotes afresh; a
    comment inside an array literal is read as no comment, so its
    apostrophe opens a quote; a heredoc opener's line continued with a
    backslash takes its body from the next line, which the shell does not;
    a `!(` opening a word is read as a negated subshell even in an argument's
    place, so a `#` at a word start inside it opens a comment that zsh, and
    bash with extglob, do not see, and a quote that comment holds pairs with
    nothing.
    Each but the first hides what follows in the reader's text; the first
    reads it as a comment, which stays in that text. Each is pinned by a
    row."""
    i = failed = group = depth = 0
    braces = []  # the backticks and subshells open at each `${` still open
    ticked = False
    glued = None  # a `#` here continues the word before it
    pattern = None  # where the pattern word after `=~` began, None outside one
    while i < len(text):
        c = text[i]
        end = None
        comment = False
        if pattern is not None and c in " \t\n" and not group:
            pattern = None
        if c == "(" and (group or not opens_subshell(text, i)):
            group += 1
        elif c == "(" and text.startswith("((", i):
            group += 2
            i += 2
            continue
        elif c == "(":
            depth += 1
        elif c == ")" and group:
            group -= 1
        elif c == ")" and depth:
            depth -= 1
        if text.startswith("$((", i):
            group += 2
            i += 3
            continue
        p = PATTERN.match(text, i)
        if p and pattern is None:
            pattern = i = p.end()
            continue
        if c == "\\":
            if glues(text, i, glued):
                glued = i + 2
            i += 2
            continue
        if text.startswith("$$", i):
            i += 2
            continue
        if text.startswith("${", i):
            braces.append((ticked, depth))
            i += 2
            continue
        if c == "}" and braces and braces[-1] == (ticked, depth):
            braces.pop()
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
        elif (c == "#" and not braces and not group and i != glued
              and pattern is None and starts_word(text, i)):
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
    """`text` with each quoted string blanked."""
    return erased(text, (s for s in spans(text) if not s[2]))


def blank(command):
    """Heredoc bodies and quoted spans carry text which names acts without
    running them, while the rest of a heredoc's opening line is a command.
    Blanking keeps offsets, so a span found in the blanked text reads the same
    span of the original. Returns the command with its heredoc bodies blanked,
    for parsing words out of, then with its quoted spans blanked as well, for
    finding acts in. A comment is found, so its quotes and backticks pair with
    nothing, but never blanked: where the reader takes for a comment what the
    shell runs, blanking it would hide the act."""
    unfenced = HEREDOC.sub(blank_body, command)
    return unfenced, erased(unfenced, (s for s in spans(unfenced) if not s[2]))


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


SEPARATOR = re.compile(r"(?<!>)\||[;&\n]")
INERT = re.compile(r"--help\b|\s-h\b|--dry-run\b")


def segments(command):
    """(start, end, raw, stripped) for each command of a shell line, a command
    ending at a pipe, `;`, `&` or a line break outside quotes and heredoc
    bodies. `raw` has its heredoc bodies blanked and its quotes kept, for
    reading arguments from; `stripped` has its quoted spans blanked as well,
    for finding acts in. A segment naming `--help`, `-h` or `--dry-run` is
    skipped: it runs nothing."""
    unfenced, stripped = blank(command)
    start = 0
    for end in [m.start() for m in SEPARATOR.finditer(stripped)] + [len(stripped)]:
        if not INERT.search(stripped[start:end]):
            yield start, end, unfenced[start:end], stripped[start:end]
        start = end + 1


FOLDER_MOVE = re.compile(r"(?<![\w./-])(?:cd|pushd|popd)(?=[\s;]|$)|\s-C(?=\s|$)|\s--chdir(?=[\s=]|$)"
                         r"|(?<![\w./-])GIT_(?:DIR|WORK_TREE)=")


def moves_folder(command):
    """Whether any command of the line may run somewhere other than where the line starts: a `cd`,
    `pushd` or `popd` at any position (in a subshell, a group or after a condition too), a `-C` or
    `--chdir` option, or a `GIT_DIR=` or `GIT_WORK_TREE=` assignment, outside quotes and heredoc
    bodies."""
    return bool(FOLDER_MOVE.search(blank(command)[1]))


LEADING_CD = re.compile(r"\s*cd(?=[ \t])")
SPACES = re.compile(r"[ \t]+")
JOINED = re.compile(r"[ \t]*(?:&&|;)")
UNREADABLE = re.compile(r"[$`\\*?\[\]{}]")


def leading_cd(command, home=None):
    """The absolute directory a line enters where its one folder move is a `cd` that comes first and
    is joined to the rest by `&&` or `;`, else None. The path is absolute, or `~` or `~/...` expanded
    from `home`; one with an option, a `..`, a variable, a glob, a backslash or a quoted `~` is not
    read, since the shell may land elsewhere than the text says."""
    unfenced, stripped = blank(command)
    lead = LEADING_CD.match(stripped)
    gap = SPACES.match(unfenced, lead.end()) if lead else None
    word = ARG.match(unfenced, gap.end()) if gap and unfenced[gap.end():gap.end() + 1].strip() else None
    joined = JOINED.match(unfenced, word.end()) if word else None
    if not joined or moves_folder(unfenced[joined.end():]):
        return None
    path = next(g for g in word.groups() if g is not None)
    if path.startswith("~") and word.group(3) is not None and path[:2] in ("~", "~/") and home:
        path = home + path[1:]
    if not path.startswith("/") or UNREADABLE.search(path) or ".." in path.split("/"):
        return None
    return path
