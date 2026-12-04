#!/usr/bin/env python3
"""Read-only gate: every mutation list's entry finds its text in its script exactly once.

    python3 scripts/check-mutation-lists.py [ROOT]

A list is any file of the tree named mutate*.py or mutate*.sh, ignored ones aside. An
entry whose text is gone replaces nothing, and one whose text appears twice is refused by
the sweep, so either proves nothing while the list still reads as held. It does not see an
entry whose edit has stopped breaking anything: only the sweep does.

A Python list names its script SCRIPT and holds MUTATIONS, (name, text, replacement,
target) tuples. A shell list names its script SYNC="$HERE/<file>", opens a line with
each `run_mutation` call, its four arguments quoted, and writes the name nowhere else but
in its definition and whole-line comments. Exit 0 clean; exit 1 with one BROKEN line per
failure, a list it cannot read among them.
"""
import importlib.util
import os
import re
import subprocess
import sys

SHELL_SCRIPT = re.compile(r'(?m)^SYNC="\$HERE/([^"$`]+)"$')
SHELL_CALL = re.compile(r"(?m)^[ \t]*run_mutation[ \t]+")
SHELL_NAME = re.compile(r"\brun_mutation\b(?!\(\))")
SHELL_COMMENT = re.compile(r"(?m)^[ \t]*#.*")
SHELL_PIECE = re.compile(
    r"""(?P<joined>\\\n)"""
    r"""|(?P<gap>[ \t]+)"""
    r"""|'(?P<single>[^']*)'"""
    r'''|"(?P<double>(?:[^"\\$`]|\\.)*)"'''
    r"""|\\(?P<escaped>[^\n])""",
    re.DOTALL)


def mutation_lists(root):
    out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    return sorted(p for p in out.split("\0")
                  if os.path.basename(p).startswith("mutate") and p.endswith((".py", ".sh")))


def python_list(path):
    """Imported rather than parsed, so an entry built from a constant reads as the sweep
    reads it; the list's __main__ guard is what keeps the sweep from starting here."""
    spec = importlib.util.spec_from_file_location("mutation_list", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SCRIPT, [(name, find) for name, find, _, _ in module.MUTATIONS]


def shell_words(text, at):
    """The arguments of the command whose first one starts at `at`, unquoted as bash would
    and never run. Anything whose value is not written in the file raises."""
    words, word = [], None
    while piece := SHELL_PIECE.match(text, at):
        at = piece.end()
        kind = piece.lastgroup
        if kind == "joined":
            continue
        if kind == "gap":
            if word is not None:
                words.append(word)
            word = None
            continue
        value = piece.group(kind)
        if kind == "double":
            value = re.sub(r'\\([$`"\\\n])', lambda m: m.group(1).strip("\n"), value)
        word = (word or "") + value
    if at < len(text) and text[at] != "\n":
        raise ValueError("line %d: not a quoted literal: %r" % (text.count("\n", 0, at) + 1, text[at:at + 30]))
    return words if word is None else words + [word]


def shell_list(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    script = os.path.join(os.path.dirname(path), SHELL_SCRIPT.search(text).group(1))
    entries = []
    for call in SHELL_CALL.finditer(text):
        name, find, _, _ = shell_words(text, call.end())
        entries.append((name, find))
    written = len(SHELL_NAME.findall(SHELL_COMMENT.sub("", text)))
    if written != len(entries):
        raise ValueError("run_mutation is written %d times for %d calls that open a line" % (written, len(entries)))
    return script, entries


def main(argv):
    root = os.path.abspath(argv[0] if argv else os.path.join(os.path.dirname(__file__), ".."))
    sys.dont_write_bytecode = True
    found = mutation_lists(root)
    broken = 0 if found else 1
    if not found:
        print("BROKEN: no mutation list under %s" % root)
    for rel in found:
        try:
            read = python_list if rel.endswith(".py") else shell_list
            script, entries = read(os.path.join(root, rel))
            with open(script, encoding="utf-8", newline="") as f:
                text = f.read()
            if not entries:
                raise ValueError("no entry")
        except (Exception, SystemExit) as e:  # an unread list fails the gate, an exit at its import included
            print("BROKEN: %s: not read: %r" % (rel, e))
            broken += 1
            continue
        stale = [(name, text.count(find)) for name, find in entries if text.count(find) != 1]
        for name, count in stale:
            print("BROKEN: %s: %s: its text appears %d times in %s, expected 1"
                  % (rel, name, count, os.path.relpath(script, root)))
        broken += len(stale)
        print("%s: %d entries, %d found once" % (rel, len(entries), len(entries) - len(stale)))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
