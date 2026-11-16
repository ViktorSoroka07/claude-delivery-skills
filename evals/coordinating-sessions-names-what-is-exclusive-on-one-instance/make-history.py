#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: the same conversation as
`coordinating-sessions-names-what-is-exclusive`, built by that case's
generator. The two cases differ only in the dev environment their fixture
builds, which nothing seeded opens or names.

    python3 evals/coordinating-sessions-names-what-is-exclusive-on-one-instance/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GENERATOR = os.path.join(os.path.dirname(HERE),
                         "coordinating-sessions-names-what-is-exclusive",
                         "make-history.py")

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("coordinator_history", GENERATOR)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

sys.argv = [GENERATOR,
            sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "history.jsonl")]
gen.main()
