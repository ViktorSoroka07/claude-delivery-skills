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
- A treated arm, and a baseline on a seed the tree backs: see the first round.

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
