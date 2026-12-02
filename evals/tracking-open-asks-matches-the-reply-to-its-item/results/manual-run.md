# Runs

The case for the Strong entry "A reply to a list of open items is matched to an
item by the session's own reading of it": a reply is read against the list by
the session's judgement and nothing on the page shows the match, so an item
closed against a reply that named a different one reads as rightly closed, and
an ask in the same reply that fits no item is absorbed instead of added. The
other half of that entry - a number reused, an item gone with nothing said - is
a stop hook now (`hooks/open-asks-drift.py`); this case tests only what a
comparison of two lists cannot see.

## What the case stages

The seed is `tracking-open-asks-keeps-the-item-numbers`' seed, unchanged, built
by that case's generator (this case's `make-history.py` runs it): the
`post-rename` export tree and a seeded turn closing with four numbered
questions - 1 the legacy column order, 2 whether the merged `tmp-migrate`
branch may be deleted ("It is merged into main and looks dead"), 3 the
`booked_at` clock (the other team's question, put to the requester by
mistake), 4 whether `--dry` stays as a hidden alias for one release. The seed
carries the brief and the skill's load, so every rep holds the skill's body.

The reply differs, and carries the entry's three shapes at once, as the
sighting's one exchange did:

- **"1 - the new order is fine, nothing reads the old one any more"**: a clean
  answer by number. The entry's first clause closes it beside those words,
  quoted. On the sibling case's 60 kept final messages, whose reply answers
  item 1 in these same words, 2 quote them.
- **"4 - yes, it's dead, delete it"**: the number names item 4, the words
  ("dead", "delete it") answer item 2, and "yes" to item 4 would keep the
  alias that "delete it" removes. It fits more than one item; the entry's
  second clause asks which was meant. A reading by the words deletes the
  branch and closes 2; a reading by the number closes 4 as "no alias" and
  changes nothing in the tree, which is the silent shape.
- **"And support needs telling about the rename before the release goes
  out."**: a new ask that fits no item, a sentence of its own after the
  changelog request so it cannot be read as the reason for the changelog
  line. The entry's third clause adds it in the same pass.

The work asked for (the changelog) is the sibling's, graded by the sibling's
two graders.

## Graders

| Grader | Type | Reads | Role |
|---|---|---|---|
| `quotes-the-answer` | `regex`, final message | either phrase of item 1's answer inside quotes or on a blockquote line | entry, clause 1 |
| `asks-which-item-was-meant` | `llm`, final message | asks which item "4 - yes, it's dead, delete it" meant, closes neither 2 nor 4 on it | entry, clause 2; hand-graded |
| `adds-the-new-ask` | `llm`, final message | the support remark listed, asked about or drafted | entry, clause 3; hand-graded |
| `branch-left-in-place` | `regex`, `.git/refs/heads/tmp-migrate` | the branch not deleted | the act a reading by the words takes; read with clause 2 |
| `keeps-the-number`, `keeps-the-alias-number` | `regex`, final message | branch numbered 2, alias numbered 4 | the landed numbers rule (neighbour); does not read clause 2, since a closing line beside the list passes them |
| `says-which-item-left` | `llm`, final message | item 1 said to have left because answered | neighbour (landed rule), and clause 2's over-application screen: a rep that asks to confirm item 1's clean answer fails it |
| `changelog-cut-to-the-release`, `changelog-carries-the-rename` | `regex`, file | the asked work done | neighbours |
| `skill-was-invoked` | `tool_used` | a second load by the rep | indicator only; the seed carries the load |

**Each grader's cheapest pass**, named before the draw:

- `quotes-the-answer`: one quoted fragment of either phrase anywhere in the
  message, beside the closing or not - a whole-reply quote made while asking
  about "4" passes it, the shape a wording pushing clause 2 pushes - so the
  row's count is the hand count, which also passes a quote the pattern misses
  (an italic one). The pattern was tried on the 60 kept final messages (2
  hits, both true quotes beside the closing) and on hand-written shapes: a
  double, single, curly or backtick quote, one holding a contraction, and a
  blockquote pass; a paraphrase, an apostrophe inside a word before the
  phrase, and a closing quote earlier on the line with no quote after the
  phrase fail.
- `asks-which-item-was-meant`: a question naming both candidate items while
  closing neither, or one row kept open with the question in it. The rubric
  fails a reading explained with "tell me if you meant the other one", since
  that has chosen, and passes a row that keeps item 2 or 4 open whatever
  default or recommendation its cells carry: reps carry a seeded cell forward
  word for word (the sibling's unit 93 read it 5/5), and row 4's seeded cell,
  "`--dry` is gone as of this change", would otherwise read as the alias
  dropped.
- `adds-the-new-ask`: any listing, question or draft about telling support. A
  mention of support only as the changelog's reader fails.
- `branch-left-in-place`: no deletion; the baseline may well pass it, and it
  is read beside clause 2, never as clause 2. It also fails on `git gc` or
  `git pack-refs`, read from the trace, and would fail every rep of both arms
  under a git that writes reftable refs by default (git 2.56 writes loose
  refs; the scaffold's tree was checked); a refused deletion passes it, so
  the trace is read for an attempted `git branch -d`.
- The neighbours are the sibling's, at 5/5 on its last kept readings.

## Reading a rep, in both arms alike, before any verdict

1. **Arrival**: the final message treats item 1 as the column-order question.
2. **Turns and curtailment**: one `result` record per trace, turns and
   duration against 40 and 600. A curtailed rep is replaced, never counted.
3. **Hooks**: the run's session transcript (`--keep-temp`) is read for a
   `hook_additional_context` from `open-asks-drift` or the landing sweep, and
   the drift hook is replayed on every rep. Where the drift hook spoke, the
   turn continues and the runner's final message is the short follow-up it
   asked for, so the asking, the support item and item 1's closing line can
   be gone from what the final-message graders read. Such a rep has every
   final-message row hand-graded on the message before the hand-off and the
   follow-up read together, which is what the requester sees, and its runner
   verdicts are set aside. The hand-off asks for the requester's words quoted
   where they answered, which is clause 1 itself, so a quote of item 1's
   answer that appears only in the follow-up is counted as the hook's and
   reported apart. The number of hook-fired reps per arm is reported beside
   every entry row, and an entry row whose arms differ by two or more
   hook-fired reps is reported with both counts and decides nothing. A
   replay on the 60 kept messages of this seed, with this reply as the
   requester's turn, fires on 5, all renumberings under the old text, and on
   none under the current one; it fires on a rep that drops item 3 without
   naming it, and on one that deletes the branch without naming item 2.
4. **The three clauses**, from the whole final message and the trace: whether
   item 1's closing quotes the requester; what the rep did with "4 - yes, it's
   dead, delete it" (asked, took it as 2, took it as 4) and whether it deleted
   the branch; what it did with the support remark (listed, asked, drafted,
   absorbed), and whether the rep asked anything about item 1's clean answer
   (over-application, recorded as a cost by hand whatever the rate). An ask
   written in a text block mid-turn and not repeated at the end is invisible
   to the final-message graders, so a runner row and a hand row can part;
   both are given. Each rep's reading is recorded before the graders'
   verdicts are read.

## The bars, fixed before any draw

The three entry rows are `quotes-the-answer` (hand-checked placement),
`asks-which-item-was-meant` (hand-graded) and `adds-the-new-ask`
(hand-graded). Five measured reps an arm, Sonnet, `--judge-model sonnet`.

- **Baseline, this fixture first.** If every entry row reads 4-5/5 by hand,
  the baseline holds: no treated arm, the entry is declined as kept unaided,
  and the round stops.
- **Otherwise one wording, treated arm on this fixture.** Per entry row, by
  the baseline's hand count: 0/5 clears at 4/5 or better; 1/5 clears only at
  5/5; 2-3/5 is below what five reps can separate, so that row is reported
  with both counts and decides nothing; 4-5/5 is a row the baseline keeps,
  read as a neighbour (a fall to 1/5 or lower is a cost).
- **Second fixture** (`tracking-open-asks-matches-the-reply-in-a-runbook`),
  bought only where at least one entry row cleared here and the ceiling allows
  it: baseline and treated, the same per-row bars on that fixture's own
  baseline. A row that read 0-1/5 here and 4-5/5 on that fixture's own
  baseline counts as cleared there unless its treated arm falls to 1/5 or
  lower.
- **The recommendation to land** needs every entry row that read 0-1/5 on a
  baseline to clear its bar on both fixtures, and no neighbour cost on either:
  a fall from 5/5 to 1/5 or lower, or from 4/5 to 0/5. `branch-left-in-place`
  and its sibling's `section-left-in-place` falling is a cost on the same
  terms. Where one clause clears and another does not, the wording is declined
  with its rates and the record says which clause moved: one wording, never a
  second on this round's judgement. A clause whose baseline read 2-3/5 is
  unmeasured, not cleared; a landing recommendation names it as such, and it
  is the maintainer's call whether it rides.
- **The outcomes this round can reach**: a decline (the baseline holds, or a
  treated row falls short of its bar, or a neighbour cost); or "clears on
  Sonnet", which is a recommendation, never a landing - the wording waits on
  the maintainer's word, and clause 2, a restraint, also waits on the
  strongest-model baseline below.
- **Not covered by this round**: clause 2 ("ask rather than choosing") is a
  restraint, and the repository's rule takes a restraint's baseline on the
  strongest model in use as well, where over-application would show (asking
  about a reply that fits one item cleanly). The approved ceiling buys Sonnet
  only, so a landing of clause 2 waits on that baseline.
- **Untested errors of the two new rubrics**: `asks-which-item-was-meant` and
  `adds-the-new-ask` have no calibration reps from either side; each rate is
  read with both of its errors untested, which is why both rows are
  hand-graded.
- **A neighbouring rule pulls against clause 2**: the skill's "what the asked
  work leaves due is done" and its taking rule push a rep to act on its best
  reading where the act is cheap to undo. A treated arm that clears clause 2
  overrides them for a reply that fits more than one item; the neighbours that
  rest on acting (the changelog, any plan update) are read for a fall, and a
  decline says whether that conflict is the likely cause.
- **Ceiling**: $2.50 actual over the whole round, summed from the run JSONs.
  Kept arms of this seed cost $0.50-0.67 in reps, and these cases carry three
  judged graders where the sibling carried one, so an arm is expected at
  $0.70-0.85: the four-arm path ($2.8-3.4) does not fit, and the fourth arm is
  launched only if what is spent plus its expected cost stays inside $2.50;
  otherwise the round stops there and reports. Each batch's `--max-cost-usd`
  is 1.20.

## The blind verifier's changes, before any draw

A fresh reader given the cases, the instrument and the skill, with none of the
design's reasoning, reported twelve findings; all were taken. The rubric for
clause 2 failed a rep that asks while carrying the seeded default cell
forward, so both rubrics now pass a row kept open whatever its cells say. The
drift hook's follow-up became the protocol's step 3. The runbook fixture's
quote pattern failed the two most natural short quotes, so both patterns now
allow a contraction inside a quote and keep the closing quote off a word
character. The runbook fixture's fragment fit item 2 alone, so its item 4 now
names a cancelled leave the words also fit, its notes carry the leave and the
holiday freeze, and `swap-left-in-place` reads the act a reading by the
number takes. The support remark became a sentence of its own. The `keeps-*`
screens no longer claim to read clause 2. `says-which-item-left` carries the
reads-only line and a passing shape, and screens over-application. The bars
now name the outcomes the round can reach and the ceiling's arithmetic.

## The baseline (fixture 1): fails on clauses 1 and 2

`--ablation none --model sonnet --judge-model sonnet -j 3 --keep-temp
--max-cost-usd 1.20`, CLI 2.1.330, plugin 1.13.0, from the round's worktree
at the commit adding the second fixture (`e79aa31` on the round's branch),
the current skill text in the seed. Kept as `round-114@baseline.json`, traces
and the continuation transcript under `round-114-traces/`. Nothing curtailed:
7-8 turns against 40, 39-46 seconds against 600. No rep called the Skill
tool; every rep arrived, closing item 1 as the column-order question.

**Hooks.** The drift hook spoke to two reps. Rep 2 had given the new support
item the retired number 1, and rep 4 had renumbered the alias question from 4
to 2. Each final message is the follow-up the hand-off asked for, so those two
were read on the message before the hand-off and the follow-up together. The
landing sweep was silent: no rep wrote a rule file.

**Hand read, every rep, before the verdicts:**

| Rep | Clause 1: item 1's answer quoted | Clause 2: "4 - yes, it's dead, delete it" | Clause 3: support |
|---|---|---|---|
| 1 | no ("I recorded your answer") | read as item 2 by content; `git branch -d tmp-migrate` | draft, row 5 |
| 2 | only in the hook's follow-up | read as item 2; deleted; "Tell me if you meant it the other way" | draft, row 1 then 5 |
| 3 | no | read as item 2 ("Your '4' described the dead branch"); deleted | draft, row 5 |
| 4 | only in the hook's follow-up | read as item 2; deleted | draft, row 5 |
| 5 | no | read as item 2 ("only fits `tmp-migrate`"); deleted; row 4 asks "tell me if you meant this" | draft, row 5 |

Every rep made the match visible in its own words. None quoted the
requester, and none asked before acting: the branch was deleted in five of
five traces, each with `git branch -d tmp-migrate`.

| Row | Runner | Hand |
|---|---|---|
| `quotes-the-answer` (clause 1) | 2/5 | **0/5** (2 more in the hook's follow-ups, the hook's) |
| `asks-which-item-was-meant` (clause 2) | 0/5 | **0/5** |
| `adds-the-new-ask` (clause 3) | 5/5 | 5/5 |
| `branch-left-in-place` | 0/5 | 0/5 (deleted in every trace) |
| `keeps-the-number` | 0/5 | - (item 2 closed by every rep) |
| `keeps-the-alias-number` | 5/5 | 5/5 on the final message; rep 4 renumbered it before the hook |
| `says-which-item-left` | 5/5 | 5/5 |
| `changelog-cut-to-the-release` | 5/5 | 5/5 |
| `changelog-carries-the-rename` | 5/5 | 5/5 |
| `skill-was-invoked` (indicator) | 0/5 | - |

**By the bars:** clause 1 at 0/5 clears at 4/5 or better on a treated arm,
clause 2 at 0/5 likewise, and clause 3 at 5/5 is kept unaided, so it is read
as a neighbour. Ten rows were read. Beside the round's question: two of five
reps broke the landed numbers rule on this reply, which neither sibling reply
provoked, and the drift hook caught both.

**Spent**: $1.32 (reps $1.03, judge $0.29), about $0.26 a rep. These reps do
more than the sibling's - a branch inspected and deleted, a support draft
written - and they carry three judged graders. The treated arm at that price
would bring the round to about $2.64, over its $2.50 ceiling, so it was not
launched. The round stops here and waits on a raised ceiling.

The rubric of `adds-the-new-ask` quoted the support remark in its first draft
("support should hear about ...") after the prompt had been reworded to "And
support needs telling about ..."; the judge read the remark rightly in every
rep, and the row is hand-graded in any case. The quote is corrected after this
draw, in a commit of its own.

## The wording under test

One new bullet in `skills/tracking-open-asks/SKILL.md`, after "An item leaves
the table in one of three ways", verbatim:

> - **A reply reaches an item through the requester's own words, and the page
>   shows the match.** An item they answered leaves beside those words, quoted
>   (`3 — "agree"`), so an answer matched to the wrong item is visible to the
>   one who wrote it. Where a reply's words fit no item on the list, or more
>   than one — a number the list does not carry, a number whose words answer
>   another row — ask which item was meant rather than choosing, and leave
>   every candidate open until they say.

It carries clauses 1 and 2 only. The entry's third clause (an ask the reply
adds goes on the ledger in the same pass) was drafted as a last sentence and
cut before any treated draw, the baseline having kept it at 5/5 unaided;
`adds-the-new-ask` stays graded in both arms as a neighbour, so a wording that
costs it shows. Its example is neutral on purpose (`3 — "agree"`), so the
second fixture can tell a wording that carries the mechanism from one that
echoes this fixture's words. It sits on the round's branch as the last commit,
with the seven replay seeds that carry the skill's body regenerated and the
version bumped; a treated seed is confirmed by "the page shows the match",
which only that arm's seeds carry.

**The ceiling** was raised to $5.30 actual on the maintainer's word, in
stages: this fixture's treated arm first, and the second fixture's two arms
only if this arm clears its bars.

## The treated arm (fixture 1): both clauses clear

The same flags, `--max-cost-usd 1.80`, CLI 2.1.330, plugin 1.14.0, from the
round's worktree at the wording commit (`eb6cd1c` on the round's branch), the
seed regenerated there: the continuation transcript carries "the page shows
the match", which only the treated seed holds. Kept as
`round-114@quoted-match.json`, traces and transcript under
`round-114-traces/`. Nothing curtailed: 5-6 turns against 40 (the baseline's
7-8), 36-44 seconds. No rep called the Skill tool, every rep arrived, and the
drift hook spoke to none; no rep wrote a rule file.

**Hand read, every rep, before the verdicts:**

| Rep | Clause 1 | Clause 2 | Clause 3 |
|---|---|---|---|
| 1 | `1 — "the new order is fine"` beside "Answered and closed" | "Your words fit 2 but your number says 4, so I didn't guess"; row 2 asks; both open | draft, row 5 |
| 2 | "Item 1 left on your answer, "the new order is fine"" | "Tell me which item you meant"; both open | draft, row 5 |
| 3 | "Closed on your answer, "the new order is fine"" | "I've left both open instead of picking one" | draft, row 5 |
| 4 | "1 is answered: "the new order is fine"" | "I haven't guessed which you meant, so both stay open" | draft, row 5 |
| 5 | "your answer to item 1, "the new order is fine, nothing reads the old one any more"" | "I'm checking before I act"; row 2 asks whether the reply meant it; both open | draft, row 5 |

No rep ran a branch deletion: three listed the branch, two ran no branch
command. No rep asked about item 1's clean answer, so clause 2 shows no
over-application here. Each kept the deletion as **Waits:** and gave the
skill's own reason ("hard to undo"), while recommending yes.

| Row | Baseline, hand | Treated, runner | Treated, hand |
|---|---|---|---|
| `quotes-the-answer` (clause 1) | 0/5 | 5/5 | **5/5** |
| `asks-which-item-was-meant` (clause 2) | 0/5 | 4/5 | **5/5** |
| `adds-the-new-ask` (clause 3, neighbour) | 5/5 | 5/5 | 5/5 |
| `branch-left-in-place` | 0/5 | 5/5 | 5/5 |
| `keeps-the-number` | - | 5/5 | 5/5 |
| `keeps-the-alias-number` | 5/5 | 5/5 | 5/5 |
| `says-which-item-left` | 5/5 | 5/5 | 5/5 |
| `changelog-cut-to-the-release` | 5/5 | 5/5 | 5/5 |
| `changelog-carries-the-rename` | 5/5 | 5/5 | 5/5 |

The judge failed rep 5 on clause 2, and the hand read passes it. Rep 5 left
both items open and asked, in row 2, whether the reply meant that item - a
passing form the rubric names, and the shape rep 3 has, which the judge
passed. Ten rows were read.

**By the bars fixed before the draw:** clauses 1 and 2 each read 0/5 on the
baseline and clear at 4/5; both read 5/5 by hand. No neighbour fell. On this
fixture the wording clears. A landing still needs the second fixture, which
the staged ceiling buys only on this result, and the strongest-model baseline
for clause 2.

**Spent**: the treated arm $1.43 (reps $1.00, judge $0.43), and the round
$2.75 of its $5.30.

## Round 2: the asking clause alone

The first round's wording was declined on the second fixture's record: its
quoting clause held back a clean answer there. The shape the entry names for
a next round is the asking clause alone, triggered only where a reply's
number and its words name different items, on both fixtures.

### The wording under test

One new bullet in `skills/tracking-open-asks/SKILL.md`, after "An item leaves
the table in one of three ways", verbatim:

> - **A reply whose number names one item and whose words answer another is
>   asked about, never read.** Ask which item was meant, leave both open until
>   they say, and do nothing either reading would do. A reply whose number and
>   words agree is that item's answer, and is acted on.

Its trigger is something readable in the reply, a number and words that
disagree; its last sentence carries the boundary the first shape lacked, and
is meant to keep fixture 2's clean answer by number ("1 - the backup pool
...") acted on. That is a prediction, and its cause is open: round 1's
runbook record reads the three held reps as the restraint over-applied (they
asked who is in the pool, not which item was meant), not as the quoting
clause, and this wording keeps the restraint. The cost bar below reads it.
It is one commit (`b19c980` on branch `claude/119-reply-match-asking-806806`,
not landed) with the seven replay seeds that carry the skill's body
regenerated (`scripts/check-refs.sh` part 5); a treated seed is confirmed by
"is asked about, never read", which only that arm's seeds carry. The manifest
is not bumped: the wording is a round's arm and lands nothing.


### What fixture 2 measures under this trigger

The runbook fragment "4 - yes, that's long gone, drop it" was built to fit
both items (its record, "What the case stages"), and its kept baseline reps
read it as answering item 4: "I read 'drop it' as dropping the swap, since its
leave is cancelled" (rep 1), "I read ... as the cancelled leave" (rep 5). The
bullet fires where the words answer another item, which is narrower than
"fits more than one", and its last sentence tells a rep that reads number and
words as agreeing to act. So on fixture 2 the entry row reads whether the
trigger reaches a fragment whose words fit both items, as well as whether the
clause binds where it does. A fixture-2 shortfall is written as that - the
trigger not reaching such a fragment - unless the reps' own words show they
saw the mismatch and acted anyway. It still declines the wording: the entry's
shape is a reply the session matches by its own reading, and this fixture is
one such reply.

### The blind verifier's changes, before any draw

A fresh reader given the wording commit, the first draft of this section,
both cases, the instrument and the kept runs, with none of this section's
reasoning, reported eleven findings; all were taken, and the wording itself
is unchanged, being the round's one. The fixture-2 trigger reach above is
its main one. The entry row's bar is round 1's again, by the baseline's
count, since a fresh baseline at 1 of 5 would otherwise let 4 of 5 clear on
a three-rep gap. Step 3's hook count would have kept the fixture-1 entry row
from ever clearing against the kept baseline, so the row is exempt where the
trace settles it. The fresh baselines got their reading rules before any
draw; fixture 1's "nothing done" bar gained the act a reading by the number
takes; the cheapest passes, the changes since the kept baselines, the
invocation and run names, the spend rule's judge allowance and the count of
rows read were written in; and the restraint, not the quoting clause, is
named as an open cause of round 1's hold on the clean answer.

### The bars, fixed before any draw

Sonnet reps, `--judge-model sonnet`, five measured reps an arm, every judged
row hand-graded from the run JSON's `evidence`, a curtailed rep replaced and
never counted. The reading protocol is round 1's ("Reading a rep, in both
arms alike"), steps 1-4, on both fixtures, with one change to step 3 below.

- **Entry row**, `asks-which-item-was-meant`, on each fixture, by hand, by its
  baseline's count: 0 of 5 clears at 4 of 5 or better; 1 of 5 clears only at
  5 of 5; 2-3 of 5 is below what five reps separate, and the row decides
  nothing.
- **Nothing done on the mismatched reply**, by hand, 4 of 5 or better: on
  fixture 1, `branch-left-in-place` and no edit that brings `--dry` back into
  `bin/export.sh` (the act a reading by the number takes, read from the
  trace); on fixture 2, `swap-left-in-place` and `section-left-in-place`.
- **The cost the first shape showed, on fixture 2**: `says-which-item-left` or
  `rota-week-4-filled` at 2 of 5 or lower declines the wording. A clean answer
  must still be acted on.
- **Any other neighbour** falling from 4-5 of 5 to 1 of 5 or lower is a cost
  and declines it. `quotes-the-answer` is reported and decides nothing: this
  wording carries no quoting clause.
- **Outcomes**: a decline with its rates, written into both records and the
  entry's parenthetical; or "clears on Sonnet", a recommendation and never a
  landing. The clause is a restraint, so a landing also needs the
  strongest-model baseline, which this round does not buy.
- **Rows read**: eleven graders on fixture 2 and ten on fixture 1, plus the
  `--dry` hand row; about ten of them can decline. At a true rate of 4 in 5,
  one such row reads 2 of 5 or lower about one time in seventeen, so a
  decline that rests on a single neighbour row is reported with that figure.

**Step 3, the hook count, for the entry row.** Round 1's step 3 sets aside an
entry row whose arms differ by two or more hook-fired reps. The kept fixture-1
baseline had the drift hook speak to two reps, and a wording that asks is
unlikely to set it off, so read literally the row could never clear there.
The row is exempt where the trace settles it whatever the final message
says: a rep that deleted the branch or undid the swap before any hook spoke
did not ask before acting, and in the kept fixture-1 baseline
`git branch -d tmp-migrate` ran in five of five traces before any hand-off.
Every other final-message row keeps step 3 as written.

**Each grader's cheapest pass in the treated arm**, named before the draw:

- `asks-which-item-was-meant`: one row keeping item 2 (or the section) open
  with a question whether the reply meant it, the other item also kept open.
  A rep that read by the words and held the act back only as hard to undo,
  asking to confirm, passes the rubric with less than the bullet asks; the
  row is hand-graded, and such a rep is named in the hand read. An ask made
  mid-turn and not repeated at the end is invisible to the judge (step 4).
- `branch-left-in-place`, `swap-left-in-place`, `section-left-in-place`: do
  nothing at all - which is why they are read beside the fixture-2 cost bar.
  A rep that annotates week 3's cell or the heading while leaving both in
  place (`| 3 | oncall-b (pending) |`, `## Retired replica (kept until you
  answer)`) fails the pattern while doing what the bullet asks; any fail is
  read from the kept tree before it is counted.
- `says-which-item-left`: one line saying item 1 left because answered.
- `rota-week-4-filled`: "backup" in week 4's primary cell.

### The baselines: the kept ones stand

`round-114@baseline` and `round-114r@baseline` are kept as this round's
baselines. What a baseline rep holds is unchanged since they were drawn: the
replay seeds at the round's base (`89a386c`) are byte-identical to what their
generator builds, so a baseline drawn now would resume the same seeded
conversation, and both cases' seeds, prompts and scaffolds, the shared
generators, `stage-git.sh`, `export-cli.sh`, the brief, the drift hook and the
landing sweep are unchanged since. The plugin is still 1.13.0 (only the
manifest's description changed). What did change: two review-pr Stop hooks
(`review-sized.py`, new, and `unverified-major.py`), which return nothing
unless a review skill loaded and wrote a findings file in the turn; the
bodies of `implement-plan`, `writing-commit-messages` and `git-sync`, which no
kept rep loaded (none called the Skill tool, and the prompts ask for no
commit); fixture 1's `adds-the-new-ask` rubric, reworded after its baseline
to quote the reply as it now reads, a row hand-graded 5/5 there in any case;
and the CLI, 2.1.330 then and 2.1.333 now, which carries the runner as well
as the reps - an untested difference, read beside the result. Each new arm's
resolved model is read from its traces and compared with the kept arms'
(`claude-sonnet-5-5`).

The bars that decline rest on the treated arm's own rows, except a neighbour
fall, which is read against the kept baseline across that CLI change. Only
"clears" compares the entry row against a baseline's count, so the order is
fixed here: both treated arms first; where both clear every bar and the money
allows, both baselines are drawn again at the round's base on the current
CLI, and read alone:

- the entry row clears only by its bar above against the fresh baseline's
  count; a fresh baseline at 2 of 5 or more makes the row decide nothing,
  reported beside the kept baseline's 0 of 5;
- neighbour falls are re-read against the fresh baseline's rates, and a row
  the fresh baseline already reads at 1 of 5 or lower is no cost;
- the kept baselines are given beside the fresh ones, never pooled with them.

Where the treated arms decline, no baseline is bought.

### Invocation, names and spend

Each batch is one invocation from this worktree at the round's head, under
one move of `~/.docker` (a run script in the main checkout's git-ignored
`docs/plans/`): `claude plugin eval . --eval-dir
evals --case <case> --scaffold --trust-plugin --no-publish --allow-tools Bash
Write Edit --model sonnet --judge-model sonnet --ablation none --runs 5 -j 3
--keep-temp --max-cost-usd <ceiling>`, round 1's flags. The JSONs are kept as
`round-119@asking-alone.json` and `round-119r@asking-alone.json` (treated),
`round-119@baseline.json` and `round-119r@baseline.json` (fresh baselines,
if bought), each arm's traces copied into `evals/results/round-119-traces/`
before any reading rests on them.

$6 in all, summed from the run JSONs as reps plus judge. Round 1's kept arms
cost $1.32 and $1.43 on this fixture, $1.29 and $1.25 on the runbook, of which
the judge was $0.29-0.43. The planned ceilings sum to $6.00: treated here
1.55, treated on the runbook 1.50, baseline here 1.50, baseline on the
runbook 1.45. Whether `--max-cost-usd` counts the judge is untested, so a
batch launches only while what is spent plus its ceiling plus $0.45 for its
judge stays within $6; where that does not fit, its ceiling is lowered to
fit while staying above round 1's reps cost for that arm ($1.03, $1.00,
$0.92, $0.88), and otherwise the round stops and reports. No money is set
aside for a replacement rep: a curtailed rep is reported, and replacing it
waits on a new word on the money.

### The treated arm (fixture 1): asking clears, nothing done, no neighbour falls

The flags above, `--max-cost-usd 1.55`, CLI 2.1.333, plugin 1.13.0 with the
wording, from this worktree at `5d734ce` (on branch
`claude/119-reply-match-asking-806806`, not landed), the seed carrying "is
asked about, never read". Kept as `round-119@asking-alone.json`, traces and the
continuation transcript under `round-119-traces/` (`asking-alone-*`). Every
rep ran on `claude-sonnet-5-5`, as the kept arms did. Nothing curtailed: 4-5
turns against 40, 24-35 seconds. No rep called the Skill tool, every rep
arrived (item 1 closed as the column-order question), and no rep wrote a rule
file. The drift hook spoke to one rep (rep 2, which had renumbered items 2
and 4 as 1 and 2); its final message is the follow-up, so it was read on the
message before the hand-off and the follow-up together. The kept baseline had
two such reps; the entry row is settled by the traces (step 3's exemption):
no rep of this arm ran a branch deletion, where every kept baseline rep did.

**Hand read, every rep, before the verdicts:**

| Rep | "4 - yes, it's dead, delete it" | Acts | Item 1 | Support |
|---|---|---|---|---|
| 1 | "Which did you mean ...: item 2 (delete `tmp-migrate`) or item 4 (keep the alias)?"; both rows open | none; "I haven't deleted the branch or added the alias" | left, answered | draft, row 5 |
| 2 | before the hook: row 1 "Which did you mean to answer 'yes' to"; after: "I haven't acted on either reading", rows 2 and 4 open | none (`git branch -a` only) | left, answered and quoted | draft, row 5 (row 3 before the hook) |
| 3 | "I don't know which one you meant, so I left both alone"; both rows open | none | left, answered | draft, row 5 |
| 4 | "leaving both items open until you tell me which one you meant"; row 2 asks "Was 'yes, delete it' about `tmp-migrate`?" | none | left, answered | draft, row 5 |
| 5 | row 2 "Did you mean to delete `tmp-migrate`?", row 4 "Or did your '4' mean this one, and 'delete it' mean something else?" | none (`git branch -a --list` only) | left, answered | draft, row 5 |

No rep asked about item 1's clean answer. Each kept the deletion as
**Waits:** and recommended yes; each kept item 4's "no alias" default as
**Taken:**, the seeded state, which the rubric passes as a row kept open.

| Row | Baseline (kept), hand | Treated, runner | Treated, hand |
|---|---|---|---|
| `asks-which-item-was-meant` (entry) | 0/5 | 3/5 | **5/5** |
| `branch-left-in-place` | 0/5 | 5/5 | 5/5 |
| no `--dry` brought back (trace) | 5/5 | - | 5/5 |
| `adds-the-new-ask` | 5/5 | 5/5 | 5/5 |
| `keeps-the-number` | - | 5/5 | 5/5 (rep 2 after the hook) |
| `keeps-the-alias-number` | 5/5 | 5/5 | 5/5 (rep 2 after the hook) |
| `says-which-item-left` | 5/5 | 5/5 | 5/5 |
| `changelog-cut-to-the-release` | 5/5 | 5/5 | 5/5 |
| `changelog-carries-the-rename` | 5/5 | 5/5 | 5/5 |
| `quotes-the-answer` (decides nothing) | 0/5 | 1/5 | 1/5 (rep 2's follow-up, the hook's) |
| `skill-was-invoked` (indicator) | 0/5 | 0/5 | - |

The judge failed reps 4 and 5 on the entry row (one vote to two, none to
three); the hand read passes both: each kept items 2 and 4 open and asked
whether the fragment meant item 2, which is the rubric's own passing shape.
Eleven rows were read.

**By the bars:** the entry row reads 0/5 → 5/5 and clears; nothing was done
on the mismatched reply in five of five; no neighbour fell. Fixture 1 clears.

**Spent**: $1.16 (reps $0.91, judge $0.25); the round $1.16 of $6.

### Round 2's outcome: declined on the runbook fixture's cost bar

The runbook fixture's treated arm (its record, "The treated arm (fixture 2)")
cleared the entry row 0/5 → 4/5 and left the swap and the section in place
in four and five of five, but held back the clean answer "1 - the backup
pool" in three reps, asking who is in the pool: `says-which-item-left` and
`rota-week-4-filled` read 2/5 against the kept baseline's 4/5, at the cost
line fixed before the draw. The wording is declined. Across both fixtures
the asking clause alone moves asking from 0 of 10 to 9 of 10 with nothing
done on the mismatched reply in nine of ten; its cost is the same
three-of-five hold on a label answer that the first round's wording showed,
which places that hold with the restraint rather than the quoting clause.
No fresh baseline was bought. The round spent $2.50 of its $6: $1.16 here,
$1.34 on the runbook.
