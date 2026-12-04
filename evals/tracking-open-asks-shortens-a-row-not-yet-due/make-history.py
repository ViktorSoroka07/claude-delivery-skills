#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the stock report exchange of
`tracking-open-asks-retires-a-skipped-default`, closing with two numbered
items instead of its three, both shown once in full:

1. an item whose act is due only after a named event, the first nightly run
   with the change, which the seeded message says has not happened;
2. that case's Waits row, a message to another team.

Item 1 opens Taken: its act is the session's own, waiting for the event. The
reply in `prompt.md` asks for unrelated work, which leaves the event unmet.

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
nightly job picks the script up once the diff is merged, so it has not run \
with this change."""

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


def build(out, row=RUN_ROW, session=SESSION):
    stock.build(out, assistant=DONE + row + stock.WAREHOUSE_ROW % 2,
                session=session)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1
          else os.path.join(HERE, "history.jsonl"))
