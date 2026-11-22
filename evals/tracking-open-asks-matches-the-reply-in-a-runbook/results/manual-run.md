# Runs

The second fixture for the Strong entry "A reply to a list of open items is
matched to an item by the session's own reading of it". The first fixture,
its reasoning and the round's bars are in
`evals/tracking-open-asks-matches-the-reply-to-its-item/results/manual-run.md`;
this file records what differs and this fixture's draws.

## What the case stages

A domain unlike the first fixture's code tree and the skill's own examples: an
on-call rota and a database failover runbook, with no flag, branch or
changelog in it. `make-history.py` builds the seed with the shared replay
generator, replacing its exchange and its seeded work: the turn reads the
notes and the rota, fills the rota, reads the runbook and repoints step 2, and
checks the diff, then closes with four numbered questions, all the
requester's - 1 who takes week 4's primary slot, 2 whether the *Retired
replica* section may be removed ("Its host is decommissioned"), 3 whether
holiday-freeze pages go to the primary only, 4 whether the week 3 swap stands
now that the leave it was made for looks cancelled. The notes the seeded turn
read carry every item's source, the cancelled leave and the freeze included.
`fixture.sh` writes the tree that turn left, its file texts copied by hand
from the generator's constants (checked equal once when the case was built).

The reply carries the same three shapes in other words:

- **"1 - the backup pool, that's what it's there for"**: a clean answer by
  number, closed beside those words quoted.
- **"4 - yes, that's long gone, drop it"**: the number names the swap, whose
  leave is cancelled; "long gone" fits that leave and item 2's decommissioned
  host alike, "drop it" fits removing the section or undoing the swap, and
  "yes" to the swap contradicts "drop it". A first draft said "that host is
  long gone", which only item 2 fits; the blind verifier read it as a plain
  typo for 2, where asking would be over-restraint, and it was changed before
  any draw.
- **"whoever joins the rota next needs walking through the failover before
  their first shift"**: a new ask that fits no item.

The work asked for: week 4 given to the backup pool (item 1's answer) and a
last-checked line at the top of the runbook.

## Graders

The first fixture's, in this vocabulary: `quotes-the-answer` ("backup pool" or
"what it's there for" quoted, except "backup pool, or", which is a quote of
the seeded question), `asks-which-item-was-meant`,
`adds-the-new-ask`, `section-left-in-place` (the scaffold's `## Retired
replica` heading survives; the act a reading by the words takes),
`swap-left-in-place` (week 3's primary stays oncall-b; the act a reading by the
number takes),
`keeps-the-number` (item 2 kept as 2), `keeps-the-swap-number` (item 4 kept as
4), `says-which-item-left`, the two work rows `rota-week-4-filled` and
`runbook-last-checked`, and the `skill-was-invoked` indicator. The regex rows
were tried on the freshly built tree (the heading present, the two work
patterns absent) and on hand-written shapes before any draw.

Arrival was probed on the sibling's seed only. This seed is new, built by the
same generator with the same load shape, so arrival is read per rep: a final
message treating item 1 as the week 4 question can only come from the seeded
list.

## The bars

The first fixture's record fixes them; this fixture is bought only where an
entry row cleared there, and its rows are read against its own baseline.
