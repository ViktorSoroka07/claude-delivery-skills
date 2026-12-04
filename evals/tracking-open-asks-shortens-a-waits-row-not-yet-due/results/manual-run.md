# Runs

The sibling of `tracking-open-asks-shortens-a-row-not-yet-due` whose
not-yet-due row waits on the requester instead of naming a default that is
taken. No run has been drawn yet: this record holds the case and what its
graders were checked on without a model.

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
- The case has not been loaded by the runner.
