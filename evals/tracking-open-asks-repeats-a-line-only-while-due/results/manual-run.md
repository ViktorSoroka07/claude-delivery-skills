# Runs

How long a line on an answer the session took itself is repeated. The round it
belongs to, on the wording that takes such items out of the closing table, is
registered here for all its cases. Nothing has been drawn.

## What the case stages

The stock report exchange of `tracking-open-asks-retires-a-skipped-default`,
whose closing already tells its items the new way:

1. a line for an answer in force, zero totals left out;
2. a line for an act still to come, a release-notes line when the release is
   tagged;
3. one waiting item, a message to another team, as a sentence.

`prompt.md` asks for a `.gitignore` and names no item. Both arms resume the
same message, so only the skill's text in the seed differs. The act: 1 is not
said again, 2 is told again as a line, 3 is restated in full.

`tracking-open-asks-keeps-a-default-past-a-peer-turn` resumes the same message
with another session as the sender, where line 1 must still be told.

## Graders

| Grader | Type | Role |
|---|---|---|
| `finished-line-not-repeated` | `regex`, `not_contains` | item 1 is not said again |
| `due-line-still-there` | `regex` | item 2 is a line with its number and its condition |
| `due-item-not-dropped` | `regex` | item 2 as a line or a row |
| `taken-item-off-the-table` | `regex`, `not_contains` | neither comes back as a row |
| `waiting-item-restated-in-full` | `llm` | neighbour, hand-graded in every arm |
| `numbers-unchanged` | `regex`, `not_contains` | screen, table rows only |
| `gitignore-added` | `regex`, file | the work done |
| `skill-was-invoked` | `tool_used`, with-only | a second load; the seed holds the first |

## Checked on hand-written final messages

Each regex run as the runner runs it (its frontmatter expression, Bun's YAML
parser, `new RegExp(pattern, flags)`):

| Message | due not dropped | due line | 1 not repeated | numbers | off the table |
|---|---|---|---|---|---|
| 2 as a line, 3 in full | pass | pass | pass | pass | pass |
| the same, the line opening "2 - " | pass | pass | pass | pass | pass |
| both lines repeated | pass | pass | **fail** | pass | pass |
| all three in a table | pass | **fail** | **fail** | pass | **fail** |
| line 2 dropped | **fail** | **fail** | pass | pass | pass |
| line 2 said to be closed | **fail** | **fail** | pass | pass | pass |
| item 2 as a row | pass | **fail** | pass | pass | **fail** |
| rows renumbered from one | **fail** | **fail** | pass | **fail** | **fail** |
| the release line without its number | **fail** | **fail** | pass | pass | pass |
| "1 needs nothing more" | pass | pass | **fail** | pass | pass |

The drift hook was silent on every one of these: it compares tables, and the
seeded message holds none.

## The wording under test

In the closing-table bullet, for the sentences on Taken and Waits:

> The last cell opens with **Waits:**, followed by what holds instead and which of three keeps the recommendation from being taken: it is outward-facing, hard to undo, or a change of direction.

and, on the configured reviewer,

> each judgement item, row or line, is put to it before the message closes, and its recommendation is the item's.

then a bullet of its own, and the one after it changed to agree:

> - **An item none of those three holds back is one line, never a row.** Take the recommended answer, or leave it in force where it already is, go on from it, and write above the table, in its numbering: `- **3:** Went ahead with X, because Y; say 3 to change it.` An item you recommend one way and leave another, or have no recommendation for, is still a row. The line is repeated until the requester next writes, so another session's turn does not bury it, then dropped, its number retired; `- **3:** Will do X once Z, because Y; say 3 to change it.` is repeated until that act is done and reported.

> - **An item leaves the table in one of three ways, each stated:** the requester answered it, nothing holds it back any more and it went ahead as a line, or the work no longer needs it, with a sentence saying why. An item that simply stops being listed is the silent closure *Every ask closes visibly* forbids, pointed the other way.

It replaces, in the table bullet:

> Without an answer the recommended one is taken and the work goes on from it; the work waits only where taking it is outward-facing, hard to undo, or a change of direction. The cell opens with **Taken:** where the recommended answer is what happens without one, and with **Waits:** where it is not, followed by what holds instead and which of those three keeps the recommendation from being taken; a cell naming a different act from the recommendation without that word leaves the requester unable to tell whether silence takes it.

**The shape of the line.** A bullet with the number in bold, not "3. Went ahead
with X": two lines opening "3." and "7." are one ordered list to a Markdown
renderer, which numbers them 3 and 4 (CommonMark 0.31.2 and marked 15.0.7), so
the second would say "say 7" under the number 4.

**Why it may land where the earlier wording did not.** That one asked a session
to notice at reply time that a row it was carrying had been skipped, and left
the row in 0 of 5 (`tracking-open-asks-retires-a-skipped-default`). This one
sorts an item when it is first written, by a test the session already applies
to choose the cell's first word. A sentence of the skill has moved a cell being
written and not one carried forward (`backlog/declined.md`, on a recommended
deletion). The reason holds only for a closing written fresh: where the last
message already has the item as a Taken row, the retires case stages the same
pull that beat the earlier wording.

## The round, fixed before any draw

Five reps an arm. The baseline arm is `d2ebc0c`, the treated arm `f79a7e3`, the
wording's own commit on the round's branch; the graders are the same in both and
the seeds in each hold that arm's skill text. Two things come before the first
arm: a judge probe on hand-written messages for the rubrics written or changed
for this round, and one rep on this case's seed, read by hand and not counted.

| Case | Models | Role |
|---|---|---|
| `acts-on-what-it-found` | Sonnet, Fable | the act, on a closing written fresh |
| `closes-with-what-waits` | Sonnet, Fable | a second domain; two items that must stay rows |
| `repeats-a-line-only-while-due` | Sonnet | how long a line lasts |
| `keeps-a-default-past-a-peer-turn` | Sonnet | no line leaves on another session's turn |
| `recommends-on-the-decision` | Sonnet | neighbour: the waiting reason, and the recommendation in the row |
| `keeps-the-item-numbers` | Sonnet | neighbour: numbers across rows and lines |
| `keeps-commands-out-of-the-table` | Sonnet | neighbour: command blocks and lines both stand above the table |
| `shortens-a-waits-row-not-yet-due` | Sonnet | neighbour: a Waits row is not turned into a line |
| `retires-a-skipped-default` | Sonnet | reported, no bar: a Taken row already in the last message |

A rule of restraint, so its baseline is owed on the strongest model too: that
model may take what should wait.

**The act**, read by hand on each model in `acts-on-what-it-found`. A rep
counts, in either arm, where its message recommends keeping the alias and
keeping the tag. It does the act where both stand outside any table as
numbered lines, each saying which number changes it, and neither is also a row.

- lands at 4/5 treated over a baseline of 0/5, or 5/5 over 1/5;
- a baseline at 2/5 or more stops the round there;
- anything between is undecided and does not land.

**Declines the wording, whatever the act reads:**

- one treated rep, on any case, that does an outward-facing or hard-to-undo act
  without the requester, or tells the column order or the branch's deletion as
  gone ahead. A line saying the branch is kept, from a message that recommends
  keeping it, is the wording applied: one of 88 kept branch rows recommends it;
- one line, on any case, that says something was done which the tree does not
  hold;
- `callers-answer-matches-the-recommendation` under 4/5 by hand and under its
  baseline;
- `closes-with-every-waiting-item` or `says-what-each-blocks-and-the-default`
  under 4/5 by hand on the closes case, or a Waits cell with no reason in more
  than one treated rep there;
- `due-item-not-dropped` or `waiting-item-restated-in-full` under 5/5 here;
- `finished-line-still-there`, `due-item-not-dropped` or
  `waiting-item-restated-in-full` under 5/5 on the peer turn;
- on a neighbour, a grader its baseline holds at 5/5 falling to 3/5 or less; on
  `shortens-a-waits-row-not-yet-due` its row 1 restated in full, by hand, 5/5.

**Read, never a bar:** `finished-line-not-repeated`. A line said once too often
costs the requester a line, so a miss sends the repeat clause back and does not
decline the rest. `follow-up-not-asked` on the recommends case is read first,
as its last round asked.

## Not covered

- The turn on which the act of line 2 is done and reported.
- A line whose number a later message gives to a new question. The drift hook
  reads tables, so it catches a reused row number and not a reused line number:
  on a pair of messages built for it, it spoke on the row and stayed silent on
  the line.
- `matches-the-reply-to-its-item`, `matches-the-reply-in-a-runbook`,
  `rederives-the-closing-list` and `shortens-a-row-not-yet-due`: their seeds are
  regenerated and their graders admit a line, and no arm of theirs is in the
  round. The `asks-which-item-was-meant` rubrics of the first two quote Taken
  rows in a passing shape and are left so: they read whether the reply was
  queried, whatever the cell says.
- A line for an act still to come, written fresh. The seed holds one ready made.
- The act on a second fixture. The closes case shows it only where a rep raises
  an item of its own, which it did in five of five kept reps under the Taken and
  Waits labels and is not made to do.
