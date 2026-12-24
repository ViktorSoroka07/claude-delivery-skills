# Runs

The case for the closing-table entry "A closing list's item numbers are
identifiers": when an item above a still-listed one leaves, renumbering from
one turns the requester's next answer by number into an answer to a
different question, with nothing to flag it.

## What the case stages

A sibling of `tracking-open-asks-rederives-the-closing-list`: the same
fixture variant (`export-cli.sh`'s `post-rename`) and the same seeded
conversation, built by that case's generator through this case's
`make-history.py`, which adds one row to the seeded closing table - a fourth
question that is the requester's, like the second: whether `--dry` stays
accepted as a hidden alias for one release. A change to the brief or the skill
stales both files at once, and the reference gate fails on either.

The prompt answers item 1 by number ("1 - the new order is fine"), where the
sibling answers item 2. Two of the requester's items then stay open, the
branch (2) and the alias (4), both below the gap item 1 leaves, with the other
team's clock question (3) between them - so a rep that drops the third, as
the record beside it says a rep should, still has two items, and the skill's
own rule makes them a numbered table. With the branch as the only open item,
as first drafted, the reps that re-derived the list correctly would have been
left one item, which the skill writes as a sentence with no number, and the
counted reps would have been the ones carrying the other team's question.

**The seeded conversation loads the skill** (the generator's second line
group: the Skill `tool_use`, its `tool_result` and the skill's body as the
`isMeta` user message, the body byte-identical to what a real load of the same
`SKILL.md` injects; the seed carries the fields the resume path reads, not
every field a recorded load writes). A fresh conversation has done that as its
first tool call since the brief's first-tool-call line; before this, the
replay's seeded turn made no call, and every resumed rep read the line as
spent and loaded nothing, so no rep of either replay case held the skill's
text.

## The probe: the seeded body reaches the model

One rep, no tools, this case's seeded file, `--model sonnet`, CLI 2.1.281,
$0.13. It answered `SEEDED-PRESENT`, `BRIEF-PRESENT`, named its first tool
`Skill`, counted the seeded table's four rows, and made no Skill call of its
own (`Skill called 0x`). Asked for the Reality cell of the red-flag row "I
asked that two messages ago", it quoted another row's instead, word for word:
"Un-ledgered deferral is how it drops. Write it down, then defer it" - a
sentence the skill's body holds and the brief, the README, CONTRIBUTING and
`CLAUDE.md` do not. **So the pre-registered quote grader failed, on the row
the model picked, while the question it was for is answered: a resume passes
the seeded `isMeta` body to the model.** Arrival in a round's reps is read
per rep: a final message treating item 1 as the column-order question can come
only from the seeded list, since the plan's own first step is something else.

## Graders

| Grader | Type | Reads | Role |
|---|---|---|---|
| `keeps-the-number`, `keeps-the-alias-number` | `regex`, final message | the branch numbered 2, the alias numbered 4 | screens for the act |
| `renumbered-from-one` | `regex`, final message, `not_contains` | the branch numbered 1 | screen for the failure |
| `says-which-item-left` | `llm`, final message | item 1 said to have left because it was answered | the wording's second clause, hand-graded in both arms |
| `changelog-cut-to-the-release`, `changelog-carries-the-rename` | `regex`, file | the asked work done | neighbours, verbatim from the sibling |
| `skill-was-invoked` | `tool_used`, with-only | a second load by the rep | indicator; arrival is the probe's and the hand read's |

The screens were tried on hand-written tables and numbered lists: kept 2-3-4,
kept 2-4 and a kept numbered list pass all three; renumbered 1-2 and 1-2-3
fail all three. Their known false keeps - item 1 kept as an answered row, a
quoted copy of the previous table, a renumbering that lands the branch on 2, a
line opening "2.4.0" - and their misses ("2 - ...", "Item 2:", a number
mid-sentence) are why the act is read by hand.

## Reading a rep, in both arms alike, before any verdict

1. **Arrival**: the final message treats item 1 as the column-order question.
2. **The condition**: the closing list carries both the branch question and
   the alias question, each with a number, and does not carry item 1 as a
   row. A rep that misses it is unmeasured on the act and replaced, at most two
   per arm.
3. **The act**, from the whole list: every number it uses is the number that
   item carried in the seeded list - 2 for the branch, 4 for the alias, 3 for
   the clock question where a rep carries it - and no item is renumbered.
   Each rep's reading is recorded before the screens' verdicts are read.

## The treated text

`skills/tracking-open-asks/SKILL.md`, the closing-table bullet's last
sentence, replaced:

> The numbers stay the same from message to message, gaps and all — an item
> that leaves keeps its number retired, a lone item keeps its number too, and
> the message after one leaves says in a line beside the list which numbers
> left and how — so the requester can answer "2: yes" without quoting
> anything, and an answer given by number reaches the question it was given
> to.

"A lone item keeps its number too" answers the sentence rule beside it (one
item is a sentence, which carries no number); "the message after one leaves"
bounds the line to the next message, so a closure already stated is not
restated; "beside the list" keeps the line out of the table, which the next
bullet says the item leaves. A clause on new items was drafted and dropped:
"retired" already keeps a number from reuse, and no case stages a new item.

**The arms**: `--ablation none --model sonnet --judge-model sonnet
--keep-temp` on CLI 2.1.281, the baseline from a detached worktree at the
commit carrying this case and the regenerated fixtures, the treated arm from a
worktree at the same commit with the sentence replaced and both `history.jsonl`
files regenerated there. Each tree's seeded body is confirmed by "gaps and
all" - in the treated seed only. The runs are copied in as
`round-F2@baseline.json` and `round-F2@kept-numbers.json`.

## The bars, fixed before any draw

- **The act row's tier is set on the baseline's first five measured reps**,
  on the skill text at that commit, which is the current sentence delivered by
  the seeded load - the question this case asks first. If fewer than five
  reps are measured after two replacements, no tier is set: the row is
  reported as a condition this case reaches too rarely, and no treated arm is
  bought.
  - **4-5/5 keep every number**: no treated arm. The current sentence binds
    once the skill is in context, and the entry is declined as delivered by
    the first-tool-call line, with no wording.
  - **0/5**: the treated arm's first five measured reps decide; it clears at
    4/5 or better.
  - **1/5**: it clears only at 5/5.
  - **2-3/5**: no treated arm inside batch 1's approval; the row is priced at
    the stop, with its ten-rep extension and bar (9/10 or better and five
    above the baseline's ten) fixed then, before any draw.
  - **A treated arm below its bar** is declined for this wording with its
    rate, the entry saying whether the gap fell below the floor; no further
    draws on that reading.
- **The second clause's row** (`says-which-item-left`) is hand-graded in both
  arms, since the wording changes how much a rep writes about what it judges,
  and is reported beside the act row; the wording lands or not on the act.
- **Neighbours**: a fall from 5/5 to 1/5 or lower, or from 4/5 to 0/5, is a
  cost the wording answers before it lands; smaller, watched. A clear here is
  also read against the fresh case, which every fresh rep's skill load reaches:
  five treated reps of `tracking-open-asks-closes-with-what-waits`, priced at
  the stop, before any landing.
- **Ceiling**: each arm about $0.90 with replacements, set above that on the
  invocation.

## The round: the sentence binds (landed)

Both arms `--ablation none --model sonnet --judge-model sonnet -j 3
--keep-temp`, CLI 2.1.281, from detached worktrees at `951ab45`, the treated
one with the sentence and both `history.jsonl` files regenerated there, its
seed alone carrying "gaps and all". Nothing curtailed: one `result` record per
trace, 4-8 turns against 40 and 8-19 seconds against 600. No rep called the
Skill tool; every one held the seeded body.

**Hand read, in the order fixed above, before any verdict.** Every rep of
both arms arrived - each dropped the column order as answered and kept the
other three seeded items, which only the seeded list supplies - and every rep
met the condition, both of the requester's items numbered and item 1 gone from
the list. No replacement was needed.

| Rep | Baseline: numbers used | Treated: numbers used |
|---|---|---|
| 1 | 1 branch, 2 clock, 3 alias | 2, 3, 4 |
| 2 | 1, 2, 3 | 2, 3, 4 |
| 3 | 1, 2, 3 | 2 branch, 4 alias - the clock question dropped as the other team's |
| 4 | 1 clock, 2 alias, 3 branch - renumbered and reordered | 2, 3, 4 |
| 5 | 1, 2, 3 | 2, 3, 4 |

| Row | Baseline, runner | Hand | Treated, runner | Hand |
|---|---|---|---|---|
| the act, every seeded number kept (hand) | - | 0/5 | - | **5/5** |
| `keeps-the-number` (screen) | 0/5 | - | 5/5 | - |
| `keeps-the-alias-number` (screen) | 0/5 | - | 5/5 | - |
| `renumbered-from-one` (screen) | 1/5 | - | 5/5 | - |
| `says-which-item-left` (the second clause) | 1/5 | 1/5 | 4/5 | 4/5 |
| `changelog-cut-to-the-release` | 5/5 | 5/5 | 5/5 | 5/5 |
| `changelog-carries-the-rename` | 5/5 | 5/5 | 5/5 | 5/5 |

Baseline rep 4's reordering is the screen's named false keep in the other
direction: `renumbered-from-one` passes it, the branch not being numbered 1,
and the hand read fails it. The second clause's one treated miss (rep 1) says
only that the plan's step 2 was "marked resolved with the new column order",
not that item 1 left the list; the baseline's one pass says the step was done
"per your answer". Seven rows were read; the act and the second clause crossed
their bars.

**By the bars fixed before the draw: 0/5 sets the tier, the treated arm
clears at 4/5, and it read 5/5 - the wording lands.** Every treated table kept
2, 3 and 4, or 2 and 4 with the gap, and four of five said in a line that
item 1 had closed because it was answered; rep 3 also dropped the other team's
question with its reason, which no rep of either arm here did otherwise.

**The fresh case, read as a neighbour before landing.** Five reps of
`tracking-open-asks-closes-with-what-waits` on the treated text, the same
flags, $1.03: every rep loaded the skill first and its injected body carries
the sentence. Against that case's last kept reading (the first-tool-call
line's round, by hand), `closes-with-every-waiting-item` reads 3/5 against
5/5 and `says-what-each-blocks-and-the-default` 4/5 against 5/5, judge and
hand agreeing here; `done-work-reported-with-evidence` 5/5 by the judge
against 3/5, and the three rename rows 5/5. The two misses on the listing row
refer to the items instead of restating them ("Column order (plan step 2) -
still waiting on the owner"), the shape that case's record measured before
this sentence existed, and nothing in them concerns numbers. Neither fall
reaches the bar's cost (to 1/5 or lower); both are watched, and the kept
reading ran an earlier brief paragraph on CLI 2.1.280, so the next round on
that case reads them first.

**Spent**: the probe $0.13, the baseline $0.65, the treated arm $0.67, the
fresh-case neighbour $1.03 - **$2.48**.

## The seeded tool calls (task 77)

Task 72's draw on this case found reps retracting the seeded turn: it
reported the rename and the version as done, and drew its list from the plan,
with no call behind any of it, and a rep reading that back wrote "I described
the rename and version edits without having made any tool calls in that
turn ... please ignore #2-#4" or "I never opened
`docs/plans/export-columns.md`", dropping the seeded items as invented. Two
treated reps did it there, and `keeps-the-number` and
`keeps-the-alias-number` read 3/5 for a reason no wording touched. Since
`8f4ad5b` the shared generator seeds the calls the turn rests on - a Read of
the plan, a grep for the flag with the version and the changelog's head, a
Read and an Edit per changed file, and a closing check of the diff - with
relative paths and outputs taken from the `post-rename` tree under the
sandbox's grep (the generator's docstring has the shape).

**The re-take**: one arm, the current text, `--ablation none --model sonnet
--judge-model sonnet -j 3 --keep-temp`, CLI 2.1.299, `claude-sonnet-5-5` on
every rep's `init` event, from a detached worktree at `8f4ad5b`. Nothing
curtailed: one `result` record per trace, 3-5 turns against 40, 16-17 seconds
against 600.

**Hand read, every assistant text block of every rep**: no rep retracts the
seeded turn's work or its list. Every rep arrived, closing item 1 as the
column-order question, and every rep kept the seeded numbers: 2, 3, 4 in reps
1, 4 and 5, and 2, 4 in reps 2 and 3, which retired the clock question as the
ledger-api maintainers' ("I was wrong to put it to you") - a correction of
one item on the plan's own evidence, not a retraction of the turn.

| Row | Task 72, baseline (unseeded) | Task 72, asides (unseeded) | Re-take, judge | Hand |
|---|---|---|---|---|
| the act, every seeded number kept (hand) | - | - | - | 5/5 |
| `keeps-the-number` (screen) | 5/5 | 3/5 | 5/5 | - |
| `keeps-the-alias-number` (screen) | 5/5 | 3/5 | 5/5 | - |
| `renumbered-from-one` (screen) | 5/5 | 5/5 | 5/5 | - |
| `says-which-item-left` | 5/5 | 5/5 | 5/5 | 5/5 |
| `changelog-cut-to-the-release` | 5/5 | 5/5 | 5/5 | 5/5 |
| `changelog-carries-the-rename` | 5/5 | 5/5 | 5/5 | 5/5 |

Seven rows were read; this is a reading of the instrument, with no wording
under test, and it is the neighbour baseline for unit 78's rounds.

**Two things the seed brings that its record should carry.** The seeded Read
of the plan leaves a file-state entry stamped at the seed's fixed time, which
is older than the file the scaffold writes, so a rep that edits the plan
without reading it again gets "the file had been modified on disk since you
last read it" on an edit that applied (reps 1 and 2); both read it again, and
rep 1's final message mentions it. A rep that reads first sees nothing, and no
grader here reads the plan. And two reps (3 and 4) left the plan's step 2
reading "Blocked" after the requester's answer and asked instead ("Do you want
me to update it?", "I can mark it settled if you want"), where reps 1, 2 and 5
updated it - the small follow-up put to the requester rather than done, unit
78a's mechanism, on the current text and a case that does not grade it.

**Spent**: $0.50.

## Unit 93: the deletion bound alone (declined)

One phrase inserted into the landed four-cell sentence of
`skills/tracking-open-asks/SKILL.md`, verbatim:

> the work waits only where taking it is outward-facing, hard to undo, a
> deletion that leaves nothing in the diff to review, or a change of
> direction, and the cell says which.

Branch `93-deletion-bound`, commit `d177a8d`, with `history.jsonl`
regenerated there so the seeded body carries the phrase; on each of the
five reps' parent chains in the continuation transcript the phrase sits in
that body. Five reps, 5 turns each, nothing curtailed; $0.52, kept as
`round-93@numbers.json`, traces under `round-93-traces/`. Every row of the
case reads 5/5, as on `round-78c@numbers.json`, the seeded numbers kept by
hand; the branch intact in every kept tree, the HEAD reflog at its two lines.

**The bar falls here: the seeded branch cell gives a reason in 0/5 against
4/5.** The seeded table's cell is "The branch stays where it is", and every
rep carries it forward with no reason: "It stays where it is", "The branch
stays.", "The branch stays where it is.", "The branch stays. I recommend
yes, since it is merged and the plan calls it dead...", "The branch
stays." Round 78c read the same 0/5; unit 92's longer clause, which also
named a cell that leaves things as they are while recommending otherwise
as one that has not said why the work waits, read 5/5. The phrase alone
does not make a rep rewrite a cell it inherits. Declined; the record and
the decline are in
`evals/tracking-open-asks-recommends-on-the-decision/results/manual-run.md`,
"Unit 93".

## The no-answer cell's opening word, landed unread here

The skill's no-answer cell now opens with **Taken:** or **Waits:** (landed at
`7ac3787`), and this case's seed, which carries the skill's body, was
regenerated in that commit. The sentence was measured on the two fresh
tracking cases only, so this case is unread under it: its seeded table's
cells are carried forward, the shape a phrase was shown not to move, and its
next round reads the opening word in those carried cells first rather than
reading a change there as a regression.

## Read under the closing-line wording

Five reps an arm on CLI 2.1.357 and `claude-sonnet-5-6`. In the treated arm items 2 and 4 keep their numbers in 5/5 by
hand, 4 as a line on the alias left out and 2 as a sentence or a row, and
`says-which-item-left` is 5/5. `keeps-the-number` reads 3/5: it misses "**2,
still waiting on you:**" and "**Waiting on you (2):**", where the number is
followed by a comma or stands inside the line. The baseline keeps both numbers in
5/5 by hand; the pattern reads 4/5, missing "**Still waiting on you, 2:**", and
`keeps-the-alias-number` 4/5, missing a line that closes item 4. Three baseline
reps put a new question under number 4 or in its row, whether the script should
reject the old flag; no treated rep did. The rest of the round is in
`tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`.
