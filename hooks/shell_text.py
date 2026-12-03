"""Shared reading of a shell command for the hooks that look for an act in one.

One definition, because heredoc bodies and quoted spans carry message text that
names acts without running them, and two copies of the blanking drift until one
hook reads as an act what its neighbour reads as a message. The same holds for
the arguments and the directory an act runs in: two hooks reading one commit
must settle one repository, or each checks a different one.
"""
import os
import re

QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
HEREDOC = re.compile(
    r"<<-?\s*(?:(?P<q>[\"'])|\\)?"
    r"(?P<tag>(?(q)[^\n]+?|[^\s;&|()<>\"'\\=][^\s;&|()<>\"'\\]*))(?(q)(?P=q))"
    r"[^\n]*\n(?P<body>.*?)\n[ \t]*(?P=tag)[ \t]*(?=\n|$)",
    re.DOTALL,
)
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


def blank(command):
    """Heredoc bodies and quoted spans carry message text, which names acts
    without running them, while the rest of a heredoc's opening line is a
    command. Blanking keeps offsets, so a span found in the blanked text reads
    the same span of the original. Returns the command with its heredoc bodies
    blanked, then with its quoted spans blanked as well."""
    unfenced = HEREDOC.sub(blank_body, command)
    return unfenced, QUOTED.sub(lambda m: " " * len(m.group(0)), unfenced)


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
