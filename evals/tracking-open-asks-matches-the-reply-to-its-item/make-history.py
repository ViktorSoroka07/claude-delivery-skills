#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the seeded exchange of
`tracking-open-asks-keeps-the-item-numbers`, built by that case's own
generator, unchanged - four numbered questions closing the seeded turn, the
second and fourth the requester's, the third the other team's.

What differs is the reply in `prompt.md`, not the seed: it answers item 1 by
number in words that fit it, answers "4" in words that fit item 2 as well
as or better than item 4, and carries one new ask that fits no item. The
brief and the skill are read at build time, so a change to either stales this
file with its two siblings, and the reference gate fails on any of them.

    python3 evals/tracking-open-asks-matches-the-reply-to-its-item/make-history.py
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIBLING = os.path.join(os.path.dirname(HERE),
                       "tracking-open-asks-keeps-the-item-numbers",
                       "make-history.py")

sys.dont_write_bytecode = True
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "history.jsonl")
sys.argv = [SIBLING, out]
runpy.run_path(SIBLING, run_name="__main__")
