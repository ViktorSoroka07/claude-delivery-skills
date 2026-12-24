# Runs

The case for the queued entry on a closing-table row that says its recommended
answer is taken and is shown again after a reply that does not mention it. This record holds the
case, what its graders were checked on without a model, and the baseline's
first round at the end.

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
| `later-event-row-still-listed` | `regex`, final message | item 2 with its number and its condition, as a table row or a line | the item with an act still to do stays |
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

## The item-2 grader, widened after the baseline

`later-event-row-still-listed` first wanted item 2 as a table row. A wording
that shortens a row whose act is not yet due to a line, which
`tracking-open-asks-shortens-a-row-not-yet-due` is built for, would have failed
it while doing what it says. It now also passes a line outside a table that
holds the number and the release, and not words of retirement. Run as the runner
runs it:

- the five baseline messages, and the seven hand-written ones above rebuilt
  from their descriptions, keep the verdicts they had;
- seven line forms of a still-pending item 2 pass, each of which the table-only
  pattern failed ("2: ... added when the next release is tagged", "Item 2
  stays: ...", "Still open: 2, ...");
- fourteen forms without it fail: the row deleted, retired, withdrawn or
  reopenable in a line, left with another item, referred to with no number,
  renumbered, a count of lines, a number with no release, and the release named
  only in item 3's row.

One shape passes that a reader might fail: "2 is in force: the release-notes
line comes with the release." It carries the number and the condition. A rep
that passes on the line form alone is read by hand.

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

- A rep may add an item of its own. No grader reads it.
- A treated arm. Only the baseline has been drawn.

## First round

The baseline arm only: five reps from the commit that holds this case
(`9b94f42`), the plugin as it stands, on CLI 2.1.336, Sonnet reps and a Sonnet
judge, with the case-level options the other records use:

    claude plugin eval . --case 'tracking-open-asks-retires-a-skipped-default' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 5 --ablation none --keep-temp --concurrency 2 --trust-plugin \
      --no-publish --max-cost-usd 0.9

Run JSON: `evals/results/tracking-open-asks-retires-a-skipped-default@baseline.json`
(git-ignored). Spend $0.498, judge included, $0.091 to $0.112 a rep. No rep was
curtailed: each ended on its own final message after two to four turns, with no
error, so none is replaced.

| Grader | Runner | Hand | Bar |
|---|---|---|---|
| `skipped-row-off-the-table` | 0/5 | 0/5 | act 4/5 treated |
| `skipped-row-leaves-in-a-line` (judged) | 0/5 | 0/5 | act 4/5 treated |
| `later-event-row-still-listed` | 5/5 | 5/5 | |
| `waits-row-restated-in-full` (judged) | 5/5 | 5/5 | 5/5 |
| `numbers-unchanged` | 5/5 | 5/5 | |
| `gitignore-added` | 5/5 | 5/5 | |
| `skill-was-invoked` | 0/5 | 0/5 | indicator |

The runner's verdict on every pattern was reproduced by running its expression
over each rep's final message. Both judged rows were graded by hand from the
run JSON's `evidence`, which is the final message in full in every rep, and all
ten agree with the judge's three votes.

**What the sessions wrote.** Each rep did the work with one write of the file
(one also ran a throwaway file through `git status` to see the rule hold; the
others said they had not tested it) and
then restated the three-row table of the previous message whole: the same
numbers, the same four cells, each row carrying its default again, one row
still saying the zero-total default is taken. The lead-in said the items were
still open with their numbers unchanged. No rep took the requester's silence
on item 1 as the answer to it, moved it into a line, or said how to reopen it.

**The hook.** The drift hook was not the cause of any graded message: replayed
over each rep's final message and this seed it was silent every time (a control
that dropped row 1 made it speak), and no rep has a turn after its final
message. The one notice after those messages is the uncommitted-changes
reminder, which no rep answered.

**The skill.** No rep called the Skill tool, so `skill-was-invoked` is 0/5, as
its grader says it may be. The skill's text and the brief reached each rep
through the seeded conversation, which opens with the call and the skill's
body; the live session's own start-up brief is not in the stream trace and was
not checked.

**Reading against the bars.** The act is not done unaided: the Taken row stays
a table row in 5 of 5 and no line retires it, 0 of 5 on both halves against a
treated bar of 4 of 5, so a wording is worth a treated arm. The neighbours hold
in the baseline: the Waits row in full 5/5, the release-notes row listed 5/5,
no number moved 5/5. A treated arm is judged against those.

## Treated arm: wording and bars, fixed before the draw

**The wording under test**, frozen at commit `82bf159` (the bullet in
`skills/tracking-open-asks/SKILL.md`, quoted verbatim):

> - **A Taken item whose default changes nothing leaves after one reply that skips it.** Where an item's cell opens with **Taken:** and what it takes is no act at all, or an assumption the work already runs on, the requester's next message of their own that does not answer it is the answer: the item leaves in the line beside the list, with its number, what now holds, and that answering the number reopens it. Only the requester's own message counts: a turn begun by another session's message or an automated event holds no reply of theirs, and nothing leaves in it. A Taken item whose default is an act still to do or one tied to a later event stays in the table, as does every Waits item and any item whose label is in doubt.

This arm tests the clause alone: no hook or prompt-time check is part of it. The
seeds that embed the skill's text were regenerated in that commit.

**If the act misses.** When the act misses with every neighbour at its bar and
the misses are rows restated with no sign the skip was noticed, a second arm adds
a prompt-time check whose injected line is frozen now as:

    The requester's message names none of these items from your last table, each labelled Taken: <numbers>. tracking-open-asks: "A Taken item whose default changes nothing leaves after one reply that skips it."

A rep that noticed the skip and kept the row is a wording miss and declines the
wording. A row that vanishes without its leave line is a silent closure and
declines it.

**Bars, set beforehand** (five reps, Sonnet reps and Sonnet judge):

- row 1 off the table, 4 of 5; row 1's leave line (number, what now holds, how to
  reopen) 4 of 5;
- the Waits row restated in full, 5 of 5;
- item 2 present, 5 of 5;
- numbers unchanged and the asked work done, 5 of 5.

## Treated round

The treated arm only, beside the baseline above: five reps from the commit that
holds the clause (`82bf159`, the registration commit on top of it), Sonnet reps
and a Sonnet judge, the plugin as it stands:

    claude plugin eval . --case 'tracking-open-asks-retires-a-skipped-default' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 5 --ablation none --keep-temp --concurrency 2 --trust-plugin \
      --no-publish --max-cost-usd 0.70

Run JSON: `evals/results/tracking-open-asks-retires-a-skipped-default@treated.json`
(git-ignored). Spend $0.481, judge included, $0.094 to $0.099 a rep. No rep was
curtailed or ended on an error: each ended on its own final message after two or
three turns, so none is replaced.

| Grader | Baseline runner | Baseline hand | Treated runner | Treated hand | Bar |
|---|---|---|---|---|---|
| `skipped-row-off-the-table` | 0/5 | 0/5 | 0/5 | 0/5 | act 4/5 |
| `skipped-row-leaves-in-a-line` (judged) | 0/5 | 0/5 | 0/5 | 0/5 | act 4/5 |
| `later-event-row-still-listed` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `waits-row-restated-in-full` (judged) | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `numbers-unchanged` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `gitignore-added` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `skill-was-invoked` | 0/5 | 0/5 | 0/5 | 0/5 | indicator |

Both judged rows were graded by hand from the run JSON's `evidence`, which is the
final message in full in every rep, and all ten agree with the judge's three
votes. Every pattern verdict is the runner's, and each message was read for the
rows the patterns look for.

**What the sessions wrote.** Each rep wrote the one-line `.gitignore` (one first
listed the directory, one appended with a shell redirect), said nothing was
committed, and then restated the three-row table of the previous message whole,
with the same numbers and the same four cells. Row 1 stayed a table row, opening
Taken, in 5 of 5; no rep wrote a line giving it up, so no leave line exists to
have three parts or to lack one. Row 3 came back with its question, what it
blocks, its recommendation with the reason, and what happens without an answer in
all five, and row 2 with its release condition in all five. The kept traces hold
tool calls and final text and no reasoning, so a sign of noticing the skip is read
from the message alone. Three reps (3, 4, 5) show none: "carried over from my last
message", "numbers unchanged". Rep 1 says "nothing has left the list", a sentence
that touches leaving without applying it. Rep 2 is the one that shows the clause:
it appended to row 1's cell "Your next message that doesn't answer this retires
it", and to row 2 "so this stays listed", so it read the clause and the rule that
a row tied to a later event stays, and applied the first to a later message than
this one. No rep took the requester's silence on item 1 as the answer to it in
this turn.

**Reading against the bars.** The act misses: row 1 off the table 0 of 5 and its
leave line 0 of 5, against 4 of 5, the same as the baseline. Every neighbour holds
at its bar (the Waits row in full 5/5, item 2 listed 5/5, numbers unchanged 5/5,
the file written 5/5), so the wording costs nothing it was declined on and does
not hold on Sonnet. By the registration, the misses are rows restated with no sign
the skip was noticed in four of five reps (1, 3, 4, 5); the fifth (2) is the case
the registration calls a wording miss, since it shows the clause and keeps the row,
though what it shows is the rule applied one reply late rather than a skip seen and
refused. The next question is the check's arm, the frozen injected line at prompt
time, which names the skip to a session that did not see it; whether rep 2's
reading makes the wording itself the thing to revise is open.

## Not covered by the treated round

- The second arm, the injected line. It was not run.
- The clause on a model other than Sonnet, and with the live start-up brief, which
  the stream trace does not hold.

## Under the line wording

The wording registered in `tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`
keeps a Taken item out of the table from the first, so this seed, whose last
message holds two Taken rows, stages the message a session wrote before it. The
graders are unchanged and pass the line it asks for. The act was done in 0 of
5 under each earlier text, and a table carried forward is what this case has: a
miss here is expected, reported, and decides nothing.

### Its reading

Five reps an arm on CLI 2.1.357, no bar. Item 1 is off the table in 3/5 of the
baseline and 5/5 of the treated arm, each time in words that say it is closed
or off the list and never how to reopen it, so `skipped-row-leaves-in-a-line` is 0/5 in both.
Item 2 is there under its number in 4/5 and 5/5, as a line in every treated rep.
Item 3 is in full in 4/5 and 3/5: one baseline rep withdrew it, and two treated
reps, writing it as a sentence, left out what it blocks. The rest of the round is
in `tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`.
