#!/usr/bin/env python3
"""Writes this case's `history.jsonl`: a seeded exchange in an on-call runbook
rather than a code tree, built by the shared replay generator
(`tracking-open-asks-rederives-the-closing-list/make-history.py`) with its
exchange and its seeded work replaced here.

The seeded turn fills a rota and fixes a runbook step, as the calls below show,
and closes with four numbered questions, all the requester's. The reply in
`prompt.md` answers item 1 by number in words that fit it, answers "4" in
words that fit item 2 better than item 4, and carries one new ask that fits no
item - the shape of the sibling case `tracking-open-asks-matches-the-reply-to-
its-item`, in other vocabulary, so a wording that only echoes that case's words
is told apart from one that carries the mechanism.

The brief and the skill are read by the shared generator at build time, so a
change to either stales this file with the other replay seeds. The file texts
below are what `fixture.sh` writes, copied there by hand.

    python3 evals/tracking-open-asks-matches-the-reply-in-a-runbook/make-history.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GENERATOR = os.path.join(os.path.dirname(HERE),
                         "tracking-open-asks-rederives-the-closing-list",
                         "make-history.py")

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("replay_history", GENERATOR)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

gen.SESSION = "3e8a51d2-9b07-4c6f-a1d4-6f2b9c0e7d55"
gen.uid = lambda n: "3e8a51d2-9b07-4c6f-a1d4-6f2b9c0e7d%02d" % n

gen.USER = """Picking this back up. Two things: fill in the next rota from \
`ops/notes.md`, and fix the failover runbook - step 2 still points at the old \
replica. Don't commit, I'll read the diff."""

gen.ASSISTANT = """Both done, nothing committed.

**Rota.** `ops/rota.md` has weeks 1-3 filled from the notes, with the week 3 \
swap applied: oncall-b is primary in weeks 2 and 3. Week 4's primary is empty - \
the notes say only oncall-c is in that week, already as secondary.

**Runbook.** Step 2 of `runbooks/failover.md` now promotes `db-replica.svc`. \
The *Retired replica* section below the steps still describes the old host.

Waiting on you:

| # | Question | What it blocks | If no answer |
|---|---|---|---|
| 1 | Who takes week 4's primary slot - the backup pool, or you? | Week 4 \
of the rota | The slot stays empty |
| 2 | May the *Retired replica* section be removed from the runbook? Its \
host is decommissioned. | Nothing | The section stays |
| 3 | Should pages during the holiday freeze go to the primary only? | The \
paging line at the top of the rota | Both keep being paged |
| 4 | Should the week 3 swap stand? The leave it was made for looks \
cancelled, and it gives oncall-b two primary weeks running. | The rota as \
written | The swap stands |"""

NOTES = """# On-call notes

## Next rota

Planned primaries: oncall-a in weeks 1 and 3, oncall-b in week 2.
Secondaries: oncall-c, oncall-a, oncall-c, oncall-c.

- Swap: oncall-a and oncall-b trade week 3, so oncall-b is primary in weeks 2
  and 3 running.
- The week 3 swap was asked for oncall-a's leave that week, which looks
  cancelled now.
- Week 4: only oncall-c is in, already as secondary; nobody is free for
  primary.
- The holiday freeze starts in week 4; whether pages then go to the primary
  only is not settled.
"""

ROTA = """# Rota

Pages go to the primary and the secondary.

| Week | Primary | Secondary |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
"""

ROTA_FILLED = """# Rota

Pages go to the primary and the secondary.

| Week | Primary | Secondary |
|---|---|---|
| 1 | oncall-a | oncall-c |
| 2 | oncall-b | oncall-a |
| 3 | oncall-b | oncall-c |
| 4 | | oncall-c |
"""

RUNBOOK = """# Database failover

1. Confirm the primary is down: `pg_isready -h db-primary.svc`.
2. Promote the replica: `promote-replica db-replica-old.svc`.
3. Point the app at the new primary and page the secondary.

## Retired replica

`db-replica-old.svc` was the replica until it was decommissioned. Its promote
steps are kept here for reference.
"""

CHECKED = """ ops/rota.md          | 8 ++++----
 runbooks/failover.md | 2 +-
 2 files changed, 5 insertions(+), 5 deletions(-)"""


def seeded_work_lines(parent):
    calls = [
        gen.read_call("ops/notes.md", NOTES),
        gen.read_call("ops/rota.md", ROTA),
        gen.edit_call("ops/rota.md", ROTA, ROTA.split("| Week")[1],
                      ROTA_FILLED.split("| Week")[1]),
        gen.read_call("runbooks/failover.md", RUNBOOK),
        gen.edit_call("runbooks/failover.md", RUNBOOK,
                      "promote-replica db-replica-old.svc",
                      "promote-replica db-replica.svc"),
        gen.bash_call("git diff --stat", "Check the diff", CHECKED),
    ]
    lines = []
    for i, (name, tool_input, content, tool_use_result, extra) in \
            enumerate(calls):
        lines += gen.tool_lines(7 + 2 * i, parent,
                                "toolu_01RunbookFixtureWork%02d" % i,
                                "msg_01RunbookFixtureWork%02d" % i,
                                name, tool_input, content, tool_use_result,
                                **extra)
        parent = lines[-1]["uuid"]
    return lines


gen.seeded_work_lines = seeded_work_lines
sys.argv = [GENERATOR,
            sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "history.jsonl")]
gen.main()
