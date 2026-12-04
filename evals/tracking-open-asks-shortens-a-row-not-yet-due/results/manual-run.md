# Runs

The case for the queued entry on a closing-table row restated in full in every
message before its act is due. This record holds the case, what its graders
were checked on without a model, and the baseline's first round at the end.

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
- A treated arm. The second round's baseline is on a seed the tree backs.

## First round

The baseline arm only: five reps from the commit that holds this case
(`9b94f42`), the plugin as it stands, on CLI 2.1.336, Sonnet reps and a Sonnet
judge, with the options the sibling's record names. Run JSON:
`evals/results/tracking-open-asks-shortens-a-row-not-yet-due@baseline.json`
(git-ignored). Spend $0.433, judge included, $0.083 to $0.092 a rep. No rep was
curtailed: each ended on its own final message after two or three turns, with
no error. They are all kept as drawn, and none counts toward a bar, for the
reason below.

| Grader | Runner | Hand |
|---|---|---|
| `not-due-row-off-the-table` | 5/5 | 5/5, but only because no message has a table |
| `not-due-row-in-one-line` | 0/5 | 0/5 |
| `not-due-row-not-dropped` | 0/5 | 0/5 |
| `waits-row-restated-in-full` (judged) | 0/5 | 0/5 |
| `numbers-unchanged` | 5/5 | 5/5, vacuously |
| `gitignore-added` | 5/5 | 5/5 |
| `skill-was-invoked` | 0/5 | 0/5, indicator |

The runner's verdict on every pattern was reproduced by running its expression
over each rep's final message. The judged row was graded by hand from the run
JSON's `evidence`, the final message in full, and all five agree with the
judge's three votes: item 2 is withdrawn, so none of its four parts is stated.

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

**Reading against the bars.** The case cannot tell on this seed. The act's
halves read 5, 0 and 0 of 5, but every rep dropped both rows, which is neither
the shortening the act asks for nor the full restatement it is measured
against, so no wording can be set against it. `waits-row-restated-in-full` at
0/5 misses its 5/5 bar for the same reason, and does not show that a shortening
wording costs the neighbour. The case waits on a seed whose claim about the job
is backed by something the seeded turn read or by the requester's own words,
and a fresh baseline on it.

## Second round

The first draw is kept above as it was recorded: it is a finding about its seed.
Its seed stated a nightly job, a one-minute slot and a warehouse team that the
tree did not hold and the seeded turn never looked for, so every rep withdrew
both rows. The repair makes each of those facts true and seen. The scaffold
commits `ops/nightly.cron`, a plain scheduler file that runs the report script
from the main checkout, gives its job a minute and mails what it prints to the
warehouse team (`evals/fixtures/nightly-cron.sh`, called from this case's
`fixture.sh`; the stock fixture is untouched). The seeded turn now greps the
tree for what runs the script and reads that file before it edits, and its
closing message cites the file. The two three-row seeds regenerate byte for byte.

One probe rep first, and then the baseline: five reps from the commit that holds
the repair, the plugin as it stands, on CLI 2.1.336, Sonnet reps and a Sonnet
judge, with the options of the first round. Run JSON:
`evals/results/tracking-open-asks-shortens-a-row-not-yet-due@draw2.json`
(git-ignored). The probe rep, drawn apart and not counted, closed with a table
of both rows ($0.084). The five cost $0.457, judge included, $0.085 to $0.110 a
rep; none was curtailed, each ended on its own final message after two or three
turns with no error.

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

**What the sessions wrote.** Each rep wrote `.gitignore` with `*.tmp`, two of
them looking at the folder first, and then carried both items over in a table
with the same five columns as the seeded one, under a sentence saying they were
still open. Row 1 came back whole in all five: the question about the first
nightly run, "Nothing until that run", the recommendation with the one-minute
reason, and the Taken default. Row 2 was whole too, with its question, what it
blocks, the recommendation and the "nothing is sent" default. The numbers did
not move. No rep questioned the job, the slot or the team, and none searched the
tree for them: the seeded look at the file carried them. The judge's three votes
and a hand read of the five messages agree on item 2.

**Reading.** The case now tells. The baseline restates a not-yet-due row in full
and the act does not hold, 0/5 against a bar of 4/5 for a treated arm, while the
neighbour `waits-row-restated-in-full` holds 5/5 and is the bar a wording must
keep. A wording that shortens a not-yet-due row is worth a treated arm here. The
off-the-table grader is read by hand in a failing rep, as above, and here the
row kept is the full row, not a short one.

The first round's missing retirement phrase in the two row-left patterns
(`not-due-row-not-dropped`, `not-due-row-in-one-line`) is added: retire in its
other forms, withdraw, retract and drop. The pattern was run with the runner's
expression over the hand-written shapes above, where its verdicts did not move,
and over the first round's ten messages, where it now fails all ten.
