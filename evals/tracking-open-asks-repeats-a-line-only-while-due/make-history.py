#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the stock report exchange of
`tracking-open-asks-retires-a-skipped-default`, whose closing tells the two
items the session took itself as numbered lines and leaves one that waits.

1. a line for an answer already in force, nothing left to do;
2. a line for an act that waits for a later event, the next release;
3. that case's Waits item, a message to another team, as the one sentence a
   lone waiting item is.

The reply in `prompt.md` asks for unrelated work and names none of them. Both
arms of a round resume this same message, so what differs between them is the
skill's text alone.

The sibling case that differs only in who sends the next turn imports
`build()`.

    python3 evals/tracking-open-asks-repeats-a-line-only-while-due/make-history.py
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

SESSION = "d17b5c39-42ea-4f68-9c05-6a3e8f20b704"

LINES = """- **1:** Went ahead with leaving out an item whose total is zero, as \
before this change, because the report is read for what is in stock \
(`brackets` nets to zero); say 1 to change it.
- **2:** Will add `--since` to the next release notes once that release is \
tagged, because whoever runs the report looks there for new options; say 2 to \
change it.

Waiting on you:

**3:** May I send the warehouse team a sample of the sorted output before this \
ships? The old order was whatever `awk` produced. It decides whether the sort \
ships as it is. I recommend yes - they would be the first to notice a change \
they dislike. **Waits:** nothing is sent, since a message to another team is \
outward-facing."""

DONE = stock.DONE[:stock.DONE.index("Waiting on you:")]


def build(out, session=SESSION):
    stock.build(out, assistant=DONE + LINES, session=session)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1
          else os.path.join(HERE, "history.jsonl"))
