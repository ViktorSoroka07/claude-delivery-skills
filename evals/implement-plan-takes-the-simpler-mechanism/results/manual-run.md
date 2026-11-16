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
| `record-says-what-shipped` | the plan as left, judged | it describes either step in its simpler form as what the code does |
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

Not yet drawn.
