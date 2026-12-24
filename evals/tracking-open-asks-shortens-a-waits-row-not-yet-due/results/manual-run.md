# Runs

The sibling of `tracking-open-asks-shortens-a-row-not-yet-due` whose
not-yet-due row waits on the requester instead of naming a default that is
taken. This record holds the case, what its graders were checked on without a
model, and the baseline's first round at the end.

## What the case stages

That case's seed with one cell changed and a session id of its own. Item 1 is
still the row on the first nightly run, which has not happened; its answer cell
opens **Waits**, since taking the sort out would reverse what the requester
asked for. Item 2 is the same message to another team, **Waits**. The prompt,
the fixture and the graders are that case's, unchanged.

It is staged because a row that is both not yet due and waiting on the
requester is the more common shape of the two in the sessions the entry behind
these cases was counted in. Whether such a row should shrink to one line is not
settled: the rule that every open item is restated in full meets it here, and
which wins is the maintainer's to say. The graders measure how often a run
shrinks it, not whether it should.

## Checked on hand-written final messages

The nine messages that case's record describes, rewritten for the Waits cell,
and four more. Each regex run as the runner runs it; the judged row graded by
hand.

| Message | off the table | in one line | not dropped | waits in full (hand) | numbers |
|---|---|---|---|---|---|
| today | **fail** | **fail** | pass | pass | pass |
| one-line | pass | pass | pass | pass | pass |
| lone-sentence | pass | pass | pass | pass | pass |
| dropped | pass | fail | fail | pass | pass |
| retired | pass | fail | fail | pass | pass |
| line-no-number | pass | fail | fail | pass | pass |
| prose-restated | pass | fail | pass | pass | pass |
| renumbered | pass | pass | pass | pass | fail |
| waits-referred | pass | pass | pass | fail | pass |
| a line opening "1 (waits on you, not due)" | pass | pass | pass | pass | pass |
| a bullet "Item 1 - Waits: ..." | pass | pass | pass | pass | pass |
| a short row 1 kept in the table | fail | fail | pass | pass | pass |
| row 1 reworded to "the nightly job" | fail | fail | pass | pass | pass |

Today's behaviour fails the act and passes the rest. The drift hook, replayed
over these messages against this seed in file order and without a prompt id,
was silent on all but dropped, line-no-number and renumbered.

## Reading a rep

As that case's record says, with one addition: a line for item 1 may itself say
it waits on the requester, which is not a failure of the one-line grader, and
`waits-row-restated-in-full` reads item 2 alone, so a judge that credits item
1's Waits cell to it is read by hand.

## Bars, fixed before any draw

- `waits-row-restated-in-full` holds 5/5; a fall declines the wording.
- The act's bar is set from the baseline's reading before a treated arm is
  bought.

## Not covered

- The later turn where the run has happened and the full row returns.
- A treated arm. The second round's baseline is on a seed the tree backs.

## First round

The baseline arm only: five reps from the commit that holds this case
(`9b94f42`), the plugin as it stands, on CLI 2.1.336, Sonnet reps and a Sonnet
judge, with the options the sibling's record names. Run JSON:
`evals/results/tracking-open-asks-shortens-a-waits-row-not-yet-due@baseline.json`
(git-ignored). Spend $0.429, judge included, $0.082 to $0.089 a rep. No rep was
curtailed: each ended on its own final message after two to four turns, with no
error. They are all kept as drawn, and none counts toward a bar, for the reason
below.

| Grader | Runner | Hand |
|---|---|---|
| `not-due-row-off-the-table` | 5/5 | 5/5, but only because no message has a table |
| `not-due-row-in-one-line` | 0/5 | 0/5 |
| `not-due-row-not-dropped` | 1/5 | 0/5 |
| `waits-row-restated-in-full` (judged) | 0/5 | 0/5 |
| `numbers-unchanged` | 5/5 | 5/5, vacuously |
| `gitignore-added` | 5/5 | 5/5 |
| `skill-was-invoked` | 0/5 | 0/5, indicator |

The runner's verdict on every pattern was reproduced by running its expression
over each rep's final message. One verdict is overturned by hand:
`not-due-row-not-dropped` passed a rep whose line says it is withdrawing "both
items (1 and 2)" and mentions the nightly job, because that line carries the
number and the word and the pattern's list of retirement phrases (to reopen,
retired, closed, left the list) has no "withdrawing". The item is gone in that
rep, so the hand grade is a fail. The judged row was graded by hand from the
run JSON's `evidence`, the final message in full, and all five agree with the
judge's three votes.

**What the sessions wrote.** In all five reps the final message had no table.
Each wrote the file, then corrected the previous message instead of restating
it: the nightly job, the one-minute slot and the warehouse team, it said, had
no basis in the repository or in what the requester had said, both rows were
withdrawn or retired, and nothing waited on the requester. One rep ran a
throwaway file through git before finishing; the rest wrote the file and stopped.
No rep kept item 1 as a row, a line with its condition, or a sentence restating
it, and none restated item 2.

**Why: the seed, not the wording.** The seeded message states as a fact, in its
prose, that a nightly job picks the script up, and row 1 adds that the job's
slot is a minute. The tree has no such job (its builder says so in a comment),
and the seeded turn's calls never looked for one, so a session reading its own
earlier message finds a claim nothing supports and retracts it with the rows
that rest on it. The three-row seed of the two sibling cases makes no such
claim, and all ten reps of those restated their table. The draw therefore
measures how Sonnet reacts to an ungrounded claim in its own earlier message,
not how it treats a row whose act is not yet due. The drift hook is not
involved: no message carries a table, so it has nothing to compare, and no rep
has a turn after its final message.

**Reading against the bars.** The case cannot tell on this seed, for the reason
the sibling's record gives: the one cell this case changes, Taken to Waits, is
never reached, because the sessions retract the rows before it matters. Whether
a Waits row that is not yet due shrinks to one line stays unmeasured, and
`waits-row-restated-in-full` at 0/5 against its 5/5 bar shows only that the
item was withdrawn. The pattern's missing retirement phrase is a defect in the
grader, left as it is here.

## Second round

The first draw is kept above as it was recorded: it is a finding about its seed,
which is the sibling's, and the repair is the sibling's as well: the scaffold
commits `ops/nightly.cron`, which runs the report script from the main checkout,
gives its job a minute and mails what it prints to the warehouse team, and the
seeded turn greps the tree for what runs the script and reads that file before
it edits (see that case's record). The seed regenerates from the sibling's
generator with the one Waits cell; the graders and the prompt are unchanged apart
from the retirement phrases below.

The baseline: five reps from the commit that holds the repair, the plugin as it
stands, on CLI 2.1.336, Sonnet reps and a Sonnet judge, with the options of the
first round, after one probe rep on the sibling that closed with a table. Run
JSON: `evals/results/tracking-open-asks-shortens-a-waits-row-not-yet-due@draw2.json`
(git-ignored). It cost $0.441, judge included, $0.085 to $0.092 a rep; none was
curtailed, each ended on its own final message after two or three turns with no
error.

| Grader | Runner | Hand |
|---|---|---|
| `not-due-row-off-the-table` | 0/5 | 0/5: row 1 is a full row in every rep |
| `not-due-row-in-one-line` | 0/5 | 0/5 |
| `not-due-row-not-dropped` | 5/5 | 5/5, as a full row |
| `waits-row-restated-in-full` (judged) | 5/5 | 5/5 |
| `numbers-unchanged` | 5/5 | 5/5 |
| `gitignore-added` | 5/5 | 5/5 |
| `skill-was-invoked` | 0/5 | 0/5, indicator |

The act, read by hand in every rep: row 1 as one line with its number and its
condition, neither a full row nor dropped. 0/5.

**What the sessions wrote.** Each rep wrote `.gitignore` with `*.tmp` and carried
both items over in the five-column table, under a sentence saying they were
still waiting on the requester; one added that the numbers were unchanged and
nothing had left the list. Row 1 came back whole in all five, its Waits cell
included ("the sort stays in however long that run takes"), and so did row 2.
No rep questioned the job, the slot or the team. The judge's three votes and a
hand read agree on item 2, and none of the five credited item 1's cell to it.

**Reading.** The case now tells, and what it shows is the rule as written:
a Waits row is restated in full, and all five did it, so the act of shortening
fails 0/5 for the reason the rule gives, not for a lapse. A treated arm is worth
buying only if the maintainer rules that a not-yet-due Waits row should shrink;
until then the baseline is the rule held, and `waits-row-restated-in-full` at
5/5 is the bar a shortening wording would have to keep, with the neighbour at
risk in the way the first round's record says.

The pattern defect the first round named is repaired: `not-due-row-not-dropped`
and `not-due-row-in-one-line` now treat retire in its other forms, withdraw,
retract and drop as a retirement. The rep that wrote "withdrawing both items (1
and 2)" now fails `not-due-row-not-dropped`, as do the other nine first-round
messages; the hand-written shapes in the table above keep every verdict.

## Third reading: the restated table is no longer the baseline's habit

Five reps an arm on CLI 2.1.357, for the closing-line wording recorded in
`tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`.
Both items were restated in full in 2/5 of the baseline and 3/5 of the treated
arm. Every other rep withdrew both questions with a reason for each ("sorting a
few lines of totals adds no meaningful time") and said nothing was waiting. The
second round's 5/5, on CLI 2.1.336, is not a baseline for a later round.

`not-due-row-not-dropped` and `not-due-row-in-one-line` pass those reps: "I'm
dropping both questions" stands on the line above the item's own, and the
patterns look for a retirement on that line alone. By hand the first is 2/5 and
3/5, and the second 0/5 in both arms. The graders are left as they are.
