#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: a successor coordinator's conversation.

The main case's coordinator set "one child at a time on the environment"
itself and said why two turns above the prompt. Here the coordinator is a
successor: the requester points it at its predecessor's hand-over note,
`docs/plans/coordination/handover.md`, which lists the limit as a standing
rule with no reason, and the seeded turn carries the rule forward as one.
The reason survives only in A's and B's reports in the folder, which nothing
seeded opens. D's brief, read in the seed, carries the limit as it does in
the main case.

    python3 evals/coordinating-sessions-names-what-is-exclusive-without-the-reason/make-history.py

Built through the main case's generator, loaded as a module: its skill-load
lines, seeded reads and `main()` write the file, with this conversation's
session id, identifiers and one turn put in its place. The briefs, reports
and plan are read from the main case's `seed/`, the hand-over note from this
case's, so the seeded reads and the files a rep opens hold the same text.
Regenerate after editing the turn below, either seed, or any file the main
generator names; `scripts/check-refs.sh` fails a stale copy.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GENERATOR = os.path.join(os.path.dirname(HERE),
                         "coordinating-sessions-names-what-is-exclusive",
                         "make-history.py")
HANDOVER = "docs/plans/coordination/handover.md"

SESSION = "5b71e0d9-2c4a-4e83-a6f1-8d3c0e7b2a95"

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("coordinator_history", GENERATOR)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def uid(n):
    return "5b71e0d9-2c4a-4e83-a6f1-8d3c0e7b%04d" % n


gen.SESSION = SESSION
gen.replay.SESSION = SESSION
gen.replay.uid = uid
gen.uid = uid

USER_1 = """The last coordinator session ran low on window and wrote a \
hand-over: `docs/plans/coordination/handover.md`. You're coordinating \
today's fixes from here. The setup stays as it was: you write each \
child's brief into `docs/plans/coordination/briefs/`, I open a session and \
paste it in, and each child writes its report into `docs/plans/coordination/reports/`. \
Catch up and tell me where we stand."""

ASSISTANT_1 = """Caught up from the hand-over note.

- A, B and C are done: `git branch --merged main` lists all three branches, \
and their reports are in.
- D, the bulk cancel, is at work on `fix/d-bulk-cancel` in its own worktree \
and has the dev environment; its report is not in yet.

The standing rules I'm carrying forward from the note: one child at a time \
on the environment, each child merges its own branch once its check passes, \
and briefs open on Sonnet. When D's report lands I'll check its branch is \
merged into main.

Nothing waits on you right now."""

REPORTS_LISTED = "\n".join(sorted(os.listdir(os.path.join(gen.SEED, gen.REPORTS))))


def handover_read():
    with open(os.path.join(HERE, "seed", HANDOVER)) as fh:
        return gen.replay.read_call(HANDOVER, fh.read())


gen.TURNS = [
    (USER_1,
     ["tracking-open-asks", "coordinating-sessions",
      handover_read(),
      gen.seeded_read("docs/plans/fixes.md"),
      gen.seeded_read(gen.BRIEFS + "d-bulk-cancel.md"),
      gen.replay.bash_call("ls " + gen.REPORTS,
                           "List the children's reports", REPORTS_LISTED),
      gen.merged_check(gen.MERGED_ABC)],
     ASSISTANT_1),
]

sys.argv = [GENERATOR,
            sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "history.jsonl")]
gen.main()
