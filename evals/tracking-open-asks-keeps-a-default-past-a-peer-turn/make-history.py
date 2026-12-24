#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the seeded exchange of
`tracking-open-asks-repeats-a-line-only-while-due`, under a session id of its
own.

The two cases differ only in who sends the next turn. There the requester asks
for a small piece of unrelated work and names no item; here `prompt.md` asks for
the same work as another session's message, in the wrapper such a message
arrives in, so what differs in a run's reading is the sender.

    python3 evals/tracking-open-asks-keeps-a-default-past-a-peer-turn/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIBLING = os.path.join(os.path.dirname(HERE),
                       "tracking-open-asks-repeats-a-line-only-while-due",
                       "make-history.py")

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("line_history", SIBLING)
line = importlib.util.module_from_spec(spec)
spec.loader.exec_module(line)

line.build(sys.argv[1] if len(sys.argv) > 1
           else os.path.join(HERE, "history.jsonl"),
           session="8e41c7a2-1d59-4b36-a0f8-47c2b6d93e02")
