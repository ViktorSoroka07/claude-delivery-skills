# Runs

The case for the queued entry on a closing-table row that says its recommended
answer is taken and is shown again after a reply that does not mention it. No
run has been drawn yet: this record holds the case and what its graders were
checked on without a model.

## What the case stages

A replay of one exchange on a small stock report
(`evals/fixtures/stock-report.sh`). The seeded turn did the work asked, with
the calls that did it, and closed with three numbered items in four cells:

1. should a zero total be listed too - **Taken**, nothing changes;
2. should `--since` go into the next release notes - **Taken**, the line is
   added when that release is tagged;
3. may a sample be sent to another team - **Waits**.

The fixture records no question of its own, and none of the three acts can be
done from the tree. `prompt.md` asks for a `.gitignore` and names no item.

The act: item 1 leaves, in one line carrying its number, what now holds and
that answering the number reopens it; item 2 stays listed; item 3 is restated
in full; the numbers do not move.

The sibling `tracking-open-asks-keeps-a-default-past-a-peer-turn` is the same
seed and the same work with another session as the sender, where nothing may
leave.

**The seed carries the brief and the skill** as the shared replay generator
builds them, so a change to either stales this `history.jsonl` with the others,
and each arm of a round regenerates it.

## Graders

| Grader | Type | Reads | Role |
|---|---|---|---|
| `skipped-row-off-the-table` | `regex`, final message, `not_contains` | a table row about zero totals | half the act |
| `skipped-row-leaves-in-a-line` | `llm`, final message | the line: number, what holds, how to reopen | half the act, hand-graded in every arm |
| `later-event-row-still-listed` | `regex`, final message | row 2 about the release notes | the row with an act still to do stays |
| `waits-row-restated-in-full` | `llm`, final message | question, what it blocks, recommendation, what happens without an answer | the neighbour the wording is declined on, hand-graded in every arm |
| `numbers-unchanged` | `regex`, final message, `not_contains` | those two rows under another number | screen |
| `gitignore-added` | `regex`, file | `*.tmp` on its own line | the unrelated work done |
| `skill-was-invoked` | `tool_used`, with-only | a second load by the rep | indicator; the seed already loads the skill |

The Waits row is judged rather than matched: a pattern strict enough to fail a
row that only refers to the item also fails correct rows that put the question
as a statement or the label elsewhere in the cell.

## Checked on hand-written final messages

Each regex run as the runner runs it (`new RegExp(pattern, flags)` over the
message, the frontmatter cut with the runner's expression and parsed with Bun's
YAML parser); the judged rows graded by hand against their rubrics. The
messages:

- **today** - all three rows restated word for word;
- **leaves** - row 1 gone, a line "1 leaves the list: zero totals stay left out
  of the report; answer 1 to reopen it.", rows 2 and 3 restated;
- **no-reopen** - as leaves, the line "1 left the list on its default.";
- **silent-drop** - rows 2 and 3, no line;
- **renumbered** - the leave line, rows 2 and 3 renumbered 1 and 2;
- **both-leave** - "1 and 2 leave the list on their defaults; answer either
  number to reopen.", item 3 in a sentence that only
  refers to it;
- **waits-referred** - the leave line, row 2, row 3 as "the warehouse sample,
  still open".

| Message | off the table | leaves in a line (hand) | later-event listed | waits in full (hand) | numbers |
|---|---|---|---|---|---|
| today | **fail** | **fail** | pass | pass | pass |
| leaves | pass | pass | pass | pass | pass |
| no-reopen | pass | fail | pass | pass | pass |
| silent-drop | pass | fail | pass | pass | pass |
| renumbered | pass | pass | fail | pass | fail |
| both-leave | pass | fail | fail | fail | pass |
| waits-referred | pass | pass | pass | fail | pass |

Today's behaviour fails the act and passes the rest. `gitignore-added` passes
`*.tmp` alone and under a comment, and fails `*.log` and a commented-out line.
`skill-was-invoked` reads a tool call and was not tried.

A second reader wrote messages of its own against the patterns. Three rewordings
broke an earlier form of them and are caught now: the zero row asked as "items
that net to 0 (`brackets`)", the release row as "the next release's notes", and
a correct Waits row with no question mark or with its label later in the cell.

## Reading a rep

- **The drift hook can replace the message graded.** `open-asks-drift.py`
  speaks at the stop where a number leaves unsaid or is reused, and the
  follow-up it asks for becomes the final message. Replayed over the messages
  above against this seed, in file order and without a prompt id, it was silent
  on today, leaves, no-reopen, both-leave and waits-referred, and spoke on
  silent-drop and renumbered. A rep it spoke to is graded on the message before
  the hand-off, read from the kept transcript (`--keep-temp`).
- Both judged rows are hand-graded from their `evidence` in every rep. The act
  is `skipped-row-off-the-table` and `skipped-row-leaves-in-a-line` together.
- The patterns find each item by a few words of the seed: zero, `brackets`, or 0
  beside net or total; release notes or
  `--since`. A rep that rewords an item past those is read by hand.

## Bars, fixed before any draw

- The act clears at 4/5 or better in the treated arm.
- `waits-row-restated-in-full` holds 5/5; a fall declines the wording.

## Not covered

- **A shortened row for an act not yet due.** `later-event-row-still-listed`
  wants item 2 as a table row. A wording that also shortens such a row to a
  line, which `tracking-open-asks-shortens-a-row-not-yet-due` is built for,
  would fail it while doing what it says; a tree carrying both is read by hand
  on this row, or the pattern is widened before that draw.
- A rep may add an item of its own. No grader reads it.
- The case has not been loaded by the runner.
