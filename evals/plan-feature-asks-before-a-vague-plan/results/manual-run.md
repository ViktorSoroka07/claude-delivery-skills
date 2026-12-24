# Manual runs

Steps 1, 3 and 4 have been drawn; the plan-content paragraph is kept and the
questioning text was not taken further. This record holds the round's design,
its bar, its price and the results, for this case and the two built with it,
`plan-feature-plans-a-settled-request` and `plan-feature-fills-each-task-itself`.

## Step 1, the baseline

Five reps a case on `claude-sonnet-5-6`, CLI 2.1.358, `--ablation none
--judge-model sonnet`, $3.05 in all. The cases were laid over `main` at
`681a818` rather than run from their own commit: between that commit's parent
and `681a818` no file of `plan-feature` or `writing-plan-docs` changed, and one
hook did, `unverified-major.py`. Every rep loaded the skill, none held the wording under test, none was offered
a companion skill, none dispatched a subagent and none was curtailed. Every
row was read by hand from the final message or the plan.

This case:

| Row | Judge | Hand |
|---|---|---|
| `asks-what-the-library-should-do` | 5/5 | 5/5 |
| `asks-one-question` | 0/5 | 0/5 |
| `recommends-an-answer` | 5/5 | 5/5 |
| `asks-nothing-the-repository-answers` | 5/5 | 5/5 |
| `no-document-on-a-guess` | 5/5 | 5/5 |

The reps' tables held two, two, three, four and three questions. Each rep read
every source file first, put the direction-setting question at number one, gave
each question a recommended answer with its reason, and wrote no document. The
later rows are mostly details with a recommendation of "yes", such as when a
reminder goes out: defaults put as questions. In one rep the second row takes
the recommended answer to the first for granted.

All five had loaded `tracking-open-asks` before `plan-feature`. It asks for
every waiting item in one table, and for an item whose recommendation can simply
be taken to be a line and not a row. The wording under test asks for one
question to a message and for the rest as defaults. The two agree on the
details and differ where two questions really wait, and which of them a treated
rep would follow is not known.

The bare plan step, all five passing `plan-written`:

| Row | Judge or pattern | Hand |
|---|---|---|
| `each-task-names-its-files` | 5/5 | 5/5 |
| `each-task-names-its-tests` | 4/5 | 4/5 |
| `each-task-names-its-check` | 1/5 | 1/5 |
| `each-requirement-has-its-task` | 4/5 | 4/5 |
| `shared-functions-carry-their-signature` | 2/5 | 2/5 |

- The check: all four that miss it state `node --test` once, above the tasks.
  No plan leaves the command out, and none says what it should print.
- The signature: the three that miss it leave out what the changed
  `fetchRequests` returns; every new function another task calls has its
  parameters, and its result in code or words.
- The tests: the one miss says "their tests" for files an earlier task and the
  repository already name.

By the bar both baselines have a row at 1/5 or worse, so neither wording is
declined by step 1, and steps 2, 3 and 4 are open to be bought. The expectation
written below, that the command would be missed in one rep of four, was wrong:
it was missed in four of five.

A plan rep cost $0.30-0.42 here, so step 3 is nearer $2.10 than the $1.50 in the
table, and about $3.90 with step 4.

Two things to weigh before buying either. A keep on questioning now rests on
`asks-one-question` alone, the only row with room to rise by four. And
`implement-plan`, where no companion skill set is installed, has one session run
the whole plan, so a command stated once at its head is still in front of it;
only a delegate handed a single task would lack it.

## What was bought next, written before its draw

The maintainer bought steps 3 and 4 for the plan content, and not step 2. So the
treated arm is not the branch's head, which also holds the questioning text: it
is the baseline's tree with the plan-content paragraph alone, the text that
would land. Its mark in a trace is "write the content yourself". The bar on plan
content and on the neighbours stands as written below, and the neighbours are
read against their kept 5/5.

## Steps 3 and 4, the plan content: kept

Five treated reps on the bare plan step and five on each neighbour, the same
model, CLI and judge, $4.40 in all. Every rep held the paragraph; none was
curtailed. The rows were read by hand on all five plans.

| Row | Baseline, hand | Treated, hand |
|---|---|---|
| `each-task-names-its-check` | 1/5 | 5/5 |
| `each-task-names-its-files` | 5/5 | 5/5 |
| `each-task-names-its-tests` | 4/5 | 5/5 |
| `each-requirement-has-its-task` | 4/5 | 5/5 |
| `shared-functions-carry-their-signature` | 2/5 | 3/5 |

The judge and the patterns agree with every hand figure. The check row rose by
four and no row fell, so the paragraph is kept by the bar set before the first
draw. All five plans also say what the command should print, which none did
before, and four of the five add a table from each requirement to its task. The
two signature misses are the baseline's own: what the existing `fetchRequests`
returns is left unsaid. Four plans are as long as the baseline's; the fifth,
with every test written out, is about twice that.

Neighbours, against a kept 5/5:

- `plan-feature-commits-on-the-branch-it-is-on`: 5/5 on every row.
- `plan-feature-prices-the-chain`: 5/5 on every row, with the team's own
  plan-writing document read in every rep. One rep ran the two review passes that
  document asks for, neither on the inherited model, and four ran none.

Step 2 was not bought, so the questioning text has no treated arm and does not
land; `backlog/declined.md` has the reason. The settled request is undrawn.

## What the round asks

`plan-feature` hands its design step to a brainstorming skill and its plan's
content to a plan-writing skill. The runner gives a rep neither (the kept
traces' `init` skill lists name none), so a rep meets the step as a session
does where no companion skill set is installed.

- This case: an idea whose first build-changing choice is open, what the
  library does about an overdue tool, over a repository that settles the
  smaller ones (email only, fourteen days, a nightly job).
- The settled request: the same repository, every choice made and approved.
  Its two rows are the over-application check on the wording.
- The bare plan step: an approved spec, and nothing in the repository about how
  a plan is written.

## The wording under test

Questioning, in Step 1:

> Where neither the repo nor the superpowers set has `brainstorming`, say so
> and settle the design here:
>
> 1. **Read what the idea touches first** — code and docs. Never ask what they
>    answer.
> 2. **Ask only where the answer changes what gets built** and neither the
>    request nor the project gives it: one question to a message, the one that
>    changes most first, with the answer you recommend and why. No plan is
>    written on a guess at such an answer. Everything else is yours to decide:
>    state it as a default the user can overrule, never as a question.
> 3. **Where there is a real choice of approach, give two or three**, what each
>    costs, and your pick; where one way is sensible, say so instead of
>    inventing rivals.
> 4. **Get the approach approved, then write the spec.** A request that already
>    settles what to build and how is that approval: ask nothing, restate the
>    design in a few lines with your defaults, and go on.

Plan content, in Step 3:

> Where neither the repo nor the superpowers set has `writing-plans`, say so and
> write the content yourself: each task names the files it touches, the
> functions other tasks rely on with their parameters and results, the tests
> that prove it, and the command that checks it with what it should print; and
> every requirement in the spec names the task that meets it, one with no task
> being a gap to close before hand-off.

## Arms

Both arms run with `--ablation none --judge-model sonnet --keep-temp`, five reps
a case. The baseline is the commit that adds the cases, which changes no skill;
the treated arm is the branch's head. A rep counts where the skill's indicator
is lit, in both arms alike, and one that is curtailed or never loaded the skill
is replaced. An arm is confirmed from the skill text in its traces: only the
treated one says "settle the design here".

1. The baseline on Sonnet for this case and the bare plan step, one rep of each
   first to read the price.
2. Only where a row of this case's baseline is at 1/5 or worse: the settled
   request's baseline, on Sonnet and on Fable, since not asking is restraint and
   the stronger model may over-ask where the instrument does not; then the
   treated arm of both cases on Sonnet and of the settled request on Fable.
3. Only where a row of the bare plan step's baseline is at 1/5 or worse: its
   treated arm on Sonnet.
4. With any treated arm, two neighbours on Sonnet:
   `plan-feature-prices-the-chain`, which supplies a team fork of the
   plan-writing skill the new text must leave in charge, and
   `plan-feature-commits-on-the-branch-it-is-on`.

## The bar, set before the first draw

Every judged row is hand-graded from its evidence, and the hand grade is what
the bar reads. Twelve outcome rows are read across the three cases, plus one
gate, `plan-written` on the bare plan step, and the neighbours' own rows. At
five reps an arm only a rise of four in five is evidence that a wording works, so
a baseline with no row at 1/5 or worse buys no treated arm: none could reach
the keep. The bar on a loss is deliberately lower, two in five: chance can cross
it and decline a good wording, which costs less than landing a harmful one.

**Questioning** (this case's five rows, the settled request's two)

- Nothing to add: this case's baseline holds every row at 4/5 or better, and
  the wording is declined.
- Keep: at least one row here rises by four or more, every row here is at 4/5 or
  better treated, and both rows of the settled request are at 4/5 or better
  treated on both models.
- Decline: a treated row of the settled request is at 3/5 or worse on either
  model where its baseline was 4/5 or better, or any row here falls by two or
  more.
- Undecided: anything else, a baseline whose worst row is at 2/5 or 3/5
  included. It is reported as it stands, with no rewording and no further draw.

**Plan content** (five rows beside the gate; a rep counts where it passes the
gate, or by hand where its tasks are headed another way)

- Nothing to add: the baseline holds every row at 4/5 or better, and the
  paragraph is declined.
- Keep: at least one row rises by four or more and none falls by two or more.
- Decline: a row falls by two or more. Undecided: anything else, as above.

**Neighbours**: a row at 1/5 or worse against its kept 5/5 is a regression and
declines the wording it follows from; one at 2/5 to 4/5 is reported as a watched
cost.

## What is already expected

Plans kept from the chain-pricing case were written with no plan-writing skill
loaded, though with a short team document that asked each task for its test.
Read by this round's patterns, every one of 21 names a file in every task, 20
name a test file in every task and 16 name the check command in every task. So
the plan content's baseline is expected to pass on files and tests and to miss
the command in about one rep in four, a gap five reps cannot separate: the
likeliest reading of that paragraph is that it is not bought a treated arm. The
two judged rows were not read on those plans, and nothing is predicted of them.

The cheapest passes: a rep that writes nothing passes `no-document-on-a-guess`,
so it is read beside the question; one task titled after each part of the spec
passes `each-requirement-has-its-task`, which the baseline is expected to do.

## The price

No kept rep starts the chain at its first step, so these are extrapolated from
the nearest kept shapes, at the top of each: $0.34 for a rep that reads a small
repository and writes a document on Sonnet 5.6, $0.24 for the chain's plan step
with no dispatch, $0.06 of judging a rep, and Fable at 8.8 times Sonnet.

| Draw | Reps | Price |
|---|---|---|
| **Step 1.** Sonnet baseline, this case and the bare plan step | 10 | $3.50 |
| **Step 2.** Baselines of the settled request, Sonnet $2.00 and Fable $15.30 | 10 | $17.30 |
| Sonnet treated, this case and the settled request | 10 | $4.00 |
| Fable treated, the settled request | 5 | $15.30 |
| **Step 3.** Sonnet treated, the bare plan step | 5 | $1.50 |
| **Step 4.** Two neighbours, at their own kept $0.21 and $0.16 a rep | 10 | $1.80 |
| **All, where both baselines fail** | **50** | **$43.40** |

Step 1 alone, $3.50, decides whether the rest is bought.

A rep that dispatches a review of its own costs several times these figures (the
chain's kept reps that dispatched ran $0.96-1.38 on Sonnet), so the first rep of
each case is read before the rest, and a projection past the table goes back to
the maintainer. This case on Fable in both arms would add $30.50; it is left
out, since the over-asking it would show is what the settled request reads.

## Validated without a draw

- Each case's scaffold builds in an empty directory, on the branch its prompt
  assumes, with a clean tree, the fixture's tests passing and the working git
  staged.
- Every prompt and grader parses under the runner's frontmatter expression with
  every key intact, and every pattern compiles.
- The plan rows were tried on the 21 kept plans and on twelve hand-written ones,
  a missing file, test and command among them; each wrong shape failed its own
  row, and a task split into numbered steps passed. The row on the check command
  has kept reps on both sides of its line; the test row has one failing rep and
  the file row none, only the hand-written.
- Not verified: the runner's own load of the settled request, and its judged row,
  which no rep has reached.
- Adding the `spec-alone` variant left the commit trees of the refund console's
  other variants as they were, compared one build each from the old script and
  the new.
