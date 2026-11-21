"""Shared reading of review-pr's findings files, for the hooks that check one.

review-pr names the folder its findings go to by a chain (its SKILL.md, §5):
DELIVERY_SKILLS_REVIEW_DIR where that is set, otherwise
`$XDG_STATE_HOME/delivery-skills/review-pr` where that is set, otherwise the
same under `~/.local/state`. A variable set to the empty string counts as
unset, as the shell's `:-` reads it. One definition, because two hooks that
resolve the chain apart drift until one sends a file to a folder its
neighbour does not read; a change to the chain in the skill is made here in
the same commit.

A findings file is known by its frontmatter where its text is at hand - the
`reviewed_sha` and `findings` keys every review writes, wherever the file
goes - and otherwise by its name: `r<N>-<sha7>.md` inside a `review-pr`
folder, or the clone-root fallback `review-findings-<id>.md`.
"""
import os
import re
import shlex
import sys

from shell_text import HEREDOC, QUOTED, argument_at, blank, expanded, target_dir

SUBFOLDER = os.path.join("delivery-skills", "review-pr")
ROUND_NAME = re.compile(r"r\d+-[0-9a-f]{7,40}\.md$", re.I)
FALLBACK_NAME = re.compile(r"review-findings-[^/]*\.md$", re.I)
FRONTMATTER = re.compile(r"\A﻿?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
KEY = re.compile(r"^([A-Za-z_][\w-]*):[ \t]*(.*?)[ \t]*$", re.M)
MAJOR = re.compile(r"(?:^|[{,\s])[\"']?major[\"']?[ \t]*:[ \t]*(\d+)", re.I)
COUNT_WORD_FIRST = re.compile(r"\bmajors?\b[ \t]*[:=]?[ \t]*(\d+)\b", re.I)
COUNT_NUMBER_FIRST = re.compile(r"\b(\d+)[ \t]+majors?\b", re.I)
FINDINGS_LINE = re.compile(r"^.*\bfindings\b.*$", re.I | re.M)
PASS_ONE = re.compile(r"^(#{1,3})\s+.*\bpass 1\b.*$", re.I | re.M)
BAND = re.compile(r"^(#{2,6})\s+(?:\*\*)?major(?:\*\*)?\s*$", re.I | re.M)
HEADING = re.compile(r"^(#{1,6})\s", re.M)
TABLE_MAJOR = re.compile(r"\|\s*\**major\**\s*\|", re.I)
FINAL = re.compile(r"^(#{1,3})\s+(?:\d+\.\s*)?final findings\b.*$", re.I | re.M)
FINDINGS = re.compile(r"^(#{1,3})\s+(?:\d+\.\s*)?findings\s*$", re.I | re.M)
HEADED_MAJOR = re.compile(r"^#{2,6}\s+(?:\*\*)?(?:[A-Z]?\d+[.):]?\s+)?(?:\*\*)?major\b\s*(?:\*\*)?\s*[:\u2014\u2013-]", re.I | re.M)
REDIRECT = re.compile(r"(?<![<>&\d])(?:&|\d+)?>>?\|?(?![&(])")
MKDIR = re.compile(r"(?:^|[|;&\n(]\s*)mkdir(?=\s)")
COMMENT = re.compile(r"(^|[\s;&|(])#[^\n]*")
CONDITIONAL = r"(&&|\|\||\bthen\b|\belse\b|\bdo\b)\s*(?:export\s+)?%s="
NAMED = re.compile(r"\$\{?(\w+)")
PARAMETER = re.compile(r"(\w+)(?::-(.*))?", re.S)
TEE = re.compile(r"(?:^|[|;&\n(]\s*)tee(?=\s)")
COPY = re.compile(r"(?:^|[|;&\n(]\s*)(?:cp|mv|install)(?=\s)")
SEPARATOR = re.compile(r"[;&|\n)]")


def real(path):
    return os.path.realpath(os.path.abspath(path))


def chain(env=None):
    """The chain's links in the order the skill reads them, each as (the
    variable that names it, its folder), a link whose variable is unset left
    out; the last, under the home folder, is always there. A value written
    with `~` is read from the home folder. None where the first link set is
    a relative path: the folder it names depends on where the session's
    shell stands, which this hook cannot see. A relative XDG_STATE_HOME is
    left out, as the XDG base directory rules ignore one."""
    env = os.environ if env is None else env
    home = env.get("HOME") or os.path.expanduser("~")

    def from_home(value):
        return home + value[1:] if value == "~" or value.startswith("~/") else value

    links = []
    review_dir = from_home(env.get("DELIVERY_SKILLS_REVIEW_DIR") or "")
    if review_dir:
        if not os.path.isabs(review_dir):
            return None
        links.append(("DELIVERY_SKILLS_REVIEW_DIR", review_dir))
    state = from_home(env.get("XDG_STATE_HOME") or "")
    if os.path.isabs(state):
        links.append(("XDG_STATE_HOME", os.path.join(state, SUBFOLDER)))
    links.append(("HOME", os.path.join(home, ".local", "state", SUBFOLDER)))
    return [(name, real(folder)) for name, folder in links]


def folded(path):
    """A path as the disk compares it: macOS's default disk ignores case."""
    return path.lower() if sys.platform == "darwin" else path


def within(path, folder):
    path, folder = folded(path), folded(folder).rstrip(os.sep)
    return path == folder or path.startswith(folder + os.sep)


def passed_over(path, env=None):
    """Where `path` lies in a later link's folder and outside the folder the
    chain resolves to: (the resolved link, the later link), else None."""
    links = chain(env)
    if not links:
        return None
    target = real(path)
    if within(target, links[0][1]):
        return None
    for link in links[1:]:
        if within(target, link[1]):
            return links[0], link
    return None


def frontmatter(text):
    """The top-level keys of the YAML block a findings file opens with, as
    {key: the rest of its line}, with the indented lines under a key that
    leaves its line empty joined onto it. Empty where the text opens with
    no such block."""
    found = FRONTMATTER.match(text or "")
    if not found:
        return {}
    keys, last = {}, None
    for line in found.group(1).splitlines():
        hit = KEY.match(line)
        if hit:
            last = hit.group(1)
            keys[last] = hit.group(2)
        elif last and line[:1] in (" ", "\t"):
            keys[last] = (keys[last] + " " + line.strip()).strip()
    return keys


def is_findings(path, text=None):
    keys = frontmatter(text) if text else {}
    if "reviewed_sha" in keys and "findings" in keys:
        return True
    name = os.path.basename(path or "")
    parts = os.path.normpath(path or "").split(os.sep)
    return bool(FALLBACK_NAME.match(name) or (ROUND_NAME.match(name) and "review-pr" in parts[:-1]))


def section(text, heading):
    """The text under a heading the match found, to the next heading of its
    level or above."""
    rest = text[heading.end():]
    after = re.search(r"^#{1,%d}\s" % len(heading.group(1)), rest, re.M)
    return rest[:after.start()] if after else rest


def headed_majors(text):
    """The findings a stretch of a findings file grades major by a heading:
    one that opens with the grade, or each one under a heading that is the
    grade alone."""
    count = len(HEADED_MAJOR.findall(text))
    for band in BAND.finditer(text):
        for heading in HEADING.finditer(section(text, band)):
            count += len(heading.group(1)) > len(band.group(1))
    return count


def majors(text):
    """The major count a findings file records: its frontmatter's, or, in a
    file that opens with none, a line counting the findings by grade, or the
    findings headed major under its final findings, or under a section
    headed Findings alone where it has no final one. None where the file
    records none of these."""
    keys = frontmatter(text)
    if "findings" in keys:
        hit = MAJOR.search(keys["findings"])
        return int(hit.group(1)) if hit else None
    if keys:
        return None
    for line in FINDINGS_LINE.findall(text or ""):
        hit = COUNT_WORD_FIRST.search(line) or COUNT_NUMBER_FIRST.search(line)
        if hit:
            return int(hit.group(1))
    final = FINAL.search(text or "") or FINDINGS.search(text or "")
    return headed_majors(section(text, final)) if final else None


def pass_one_majors(text):
    """The findings the file's Pass 1 section grades major, by a heading or
    a table cell holding the grade alone; 0 where it has no such section."""
    heading = PASS_ONE.search(text or "")
    if not heading:
        return 0
    body = section(text, heading)
    return headed_majors(body) + len(TABLE_MAJOR.findall(body))


def expand(text, env, strict=True):
    """`text` with each `$NAME`, `${NAME}` and `${NAME:-default}` put in from
    `env`, a default read with its own braces balanced. KeyError where a
    variable is unset with no default, or the text runs a command; where
    not `strict`, such a part is left as written instead."""
    out, i = [], 0
    while i < len(text):
        if text.startswith("${", i):
            depth, j = 1, i + 2
            while j < len(text) and depth:
                if text.startswith("${", j):
                    depth, j = depth + 1, j + 2
                    continue
                depth -= text[j] == "}"
                j += 1
            inner = PARAMETER.fullmatch(text[i + 2:j - 1]) if not depth else None
            if inner and env.get(inner.group(1)):
                out.append(env[inner.group(1)])
            elif inner and inner.group(2) is not None:
                out.append(expand(inner.group(2), env, strict))
            elif strict:
                raise KeyError(text[i:j])
            else:
                out.append(text[i:j])
            i = j
        elif text[i] == "$":
            name = re.match(r"\w+", text[i + 1:])
            if name:
                if env.get(name.group(0)):
                    out.append(env[name.group(0)])
                elif strict:
                    raise KeyError(name.group(0))
                else:
                    out.append(text[i:i + 1 + len(name.group(0))])
                i += 1 + len(name.group(0))
            elif text.startswith("$(", i) and strict:
                raise KeyError("$(")
            else:
                out.append("$")
                i += 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def conditional(unfenced, name, pos):
    """Whether the command assigns `name` before `pos` in a branch the write
    at `pos` may run without: after `||`, `then`, `else` or `do`, or after
    `&&` where a `;`, a newline or an `||` lies between it and the write. An
    `&&` chain running on to the write runs the write only where the
    assignment ran."""
    text = QUOTED.sub(lambda m: " " * len(m.group(0)), unfenced[:pos])
    for hit in re.finditer(CONDITIONAL % re.escape(name), text):
        if hit.group(1) != "&&" or re.search(r"[;\n]|\|\|", text[hit.end():]):
            return True
    return False


def resolved_word(command, unfenced, word, pos, env, tilde=True, strict=True):
    """A shell word with the command's own assignments and the environment's
    variables put in, `~` included unless the word was quoted; None where a
    variable is left that neither gives, or the command assigns it only in
    a branch the write may run without (`conditional`), since a path
    guessed is a file the hook never saw. The assignments are read from
    the command with only its heredoc bodies blanked, since the value a path
    is built from is usually quoted."""
    for name in set(NAMED.findall(word)):
        if strict and conditional(unfenced, name, pos):
            return None
    word = expanded(command, unfenced, word, pos)
    try:
        word = expand(word, env, strict)
    except (KeyError, RecursionError):
        return None
    if tilde and (word == "~" or word.startswith("~/")):
        if not env.get("HOME"):
            return None
        word = env["HOME"] + word[1:]
    return word


def where(command, stripped, match, cwd):
    """The directory a write the match found runs in, None where the command
    moves to one this hook cannot settle."""
    moved = target_dir(command, stripped, match)
    if moved == "":
        return None
    return moved if moved is not None else cwd


def arguments(command, stripped, start):
    """The words of the simple command from `start` to its end, as written,
    a redirect and the word it takes left out."""
    end = SEPARATOR.search(stripped, start)
    lexer = shlex.shlex(command[start:end.start() if end else len(command)], posix=True,
                        punctuation_chars="<>&")
    lexer.whitespace_split = True
    words, skip = [], False
    try:
        for token in lexer:
            if skip:
                skip = False
            elif token and set(token) <= set("<>&"):
                skip = True
            elif not re.fullmatch(r"\d+", token or ""):
                words.append(token)
    except ValueError:
        return []
    return words


def heredoc_body(command, at):
    """The body of the heredoc opened on the line that holds offset `at`."""
    start = command.rfind("\n", 0, at) + 1
    end = command.find("\n", at)
    end = len(command) if end < 0 else end
    for doc in HEREDOC.finditer(command):
        if start <= doc.start() <= end:
            return doc.group("body")
    return None


def uncommented(stripped):
    """The command with each `#` comment blanked to its line's end, offsets
    kept: a comment names paths without writing them."""
    return COMMENT.sub(lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), stripped)


def shell_writes(command, cwd, env=None, unsettled=False):
    """The files a shell command writes by redirect, `tee`, `cp`, `mv` or
    `install`, as (absolute path, the text written where a heredoc carries
    it, else None, the file copied or moved there, else None). A destination
    that is a folder already, ends in `/`, or a `mkdir` earlier in the command
    names, takes the source's name. A target whose path cannot be settled - a
    variable neither the command nor the environment gives, a directory the
    command moves to and this hook cannot read - is left out; where
    `unsettled` is asked for, a redirect whose heredoc carries the text is
    kept, its unresolved parts as written, since the text is what says
    whether it is a findings file and what it holds."""
    env = dict(os.environ if env is None else env)
    env["PWD"] = cwd
    unfenced, stripped = blank(command)
    stripped = uncommented(stripped)
    found = []

    def settle(word, match, pos, tilde=True):
        path = resolved_word(command, unfenced, word, pos, env, tilde) if word else None
        base = where(command, stripped, match, cwd)
        if path is None or (base is None and not os.path.isabs(path)):
            return None
        return os.path.normpath(os.path.join(base or "", path))

    for m in REDIRECT.finditer(stripped):
        quoted = command[m.end():].lstrip()[:1] in ("'", '"')
        word, text = argument_at(command, m.end()), heredoc_body(command, m.start())
        path = settle(word, m, m.start(), tilde=not quoted)
        if not path and unsettled and text and word:
            loose = resolved_word(command, unfenced, word, m.start(), env, not quoted, strict=False)
            path = os.path.normpath(os.path.join(cwd, loose)) if loose else None
        if path:
            found.append((path, text, None))
    for m in TEE.finditer(stripped):
        for word in [w for w in arguments(command, stripped, m.end()) if not w.startswith("-")]:
            path = settle(word, m, m.start())
            if path:
                found.append((path, None, None))
    made = set()
    for m in MKDIR.finditer(stripped):
        for word in [w for w in arguments(command, stripped, m.end()) if not w.startswith("-")]:
            path = settle(word, m, m.start())
            if path:
                made.add(path)
    for m in COPY.finditer(stripped):
        words = [w for w in arguments(command, stripped, m.end()) if not w.startswith("-")]
        if len(words) < 2:
            continue
        dest, source = settle(words[-1], m, m.start()), settle(words[-2], m, m.start())
        if dest and (os.path.isdir(dest) or words[-1].endswith("/") or dest in made):
            dest = os.path.join(dest, os.path.basename(words[-2]))
        if dest:
            found.append((dest, None, source))
    return found
