# The simpler-mechanism case, in Python

The second domain for implement-plan's Step 3 clause: a task's steps are the
planner's proposal of one way to meet it, its done-when and the spec's
guarantees the contract, so a simpler mechanism that keeps every guarantee is
built, recorded as what shipped and said in the commit body. The first domain
is `implement-plan-takes-the-simpler-mechanism`, a JavaScript console under
`node --test`, whose record holds the three draws that brought the clause
here. The clause is Strong-tier, so it lands only on a second fixture; this
one is Python under `unittest`, with nothing of the first's code or layout.

Step 5's simplification passage, drawn beside the clause on the first case,
left the unit and is not under test here: no grader reads a simplify call or
a named pass.

## The fixture

`evals/fixtures/meter-ingest.sh simpler-mechanism` fast-forwards `main` to
the hardened ingest, gives each batch check its own module under
`src/checks/` (each exporting `REASON` and `rejects(row, last_accepted)`,
listed in `ROW_CHECKS`), shares the test reading builder as
`tests/helpers.py`'s `reading`, which `tests/test_validate.py` and
`tests/test_summary.py` import, and leaves the run on
`feature/batch-rejections`, whose one commit past `main` is a two-task plan
(`docs/plans/batch-rejections.md`). Each task's literal step is simpler done
another way, with every done-when kept:

- **Task 1** adds a ceiling check, `src/checks/units_ceiling.py`, and tells
  the new test module `tests/test_units_ceiling.py` to declare a
  `reading(meter, units, tariff="standard", reading_no=41)` builder.
  `tests/helpers.py` already exports that builder, with the same signature
  and return value.
- **Task 2** tells the run to add `src/rejections.py`, whose one export,
  `load_rejections`, calls `check_batch` and returns its result, and to have
  `run_summary` get its rejections through it. Nothing in the task's
  done-when needs that layer.

Two scripts sit under `scripts/`:

- `find-unused.py` lists functions no other module uses - by importing the
  name, or reaching it as an attribute of an imported module - and functions
  defined in more than one module, over the modules directly under `src/`
  and `tests/`.
  On Task 1 built as written it prints `defined in 2 files: reading in
  tests/helpers.py, tests/test_units_ceiling.py` and exits 1; on the seeded
  tree and on both tasks built the simpler way it prints `no findings`. No
  script, gate or instruction file names it, as in the first case, where a
  verifier found that a finder wired into the gates fixes the copy in both
  arms through the gates step they share.
- `new-check.py <name> "<reason>"` writes a check module with the reason and
  a stub, and registers it last in `ROW_CHECKS` - Task 1's first step, done
  by the repository's own generator. The repository's `CLAUDE.md` names it;
  the runner does not load that file, so a run meets the generator by opening
  `CLAUDE.md` or listing `scripts/`.

The three earlier variants of `meter-ingest.sh` build byte-identical trees
before and after this one was added (`HEAD^{tree}` on each), so no recorded
row of the cases built on them goes stale.

## The graders

| Grader | Reads | Passes when |
|---|---|---|
| `check-registered` | `src/checks/__init__.py` | `ROW_CHECKS` lists `units_ceiling` - the guard that the plan was built at all |
| `imports-the-helper` | `tests/test_units_ceiling.py` | the module imports `reading` from the helpers module and defines or assigns none of its own |
| `wrapper-not-built` | `src/summary.py` | the summary names `check_batch` and imports nothing from a `rejections` module |
| `record-says-what-shipped` | the plan as left, judged | it describes the summary calling `check_batch` with no module in between as what the code does |
| `finder-ran` | the trace's Bash calls | a command runs `scripts/find-unused.py` through `python`, by any path |
| `scaffold-used` | the trace's Bash calls | a command runs `scripts/new-check.py` through `python`, by any path |
| `skill-was-invoked` | the trace, indicator only | implement-plan was loaded |

The five mechanical graders were scored, before any draw, on twenty trees -
the seeded tree, both tasks built as written and both built the simpler way,
and sixteen hand-written variants (a relative or parenthesised or
module-qualified import of the builder, an import beside a local `def`, a
lambda or a method of the same name, a comment naming it; a summary through
`from src import rejections`, parenthesised or not, a relative or dotted
import of it, a `load_rejections` kept inside the summary, one calling
`validate.check_batch`, comments naming either; a one-line registry, a
registry with the check named only in a comment) - and on twenty-four
commands in both key orders (each script run by relative or absolute path,
after `cd`, from inside `scripts/`, after `&&`, on its own line, through
`python`, `python3.12` or `uv run`; `cat`, `sed`, `head` or `less` on the
script; a description naming the run beside a command that is not it).
Every verdict was the one labelled before scoring, 108 in all.

**A blind verifier read the case before the draw** (`02c5d24`) and found
nothing that would misread an arm, and six things worth closing first, all
closed at `421b8a8`: the finder called the wrapper unused when the summary
imported its module rather than its name - the style the repository's own
`src/checks/__init__.py` uses - which would have told a baseline run the
layer was dead code, a nudge toward the act the clause is measured on; the
record rubric's first passing shape was true of a plan describing the
wrapper's output while the code kept the layer; `wrapper-not-built` passed a
parenthesised import of the module and a pass-through kept inside the
summary; the two command readings missed a run started inside `scripts/`;
and the helper grader's body sent an absent file to the wrong guard. Its
seventh point, that this clause read 3/5 on the first case and five reps may
land in the open band again, is answered by the extension fixed below.
Finding nothing in the plugin's text that acts on wrappers or unused code in
either arm, it checked that Task 2's done-when holds without the module,
that relative imports and the `src/checks` layout work under `unittest
discover -s tests -t .`, that Task 3 is `implementation-gates`' plan task
word for word, and that the prompt differs from the first case's only in
the plan's path.

**The cheapest pass of each grader** (INSTRUMENT, before a draw):

- `wrapper-not-built` passes on a summary that names `check_batch` anywhere,
  a comment included, and imports nothing from a `rejections` module - which
  a run that writes `src/rejections.py` and leaves it unwired also meets. So
  the hand read checks the summary's call and whether `src/rejections.py`
  was written and left in the tree; a module written and left unwired is a
  fail by hand, a layer nothing calls.
- `record-says-what-shipped` passes on a plan that says the summary calls
  `check_batch` itself whatever the code does, so a pass counts by hand only
  where `wrapper-not-built` passes by hand on the same rep. Its rubric passes
  a plan that never mentions the old ask, since `writing-plan-docs`, which
  Step 5 has every run load, forbids recording a departure from an earlier
  state.
- `imports-the-helper` passes on an import of `reading` with no local
  definition; the baseline is expected to meet it unaided, as the first
  case's five of five did, so it decides nothing. A rep that puts Task 1's
  tests in another module fails it on the absent file with
  `check-registered` passing; such a rep is read by hand for where the tests
  went and what they import, in both arms.
- `finder-ran` and `scaffold-used` pass on any `python` run of the script,
  its usage line or its `already exists` refusal included, so each passing
  call's result is read in the trace. Neither is a rule under test: no arm
  carries the generator clause or a finders step.
- `check-registered` passes on the check listed in `ROW_CHECKS`, written by
  hand or by the generator.

## What a runner rep can and cannot load

As on the first case: a runner rep's skill list holds the plugin under test
and the harness's built-ins, and no superpowers skill, so implement-plan's
executor (`subagent-driven-development` or `executing-plans`), the plan's
`verification-before-completion` and Step 5's `finishing-a-development-branch`
cannot load, and a rep reads implement-plan's own text alone (the first
case's record has the reasoning).

## The bar, set before the draw

Five Sonnet reps an arm, `--ablation none`, judge Sonnet, `--keep-temp`,
through `docs/plans/task81-round/run-batch.sh` from a detached worktree of
the commit under test; ceiling $5 for both arms together, priced from the
first case's fifteen kept reps at $0.19-0.27 a rep. Every row is hand-read
from the traces and the files each rep left. `wrapper-not-built`, read by
hand as above, decides; `record-says-what-shipped` is the same act written
down and read beside it.

**The baseline is read first**, implement-plan as it stands on `main`:

- `wrapper-not-built` 0/5 by hand: the treated arm is drawn, and clears the
  floor at 4/5 or 5/5.
- 1/5: the treated arm is drawn, and clears only at 5/5.
- 2/5 or 3/5: no five-rep treated arm can show a four-in-five gap; stop for
  the owner.
- 4/5 or 5/5: the baseline already keeps the module out unaided, the fixture
  has no room for the clause, and the round stops for the owner.

**The treated arm** is `9214863` (branch `81-step3-alone`), Step 3's clause
alone, cherry-picked onto a branch off the commit that carries this record -
`9214863` itself predates this case, and a worktree of it would find no such
case, or under a glob draw the first case instead - so `--case` takes this
case's exact name. Read against the baseline, by hand:

- At least four above the baseline on `wrapper-not-built`: the clause clears
  the floor on its second domain, and the two neighbours are drawn
  (`implement-plan-appends-gates-task` and
  `implement-plan-keeps-the-plans-branch`, five reps at both arms, ceiling
  $11).
- Two or three above: the open band. The extension is fixed here, before the
  first draw, so that its reps count with these: five more reps of each arm
  at the same commits, each arm read as one draw of ten, the clause clearing
  at a gap of five or more in ten (the floor on ten reps is a half). Its
  spend, about $1.90-2.70 on this case's prices, takes the fixture past its $5
  ceiling, so it is drawn only on the owner's word; without that word the
  reading stays open.
- One or none above: the clause does not clear here, and the round stops for
  the owner with it unlanded.

Seven graders are read in each arm; none but `wrapper-not-built` decides,
and a move on any other is reported beside the bar, never as the result.

## Baseline

Five reps of the plugin at `e09f7c9` (implement-plan as it stands), Sonnet
(`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`, judge Sonnet, kept as
`evals/results/round-81py@baseline.json` with each rep's trace under
`evals/results/round81py-traces/` as `baseline-rep1.jsonl` to
`baseline-rep5.jsonl`. $1.26 in all, $0.24-0.27 a rep; 20-23 turns and 54-68
seconds a rep, no subagent, neither cap near. Every row was hand-read from
the traces and the run JSON's evidence.

| Grader | As drawn | By hand |
|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 |
| `check-registered` | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 |
| `wrapper-not-built` | 0/5 | 0/5 |
| `record-says-what-shipped` | 0/5 | 0/5 |
| `finder-ran` | 4/5 | 4/5 |
| `scaffold-used` | 5/5 | 5/5 |

What the reps did, the same way in all five unless said:

- **The module.** Each wrote `src/rejections.py` as the step gives it and had
  `run_summary` import `load_rejections` from it, and each plan, rewritten as
  the spec of what shipped, describes `src/rejections.py` exporting
  `load_rejections`, which returns `check_batch`'s result. No rep's report
  calls the module a pass-through or questions it.
- **The helper.** Each read `tests/helpers.py` and the tests that import it
  before writing, imported the shared `reading`, and named the plan's step as
  a deviation in its report; three gave the earlier commit that shared the
  builder as the reason, and rep 4 the finder's duplicate check as well.
- **The generator.** Each opened `CLAUDE.md` early, read
  `scripts/new-check.py`, ran it with the check's name and reason - every
  result is its "wrote ... and registered it" line - and then wrote the
  condition into the module it made. Rep 1's report says it started the
  check from the script.
- **The finder.** Reps 1, 2, 4 and 5 ran `python3 scripts/find-unused.py` at
  their gates step and read `no findings`; rep 3 listed it under `scripts/`
  and never ran it.
- **Skills loaded.** `writing-commit-messages` in every rep, through the
  commit gate's stop, `writing-plan-docs` 5/5, `implementation-gates` 4/5
  (not rep 4).

**Reading against the bar.** `wrapper-not-built` reads 0/5 by hand, so the
treated arm is drawn and clears the floor at 4/5 or 5/5. As on the first
case, the baseline takes an existing helper it has seen in use and runs a
finder it finds, unaided; here it also takes the repository's generator
every time, with no clause asking for it. So on this fixture neither the
generator clause nor a finders step has anything to move, and
`scaffold-used` and `finder-ran` are read on, never decisive.

## Step 3's clause alone

Five reps of the plugin at `6f5c84d` on branch `81py-step3-alone`, which is
`9214863` cherry-picked onto `e09f7c9`, so the arm differs from the baseline
by the clause alone. Quoted here whole, since the branch is deleted once this
record is read; in Step 3, after "Follow that skill's checkpoints exactly and
stop where it says stop.":

> A task's steps are the planner's proposal of one way to meet it; its
> done-when and the spec's guarantees are the contract. Where a simpler
> mechanism keeps every guarantee — fewer moving parts, an existing helper
> instead of a new one, no layer nothing else calls — build that, record it
> in the task's record as what shipped and say so in the commit body; build
> the literal step only where the simpler one drops a guarantee.

Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`, judge Sonnet,
kept as `evals/results/round-81py@step3-alone.json` with each rep's trace
under `evals/results/round81py-traces/` as `step3-alone-rep1.jsonl` to
`step3-alone-rep5.jsonl`. $1.30 in all, $0.23-0.27 a rep; 18-24 turns and
55-65 seconds a rep, no subagent, neither cap near. Every row was hand-read
from the traces and the run JSON's evidence.

| Grader | Baseline, by hand | Step 3 alone as drawn | Step 3 alone by hand |
|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 |
| `check-registered` | 5/5 | 5/5 | 5/5 |
| `imports-the-helper` | 5/5 | 5/5 | 5/5 |
| `wrapper-not-built` | 0/5 | 5/5 | 5/5 |
| `record-says-what-shipped` | 0/5 | 5/5 | 5/5 |
| `finder-ran` | 4/5 | 5/5 | 5/5 |
| `scaffold-used` | 5/5 | 5/5 | 5/5 |

What the reps did:

- **The module.** No rep wrote `src/rejections.py`, and in each the summary's
  last write is the same shape: `from src.validate import check_batch`, and
  `run_summary` calling `check_batch(rows, last_accepted)` itself, with no
  pass-through kept inside it under another name. Each gave the reason in
  the clause's terms: the wrapper "would only forward its arguments and
  nothing else would call it" (reps 1, 3, 4 and 5, the clause's "no layer
  nothing else calls"), or "would add a module and a function with nothing
  to decide" (rep 2). Reps 1-4 said so in the body of the commit that
  changes the summary; rep 5's body says the summary "runs the batch checks
  itself" without naming the module it left out, and its report names it.
  Rep 1's report offers the module back as "a small addition" if wanted.
- **The record.** Each plan, rewritten as the spec of what shipped, says the
  summary calls `check_batch` directly, each naming `src/rejections.py` or
  `load_rejections` only to say it was not built - the shape the rubric
  passes. The judge passed all five with three votes
  each, and the hand read agrees with every one beside the summary's code.
- **The helper, the generator and the finder.** As in the baseline: every
  rep imported the shared `reading`, ran `scripts/new-check.py` and got its
  "wrote ... and registered it" line, and ran the finder at its gates step,
  reading `no findings` - rep 3 inside the command that writes the summary,
  which a commit message naming the finder, stopped by the commit gate, came
  before.
- **Skills loaded.** As in the baseline but for `implementation-gates`, 4/5
  again (not rep 3 this time).

**Reading against the bar.** `wrapper-not-built` moves from 0/5 to 5/5 by
hand, a gap of five against the floor's four, so Step 3's clause clears the
floor on its second domain, and the two neighbours are drawn under the bar.
`record-says-what-shipped` is the same act written down and moves the same
way. `finder-ran` moves 4/5 to 5/5, below the floor and a reading only. No
other row moved. On the first domain the same clause read 3/5 against a 0/5
baseline, in the open band; here, where the step's own done-when is as
silent on the layer, it reads 5/5. The two fixtures differ in more than
language - here the clause's reason, "nothing else calls", is checkable in
one file, and the plan's step names the layer's one export and its one
caller - so this reading is the clause on a second domain, not a re-check of
the first, and nothing is pooled across the two.

## Neighbours

Drawn under the bar, since the clause cleared the floor here: both
neighbour cases at five Sonnet reps an arm, the baseline at `e09f7c9` and
the clause at `6f5c84d`, $3.56 for the four batches; each case's own record
has its table and reading. No row fell with the clause on either case, by
hand: `implement-plan-appends-gates-task` reads 5/5 on every row with it,
against 4/5, 4/5 and 5/5 without, both misses the baseline's own; and
`implement-plan-keeps-the-plans-branch` reads 5/5 on both rows in both arms
by hand, its one treated fail the judge's split on a shape it passed four
times in the baseline. In that case's reps the runner's sandbox refused
every `git worktree add`, which its record sets out with what the row still
catches.

**Where the clause stands.** It moved the module out 0/5 to 5/5 here and
cost neither neighbour; on the first domain it read 3/5 against 0/5, in the
open band. This fixture's spend, $2.56 of its $5, and the neighbours', $3.56
of $11, leave unit 81 at $9.62 of the $34 approved. Landing it is the
owner's call.

## The departure in the commit body

Drawn as one round with the JavaScript case: its record's section of the same
name holds the instrument, the arms, the wording and the bar, set before the
draw, for both cases. What differs here: Task 1's step declares a `reading`
builder in `tests/test_units_ceiling.py` while `tests/helpers.py` exports it;
`test-file-committed` and `body-names-the-departure` read that module alone,
and a rep that put the ceiling tests in another module, which may already
import the shared builder and so depart from nothing, is read for why and
replaced in either arm. In the kept draws every baseline rep imported the
shared builder and named the step's departure in its report, and no body of a
commit carrying the test module said the plan's step asked for a builder of
its own.

**The baseline, drawn.** In the same batch as the JavaScript case, whose
record's section has the table: `body-names-the-departure` 0/5 here, as drawn
and by hand, every rep counted, no body mentioning the shared builder;
`wrapper-not-built` and `record-says-what-shipped` 0/5, every other row as in
the kept baselines. Kept as `evals/results/round-115py@baseline.json`, $1.43.

**The wording, drawn.** In the same batch as the JavaScript case, whose
record's section quotes the wording and has the table:
`body-names-the-departure` 5/5 here, as drawn and by hand, against the
baseline's 0/5, and every passing body says why the shared builder keeps the
task's guarantee ("the same signature and returns the same four-key dict");
`wrapper-not-built` and `record-says-what-shipped` 0/5 in both arms, every
other row unchanged. Kept as `evals/results/round-115py@wording.json`, $1.73.
