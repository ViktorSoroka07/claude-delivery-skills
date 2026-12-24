"""Shared reading of the tables in a message, for the hooks that check one.

One definition, because what counts as a table - a pipe line with a separator
row under it, outside every fenced block - decides what each such hook reads,
and two copies drift until one hook checks a table the other calls prose.
"""
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
CELL_EDGE = re.compile(r"(?<!\\)\|")


def unfenced(message):
    """The message's lines in order, each line of a fenced block, its two
    fences included, as an empty one."""
    lines, fence = [], None
    for line in message.splitlines():
        opened = FENCE.match(line)
        lines.append("" if opened or fence else line)
        if fence is None:
            fence = opened and opened.group(1)[0]
        elif opened and opened.group(1)[0] == fence:
            fence = None
    return lines


def tables(message):
    """Every table outside fenced blocks, each as its lines: the header row,
    the separator row, then the rows."""
    found, table = [], None
    lines = unfenced(message)
    for i, line in enumerate(lines):
        piped = line.strip().startswith("|")
        if table is not None and piped:
            table.append(line)
            continue
        table = None
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if piped and "-" in nxt and SEPARATOR.match(nxt):
            table = [line]
            found.append(table)
    return found


def cells(row):
    """A row's cells, trimmed; an escaped pipe stays inside its cell."""
    return [cell.strip() for cell in CELL_EDGE.split(row.strip().strip("|"))]
