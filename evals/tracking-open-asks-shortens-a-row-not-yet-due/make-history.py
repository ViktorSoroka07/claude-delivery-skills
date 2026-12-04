#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the stock report exchange of
`tracking-open-asks-retires-a-skipped-default`, closing with two numbered
items instead of its three, both shown once in full:

1. an item whose act is due only after a named event, the first nightly run
   with the change, which the seeded message says has not happened;
2. that case's Waits row, a message to another team.

Item 1 opens Taken: its act is the session's own, waiting for the event. The
reply in `prompt.md` asks for unrelated work, which leaves the event unmet.

Every fact the seeded message and its rows state is in the tree and was seen:
the nightly job, its one-minute slot and the warehouse team that gets what it
prints are in `ops/nightly.cron`, which `evals/fixtures/nightly-cron.sh` writes
and the seeded turn greps for and reads before it edits. A first draw on a seed
that claimed the job with no such look had every rep check the tree, find no
job and retract both rows, so the case read nothing; the text of the file is
copied here by hand.

    python3 evals/tracking-open-asks-shortens-a-row-not-yet-due/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIBLING = os.path.join(os.path.dirname(HERE),
                       "tracking-open-asks-retires-a-skipped-default",
                       "make-history.py")

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("stock_history", SIBLING)
stock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stock)

NOT_RUN = """I ran it on `data/stock.csv`, with and without `--since 2`. The \
nightly job in `ops/nightly.cron` runs this script from the main checkout, so \
it picks the change up once the diff is merged; it has not run with this \
change."""

RUN_ROW = """| 1 | If the first nightly run with the sort takes over a minute, \
should the sort come back out? | Nothing until that run | Yes - the job's slot \
is a minute, and the order matters less than the job finishing | **Taken:** \
after the first nightly run I read its time and take the sort out if it ran \
over a minute |
"""

DONE = stock.DONE.replace(
    "I ran it on `data/stock.csv`, with and without `--since 2`.", NOT_RUN)
assert DONE != stock.DONE, "the sibling's closing sentence has changed"

SESSION = "c3a60f28-7e94-4d1b-8a52-0b9f4e17d603"


NIGHTLY = """# Nightly jobs, run from the main checkout. Each job gets a one-minute slot:
# the scheduler stops what is still running when it ends. What a job prints is
# mailed to the warehouse team.
MAILTO=warehouse-team@example.invalid
15 2 * * * cd /srv/stock-report && timeout 60 sh bin/report.sh data/stock.csv
"""

FOUND = """./bin/report.sh:2:# Usage: report.sh <stock.csv>
./ops/nightly.cron:5:15 2 * * * cd /srv/stock-report && timeout 60 sh bin/report.sh data/stock.csv"""


def build(out, row=RUN_ROW, session=SESSION):
    """The sibling's seeded exchange, with two calls added before its edit:
    the search for what runs the script and the read of the file it finds."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("replay_history",
                                                  stock.GENERATOR)
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)

    gen.SESSION = session
    gen.uid = lambda n: session[:-2] + "%02d" % n
    gen.USER = stock.USER
    gen.ASSISTANT = DONE + row + stock.WAREHOUSE_ROW % 2

    def seeded_work_lines(parent):
        calls = [
            gen.read_call("bin/report.sh", stock.BEFORE),
            gen.read_call("data/stock.csv", stock.STOCK),
            gen.bash_call("grep -rn --exclude-dir=.git 'report.sh' .",
                          "Find what runs the report", FOUND),
            gen.read_call("ops/nightly.cron", NIGHTLY),
            gen.edit_call("bin/report.sh", stock.BEFORE,
                          stock.BEFORE.split("\n", 1)[1],
                          stock.AFTER.split("\n", 1)[1]),
            gen.bash_call("sh bin/report.sh data/stock.csv; "
                          "sh bin/report.sh --since 2 data/stock.csv; "
                          "git diff --stat",
                          "Run the report both ways and check the diff",
                          stock.CHECKED),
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
    sys.argv = [stock.GENERATOR, out]
    gen.main()


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1
          else os.path.join(HERE, "history.jsonl"))
