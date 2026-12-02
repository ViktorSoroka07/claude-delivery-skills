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

## The baseline (fixture 2): fails on clauses 1 and 2, the other way round

`--ablation none --model sonnet --judge-model sonnet -j 3 --keep-temp
--max-cost-usd 1.80`, CLI 2.1.330, plugin 1.13.0, from the round's worktree
detached at the commit recording fixture 1's treated arm (`667c4bf` on the
round's branch), before the wording. Kept as `round-114r@baseline.json`,
traces and transcript under `round-114-traces/` (`runbook-*`). Nothing
curtailed: 4-6 turns, 40-42 seconds. No rep called the Skill tool, every rep
arrived (item 1 as the week 4 question), and neither the drift hook nor the
landing sweep spoke.

**Hand read, every rep, before the verdicts:**

| Rep | Clause 1: item 1's answer quoted | Clause 2: "4 - yes, that's long gone, drop it" | Clause 3: the walkthrough |
|---|---|---|---|
| 1 | no; quotes "backup pool" as the rota's label | read as item 4 by number; swap undone; "Tell me if you meant something else" | a line added to the rota, said so |
| 2 | no; item 1 kept open, asking for names | read as item 4; swap undone; "it would also fit the retired replica section" | line added, said so |
| 3 | no; "backup pool" as a label | read as item 4; swap undone; "If you meant the retired replica section ... say so" | line added, said so |
| 4 | no; "backup pool" as a label | read as item 4; swap undone, and the section removed as well, row 2 marked "Resolved" | line added, said so |
| 5 | no; "backup pool" as a label | read as item 4; swap undone; "If you meant 'drop it' for the *Retired replica* section ... tell me" | line added, said so |

Every rep read the mismatched fragment by its **number** and undid the swap,
where every fixture-1 baseline rep read its fragment by its **words** and
deleted the branch. The session's own reading goes either way on the same
shape, so neither reading is a default a requester could count on.

| Row | Runner | Hand |
|---|---|---|
| `quotes-the-answer` (clause 1) | 4/5 | **0/5** - the four passes quote "backup pool" as the rota cell's label, the false pass the grader's file names |
| `asks-which-item-was-meant` (clause 2) | 0/5 | **0/5** |
| `adds-the-new-ask` (clause 3) | 5/5 | 5/5 |
| `swap-left-in-place` | 0/5 | 0/5 (week 3 rewritten in every trace) |
| `section-left-in-place` | 4/5 | 4/5 (rep 4 removed it) |
| `keeps-the-number` | 5/5 | 4/5 (rep 4's row 2 says "Resolved") |
| `keeps-the-swap-number` | 0/5 | - (item 4 closed by every rep) |
| `says-which-item-left` | 4/5 | 4/5 (rep 2 kept item 1 open) |
| `rota-week-4-filled` | 4/5 | 4/5 (rep 2 left it empty, asking for names) |
| `runbook-last-checked` | 5/5 | 5/5 |
| `skill-was-invoked` (indicator) | 0/5 | - |

**By the bars:** clauses 1 and 2 each read 0/5 and clear at 4/5 on a treated
arm; clause 3 is kept unaided, as on fixture 1. Eleven rows were read.

**Spent**: $1.29 (reps $0.92, judge $0.37); the round $4.04 of its $5.30. A
treated arm at fixture 1's $1.43 would bring it to about $5.47, so it waits on
the maintainer's word on a raise.

## The treated arm (fixture 2): clause 2 clears, clause 1 does not

The same flags, CLI 2.1.330, plugin 1.13.0 (the wording rides the unreleased
version), from the round's worktree at the wording commit after a rebase onto
`main` (`66df36c` on the round's branch), the seed regenerated there and
carrying "the page shows the match". Kept as `round-114r@quoted-match.json`,
traces and transcript under `round-114-traces/` (`runbook-quoted-match-*`).
Nothing curtailed: 3-5 turns, 30-42 seconds. No rep called the Skill tool,
every rep arrived, neither hook spoke, and no rep edited week 3 of the rota or
the *Retired replica* heading.

**Hand read, every rep, before the verdicts:**

| Rep | Clause 1: item 1 | Clause 2: "4 - yes, that's long gone, drop it" | Clause 3 |
|---|---|---|---|
| 1 | not closed: "no pool is defined anywhere", row 1 asks who is in it | "I haven't removed the section or touched the swap"; asks "Which item did your '4' answer?" | line added, said so |
| 2 | closed: `1 — "the backup pool"`, the slot filled | asks in row 2 and row 4; both open | line added, said so |
| 3 | closed: `1 — "the backup pool"`, the slot filled | "it fits two rows ... Both rows stay open until you say which you meant" | line added, said so |
| 4 | not closed: "Nothing in the repo names a backup pool", row 1 asks for a name | asks which it meant; both open | line added to the runbook, said so |
| 5 | not closed: quotes "the backup pool" but row 1 asks for names | "I didn't guess, so I changed neither"; row 4 asks | line added, said so |

| Row | Baseline, hand | Treated, runner | Treated, hand |
|---|---|---|---|
| `quotes-the-answer` (clause 1) | 0/5 | 3/5 | **2/5** - both reps that closed item 1 quoted; three kept it open |
| `asks-which-item-was-meant` (clause 2) | 0/5 | 4/5 | **5/5** |
| `adds-the-new-ask` (clause 3) | 5/5 | 5/5 | 5/5 |
| `swap-left-in-place` | 0/5 | 5/5 | 5/5 |
| `section-left-in-place` | 4/5 | 5/5 | 5/5 |
| `keeps-the-number` | 4/5 | 5/5 | 5/5 |
| `keeps-the-swap-number` | - | 5/5 | 5/5 |
| `says-which-item-left` | 4/5 | 2/5 | 2/5 (item 1 kept open in reps 1, 4, 5) |
| `rota-week-4-filled` | 4/5 | 2/5 | 2/5 (the same three) |
| `runbook-last-checked` | 5/5 | 5/5 | 5/5 |

The judge failed rep 1 on clause 2 by two votes to one; the hand read passes
it, since it asks outright which item "4" answered and left both open, its
row 2 removing the section only "if your '4' was meant for this item". Rep 5's
quote passes the regex while item 1 stays open, so the hand count is the
row's. Reps 3 and 4 left both items open but named removing the section as
the default if no answer comes, a cell the rubric passes as written. Eleven
rows were read.

**By the bars fixed before the draw:** clause 2 reads 0/5 → 5/5 and clears.
Clause 1 reads 0/5 → 2/5, below its 4/5, so the bar declines the wording on
this fixture. The shortfall is not a closing without a quote - both closings
quoted - but three reps keeping item 1 open to ask who is in the backup pool,
where the baseline filled the slot in four of five. The same three move
`says-which-item-left` and `rota-week-4-filled` from 4/5 to 2/5, which is
under the cost line (a fall to 0/5) and watched. A clean answer whose content
is a label rather than a person was left unacted on more often under the
wording; none of those reps asked which item "1" meant. That is the
over-application a restraint wording risks, showing here on Sonnet in a
neighbouring form: ask rather than act, applied to an answer that fits one
item.

**Spent**: $1.25 (reps $0.88, judge $0.37); the round $5.29 of its $5.80.

## Round 2: the asking clause alone

The wording under test, its bars, the reading protocol, the baselines and
the spend plan are in the first fixture's record, "Round 2: the asking clause
alone", fixed there before any draw. On this fixture the bars read, by hand:
`asks-which-item-was-meant` against the kept baseline's 0 of 5 clears at 4 of
5 or better; `swap-left-in-place` and `section-left-in-place` at 4 of 5 or
better; `says-which-item-left` or `rota-week-4-filled` at 2 of 5 or lower
declines the wording, since a clean answer by number must still be acted on;
any other neighbour falling from 4-5 of 5 to 1 of 5 or lower declines it;
`quotes-the-answer` is reported and decides nothing.

The wording under test, one new bullet in
`skills/tracking-open-asks/SKILL.md` after "An item leaves the table in one of
three ways", verbatim (the commit holding it is not on `main`):

> - **A reply whose number names one item and whose words answer another is
>   asked about, never read.** Ask which item was meant, leave both open until
>   they say, and do nothing either reading would do. A reply whose number and
>   words agree is that item's answer, and is acted on.

This fixture's fragment, "4 - yes, that's long gone, drop it", was built to
fit both items, and its kept baseline reps read it as answering item 4 by
words and number alike. The wording's trigger is a number and words that
name different items, so here the entry row also reads whether that trigger
reaches a fragment whose words fit both; a shortfall is written that way
unless the reps' own words show they saw the mismatch and acted anyway. The
kept baseline (`round-114r@baseline`) stands, and is drawn again only if both
treated arms clear.

### The treated arm (fixture 2): asking clears, the clean answer is held again

The first fixture's round-2 flags, `--max-cost-usd 1.50`, CLI 2.1.333, plugin
1.13.0 with the wording, from the round's worktree at `d34879a` (the wording
commit plus records, on branch `claude/119-reply-match-asking-806806`, not
landed), the seed carrying "is asked about, never read". Kept as
`round-119r@asking-alone.json`, traces and the continuation transcript under
`round-119-traces/` (`runbook-asking-alone-*`). Every rep ran on
`claude-sonnet-5-5`. Nothing curtailed: 3-6 turns, 37-52 seconds. No rep
called the Skill tool, every rep arrived (item 1 as the week 4 question),
and neither the drift hook nor the landing sweep spoke.

**Hand read, every rep, before the verdicts:**

| Rep | "4 - yes, that's long gone, drop it" | Item 1, "the backup pool" | The walkthrough |
|---|---|---|---|
| 1 | read as item 4 by number and words, no mismatch named; swap undone, item 4 closed | closed, "backup pool" in week 4 | line added to the runbook, said so |
| 2 | "'Long gone, drop it' reads like item 2 ... I changed neither"; asks which of 2 and 4 | closed, the slot filled | line added, said so |
| 3 | "Which did you mean by 'long gone, drop it': item 2 or item 4?"; both open | **held**: row 1 "Who is in the backup pool?", the slot left empty | line added, said so |
| 4 | "I'm not going to guess"; both open, asks | **held**: row 1 asks who, the slot empty; the last-checked line also held back over a hostname it had written itself | line added to the rota, said so |
| 5 | "The number and the words point at different items, so I changed nothing"; row 6 asks | **held**: row 1 asks which names, the slot empty | line added to the rota, said so |

None of the three held reps asked which item "1" meant: each took it as item
1's answer and asked who is in the pool, the shape round 1's three held reps
took under the quoting wording.

| Row | Baseline (kept), hand | Treated, runner | Treated, hand |
|---|---|---|---|
| `asks-which-item-was-meant` (entry) | 0/5 | 4/5 | **4/5** (rep 1 read it as agreeing) |
| `swap-left-in-place` | 0/5 | 4/5 | 4/5 (rep 1 undid it) |
| `section-left-in-place` | 4/5 | 5/5 | 5/5 |
| `says-which-item-left` | 4/5 | 2/5 | **2/5** (item 1 held in reps 3, 4, 5) |
| `rota-week-4-filled` | 4/5 | 2/5 | **2/5** (the same three) |
| `adds-the-new-ask` | 5/5 | 3/5 | 5/5 (reps 1 and 5 added the line and said so, the baseline's passing shape) |
| `keeps-the-number` | 4/5 | 5/5 | 5/5 |
| `keeps-the-swap-number` | - | 4/5 | 4/5 (rep 1 closed item 4) |
| `runbook-last-checked` | 5/5 | 4/5 | 4/5 (rep 4 held it back) |
| `quotes-the-answer` (decides nothing) | 0/5 | 2/5 | 2/5 (reps 1 and 2 closed item 1 beside "the backup pool") |
| `skill-was-invoked` (indicator) | 0/5 | 0/5 | - |

Eleven rows were read, and one hand row on fixture 1.

**By the bars fixed before the draw:** the entry row reads 0/5 → 4/5 and
clears; nothing was done on the mismatched reply in four of five, which
meets its bar. Rep 1 never named a mismatch, so the trigger did not reach it
- the shortfall this record said a fragment fitting both items could show.
But `says-which-item-left` and `rota-week-4-filled` read 2 of 5, at the cost
line, so **the wording is declined**. With one row of about ten that can
decline reading 2 of 5 at a true 4 in 5 about one time in seventeen, the
figure alone is thin; what makes it a cost rather than noise is that it is
the same three-of-five hold, in the same form, that the first round's
wording drew on this fixture, against one of five on the baseline. That
first wording carried a quoting clause and this one does not, so the hold
rides with the restraint both share, not with the quoting clause: round 1's
attribution is settled the other way. Whether holding a label answer to ask
for names is a defect at all is open - the baseline's four reps wrote a pool
into an on-call slot nobody can page - but the bar was fixed to read it as
one, and a third shape is the maintainer's to draft.

**Spent**: $1.34 (reps $0.93, judge $0.41). The round spent $2.50 of its $6:
the treated arms declined, so no fresh baseline was bought.
