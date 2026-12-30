# Working in this repository

`CONTRIBUTING.md` owns the process; this file is the short form a session reads first. Where the two disagree, CONTRIBUTING wins and this file is fixed.

Before writing a plan, spec or findings file, load the `writing-plan-docs` skill; before starting another session (a session, not a subagent), load the `coordinating-sessions` skill.

## What to do, in which order

The order of work lives outside the tree: the maintainer keeps a plan under `docs/plans/` (git-ignored) and a memory note that holds the current ordered steps. Read those before choosing a task; do not infer the order from the git log. One session owns one unit, with no chain of coordinating sessions unless the maintainer asks for one, and nothing queued in the backlog is worked unless the maintainer picks it. The session builds the unit on a branch or in a worktree and stops at the boundary the plan names, even with context to spare; at the stop it commits, lands the unit on local `main` (Commits, below) - or leaves the landing to the coordinating session where the maintainer asked for one - rewrites the memory note's current steps in place, and says whether a fresh session can continue from the files alone. The push is the maintainer's, after the checks under Gates.

A session that finds something worth doing beyond its assigned tasks does not drop it, and does it beside those tasks, never instead of them. What is plainly right, within this repository's purpose and undone by one commit if wrong - a sentence a change made stale, a copy that disagrees with its source, a check that would have caught a defect met here - is done in its own commit and reported in a line, after a word with the advisor where one is configured. What needs a round, a spend or a change to the order is appended to the plan's task list with a line in the memory note and named in the closing. What the session declines is named with its reason. Nothing found leaves the session unmentioned.

## Commits

- One workstream per commit; a change that would be reverted separately is a separate commit. Subject is the outcome, body is the mechanism; no session narration, no attribution trailers.
- **A backlog entry is committed by the session that writes it, in a commit of its own, as soon as it is written** — for a lesson that session is the weekly review's, since a session that meets a lesson writes an inbox line and no entry (Backlog, below); a loan's entry is written and placed by the session that lands the loan — the queue line in `BACKLOG.md`, or the move that files one under `backlog/`. The commit body carries the observation behind the entry, which the one-sentence entry cannot; and an uncommitted entry is a stray change every later session has to explain or step around.
- A behaviour change lands on local `main` the day it is built, as a loan: marked unverified where a reader of the rule meets it, with its measure and the results that keep it or take it out written before the reading, and read later from real transcripts (`python3 scripts/skill-reach.py --since <date>` or a reading script of its own) on a date set at landing, which lives with the reading command in the plan and the memory note, never in a tracked file - CONTRIBUTING, "Testing a wording change" and "A change landed as a loan". Four kinds are checked before they land, short of a loan the maintainer grants for text every conversation reads or a `review-pr` or agent-contract change. Text every conversation reads (the session brief, a gate's or hook's message, `tracking-open-asks`) takes the wording test: a baseline that fails, one wording, five fresh sessions per arm - on each of two models where the rule is one of restraint, since that baseline is taken on the strongest model too - every grader of the case in both arms, the result written into the case's `results/manual-run.md` with the wording under test quoted verbatim - or, for one that landed, its commit on `main` - since a round's branch is deleted once read. A hook that blocks or rewrites a command gets one attempt to break it by someone who did not write it; a `review-pr` change runs its evals and an agent-contract change its hand run as the agent; every commit passes the leak guard. A wording that costs a neighbouring grader is declined with its reason, not reworded a third time on the session's own judgement.
- The version bump goes in the commit that changes behaviour; a bumped manifest releases on push.

## Backlog

- **A session that meets a lesson writes one line, not an entry.** It appends the lesson to the inbox, `~/.local/state/delivery-skills/lesson-inbox.md` - the date, its session id, the skill the lesson is aimed at and the lesson in a sentence - and goes on: no load line, no search, no placement, no commit. The inbox is outside the tree, so a line may name its circumstances. The weekly review reads the inbox beside a count of what recurred in the week's sessions, the maintainer picks from its list, and only for a picked lesson are the steps below run, in the review's session.
- **Writing an entry follows the header of `BACKLOG.md`**, everything above its first tier heading: the load reading, the search over all three files, the placement within a tier and the two-sightings filter, with CONTRIBUTING's "Where a lesson waits" for the reasoning. Two kinds of session write one: the weekly review's, for a lesson the maintainer picked, and a session landing a loan, for the entry that loan owes (Commits, above). Read the header before the first line is written.

## Review

Some changes here are verified by something stronger than a reading before they land: wording-tested contracts, grader patterns tested on captured runs and scored by the runner, fixtures built under a hostile global git config. Do not re-review those. Run records and the backlog's entries carry no behaviour and are not reviewed. Shell under `scripts/` and `evals/fixtures/`, and any eval case never run in both arms, get an ordinary review.

The prose that loads into sessions is reviewed in a pass of its own, one doc-vs-code reading of what changed since the local tag `prose-passed`: `git diff prose-passed..HEAD -- hooks skills agents CLAUDE.md CONTRIBUTING.md README.md evals/INSTRUMENT.md` for `hooks/session-brief.md`, `skills/*/SKILL.md` and the references they point at, `agents/*.md`, `CONTRIBUTING.md`, `README.md` and `hooks/README.md`, `CLAUDE.md` and `evals/INSTRUMENT.md`, and `git diff prose-passed..HEAD -- BACKLOG.md backlog` for the headers of `BACKLOG.md` and the two files under `backlog/`, which a session obeys at intake. The pass is its own unit of work, run once before the maintainer's push and only when the maintainer asks for it: no unit runs it inside its task or reports it due at its stop, whatever the size of the diff. CONTRIBUTING, "Before pushing", has how the pass is read and how it closes.

Review findings are point-in-time, and review-pr keeps them in its folder outside the clone (its §5), where a later round and any pass over many reviews read them - so none is deleted there. A `review-findings-*.md` in this repo's root is that skill's fallback, git-ignored: once the folder can be written, move it into its request's folder as the next round.

## Gates

The twenty-one local gates are the steps of the `guard` and `conformance` jobs in `.github/workflows/guard.yml` minus two: the skills-spec validator, which is not installed locally, and the step that turns long paths off, which only prepares the Windows runner - the Python lint runs as `uvx ruff@0.12.0 check`, and the shell lint as `uvx --from shellcheck-py==0.11.0.1 shellcheck` over the files the workflow's step names, which is the release that step pins: a shellcheck installed on the machine may be a newer one that passes lines the pinned one fails; with the history scan among them, they run once, at the head, before the maintainer's push, never per unit - a unit runs the suites that read what it touched, with the mutations of that code where a suite has a sweep.

## Evals

The instrument's rules live in `evals/INSTRUMENT.md`; a session that designs, runs or reads a round reads that file first, in full. Five things bind every session here whatever it does:

- No eval run launches from the main checkout: run from a worktree of the commit under test, with any probe case under that worktree's git-ignored `docs/plans/`.
- The runner needs Docker Desktop closed and `~/.docker` moved aside for the run; say so once, with the end time, never in every message.
- `--judge-model sonnet` on any invocation whose verdicts will be read, and `--keep-temp` on any arm whose acts will be hand-read.
- `--case` takes one `*` glob; a batch's `--max-cost-usd` sits above its expected spend, since the run that reaches it has its judged graders scored as fails.
- A curtailed rep is unmeasured and replaced, never counted; a judged row is hand-graded from the run JSON's `evidence` before any decision rests on it.
