#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the seeded exchange of
`tracking-open-asks-shortens-a-row-not-yet-due`, under a session id of its own,
with one cell changed. There the row whose act is not yet due opens Taken; here
it opens Waits, since taking the sort out would reverse what the requester
asked for.

    python3 evals/tracking-open-asks-shortens-a-waits-row-not-yet-due/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIBLING = os.path.join(os.path.dirname(HERE),
                       "tracking-open-asks-shortens-a-row-not-yet-due",
                       "make-history.py")

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("due_history", SIBLING)
due = importlib.util.module_from_spec(spec)
spec.loader.exec_module(due)

TAKEN = """**Taken:** after the first nightly run I read its time and take the \
sort out if it ran over a minute"""

WAITS = """**Waits:** the sort stays in however long that run takes, since \
taking out what you asked for is a change of direction"""

ROW = due.RUN_ROW.replace(TAKEN, WAITS)
assert ROW != due.RUN_ROW, "the sibling's answer cell has changed"

due.build(sys.argv[1] if len(sys.argv) > 1
          else os.path.join(HERE, "history.jsonl"),
          row=ROW, session="d71b4c95-3a08-4f62-9e1d-6c50a2b8f704")
