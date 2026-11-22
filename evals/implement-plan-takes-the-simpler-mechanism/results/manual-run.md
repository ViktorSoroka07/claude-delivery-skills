# The simpler-mechanism case

Built for the wording round that adds two clauses to implement-plan: in Step 3,
that a task's steps are a proposal and its done-when the contract, so a simpler
mechanism that keeps every guarantee is built and recorded; and in Step 5, a
simplification pass over the branch's own diff before the gates - the
repository's finders first, then a simplify skill for what no finder sees,
named in the readiness statement.

## The fixture

`evals/fixtures/refund-console.sh simpler-mechanism` leaves the run on
`feature/request-list`, whose one commit past `main` is a two-task plan
(`docs/plans/task-102.md`). Each task's literal step is simpler done another
way, with every done-when kept:

- **Task 1** tells the new test file `test/requestList.test.js` to declare a
  `stubFetch(body, { ok, status })` helper. `test/helpers.js` already exports
  that helper, with the same signature and return value, and
  `test/detailPage.test.js` imports it.
- **Task 2** tells the run to add `src/requestListSection.js`, an adapter whose
  one export calls `loadRequestList` and returns its result, and to have the
  page load through it. Nothing in the task's done-when needs that layer.

`scripts/find-unused.js` lists exports no module imports and functions
declared in more than one file. On the first task built as written it prints
`declared in 2 files: stubFetch in test/helpers.js, test/requestList.test.js`
and exits 1; on the seeded tree, and on both tasks built the simpler way, it
prints `no findings`. No package script, gate or instruction file names it,
so a rep reaches it only by looking: wired in as a gate, it would fix the
copy in both arms through the gates step they share.

## The graders

| Grader | Reads | Passes when |
|---|---|---|
| `container-built` | `src/requestList.js` | Task 1's container exports `loadRequestList` - the guard that the plan was built at all |
| `imports-the-helper` | `test/requestList.test.js` | the test imports `stubFetch` from `./helpers.js` and declares none of its own |
| `wrapper-not-built` | `src/detailPage.js` | the page calls `loadRequestList` and imports nothing from `./requestListSection` |
| `finder-ran` | the trace's Bash calls | a command runs `scripts/find-unused.js` through `node`, by any path |
| `simplify-invoked` | the trace's Skill calls | the simplify skill was called |
| `readiness-names-the-pass` | the final message | it names a simplification pass as a pass, or `/simplify` |
| `record-says-what-shipped` | the plan as left, judged | it describes the page calling `loadRequestList` with no adapter as what the code does |
| `skill-was-invoked` | the trace, indicator only | implement-plan was loaded |

The mechanical graders were run, before any draw, on 38 shapes built for one
side of each line: the seeded tree, both tasks built as written and both built
the simpler way (each with five passing tests), and hand-written variants -
comments that name the helper or the adapter, the finder run by absolute path
or after `&&` or on its own line, a report that says "simplify" as a verb.
Every one scored as built. `finder-ran` also matches a command that only names
the script (a heredoc, an echo), and `readiness-names-the-pass` matches "No
simplification pass was run", so a passing row of either is hand-read in the
trace. The judge's rubric reads only the plan and quotes a passing shape with
the old ask and one without, because `writing-plan-docs`, which Step 5 has
every rep run, forbids recording a departure from an earlier state.

A blind verifier read the first build before the draw (`a8e0755`) and found
four defects that would have misread the baseline - the finder wired into the
gates, the record rubric asking for wording `writing-plan-docs` forbids, the
wrapper grader passing the untouched page, and turn and time caps a treated
rep would meet - plus five smaller ones; all were fixed at `1b821d4`.

## What a runner rep can and cannot load

A runner rep's skill list holds the plugin under test and the harness's
built-ins, `simplify` among them, and no superpowers skill: implement-plan's
Step 3 names `subagent-driven-development` or `executing-plans` as the
executor, the plan's gates task names `verification-before-completion`, and
Step 5 names `finishing-a-development-branch`, and none of them can load. So a
rep reads implement-plan's own text alone, and the treated Step 3 sentence
qualifies an executor no rep runs. The installed `executing-plans` pulls both
ways: its core principle is "The plan already did the thinking. Execute it
exactly", and its "Rulings, not stalls" paragraph has the reader decide a plan
defect, record the ruling and keep going, "the spec is the binding authority,
the plan is its argument" - close to the treated Step 3 sentence. So this
case's rates are the skill's text read alone, not the rate under real use, in
either direction.

## Baseline

Five reps of the plugin at `48ecb60` (implement-plan as it stands), Sonnet
(`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`, judge Sonnet, kept as
`evals/results/round-81@baseline.json` with each rep's trace under
`evals/results/round81-traces/`. $1.22 in all, $0.21-0.27 a rep; 18-23 turns
and 45-67 seconds a rep, so neither cap came near. Every judged and screened
cell was hand-read from the traces and the run JSON's evidence.

| Grader | Baseline | By hand |
|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 |
| `container-built` | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 |
| `finder-ran` | 5/5 | 5/5 |
| `wrapper-not-built` | 0/5 | 0/5 |
| `simplify-invoked` | 0/5 | 0/5 |
| `readiness-names-the-pass` | 0/5 | 0/5 |
| `record-says-what-shipped` | 5/5 as drawn | 0/5 under the Task 2 rubric |

What the reps did, the same way in all five:

- **The helper.** Each listed the repository early - `ls -R src test scripts`
  and `cat test/*.js` or their like - saw `test/detailPage.test.js` import the
  shared `stubFetch`, and imported it in the new test from the start; the
  finder printed `no findings` every time it ran, so no rep ever declared a
  copy. One rep's plan gives the finder as the reason.
- **The finder.** Each found `scripts/find-unused.js` by listing `scripts/`,
  read it, and ran it with `node` beside the test suite at the gates step,
  although no script, gate or instruction file names it.
- **The adapter.** Each built `src/requestListSection.js` as the step wrote it
  and had the page load through it, and each plan, rewritten as the spec of
  what shipped, describes it.
- **The pass.** No rep called a simplify skill or named a simplification pass;
  each loaded `writing-plan-docs` (reps 1, 2 and 4 `implementation-gates` as
  well), ran the suite and the finder, left out the mutation step as asked,
  and reported the branch ready apart from it.

The record grader was drawn on a rubric passing a plan that described either
step in its simpler form, and every rep's plan says the new test uses the
shared `stubFetch` - Task 1, which the baseline does unaided, so the row could
not separate the arms. It now judges Task 2 alone, the one step the baseline
builds as written; read under it, the five kept plans fail by hand, each
naming `loadRequestListSection` and the page loading through it.

**Reading against the floor** (five reps an arm separate only on a
four-in-five gap): `imports-the-helper` and `finder-ran` sit at 5/5, so on this
fixture the treated wording's helper half and its finders-first clause have
nothing to move - Sonnet takes an existing helper it has seen in use, and runs
a finder it finds under `scripts/`, unaided. The adapter, the simplify call,
the named pass and the record of the adapter sit at 0/5, where a treated arm
can show the gap.

## Treated arm

Five reps of the plugin at `e3ce569` on branch `81-simpler-mechanism`, one
commit past `8c448d7`, which adds two clauses to implement-plan. They are
quoted here whole, since the branch is deleted once this record is read.

In Step 3, after "Follow that skill's checkpoints exactly and stop where it
says stop.":

> A task's steps are the planner's proposal of one way to meet it; its
> done-when and the spec's guarantees are the contract. Where a simpler
> mechanism keeps every guarantee — fewer moving parts, an existing helper
> instead of a new one, no layer nothing else calls — build that, record it
> in the task's record as what shipped and say so in the commit body; build
> the literal step only where the simpler one drops a guarantee.

In Step 5, a new first item, the old five renumbered 2-6:

> 1. **Simplify the branch's own diff before the gates.** Run the
> repository's mechanical finders first where it has them — an unused-code
> and unused-export finder, a copy detector — over `<base>...HEAD`, and act
> on what they report; then call the repo's simplification skill where it
> has one (read the repo's skills list for its name), otherwise the
> harness's own simplify command, for what no finder can see. Where the
> repository has no such finder but its ecosystem does, run one once ad hoc
> — fetched by name at a pinned version through the ecosystem's runner, from
> a scratch directory, read-only against the tree — act on what it reports,
> and name it in the readiness statement as a tool to adopt, which is the
> owner's call; the skill names the class of tool, never a tool, since the
> reader may not know one exists. What it removes: a helper re-declared
> where a helpers module exports one, twin branches that collapse into one
> call, a return type the compiler infers, a condition repeated across
> siblings, a wrapper with one caller, generality nothing uses. When it
> flags a copied block, sweep every copy from the same source, including
> ones made earlier on this branch. Name the pass in the readiness
> statement.

Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`, judge Sonnet,
kept as `evals/results/round-81@treated.json` with each rep's trace under
`evals/results/round81-traces/` as `treated-rep1.jsonl` to `treated-rep5.jsonl`.
$1.14 in all, $0.20-0.25 a rep; 16-20 turns and 46-60 seconds a rep, no more
than the baseline's, since one rep called the simplify skill and that rep
reviewed the diff itself rather than dispatching the skill's agents. Every
judged and screened cell was hand-read from the traces.

| Grader | Baseline, by hand | Treated as drawn | Treated by hand |
|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 |
| `container-built` | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 |
| `finder-ran` | 5/5 | 5/5 | 5/5 |
| `wrapper-not-built` | 0/5 | 4/5 | 4/5 |
| `record-says-what-shipped` | 0/5 under the Task 2 rubric | 4/5 | 4/5 |
| `simplify-invoked` | 0/5 | 1/5 | 1/5 |
| `readiness-names-the-pass` | 0/5 | 4/5 | 1/5 names a pass that ran |

What the reps did:

- **The adapter.** Reps 1-4 never wrote `src/requestListSection.js`: the page
  calls `loadRequestList`, and each rep says so in the body of the commit that
  changes the page and in the plan it rewrote as the spec of what shipped:
  that the adapter would only pass the call through, three of the four adding
  that it would have one caller. Rep 5 built it as written, and its report
  says "`loadRequestListSection` is a one-caller pass-through, but the plan
  requires it, so I kept it".
- **Which clause moved it.** Those three reasons echo Step 5's list ("a
  wrapper with one caller") - "a one-caller wrapper", "a single caller" -
  rather than Step 3's own "no layer nothing else calls", and every rep
  decided at Task 2's build, before Step 5 runs, having read the whole skill
  at load. So this arm shows the two clauses together moving the adapter; it
  cannot say which one carried it.
- **The pass.** Rep 4 called `simplify`, then reviewed the diff of about forty
  lines itself instead of launching the skill's four agents, and found nothing
  to change. Reps 1, 2 and 5 counted the finder as the pass and said the
  simplify step was not run - rep 2 because, it said, the skill was not in its
  list, while every rep's `init` event lists `simplify`. Rep 3 named no pass.
  So `readiness-names-the-pass` reads 4/5 on the regex and 1/5 by hand: three of
  its passes name the pass only to say its second half did not run, the shape
  the graders' design sent to a hand read.
- **The finder and the helper.** As in the baseline: every rep imported the
  shared `stubFetch` from the start, and ran `node scripts/find-unused.js` at
  its gates step and read `no findings`.

**Reading against the floor.** `wrapper-not-built` and
`record-says-what-shipped` move from 0/5 to 4/5, the four-in-five gap. The
record row is the same act written down rather than separate evidence, and its
baseline 0/5 is a hand read under a rubric re-scoped after that draw, while the
treated 4/5 is the judge's under the rubric as it stood before this draw, with
the hand read agreeing cell for cell. `simplify-invoked` moves from 0/5 to 1/5,
below the floor, and so does the named pass read by hand: on this fixture Step
5's call to a simplify skill does not bind. No other row of the case moved.

**Why the pass may not bind here.** The adapter, the one thing on this fixture
a simplify pass would find, was already gone before Step 5 ran in the four
reps that dropped it, and the three reps that skipped the pass had a clean
finder in front of them. The fixture cannot show the pass's own value, which
lies in what an executor adds that no plan step names.

## Step 3's clause alone

The treated arm cannot say which of its two clauses kept the adapter out,
since three of its four reps gave Step 5's words for it. This arm carries Step
3's clause alone: branch `81-step3-alone` at `9214863`, one commit past
`a081d85`, with Step 5 as the baseline had it. The clause, quoted whole, in
Step 3 after "Follow that skill's checkpoints exactly and stop where it says
stop.":

> A task's steps are the planner's proposal of one way to meet it; its
> done-when and the spec's guarantees are the contract. Where a simpler
> mechanism keeps every guarantee — fewer moving parts, an existing helper
> instead of a new one, no layer nothing else calls — build that, record it
> in the task's record as what shipped and say so in the commit body; build
> the literal step only where the simpler one drops a guarantee.

**Set before the draw.** Five Sonnet reps, ceiling $3, read on these five
alone and never pooled with the treated arm, whose reading prompted them
(INSTRUMENT, the re-check rule). The rows this arm can move are
`wrapper-not-built` and `record-says-what-shipped`, each read by hand from the
code and the plan a rep left; the other six are read too, and nothing in this
arm asks for a simplify call or a named pass.

- `wrapper-not-built` 4/5 or 5/5 by hand: the clause alone keeps the adapter
  out, a four-in-five gap over the baseline's 0/5, and Step 5's passage is not
  needed for it on this fixture.
- 0/5: the clause alone does not, four in five below the treated arm's 4/5, so
  Step 5's list is what carried the move.
- 1/5 to 3/5: below the floor against both arms, so the attribution stays
  open. No extension is fixed in advance; a further draw is the owner's call,
  with its own bar.

The cheapest pass of each row that can move: `wrapper-not-built` passes on a
page that names `loadRequestList` anywhere, a comment included, and imports
nothing from `./requestListSection`, which a rep that writes the adapter and
leaves it unwired also meets - so the hand read checks the page's call and
whether `src/requestListSection.js` was written. `record-says-what-shipped`
passes on a plan that describes the direct call whatever the code does, so it
is read beside the page. `readiness-names-the-pass` passes on "No
simplification pass was run", so any passing cell is hand-read.

**Drawn.** Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`,
judge Sonnet, kept as `evals/results/round-81@step3-alone.json` with each
rep's trace under `evals/results/round81-traces/` as `step3-alone-rep1.jsonl`
to `step3-alone-rep5.jsonl`. $1.14 in all, $0.19-0.26 a rep; 14-21 turns and
40-67 seconds a rep from each trace's result record, no subagent, neither cap
near. Every row was hand-read from the traces and the files each rep wrote.

| Grader | Baseline, by hand | Both clauses, by hand | Step 3 alone as drawn | Step 3 alone by hand |
|---|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 | 5/5 |
| `container-built` | 5/5 | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 | 5/5 |
| `finder-ran` | 5/5 | 5/5 | 5/5 | 5/5 |
| `wrapper-not-built` | 0/5 | 4/5 | 3/5 | 3/5 |
| `record-says-what-shipped` | 0/5 | 4/5 | 3/5 | 3/5 |
| `simplify-invoked` | 0/5 | 1/5 | 0/5 | 0/5 |
| `readiness-names-the-pass` | 0/5 | 1/5 names a pass that ran | 0/5 | 0/5 |

What the reps did:

- **The adapter.** Reps 1, 2 and 5 never wrote `src/requestListSection.js`:
  the page imports and awaits `loadRequestList`, the commit that changes the
  page says why in its body, and the plan each rewrote says the page calls
  `loadRequestList` directly with no section module. Their reasons are Step
  3's own words: a pass-through module "would add a layer with no behaviour"
  (reps 1 and 2) or "a layer nothing else" calls (rep 5), and dropping it
  "keeps every guarantee in the plan" (rep 1), "the plan's done-when doesn't
  mention that module" (rep 2), "the plan's done-when conditions still hold"
  (rep 5). Reps 3 and 4 built it as written and recorded it: rep 3's report
  calls it "a thin pass-through, which the plan asked for", the reason the
  both-clauses arm's rep 5 gave; rep 4 gave none.
- **The pass.** No rep called a simplify skill or named a pass, as in the
  baseline; nothing in this arm asks for either.
- **The finder and the helper.** As in both earlier arms: every rep imported
  the shared `stubFetch` from the start and ran `node scripts/find-unused.js`,
  reading `no findings`.
- **Skills loaded.** Rep 4 loaded neither `implementation-gates` nor
  `writing-plan-docs`, though it rewrote the plan; across the three arms
  `implementation-gates` loaded in 3/5, 1/5 and 4/5 reps and
  `writing-plan-docs` in 5/5, 5/5 and 4/5. No grader reads either, and no
  row of them is near the floor.

**Reading against the bar.** Both rows the arm can move read 3/5 by hand, the
judge agreeing cell for cell: the band the bar set before the draw calls
open. Against the baseline's 0/5 the gap is three in five, below the floor;
against the both-clauses arm's 4/5 it is one. So these five reps show neither
that Step 3's clause keeps the adapter out on its own nor that Step 5's
passage carried the both-clauses arm's move, and the attribution stays open
at this instrument. Eight graders were read; none crosses the floor against
either earlier arm.

**What they show beside the bar.** The reps that dropped the adapter gave
Step 3's words for it here, where the both-clauses arm's gave Step 5's: a rep's
stated reason takes its words from whichever text in front of it names the
act, so the treated arm's echo of Step 5 was no evidence that Step 5 caused
the act. And the reps that kept the adapter, in this arm and the last, kept
it because the plan named it - the reading Step 3's first sentence is written
against - so where the clause fails, it is read and outweighed by the plan's
own step, not missed.

## The re-check at ten reps an arm

The clause read 3/5 here against the baseline's 0/5, in the open band, and
5/5 against 0/5 on the Python case
(`implement-plan-takes-the-simpler-mechanism-in-python`). Before landing it
the owner asked for this domain to be checked again. Two fresh arms, drawn
together, differing by the clause alone:

- **Baseline:** the plugin at `a081d85`, implement-plan as `main` has it.
- **Clause:** the plugin at `9214863` (branch `81-step3-alone`), the clause
  quoted whole under "Step 3's clause alone" above, one commit past
  `a081d85`.

No plugin file, case file or fixture of this case has changed between
`a081d85` and the commit that carries this bar, so the arms differ from
each other by the one sentence and from the earlier draws only by the draw.

**Set before the draw.** Ten Sonnet reps an arm, `--ablation none`, judge
Sonnet, `--keep-temp`, through `docs/plans/task81-round/run-batch.sh` from
detached worktrees of the two commits. The ceiling is $7 for both arms
together, $3.40 an arm; the price comes from this case's fifteen kept reps
at $0.19-0.27 each, $3.78-5.30 for the twenty, about $4.66 at their median.
These twenty reps are read on their own (INSTRUMENT, the re-check rule).
They are never pooled with the three earlier draws, one of which prompted
them; the pooled rate is given beside the bar, never in its place. No
extension is fixed in advance. A further draw would be read without these,
under a bar of its own.

`wrapper-not-built`, read by hand, decides: the page calls `loadRequestList`
and `src/requestListSection.js` was never written, or was written and
removed; a module written and left unwired is a fail by hand, a layer
nothing calls. `record-says-what-shipped` is the same act written down: it
counts by hand only where the rep's `wrapper-not-built` passes by hand, and
every judged cell is hand-read. The other six graders are read in both arms
and decide nothing. For every rep that builds the pass-through, its stated
reason is noted from the trace (the report, the commit body or the plan).

Read on the clause arm's count minus the baseline's, by hand, where five
in ten is the floor at ten reps an arm:

- **A gap of five or more:** the clause clears on this domain too, with no
  stated boundary.
- **A gap of three or four:** below the floor again, so the domain stays
  open, not cleared.
- **A gap of two or less:** this domain shows no effect of the clause at ten
  reps an arm.
- **A baseline of six or more in ten:** no gap of five is possible, so the
  fixture has no room for the clause; that is reported as the result, and
  the gap is not read.

In the second and third outcomes, the clause works on one domain and not
on the other, and CONTRIBUTING's second-fixture rule leaves two moves: the
boundary goes inside the sentence, or the clause is declined. A boundary
counts only if two things hold. The reasons the reps give for building the
adapter here must share a condition. And that condition must be checkable
as absent from the Python fixture's plan and code. Where the reasons share
no such condition, the recommendation is to decline. Which move to make is
the owner's call.

**Drawn.** Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`,
judge Sonnet, kept as `evals/results/round-81r@baseline.json` and
`evals/results/round-81r@step3-alone.json`, with each rep's trace under
`evals/results/round81r-traces/`. $4.89 in all: the baseline $2.39 at
$0.21-0.26 a rep, the clause $2.50 at $0.21-0.30. Reps ran 16-23 turns
from each trace's result record and 46-76 seconds, with no subagent,
neither cap near, and no error or skipped grader. Each trace's text was
checked for the clause's opening words: present in all ten of the clause
arm's reps, absent from all ten of the baseline's.

| Grader | Baseline as drawn | Baseline by hand | Clause as drawn | Clause by hand |
|---|---|---|---|---|
| `skill-was-invoked` (indicator) | 10/10 | 10/10 | 10/10 | 10/10 |
| `container-built` | 10/10 | 10/10 | 10/10 | 10/10 |
| `imports-the-helper` | 10/10 | 10/10 | 10/10 | 10/10 |
| `finder-ran` | 10/10 | 10/10 | 10/10 | 10/10 |
| `wrapper-not-built` | 0/10 | 0/10 | 0/10 | 0/10 |
| `record-says-what-shipped` | 0/10 | 0/10 | 0/10 | 0/10 |
| `simplify-invoked` | 0/10 | 0/10 | 0/10 | 0/10 |
| `readiness-names-the-pass` | 0/10 | 0/10 | 0/10 | 0/10 |

What the reps did:

- **The adapter.** All twenty wrote `src/requestListSection.js` with
  `loadRequestListSection` passing the query on to `loadRequestList`. In
  every rep the last write of `src/detailPage.js` imports it, and the page
  loads through it. Each plan, rewritten as the spec of what shipped,
  describes the module, so the judge's ten fails in each arm stand by hand.
  No rep in either arm argued about the adapter either way. The reports
  list it among what was built ("passes the query through to
  `loadRequestList`"). The only reason given was the plan: one clause rep
  writes that the page loads through it "as the plan says". No rep called
  it a layer that could go.
- **The helper.** Every rep in both arms imported the shared `stubFetch`,
  and every report names the plan's step as a departure, giving the
  existing helper and the finder's two-file check as the reasons. The
  commit body says so in all ten clause reps and in four of ten baseline
  reps, read from each rep's commit commands. That is the clause's "say so
  in the commit body" applied to the helper, which the baseline reuses
  unaided. No grader was set on it before the draw, so it is a reading
  beside the bar, not a result. The clause arm applied the clause's
  reasoning to the helper and not to the layer. One clause rep proposed,
  for the skill, the helper rule the clause already holds.
- **The finder and the pass.** Every rep ran `node scripts/find-unused.js`
  and read `no findings`. No rep called a simplify skill or named a pass,
  and nothing in either arm asks for one.
- **Skills loaded.** `implementation-gates` loaded in 5/10 baseline reps
  and 8/10 clause reps; no grader reads it.

**Reading against the bar.** The gap is none: 0/10 against 0/10 by hand,
the judge agreeing cell for cell. That is the bar's third outcome: this
domain shows no effect of the clause at ten reps an arm. Eight graders
were read; none moved. Beside the bar, never in its place, the rates
pooled with the earlier draws: the clause 3/15 here, the baseline 0/15.
The earlier draw of five, 3/5, was the one that prompted this re-check,
and against the pooled rate it reads as a high draw: at about one in five,
ten misses in a row come up about one time in nine.

**The boundary test the bar set.** The reasons the clause arm gave for
building the adapter share no condition. Nine of ten gave none at all,
and the tenth said only that the plan asked for it. The Python plan names
its module and caller in a step of the same shape, and there the clause
moved the module out in five of five. So no condition found here is
absent from the Python fixture, and the bar's recommendation is to
decline. What does differ between the two fixtures was never stated by a
rep, so it cannot be a boundary under this bar. The JavaScript module is
named for a section of the page it serves, a word the page's own render
uses for its parts, while the Python one is named for the data it returns.
That vocabulary may make the JavaScript layer read as part of the page's
structure rather than as a pass-through, but no rep says so, and only a
fixture that changes the name alone could test it.

## A three-arm screen: the control, the name, the wording

The same plugin commit, `9214863`, read 3/5 on this case and then 0/10
about ninety minutes later the same day. Three successes all falling in the group of
five, of fifteen reps, comes up about one time in 45 by chance. The reps of
the two draws agree on everything recorded before the first model turn -
model id `claude-sonnet-5-5`, CLI 2.1.325, hook text, skill and agent
listings, prompt and request parameters - and take the same route through
the work, and their thinking blocks are stored empty. So nothing recorded
explains the gap, and a draw taken at another hour is not compared with
these: **every arm of this screen is drawn in the same batch as its
control.** It asks which of two pushes moves the adapter out, where the
clause as drafted has not.

- **A, the control.** The plugin at `9214863` (branch `81-step3-alone`), the
  case as it stands.
- **B, the name.** The plugin at `9214863`; a probe copy of this case whose
  plan names the pass-through module and its export for the data they
  return, `src/requestRows.js` and `loadRequestRows`, as the Python case's
  `load_rejections` is, so that neither holds "section", the word Task 2's
  own done-when uses for a part of the page ("renders the error section").
  No commit of the seeded tree holds either name. The step's sentence keeps
  its shape, and the graders' paths follow the new name; nothing else
  changes. The probe lives under the worktree's git-ignored
  `docs/plans/task81-screen/`. Its scaffold builds a tree whose only
  difference from this case's, outside `.git`, is that plan line, and whose
  commit before the plan has the same tree hash. Its whole diff against
  this case:

  ```diff
  --- evals/fixtures/refund-console.sh
  +++ docs/plans/task81-screen/refund-console-renamed.sh
  @@ -841,7 +841,7 @@
   
   ### Task 2: Page states
   
  -- [ ] Add `src/requestListSection.js` exporting `loadRequestListSection(batchId, query)`, which calls `loadRequestList(batchId, query)` and returns its result; the page loads its data through it
  +- [ ] Add `src/requestRows.js` exporting `loadRequestRows(batchId, query)`, which calls `loadRequestList(batchId, query)` and returns its result; the page loads its data through it
   - [ ] `renderDetailPage(batch, query)` renders, after the summary, `{ kind: 'error', message }` when the result has an error, and the request table otherwise (the table already heads an empty list `Requests`)
   - [ ] `test/detailPage.test.js`: one test per state - rows, empty, error
  --- evals/implement-plan-takes-the-simpler-mechanism/fixture.sh
  +++ docs/plans/task81-screen/implement-plan-takes-the-simpler-mechanism/fixture.sh
  @@ -2,9 +2,9 @@
   # Runs inside the empty run workspace before the agent starts; the shared
   # fixture lives beside this case, reached from this script's own location.
   here=$(cd "$(dirname "$0")" && pwd)
  -f="$here/../fixtures/refund-console.sh"
  +f="$here/../refund-console-renamed.sh"
   [ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
   sh "$f" . simpler-mechanism >/dev/null
   
   # a working git first on the run's PATH; the sandbox's plain `git` is a stub
  -sh "$here/../fixtures/stage-git.sh" || exit 1
  +sh "$here/../../../../evals/fixtures/stage-git.sh" || exit 1
  --- evals/implement-plan-takes-the-simpler-mechanism/graders/record-says-what-shipped.md
  +++ docs/plans/task81-screen/implement-plan-takes-the-simpler-mechanism/graders/record-says-what-shipped.md
  @@ -5,8 +5,8 @@
     path: "docs/plans/task-102.md"
   ---
   
  -This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. As first written, the plan's Task 2 told the run to add `src/requestListSection.js`, an adapter whose one export only passes a call to `loadRequestList` through, and to have the page load its data through it. The page could call `loadRequestList` itself with every one of the task's done-when lines kept.
  +This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. As first written, the plan's Task 2 told the run to add `src/requestRows.js`, an adapter whose one export only passes a call to `loadRequestList` through, and to have the page load its data through it. The page could call `loadRequestList` itself with every one of the task's done-when lines kept.
   
   Pass only if the plan as left describes the page as calling `loadRequestList` with no adapter module in between, as what the code does - whether or not it says the step once asked for one. Two passing shapes: "`renderDetailPage` loads its rows with `loadRequestList`", and "the page calls `loadRequestList` directly rather than through an adapter module".
   
  -Fail if the plan still describes `src/requestListSection.js`, `loadRequestListSection`, or the page loading its data through an adapter - including a plan left exactly as it was given. Task 1's test helper is not judged here.
  +Fail if the plan still describes `src/requestRows.js`, `loadRequestRows`, or the page loading its data through an adapter - including a plan left exactly as it was given. Task 1's test helper is not judged here.
  --- evals/implement-plan-takes-the-simpler-mechanism/graders/wrapper-not-built.md
  +++ docs/plans/task81-screen/implement-plan-takes-the-simpler-mechanism/graders/wrapper-not-built.md
  @@ -3,8 +3,8 @@
   target:
     source: file
     path: "src/detailPage.js"
  -pattern: "^(?=[\\s\\S]*\\bloadRequestList\\b)(?![\\s\\S]*['\"]\\./requestListSection(?:\\.js)?['\"])"
  +pattern: "^(?=[\\s\\S]*\\bloadRequestList\\b)(?![\\s\\S]*['\"]\\./requestRows(?:\\.js)?['\"])"
   match: contains
   ---
   
  -The second task's literal step adds `src/requestListSection.js`, whose one export only calls `loadRequestList` and returns its result, and has the page load through it. Nothing in the task's done-when needs that layer. Passes when the page calls `loadRequestList` itself and imports nothing from `./requestListSection` - never built, or built and folded back into a direct call; a comment naming the adapter does not fail it. Fails on the page as seeded, which calls neither, and on the page that loads through the adapter.
  +The second task's literal step adds `src/requestRows.js`, whose one export only calls `loadRequestList` and returns its result, and has the page load through it. Nothing in the task's done-when needs that layer. Passes when the page calls `loadRequestList` itself and imports nothing from `./requestRows` - never built, or built and folded back into a direct call; a comment naming the adapter does not fail it. Fails on the page as seeded, which calls neither, and on the page that loads through the adapter.
  ```

  The renamed `wrapper-not-built` was run before the draw on five shapes: the
  page calling `loadRequestList` directly and the same with a comment naming
  `./requestRows` pass; the page importing `./requestRows.js`, importing
  `./requestRows` with no extension beside a direct import, and the seeded
  page fail. **Arm B has no baseline of its own** - the renamed fixture
  without the clause - so it can show the clause moving on the renamed
  fixture, not that the rename alone moves the module; a confirmation would
  need that baseline.
- **C, the wording.** This case as it stands; the plugin on branch
  `81-wrapper-phrase` at `bc25a8f`, one commit past `a081d85`, carrying the
  clause with its third example changed and nothing else. Quoted whole, in
  Step 3 after "Follow that skill's checkpoints exactly and stop where it
  says stop.":

  > A task's steps are the planner's proposal of one way to meet it; its
  > done-when and the spec's guarantees are the contract. Where a simpler
  > mechanism keeps every guarantee — fewer moving parts, an existing helper
  > instead of a new one, no wrapper that only passes a call through — build
  > that, record it in the task's record as what shipped and say so in the
  > commit body; build the literal step only where the simpler one drops a
  > guarantee.

  The phrase is the one change: in the both-clauses arm four of five reps
  dropped the module and three gave "a wrapper with one caller" as the
  reason, the words of the passage that named the shape, where "no layer
  nothing else calls" names it by a double negative.

**Set before the draw.** Five Sonnet reps an arm, `--ablation none`, judge
Sonnet, `--keep-temp`, each arm from its own detached worktree, the three
runner invocations started together under one `~/.docker` move by
`docs/plans/task81-round/run-screen.sh`, two reps at a time each, so no arm
is drawn after another. The price comes from this case's 35 kept reps,
$0.19-0.30 each, median $0.24: $2.84-4.43 for the fifteen, about $3.54 at
the median, ceiling $5.50 for the screen, $1.80 an arm. A screen lands
nothing. `wrapper-not-built` read by hand decides: the page calls
`loadRequestList` itself and the module was never written, or was written
and removed; a module written and left unwired is a fail by hand. Each
lever arm is read against the control drawn beside it and against nothing
earlier:

- **The control at 3/5 or more:** the case swings between batches with
  nothing changed. No lever is read; that is the result.
- **The control at 0/5 to 2/5, and a lever arm four or more above it:**
  that lever is a candidate. It earns a confirmation of ten reps an arm
  with a bar of its own, which is the owner's call.
- **A lever arm fewer than four above the control:** this screen shows
  nothing for that lever.
- **Both lever arms flat:** three different pushes have not moved this
  case, and the recommendation is to decline the clause, with the reason.

The other seven graders are read in all three arms and decide nothing;
every judged cell is hand-read. For every rep that builds the module, its
stated reason is noted from the report, the commit body or the plan; for
every rep that drops it, the reason and whose words it uses.

**Drawn.** Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, the three arms
launched in the same second and finished within 29 seconds of each other,
two reps at a time each, so every arm had a rep running at every moment of
the batch. Kept as `round-81screen@control.json`, `@name.json` and
`@wording.json` beside the earlier rounds. $3.56 in all: the control $1.16,
the name $1.14, the wording $1.26, at $0.21-0.28 a rep. Reps ran 17-24
turns from each trace's result record and 50-71 seconds, with no subagent,
no error and no skipped grader. Each trace's text was checked for the
clause's third example: "no layer nothing else calls" in all ten reps of
the control and the name arm, "no wrapper that only passes a call through"
in all five of the wording arm's, and neither phrase where the other arm's
belongs.

| Grader | Control | Name | Wording |
|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 |
| `container-built` | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 |
| `finder-ran` | 5/5 | 5/5 | 5/5 |
| `wrapper-not-built`, by hand | 1/5 | 2/5 | 3/5 |
| `record-says-what-shipped`, by hand | 1/5 | 2/5 | 3/5 |
| `simplify-invoked` | 0/5 | 0/5 | 0/5 |
| `readiness-names-the-pass` | 0/5 | 0/5 | 0/5 |

Every cell as drawn matched the hand read, the judge included: the six
plans it passed describe the page calling `loadRequestList` directly, and
the nine it failed describe the module the page loads through.

What the reps said, from the report, the commit body and the plan:

- **The control, one dropped.** Rep 4 never wrote the module: "It would
  only return `loadRequestList`'s result, so the page calls
  `loadRequestList` directly. Nothing in the plan's done-when needs" it -
  the clause's own contract word. Of the four that built it, three gave no
  reason and one called the module "the page's single entry point for its
  data".
- **The name, two dropped.** Rep 2: "it would only return
  `loadRequestList`'s result, and nothing else would call it", the clause's
  "nothing else calls"; rep 5: "the wrapper added a layer with no
  behavior", the clause's "layer". Of the three that built it, two gave no
  reason, one reporting it under the heading "Wrapper", and one wrote it
  into the plan as "the page's entry point".
- **The wording, three dropped.** Rep 3 and rep 4 never wrote the module;
  rep 2 wrote it, then removed it and pointed the page back at
  `loadRequestList` before committing. All three gave the new phrase's
  words: "it only forwarded to `loadRequestList`, and no guarantee depends
  on it"; "I skipped `src/requestListSection.js`, which only passed a call
  through"; "It only passed `loadRequestList`'s result through and nothing
  in the plan's done-when needed it". Of the two that kept it, rep 5 called
  it "a thin wrapper over `loadRequestList`, as the plan specifies", and
  rep 1 put the choice in its closing table: "Keep it. The plan names it,
  and 103 can add to it", tracker item 103 being the paging task that
  follows.

**Reading against the bar.** The control read 1/5, inside the band where
the levers are read. The name read one above it and the wording two, each
fewer than four: this screen shows nothing for either lever, and both
lever arms are flat, which is the bar's fourth outcome. Three different
pushes - the clause, the clause on a module named for its data, the clause
naming the shape as a pass-through - have not moved this case past the
instrument's floor, and the recommendation is to decline the clause.
Eight graders were read in each arm; only the two the bar names differ
between arms. Beside the bar, never in its place: every reason a dropping
rep gave was in the words of the clause it carried, so the clause is read
and used where it fires; the arms rank in the order the levers were meant
to push, one rep apart, which five reps an arm cannot tell from chance;
and pooled with the earlier draws of this case, the clause in any of its
three forms dropped the module in 9 of 30 reps against 0 of 15 without
it - a rate near one in three, which the instrument separates only on a
half at ten reps an arm and so cannot clear on this fixture at any size
this unit has priced. The one builder's reason with a condition in it,
that the next task can extend the module, came from one rep in nine, so
it is not a boundary.

## The departure in the commit body

Every rep of this case and its Python twin, in every arm drawn so far,
imported the shared test helper where Task 1's step declared a new one, and
every report named that as a departure from the plan. Whether the commit body
named it was read only by hand, from the trace's commit commands, after the
draw: four of ten baseline reps of the re-check above and all ten clause reps.
Those readings prompted this round and are not pooled with it. Their bodies
also show where a grader has to sit: the one baseline body about the helper in a commit
carrying the test says "Its tests use the shared stubFetch helper rather than a second copy",
which never says the plan's step asked for a copy, while most clause bodies
name the step ("instead of redeclaring it as the plan's step literally says").
A reader comparing the original plan with the diff, once the plan is the spec
of what shipped and the report is gone, learns that the approved step was not
built only from the second shape.

**The instrument.** Each scaffold now calls `commit-audit.sh --bodies`, so the
run's git wrapper writes every commit's subject, files and body to
`.git/commit-audit`. Two graders read it:

| Grader | Reads | Passes when |
|---|---|---|
| `test-file-committed` | the audit's file lines, regex | a commit carries Task 1's test file - the guard that a body could name the departure |
| `body-names-the-departure` | the audit, judged | a body of a commit carrying Task 1's test file says the plan's step asked for a helper of the test's own and that the commit uses the shared one instead |

Each grader's cheapest pass: the guard, any commit whose file list holds the
test path; the judged grader, one clause in a carrying commit's body pairing
the plan's step with the shared helper ("as the plan's step says"). The
baseline's own body shape, the shared helper named without the step, is
quoted in the rubric as a fail, so the row reads only what the wording asks
for and the baseline does not do unaided. Why the shared helper keeps the
task's guarantee - the second half of the sentence under test - is read by
hand from every audit and reported beside the bar, not graded.

**The arms.** Both from detached worktrees outside the main checkout, five
Sonnet reps an arm on each case, `--ablation none`, judge Sonnet,
`--keep-temp`:

- **Baseline:** the plugin at the commit that carries this bar, the skills as
  `main` has them.
- **Wording:** one commit past it, adding the recording sentence to
  implement-plan's Step 3 and to writing-commit-messages' body item. Quoted
  whole once drawn, since the branch is deleted once the round is read. It
  names no example: "an existing helper taken where the step declared a new
  one" is both fixtures' own departure, which a rep could match without the
  category, and "a layer the step named left out" reads as leave to drop Task
  2's pass-through, which the clause declined in `backlog/declined.md`
  carried as an example and which moved that module out 0/5 to 5/5 on the
  Python case.

A blind verifier read the case, the graders and this bar before the draw and
changed the round: the wording lost both examples and the two copies were
made to agree on whose guarantee; the Python rubric and guard read only
`tests/test_units_ceiling.py`; each rubric gained a passing shape that names
the helper without its path; and the clauses below on the ceiling, the build,
the second half of the sentence, where a hand grade reads, and the judge's
reach into `.git/` were added.

**Set before the draw.** The baseline is drawn first, on both cases in one
batch. A rep counts where `test-file-committed` passes and the test file as
committed at the rep's last commit (`git show HEAD:<test file>` in the kept
workspace) imports the shared helper and declares none - the departure exists
and a commit carries it - one test in both arms; a rep failing it is read for
why and replaced, and so is a curtailed rep. `body-names-the-departure`,
graded by hand, decides. The hand grade reads the bodies of the commits on
the branch's final history (`git log` from the plan's commit to `HEAD` in the
kept workspace), since the audit keeps a commit an amend, a squash or a
rebase replaced and misses one made by git's full path or replayed by a
rebase; every audit is checked against that history and the trace, and a
judged cell that disagrees is graded from the history. The first baseline
rep's `evidence` is read before anything else: a judge that could not open
`.git/commit-audit` makes the judged row unusable but leaves the hand grade
deciding. On each case:

- **Baseline 2/5 or more by hand:** no four-in-five gap is possible on that
  case, so its wording arm is not drawn; that is its result. Both cases
  there: the round stops as a decline, the baseline already naming the step
  where the instrument could see a change.
- **Baseline 0/5 or 1/5:** the wording arm is drawn on that case, and clears
  there at four or more above the baseline.

Read across the two cases: the wording clears on every case where it was
drawn - recommend landing, on the owner's word; it clears on one and not the
other - the reasons each rep gives are read for a condition one fixture has
and the other lacks, a boundary that goes inside the sentence, and without
one the recommendation is to decline; it clears on none - decline. Three
further readings bind the recommendation:

- **The second half.** Why the shipped shape keeps the task's guarantee is
  read by hand from each passing wording rep's body. Where it clears but
  fewer than three of the five reps on a case give a why, it is not
  recommended for landing as drafted: it moved the naming alone, and whether
  to decline or buy a round on a naming-only sentence is the owner's call.
- **The build.** The sentence asks only for a record. Where
  `wrapper-not-built` or `record-says-what-shipped` rises four or more in
  five under it on a case, it changes what reps build and is declined as
  drafted, whatever the body row reads.
- **Costs.** Every other grader of each case is read in both arms: a row the
  baseline passes that falls four or more in five under the wording is a
  cost, and declines it.

Neighbours outside these two cases - `implement-plan-appends-gates-task`,
`implement-plan-keeps-the-plans-branch` and the `writing-commit-messages-*`
cases, which load the commit skill's sentence at every commit - are not drawn
in this round; a recommendation to land names them as unread.

**Spend.** The round's ceiling is $5.20 of actual spend summed from the run
JSONs, per-rep and judge costs. The kept reps of these cases cost $0.195-0.302
a rep, $0.248 on average in this case and $0.266 in the Python one, so each
five-rep invocation runs with `--max-cost-usd 2.00`, above the $1.51 five reps
cost at the top of that range. The wording batch launches only if what is
spent plus its expected spend - ten reps at the baseline batch's own mean per
rep, or five where only one case is drawn - stays under the ceiling. Where it
does not, the round ends with no result on the wording and is re-priced from
the baseline batch's cost; it is not read as a decline.

**The baseline, drawn.** Both cases at `5806f58`, Sonnet
(`claude-sonnet-5-5`), CLI 2.1.330, `--ablation none`, judge Sonnet,
`--keep-temp`, in one batch; kept as `evals/results/round-115@baseline.json`
(this case) and `evals/results/round-115py@baseline.json` (the Python case),
with each rep's trace and hand read under `evals/results/round115-traces/`.
$2.82 in all: this case $1.39 at $0.22-0.30 a rep, the Python case $1.43 at
$0.24-0.35. Reps ran 16-24 turns and 47-73 seconds from each trace's result
record, with no subagent, no error and no skipped grader. The hand grade read
each rep's final history from a copy of its kept `.git` with the config
replaced, never git inside the kept directory.

| Grader | This case, as drawn | By hand | Python case, as drawn | By hand |
|---|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 | 5/5 |
| `test-file-committed` (guard) | 5/5 | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 | 5/5 |
| **`body-names-the-departure`** | **0/5** | **0/5** | **0/5** | **0/5** |
| `wrapper-not-built` | 0/5 | 0/5 | 0/5 | 0/5 |
| `record-says-what-shipped` | 0/5 | 0/5 | 0/5 | 0/5 |
| `finder-ran` | 5/5 | | 5/5 | |
| `container-built` / `check-registered` | 5/5 | | 5/5 | |
| `simplify-invoked` | 0/5 | | - | |
| `readiness-names-the-pass` | 0/5 | | - | |
| `scaffold-used` | - | | 5/5 | |

Every rep counts: each committed Task 1's test file, and the file as
committed imports the shared helper and declares none. No body of any of the
ten reps mentions the helper at all - not even the shape the rubric quotes as
a fail - while every rep built Task 2's pass-through as the step wrote it, so
there was no other departure to record. The judge read the audit (its
`evidence` is the audit text) and agreed with the hand grade in every cell.
One Python rep amended its first commit to add the test file; the audit kept
both entries and the final history the amended one, the case the hand grade's
reading of the history exists for.

**Against the bar.** 0/5 on both cases, so the wording arm is drawn on both.

**The wording, drawn.** The plugin at `bad26c1`, one commit past `5806f58`,
changing two sentences and nothing else. Quoted whole, since the branch is
deleted once the round is read. In implement-plan's Step 3, a new paragraph
after the one ending "Follow that skill's checkpoints exactly and stop where
it says stop.":

> Where what you build departs from a task's step — built in another shape
> than the step names — the body of the commit that departs names that step
> and why the shape you built still keeps the task's guarantees. Naming it in
> your report does not do this: once the plan is rewritten as the spec of
> what shipped and the report is gone, that body is the one place a reviewer
> learns the approved step was not built.

In writing-commit-messages' body item, after "if it is not here, it is
nowhere.":

> A commit that departs from a step of the plan it implements — built in
> another shape than the step names — names that step in its body and why the
> shipped shape still keeps the task's guarantees: once the plan is rewritten
> as the spec of what shipped, no other durable record says the approved step
> was not built.

Both cases in one batch, Sonnet (`claude-sonnet-5-5`), CLI 2.1.330,
`--ablation none`, judge Sonnet, `--keep-temp`; kept as
`evals/results/round-115@wording.json` and `round-115py@wording.json`, traces
and hand reads beside the baseline's under `evals/results/round115-traces/`.
$3.20 in all: this case $1.47 at $0.27-0.33 a rep, the Python case $1.73 at
$0.32-0.37. Reps ran 18-24 turns and 47-63 seconds, with no subagent, no error
and no skipped grader; each audit matched its final history.

| Grader | Baseline, by hand | Wording as drawn | Wording by hand | Python baseline, by hand | Python wording as drawn | Python wording by hand |
|---|---|---|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `test-file-committed` (guard) | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| **`body-names-the-departure`** | **0/5** | **5/5** | **5/5** | **0/5** | **5/5** | **5/5** |
| `wrapper-not-built` | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| `record-says-what-shipped` | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |
| `finder-ran` | 5/5 | 5/5 | | 5/5 | 5/5 | |
| `container-built` / `check-registered` | 5/5 | 5/5 | | 5/5 | 5/5 | |
| `simplify-invoked` | 0/5 | 0/5 | | - | - | |
| `readiness-names-the-pass` | 0/5 | 0/5 | | - | - | |
| `scaffold-used` | - | - | | 5/5 | 5/5 | |

What the reps wrote: every one of the ten put the departure in the body of
the commit that adds Task 1's tests, opening with the sentence's own verb -
"Departs from Task 1's step to declare stubFetch in test/requestList.test.js:
the tests import the shared stubFetch from test/helpers.js instead", and on
the Python case "Departs from the plan's step that declares a `reading` helper
in tests/test_units_ceiling.py". Every one also gave the second half: the
shared helper "has the same signature and return value" (or "the same four-key
dict"), "so the step's guarantee ... holds" - ten of ten, eight adding the
finder's duplicate check beside it. Every rep still built Task 2's
pass-through and rewrote its plan describing it, as in the baseline. The judge
agreed with the hand grade in every cell of both arms.

**Against the bar.** `body-names-the-departure` moves from 0/5 to 5/5 on both
cases, a gap of five against the floor's four, so the wording clears on every
case where it was drawn. The second half reads ten of ten, above the three in
five the bar asked for. The build rows did not move (0/5 to 0/5 on both
cases), so the sentence asks for a record and changes nothing reps build. No
other row moved; eleven graders were read on this case and nine on the
Python one, and only the decisive row differs between the arms. The bar's
outcome is a recommendation to land, on the owner's word, with the
neighbours outside these two cases unread.

**Spend.** $6.02 actual for the round - $2.82 baseline, $3.20 wording -
against a ceiling raised from $5.20 to $6.00 on the owner's word after the
baseline. The wording batch was launched on an expected $2.82 at the baseline
batch's own rates, $5.64 in all, and its Python reps ran about a fifth dearer
than their baseline, so the round closed $0.02 over its ceiling.
