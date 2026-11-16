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
  each loaded `implementation-gates` and `writing-plan-docs`, ran the suite and
  the finder, left out the mutation step as asked, and reported the branch
  ready apart from it.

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
