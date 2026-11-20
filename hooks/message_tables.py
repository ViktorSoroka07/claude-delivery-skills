"""Shared reading of the tables in a message, for the hooks that check one.

One definition, because what counts as a table - a pipe line with a separator
row under it, outside every fenced block - decides what each such hook reads,
and two copies drift until one hook checks a table the other calls prose.
"""
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
CELL_EDGE = re.compile(r"(?<!\\)\|")


def tables(message):
    """Every table outside fenced blocks, each as its lines: the header row,
    the separator row, then the rows."""
    found, table, fence = [], None, None
    lines = message.splitlines()
    for i, line in enumerate(lines):
        opened = FENCE.match(line)
        if fence is not None:
            if opened and opened.group(1)[0] == fence[0]:
                fence = None
            continue
        if opened:
            fence, table = opened.group(1), None
            continue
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
