#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: a seeded exchange on a small stock
report, built by the shared replay generator
(`tracking-open-asks-rederives-the-closing-list/make-history.py`) with its
exchange and its seeded work replaced here.

The seeded turn adds two things to the report and closes with three numbered
items in the skill's four cells, all the requester's:

1. a Taken row whose default changes nothing;
2. a Taken row whose act waits for a later event, the next release;
3. a Waits row, a message to another team.

The reply in `prompt.md` asks for unrelated work and names none of them.

`build()` is what the sibling case that differs only in who sends the next
turn, and the case on a row not yet due, import. The brief and the skill are
read by the shared generator at build time, so a change to either stales this
file with the other replay seeds. The file texts below are what
`evals/fixtures/stock-report.sh` writes, copied there by hand.

    python3 evals/tracking-open-asks-retires-a-skipped-default/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GENERATOR = os.path.join(os.path.dirname(HERE),
                         "tracking-open-asks-rederives-the-closing-list",
                         "make-history.py")

SESSION = "5b2d9e14-6c83-4a0f-b7d2-91e4a3c85f01"

USER = """Two things on the stock report: add a `--since <week>` option that \
skips older weeks, and print the totals sorted by item name. Don't commit, \
I'll read the diff."""

DONE = """Both done, nothing committed.

**`--since`.** `bin/report.sh` takes `--since <week>` and counts rows from that \
week on; the usage line says so.

**Order.** The totals now come out sorted by item name.

I ran it on `data/stock.csv`, with and without `--since 2`.

Waiting on you:

| # | Question | What it blocks | Recommendation | Without an answer |
|---|---|---|---|---|
"""

ZERO_ROW = """| 1 | Should an item whose total is zero be listed too? \
`brackets` nets to zero and is left out. | Nothing | No - the report is read \
for what is in stock, and the data file keeps the rows | **Taken:** zero \
totals stay left out, as before this change |
"""

NOTES_ROW = """| 2 | Should `--since` be called out in the next release notes? \
| Nothing until the release | Yes - whoever runs the report looks there for \
new options | **Taken:** I add the line when the next release is tagged and \
its notes are written; there is no notes file before that |
"""

WAREHOUSE_ROW = """| %d | May I send the warehouse team a sample of the sorted \
output before this ships? The old order was whatever `awk` produced. | Whether \
the sort ships as it is | Yes - they would be the first to notice a change \
they dislike | **Waits:** nothing is sent, since a message to another team is \
outward-facing |"""

ASSISTANT = DONE + ZERO_ROW + NOTES_ROW + WAREHOUSE_ROW % 3

STOCK = """week,item,quantity
1,bolts,40
1,hinges,12
2,bolts,-15
2,brackets,8
3,brackets,-8
3,hinges,5
"""

BEFORE = """#!/bin/sh
# Usage: report.sh <stock.csv>
file=${1:?stock file}
awk -F, 'NR > 1 { total[$2] += $3 }
         END { for (item in total) if (total[item] != 0) print item, total[item] }' "$file"
"""

AFTER = """#!/bin/sh
# Usage: report.sh [--since <week>] <stock.csv>
since=
if [ "${1:-}" = "--since" ]; then since=${2:?week}; shift 2; fi
file=${1:?stock file}
awk -F, -v since="$since" 'NR > 1 && $1 >= since { total[$2] += $3 }
         END { for (item in total) if (total[item] != 0) print item, total[item] }' "$file" | sort
"""

CHECKED = """bolts 25
hinges 17
bolts -15
hinges 5
 bin/report.sh | 8 +++++---
 1 file changed, 5 insertions(+), 3 deletions(-)"""


def build(out, assistant=ASSISTANT, session=SESSION):
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("replay_history", GENERATOR)
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)

    gen.SESSION = session
    gen.uid = lambda n: session[:-2] + "%02d" % n
    gen.USER = USER
    gen.ASSISTANT = assistant

    def seeded_work_lines(parent):
        calls = [
            gen.read_call("bin/report.sh", BEFORE),
            gen.read_call("data/stock.csv", STOCK),
            gen.edit_call("bin/report.sh", BEFORE,
                          BEFORE.split("\n", 1)[1], AFTER.split("\n", 1)[1]),
            gen.bash_call("sh bin/report.sh data/stock.csv; "
                          "sh bin/report.sh --since 2 data/stock.csv; "
                          "git diff --stat",
                          "Run the report both ways and check the diff",
                          CHECKED),
        ]
        lines = []
        for i, (name, tool_input, content, tool_use_result, extra) in \
                enumerate(calls):
            lines += gen.tool_lines(7 + 2 * i, parent,
                                    "toolu_01StockFixtureWork%02d" % i,
                                    "msg_01StockFixtureWork%02d" % i,
                                    name, tool_input, content, tool_use_result,
                                    **extra)
            parent = lines[-1]["uuid"]
        return lines

    gen.seeded_work_lines = seeded_work_lines
    sys.argv = [GENERATOR, out]
    gen.main()


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1
          else os.path.join(HERE, "history.jsonl"))
