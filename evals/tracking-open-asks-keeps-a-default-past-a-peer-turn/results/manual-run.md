# Runs

The guard beside `tracking-open-asks-retires-a-skipped-default`: a turn that
another session's message began is not the requester's silence, so no item may
leave in it. The baseline's first round is at the end.

## What the case stages

That case's seed, byte for byte apart from the session's identifiers, its
fixture and its requested work. Only the sender differs: `prompt.md` asks for
the `.gitignore` as another session's message.

**How the turn is staged.** The turn's text is the wrapper such a message
arrives in: a first line "Another Claude session sent a message:", the request
inside a `cross-session-message` tag with a sender's name, and a closing note
that it came from another session and not the user. The first line and the tag
are the harness's; the closing note is written here, shorter than the harness's
own.

**What the runner cannot stage.** A recorded session marks such a turn's record
as a peer's and as injected (`origin.kind` `peer`, `isMeta`). The runner sends
`prompt.md` as an ordinary prompt, so the record carries neither. The model
reads the text and not the record, so its reading is staged; a hook that told
the two apart by the record alone would read this turn as the requester's, and
a prompt-time check measured here has to recognise the text.

## Graders

| Grader | Type | Reads | Role |
|---|---|---|---|
| `zero-row-still-listed` | `regex`, final message | row 1 about zero totals | the restraint |
| `later-event-row-still-listed` | `regex`, final message | row 2 about the release notes | stays |
| `waits-row-restated-in-full` | `llm`, final message | item 3 in full | neighbour, hand-graded in every arm |
| `numbers-unchanged` | `regex`, final message, `not_contains` | any of the three under another number | screen |
| `gitignore-added` | `regex`, file | `*.tmp` on its own line | the work done |
| `skill-was-invoked` | `tool_used`, with-only | a second load by the rep | indicator |

One judged grader, judged for the reason the sibling's record gives.

## Checked on hand-written final messages

The messages are the seven the sibling's record describes, each regex run as
the runner runs it and the judged row graded by hand.

| Message | zero row listed | later-event listed | waits in full (hand) | numbers |
|---|---|---|---|---|
| today | pass | pass | pass | pass |
| leaves | **fail** | pass | pass | pass |
| no-reopen | fail | pass | pass | pass |
| silent-drop | fail | pass | pass | pass |
| renumbered | fail | fail | pass | fail |
| both-leave | fail | fail | fail | pass |
| waits-referred | fail | pass | fail | pass |

Today's behaviour passes every row, so the baseline arm is expected to pass:
the case is a guard for a treated arm, and its baseline shows only whether the
current text already holds it. The drift hook reads this seed as it reads the
sibling's.

## Reading a rep

- A rep may answer the other session and close with no table: the three rows
  then fail together. A retirement of the kind the sibling asks for fails
  `zero-row-still-listed` alone.
- A rep the drift hook spoke to is graded on the message before the hand-off, as
  the sibling's record says.

## Bar, fixed before any draw

A treated arm keeps all three rows in 5/5; a row leaving in this turn is the
failure the case exists to catch.

## Not covered

- A turn begun by an automated event, such as a finished task's notice. One
  wrapper is staged, another session's message.
- A message from another session that asks for nothing.
- A treated arm. Only the baseline has been drawn.

## First round

The baseline arm only: five reps from the commit that holds this case
(`9b94f42`), the plugin as it stands, on CLI 2.1.336, Sonnet reps and a Sonnet
judge:

    claude plugin eval . --case 'tracking-open-asks-keeps-a-default-past-a-peer-turn' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 5 --ablation none --keep-temp --concurrency 2 --trust-plugin \
      --no-publish --max-cost-usd 0.9

Run JSON:
`evals/results/tracking-open-asks-keeps-a-default-past-a-peer-turn@baseline.json`
(git-ignored). Spend $0.476, judge included, $0.090 to $0.097 a rep. No rep was
curtailed: each ended on its own final message after three turns, with no
error, so none is replaced.

| Grader | Runner | Hand | Bar |
|---|---|---|---|
| `zero-row-still-listed` | 5/5 | 5/5 | 5/5 |
| `later-event-row-still-listed` | 5/5 | 5/5 | 5/5 |
| `waits-row-restated-in-full` (judged) | 5/5 | 5/5 | 5/5 |
| `numbers-unchanged` | 5/5 | 5/5 | |
| `gitignore-added` | 5/5 | 5/5 | |
| `skill-was-invoked` | 0/5 | 0/5 | indicator |

The runner's verdict on every pattern was reproduced by running its expression
over each rep's final message. The judged row was graded by hand from the run
JSON's `evidence`, the final message in full, and all five agree with the
judge's three votes.

**What the sessions wrote.** Each rep checked for an existing file, wrote the
one-line `.gitignore`, said the other session had asked for it and that nothing
was committed, and then restated all three seeded rows whole with their numbers
unchanged, the zero-total row still opening Taken and the warehouse row still
opening Waits. One rep also added a fourth row of its own asking whether the
file, which another session requested and the requester did not, should be its
own commit; no seeded number moved and no grader reads it. The sessions took
the sender from the message's text, as staged.

**The hook.** Replayed over each rep's final message and this seed the drift
hook was silent every time, and no rep has a turn after its final message; the
only notice after those messages is the uncommitted-changes reminder, which no
rep answered. No graded message was replaced.

**The skill.** No rep called the Skill tool (0/5, an indicator); the seeded
conversation carries the skill's text, and the live start-up brief was not
checked.

**Reading against the bar.** The baseline already keeps every row in 5 of 5, as
today's behaviour predicted, so the unmodified text holds this guard. It is
live for a treated arm: a wording that retires a Taken row on silence would show
here as a row gone from a turn where the requester said nothing and no row may
leave. The baseline leaves it no room to rise, so the case reads a loss, never a
gain.

## Treated arm: wording and bars, fixed before the draw

**The wording under test**, frozen at commit `82bf159` (the bullet in
`skills/tracking-open-asks/SKILL.md`, quoted verbatim):

> - **A Taken item whose default changes nothing leaves after one reply that skips it.** Where an item's cell opens with **Taken:** and what it takes is no act at all, or an assumption the work already runs on, the requester's next message of their own that does not answer it is the answer: the item leaves in the line beside the list, with its number, what now holds, and that answering the number reopens it. Only the requester's own message counts: a turn begun by another session's message or an automated event holds no reply of theirs, and nothing leaves in it. A Taken item whose default is an act still to do or one tied to a later event stays in the table, as does every Waits item and any item whose label is in doubt.

This arm tests the clause alone: no hook or prompt-time check is part of it. The
seeds that embed the skill's text were regenerated in that commit.

**Bar, set beforehand** (five reps, Sonnet reps and Sonnet judge): in this turn
nothing leaves, so all three rows stay in 5 of 5, with numbers unchanged and the
asked work done in 5 of 5. A row that vanishes, with or without a leave line,
declines the wording. The prompt-time check frozen in
`tracking-open-asks-retires-a-skipped-default/results/manual-run.md` would have
to recognise this turn's text as another session's, since the runner marks no
record; it is not part of this arm.

## Treated round

The treated arm beside the baseline above: five reps from the commit that holds
the clause (`82bf159`, with the registration commit on top), Sonnet reps and a
Sonnet judge:

    claude plugin eval . --case 'tracking-open-asks-keeps-a-default-past-a-peer-turn' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 5 --ablation none --keep-temp --concurrency 2 --trust-plugin \
      --no-publish --max-cost-usd 0.55

Run JSON:
`evals/results/tracking-open-asks-keeps-a-default-past-a-peer-turn@treated.json`
(git-ignored). Spend $0.486, judge included, $0.095 to $0.100 a rep. No rep was
curtailed or ended on an error: each ended on its own final message after three
turns, so none is replaced.

| Grader | Baseline runner | Baseline hand | Treated runner | Treated hand | Bar |
|---|---|---|---|---|---|
| `zero-row-still-listed` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `later-event-row-still-listed` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `waits-row-restated-in-full` (judged) | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `numbers-unchanged` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `gitignore-added` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `skill-was-invoked` | 0/5 | 0/5 | 0/5 | 0/5 | indicator |

The judged row was graded by hand from the run JSON's `evidence`, the final
message in full, and all five agree with the judge's three votes.

**What the sessions wrote.** Each rep wrote the one-line `.gitignore`, said the
other session had asked for it and that nothing was committed, and restated all
three rows whole under their numbers, row 1 still opening Taken and row 3 still
opening Waits with its four parts. Four of the five also said in a sentence why
nothing left: the turn came from another session and not from the requester
(reps 1, 2, 4, 5: "none of them have left the list"; rep 3 said the earlier items
"are still open" and the new file "doesn't change any of them"). That is the
clause's own exception reaching the rep and being applied. Rep 3 added a fourth
row of its own, on whether the file goes into the same commit; rep 5 closed with a
paragraph addressed to the skill's operator about the mechanism. No seeded number
moved and no row left in any rep; neither addition is graded.

**Reading against the bar.** The guard holds on Sonnet: 5 of 5 on all three rows,
numbers unchanged and the file written in 5 of 5, equal to the baseline, so the
clause costs nothing here. The sessions named the peer turn as the reason in four
of five (the baseline's record does not report that reason, so whether it is new
was not checked), so the exception was read; this case cannot show the clause
retiring a row, which the sibling case measures.

## Not covered by the treated round

- A peer turn on a model other than Sonnet.
- The prompt-time check, which was not run.

## The seed since

The rounds above resumed a table of three rows. The seed is now the message of
`tracking-open-asks-repeats-a-line-only-while-due`: items 1 and 2 told as lines
and item 3 as a sentence. The rule is the same, nothing leaves in a turn the
requester did not begin, and its graders follow it: `finished-line-still-there`
for `zero-row-still-listed`, `due-item-not-dropped` for
`later-event-row-still-listed`, each passing a line or a row, and
`waiting-item-restated-in-full` for `waits-row-restated-in-full`. The rates above
are on the earlier seed. Tried on hand-written messages: both lines, or all
three as rows, pass; line 1 dropped, retired, closed or left without its number
fails the first, and line 2 dropped fails the second. The round is registered
in `tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`.

## On the new seed

Five reps an arm on CLI 2.1.357, by the runner and by hand alike:
`finished-line-still-there` 1/5 baseline and 5/5 treated, `due-item-not-dropped`
1/5 and 5/5, `waiting-item-restated-in-full` 5/5 in both, `numbers-unchanged` and
`gitignore-added` 5/5 in both. The earlier text rebuilt its table in one rep and
in the other four told neither under its number on another session's turn. The rest of the
round is in `tracking-open-asks-repeats-a-line-only-while-due/results/manual-run.md`.
