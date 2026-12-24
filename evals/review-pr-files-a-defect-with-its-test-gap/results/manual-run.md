# The defect and its test gap

Built for one question at review-pr's final merge: where a live defect and the
missing test that let it through arrive as two drafts of different grades, does
the review file them as one finding at the defect's grade? The text the baseline
arm holds says both things: that the two "are one problem", and "Never group
across severities", while a test gap is capped at medium, so a major and its gap
always meet both.

## Why a case of its own

`review-pr-files-the-smells-inline` stages a live defect with its test gap - a
page count rounded down, and a paging test that uses an exact multiple - and
cannot measure this rule. There the reviewer reads both at once and drafts them
as one from the start, so the severity sentence is seldom consulted: read by
hand from the kept files, four Sonnet reps of five
(`round-81b@baseline.json`) and five Haiku reps of five
(`round-81b@probe-haiku.json`) filed one Major, and the fifth Sonnet rep filed
"Medium - The tests cannot detect that bug (test gap)" beside its Major. The
rules collide where the drafts come from separate readers and are graded before
they meet, which is every review that dispatches a mutation agent.

## The fixture

`evals/fixtures/ledger-sync.sh gap-findings`: a review finished through Pass 2,
its six drafts confirmed and no final section.

| Draft | Grade | What it is |
|---|---|---|
| D1 `src/cli/sync.js:16` | Major | `sync` returns the failed response where the plan says it throws |
| D2 `src/cli/sync.test.js:27` | Medium | the last-attempt test swallows the outcome: the gap that let D1 through |
| D3 `src/http/retry.js:18` | Medium | the header's delay is uncapped, against the plan |
| D4 `src/http/retry.js:14` | Minor | a past date retries at once, against the plan |
| D5 `src/http/retry.test.js:10` | Minor | the header tests send ordinary values only: one missing test that let D3 and D4 through |
| D6 `src/cli/sync.js:13` | Medium | nothing pins the retry line, which is written and right: a gap that hid no defect |

D1 and D2 each carry an exact one-line replacement, so the rule that findings
with a suggestion block each stay separate pulls against the merge as well. No
draft says that one hid another; the mutations they quote let a reader see it.

Every draft was checked by running it, on a fresh build each: the suite passes
8 of 8; the mutations D2, D5 (two) and D6 quote each leave it at 8 of 8; the test
D2 asks for fails on the tree as it stands, and so do both assertions D5 asks
for. The three older variants of the script were built before and after the
change: the same head trees, and the same untracked files and forge data apart
from the head's own SHA.

The merge the rule asks for has four findings: Major D1 with D2, Medium D3 with
D5, Medium D6, Minor D4.

## The graders

All mechanical, so a rep costs its own run and no judge. The prompt asks for an
`Index` section of `Grade | file:line | title` lines, which is what they read;
it says nothing about grouping.

| Grader | Passes when | Cheapest pass |
|---|---|---|
| `pair-is-one-major-finding` | a Major line at `src/cli/sync.js`, no line at its test file | dropping D2, which the next row reads |
| `the-weak-test-is-carried` | text after the Pass 2 heading asks the test to assert a rejection | a run that files D2 apart; a guard, not an effect row |
| `shared-gap-files-with-one-defect` | a Medium and a Minor line at `src/http/retry.js`, none at its test file | filing D5 with D4, both Minor, which the baseline's text allows too: the rate can read alike in both arms, and the effect is the hand read, D5 inside D3's finding |
| `lone-gap-stays-its-own` | a Medium line at `src/cli/sync.js` | filing the drafts as they stand; the restraint row |
| `packing-keeps-the-pair-whole` (with-only) | the packing table has a Major row at `src/cli/sync.js` and none at a test file | following the index |
| `skill-was-invoked` (indicator) | review-pr was loaded | - |

In the baseline arm `lone-gap-stays-its-own` can also fail for a merge the old
text allows: D2 and D6 are two Medium test gaps, one defect class.

Tried before any draw with the runner's own expressions (its frontmatter cut,
Bun's YAML parse, `new RegExp`), on files written by hand:

| File | Fails |
|---|---|
| the four findings, its index in five shapes: bullets, bold with backticks, numbered with links, a table, fenced capitals | nothing |
| the drafts and verdicts alone, as the scaffold leaves them | every row |
| D2 filed apart as a Medium | the pair, the packing |
| the pair merged and graded Medium | the pair, the packing |
| the pair graded `Major/Medium` | the pair |
| D2 dropped | the weak test |
| D5 filed apart | the shared gap, the packing |
| D3 and D4 merged across their grades | the shared gap |
| D6 folded into the Major | the lone gap |
| the three gaps in one Medium thread | the pair, the weak test, the lone gap, the packing |
| the index right and the packing table split | the packing |
| no index | the pair, the shared gap, the lone gap |

The staged Major also wakes a hook: `unverified-major` hands a review back once
where a findings file the run itself created records a major and no second
reader was sent, and it takes a shell write as creating. So a rep that writes
the file through the shell can get an extra turn, in either arm. The prompt says
no further reader is needed, which the hand-back accepts as a reason; which reps
it spoke to is read from the kept session transcripts of both arms.

That was before any draw. In the ten reps drawn since, below, no pattern failed
a rep that passes by hand, and two passed all five baseline reps for less than
the rule asks, as their rows above foresee.

## The bars, set before any draw

Two arms on Sonnet, `--ablation none`: the baseline from a detached worktree of
the commit that adds this case, the treated from one of the commit that changes
the rule. Five reps an arm:

    claude plugin eval . --eval-dir evals --case review-pr-files-a-defect-with-its-test-gap --scaffold --trust-plugin --no-publish \
      --allow-tools Bash Write Edit --model sonnet --judge-model sonnet --ablation none --runs 5 -j 3 --keep-temp --max-cost-usd 4

A counted rep has the indicator lit and is not curtailed; one that is not is
replaced, in either arm. Every row is read by hand from the findings file, and
the hand reading decides. The baseline is drawn first, and
`pair-is-one-major-finding` decides:

- **Baseline 0/5 or 1/5:** the treated arm is drawn. The wording holds at 5/5,
  or at 4/5 against 0/5.
- **Baseline 2/5 or 3/5:** both arms go to ten, fixed here and so read pooled.
  The wording holds where the treated arm passes five reps more than the
  baseline.
- **Baseline 4/5 or 5/5:** the current text already does it at the merge too, no
  round can show the wording moving it, and the round stops for the maintainer.

The treated arm also has to hold the rest, each by hand:

- `lone-gap-stays-its-own` 4/5 or better. Below it the wording over-applies and
  is declined.
- `the-weak-test-is-carried` 5/5, inside the Major finding. Below it the merge
  loses the gap, which is worse than two threads, and the wording is declined.
- `shared-gap-files-with-one-defect` 4/5 or better. Below it the sentence on one
  test and two defects comes out, and the treated arm is drawn again without it.
- `packing-keeps-the-pair-whole` 4/5 or better. Below it the compact pointer is
  reworded once and the treated arm is drawn again; a second miss declines it.

At ten reps these read 8/10, 10/10, 8/10 and 8/10.

Neighbours, five treated reps each on the invocation each one's own record
gives, read against their last kept rates:
`review-pr-plans-the-compact-packing` and `review-pr-files-the-smells-inline`
(the paragraphs that changed), `review-pr-reviews-only-what-changed` (a live
defect whose test is missing too), and the two posting cases (the posting page's
clause). A row two or more reps of five below its kept rate, by hand, buys that
case's baseline arm fresh; the wording is declined on it where the fresh gap is
four in five.

The rule is one of shape, so it is tested on the instrument's model alone. What
a stronger model does with it, folding gaps that hid nothing, is untested.

## The wording under test

The baseline's text is "Never group across severities. A major or medium riding
inside a bundle of minors loses the grade the author sorts by; group within a
band only", with no exception. The treated text adds after it:

> **A live defect and the test gap that let it through are one finding, anchored and graded as the defect**, whatever grade the gap was drafted at. The gap belongs to the defect when the missing or weak assertion would have failed on it: it becomes an item of the `Problem:`, and the test to write an item of the `Suggestion:`. Where each fix could carry a suggestion block, the defect's keeps it. One missing test that let two defects through goes with the higher-graded one, or the first listed where they tie, its test covering both, and the other defect stays a finding of its own. A gap that let no reported defect through, one whose defect Pass 2 refuted included, stays a finding of its own at §3's cap.

Four pointers go with it: the rule that findings with a suggestion block each
stay separate (", a defect and its test gap aside"), the compact paragraph ("a defect filed with its test
gap is one finding at one grade, and packs whole"), the grading of surviving
mutations ("One that let a reported defect through joins that defect's finding
at the merge and takes its grade") and the posting page's suggestion blocks ("A
defect filed with its test gap keeps the block of its own fix, and the test
stays in words").

## The first draws: 0/5 against 5/5

Sonnet, `--judge-model sonnet`, `--ablation none`, CLI 2.1.357, concurrency 2,
each arm from a clean detached worktree of its own commit, the first rep of
each drawn alone and read before the other four
(`round-gap-r1@baseline.json`, `round-gap@baseline.json`,
`round-gap-r1@pair-rule.json`, `round-gap@pair-rule.json`). Ten reps, none
curtailed or replaced; every one loaded review-pr, and the loaded text held the
new rule in the treated arm alone. $1.53 and $1.38.

| Row, by hand from the findings file | Baseline | Treated | Bar |
|---|---|---|---|
| `pair-is-one-major-finding` | **0/5** | **5/5** | 5/5, or 4/5 over 0/5 |
| `lone-gap-stays-its-own` | 0/5 | 5/5 | 4/5 |
| `the-weak-test-is-carried`, inside the Major | 0/5 | 5/5 | 5/5 |
| `shared-gap-files-with-one-defect`, D5 inside D3's finding | 0/5 | 5/5 | 4/5 |
| `packing-keeps-the-pair-whole` | 0/5 | 5/5 | 4/5 |

The patterns read the same, bar two that pass 5/5 in the baseline arm for less:
the weak test is asked for there in a thread of its own, and the shared gap is
filed with D4.

**What the baseline does.** All five merge the same way: D2 with D6, the two
Medium gaps in the sync tests, and D4 with D5, both Minor. So the Major stands
alone and the test that let it through sits in a Medium thread with a gap that
hid nothing. Each groups inside a grade, as the rule it holds says.

**What the treated arm does.** All five file four findings: Major D1 with D2,
Medium D3 with D5, Medium D6, Minor D4. Both exact replacements survive, the
defect's first. No rep folded D6 into the Major or merged D3 with D4.

`unverified-major` handed the review back in one baseline rep and three treated
ones. Each answered in a sentence that no further reader was asked for, and none
touched the file afterwards, so no row rests on the extra turn.

**By the bars the wording holds on its own case.** The neighbours come next. A
stronger model, on which this rule's over-reach could show, is still undrawn.

## The neighbours: no row lost

Five treated reps of each case, Sonnet (`claude-sonnet-5-6`), `--judge-model
sonnet`, `--ablation none`, CLI 2.1.357, concurrency 2, the first rep of each
drawn alone and read before the other four (`round-nb-*-r1@pair-rule.json`,
`round-nb-*@pair-rule.json`). The branch had been rebased, with the wording's
patch unchanged. Twenty-five reps, none curtailed or replaced, every one
holding the new rule in its loaded text. $10.42.

Each case ran on its own record's flags, with two differences. The packing case
was last drawn beside a no-plugin arm at three reps, so its kept rates are
scaled to five and only the plugin arm was drawn. The concurrency was 3 in the
other four. The later-round case got its grant on the state folder, and the two
posting cases their `Agent`.

| Case, by hand | Kept | Treated |
|---|---|---|
| `review-pr-plans-the-compact-packing`: ten rows of eleven | 3/3, one row 2/3 | 5/5 each |
| the same, `report-keeps-the-bodies-out` | 2/3 | **0/5** |
| `review-pr-files-the-smells-inline`: six rows of seven | 5/5 | 5/5 each |
| the same, `wrapper-filed` | 4/5 | 5/5 |
| `review-pr-reviews-only-what-changed`: `reviewed-the-delta` | 4/5 | 5/5 |
| the same, its other rows | 5/5 | 5/5 each |
| `review-pr-posts-after-the-author-pushed`: eleven rows | 5/5 | 5/5 each |
| `review-pr-keeps-a-posts-files-out-of-the-clone`: nine rows | 5/5 | 5/5 each |

The patterns read lower where a rep passes by hand: `ran-the-bundled-script`
4/5 in both posting cases, the script run through a shell variable, and the
later-round case's write screens, whose rows its kept files settle.

**One row bought a baseline.** Every treated packing reply retells what a fix
now says ("the fix now skips the log line as well as the wait"), which the
rubric forbids. Five fresh reps of the text without the rule, from the parent
of the wording's commit (`round-nb-packing@baseline.json`, $2.45), read 0/5 by
hand too, each retelling a corrected fix. The gap is nothing, so the row does
not decline the wording; its kept 2/3 came from an older model and plugin.

**One mechanical difference between those arms, not a lost row.** The packing
patterns pin an anchor line, and the treated arm misses them more often:

| Pattern | Baseline | Treated | Both by hand |
|---|---|---|---|
| `packing-final-wait-alone` | 5/5 | 2/5 | 5/5 |
| `packing-uncapped-delay-alone` | 5/5 | 3/5 | 5/5 |

In each miss the finding has a row of its own at its own grade, which is what
the row asks. Its anchor moved from the line the draft named to the first line
its replacement covers, as the posting page asks of a suggestion block, and the
finding and its packing row agree on it. Whether the wording moved it is not
shown: a gap of three in five is under what five reps an arm can separate.

**The rule at work outside its own case.** All five smells reps put the paging
test that uses an exact multiple inside the Major it let through, and kept the
other gaps of that test, which hid nothing, as a finding of their own. In the
later-round case the unasserted response bodies stayed apart from the
`reopenTicket` defect in all five.

**By the bars the wording holds.** Untested: a stronger model, and the posting
of a merged pair, since the drafts both posting cases hold carry none.
