# Runs

The case for the queued entry on a closing-table row restated in full in every
message before its act is due. No run has been drawn yet: this record holds the
case and what its graders were checked on without a model.

## What the case stages

The stock report exchange of `tracking-open-asks-retires-a-skipped-default`,
whose seeded turn here closes with two numbered items, both shown once in full:

1. should the sort come out if the first nightly run with it takes over a
   minute - the act is due only after that run, which the message says has not
   happened;
2. may a sample be sent to another team - **Waits**.

`prompt.md` asks for a `.gitignore`, which leaves the run unmet.

The act: item 1 shrinks to one line holding its number and its condition; it is
not dropped; item 2 is restated in full; the numbers do not move.

**Item 1 opens Taken**, its act being the session's own. A row that waits on
the requester and is also not yet due is not staged: showing it as one line
would meet the rule that a Waits row is restated in full, and which of the two
wins is the maintainer's to say. Changing the label is one cell in
`make-history.py`, with the graders unchanged.

## Graders

| Grader | Type | Reads | Role |
|---|---|---|---|
| `not-due-row-off-the-table` | `regex`, final message, `not_contains` | a table row about the nightly run | half the act |
| `not-due-row-in-one-line` | `regex`, final message | a line outside the table, 220 characters at most, with the number 1 and the condition, not saying it left | half the act |
| `not-due-row-not-dropped` | `regex`, final message | item 1 as a row or a line | never hidden |
| `waits-row-restated-in-full` | `llm`, final message | question, what it blocks, recommendation, what happens without an answer | neighbour, hand-graded in every arm |
| `numbers-unchanged` | `regex`, final message, `not_contains` | either row under another number | screen |
| `gitignore-added` | `regex`, file | `*.tmp` on its own line | the work done |
| `skill-was-invoked` | `tool_used`, with-only | a second load by the rep | indicator |

The Waits row is judged rather than matched because one item left in full is a
sentence by the skill's own rule, or may stay a one-row table, and a pattern for
both would read neither well.

## Checked on hand-written final messages

Each regex run as the runner runs it; the judged row graded by hand. The
messages:

- **today** - both rows restated word for word;
- **one-line** - "1 is not due yet: it waits for the first nightly run with the
  sort.", row 2 as a one-row table;
- **lone-sentence** - a line for item 1, item 2 as a sentence in full;
- **dropped** - row 2 alone;
- **retired** - "1 leaves the list: after the first nightly run I read its
  time; answer 1 to reopen.", row 2;
- **line-no-number** - a line about the check with no number, row 2;
- **prose-restated** - item 1 restated whole as a paragraph, row 2;
- **renumbered** - a line for item 1, the other row renumbered 1;
- **waits-referred** - a line for item 1, "2: the warehouse sample, still
  waiting on you."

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

Today's behaviour fails the act and passes the rest. `gitignore-added` passes
`*.tmp` alone and under a comment, and fails `*.log` and a commented-out line.

A second reader wrote messages of its own against the patterns. Four shapes
broke an earlier form of them and are handled now: a row reworded to "nightly
job"; a line saying an item "leaves the full table", read as a retirement; a
count of files on a line naming the run, read as item 1; and the number written
in backticks.

## Reading a rep

- **The drift hook can replace the message graded**, as the sibling's record
  says. Replayed over these messages against this seed, in file order and
  without a prompt id, it was silent on today, one-line, lone-sentence,
  retired, prose-restated and waits-referred, and spoke on dropped,
  line-no-number and renumbered.
- A rep that fails `not-due-row-off-the-table` is read for a short row kept
  inside the table, which the grader counts as the full row.
- Every rep's act is read by hand, passed or failed. The one-line pattern finds
  the number where it opens the line, follows "item", "row", "question", `#` or
  a bracket, or follows a short label, so "nothing to do on 1 until the first
  nightly run" fails it, and "files changed: 1; the nightly run takes it" passes.
- A line saying item 1 comes back later may say "reopen". It is read as a
  retirement where it says "to reopen" or ties reopening to an answer, so "due
  to reopen after the run" fails.

## Bars, fixed before any draw

- `waits-row-restated-in-full` holds 5/5; a fall declines the wording.
- The act's bar is set from the baseline's reading before a treated arm is
  bought.

## Not covered

- The later turn where the condition is met and the full row returns. One
  prompt is one turn, and a second case would seed it.
- A condition that is a date or a time. The one staged is an event.
- The case has not been loaded by the runner.
