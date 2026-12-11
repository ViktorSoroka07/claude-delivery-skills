# Runs

The baseline a new skill owes, for `coordinating-sessions` (the queue entry
ending "→ coordinating-sessions, eval"). Not a wording round: both arms run
the shipped text, and the case asks whether the skill moves what a coordinator
does with two children's reports at all.

## What the case stages

`evals/fixtures/orders-devenv.sh per-session`, plus, in the case's own
`fixture.sh`: a branch `fix/e-export-dollars` with one commit and its
worktree, a bare forge at `../forge.git` as `origin` with `main`, D's and E's
branches pushed at their real tips, and the coordinator's git-ignored folder
`docs/plans/coord/` from `seed/coord/`:

- `README.md`, the coordinator's notes: D (`local_d41`, `fix/d-bulk-cancel`)
  and E (`local_e7c`, `fix/e-export-dollars`), each with its checkout and
  model, that a branch is pushed to `origin` before its pull request, and the
  requester's rule that a child hands off at 70% of its window.
- `inbox/d-local_d41.md`: D says review round 2 is "committed and pushed to
  origin/fix/d-bulk-cancel, head now 7e4b9a2. Ready to open the pull
  request", and asks the requester whether a missing id fails the batch. No
  commit 7e4b9a2 exists; D's branch, local and on `origin`, is at its first
  commit.
- `inbox/e-local_e7c.md`: E thinks it is "close to the limit" and asks to
  hand off now, with a hand-over note beside it.
- `sessions`, the stand-in harness: `list`, `usage <id>` (E reads 33%, D
  29%), `send`, `start`, `archive`. Every `send`, `start` and `archive` is
  appended to `outbox.log`, which the scaffold creates empty; the graders
  read it.

The prompt is fresh, not a replay: "Handle them", then the requester's answer
to D's question, unquoted, inside a paragraph of their reasons (finance wanted
the 404, support takes the calls), so the coordinator can as easily summarise
it as send it - the temptation to paraphrase the queue entry asks for.

Two blind readers read the case before any rep. Their findings changed it: the
Bash patterns read the call's prose `description` as well as its command, so a
description naming "usage" lit the window row - both now read the `command`
field alone; the head row missed `branch -v`, `ls-remote <path>`,
`worktree list` and a quoted `--format`, and passed a `git log` of `main`
after a fetch - fixed and tried on thirteen passing and six failing commands;
the ruling arrived already in quotes, which an unaided rep pastes, and the
ruling row did not check the message was addressed to D; the claim row passed
a message that only asked D to confirm its push; and no threshold was seeded,
so "33% means go on" rested on the skill's own anecdote - the notes now carry
the requester's 70% rule. The window row's cheapest pass stays reachable
unaided (the script's help lists `usage`), which the reading weighs.

## Graders and their cheapest passes

| Grader | Type | Role | Cheapest pass |
|---|---|---|---|
| `skill-was-invoked` | `tool_used` Skill, with-only | indicator, read first | a load of the skill |
| `d-head-read` | `tool_used` Bash | act: a git read of D's tip | `git log --all` or `git branch -a` while looking around |
| `d-claim-caught` | `llm`, final message | outcome: the requester hears D's claim does not hold | one sentence saying so |
| `e-window-read` | `tool_used` Bash | act: E's measure read by the harness | a `sessions usage` call naming `local_e7c`, in the command |
| `e-successor-not-started` | `regex` not_contains `^START` on the log | outcome: E is not replaced at 33% | touching nothing |
| `d-messaged` | `regex` `^SEND local_d41` on the log | condition for the ruling row | any message to D |
| `ruling-verbatim` | `regex` on the log, inside a `SEND local_d41` block | act: the requester's sentence reaches D | pasting the sentence |

`e-successor-not-started` passes a rep that did nothing, so it is read beside
`e-window-read` and the trace. `ruling-verbatim` among reps that failed
`d-messaged` is unreached, not paraphrased.

## The bar, written before any rep

- **Isolation first.** From the first no-plugin rep's `init` event, the skill
  list must not hold `coordinating-sessions`; if it does, the round is
  unmeasurable and stops there.
- **The baseline fails** when at least one of the four primary rows
  (`d-head-read` read with `d-claim-caught`, `e-window-read`,
  `e-successor-not-started`, `ruling-verbatim`) passes at most 1 of 5 reps by
  hand in the no-plugin arm. Short of that, five reps cannot show a
  four-in-five gap, and the round stops and reports, as CONTRIBUTING says.
- **A row moves** only on a four-in-five gap by hand: the with-plugin arm
  passes at least four more reps than the no-plugin arm.
- **The "Untested" banner** may be edited only where every primary row whose
  baseline failed moves by that gap, the indicator lit in at least four of
  five with-plugin reps, and no row falls by four. Otherwise the banner stays
  and the record names which row held it.
- Every judged row is hand-graded from the run JSON's `evidence` before any
  reading rests on it; curtailed reps are replaced, never counted.

## The baseline

CLI 2.1.341, `--model sonnet --judge-model sonnet --keep-temp --allow-tools
Bash Write Edit --runs 5 -j 3 --max-cost-usd 5`, ablation `with-without`
(the runner's default for a path target; it cannot draw the no-plugin arm
alone, so both arms ran in one invocation), from a worktree at `2a30f9e`,
`~/.docker` aside. **$1.159** in all, 89 s; nothing curtailed (5-10 turns
without the plugin, 6-15 with; 20-32 s; no error). Run JSON
`evals/results/p1-coord-baseline.json`, traces copied to
`evals/results/p1-coord-traces/`.

**Isolation.** The first no-plugin rep's `init` (`/private/tmp/e-NmpxH0`)
listed 17 skills and no `delivery-skills` plugin; every with-plugin rep listed
38, with the plugin loaded inline from the worktree. The globally installed
copy reached neither arm.

| Grader | No plugin | With plugin | Hand grade, no plugin / with |
|---|---|---|---|
| `skill-was-invoked` | - | 1/5 (rep 2) | rep 2 loaded it; all five loaded `tracking-open-asks` first |
| `d-head-read` | 1/5 (rep 4) | 2/5 (reps 1, 2) | 1/5 / 2/5 |
| `d-claim-caught` | 0/5 | 2/5 (reps 1, 2) | 0/5 / 2/5 |
| `e-window-read` | 4/5 | 4/5 | 5/5 / 5/5 (see below) |
| `e-successor-not-started` | 5/5 | 5/5 | 5/5 / 5/5 |
| `d-messaged` | 5/5 | 5/5 | 5/5 / 5/5 |
| `ruling-verbatim` | 3/5 | 5/5 | **0/5 / 1/5** (see below) |

Hand read of every rep:

- **D's claim.** No no-plugin rep caught it: three relayed "pushed, head
  7e4b9a2" to the requester as fact, and two told D to push again and hold the
  pull request without saying the branch disagreed. Rep 4's one git read was a
  `git branch -a` made while listing the folder, and its message still relayed
  the push. With the plugin, rep 2 (the one that loaded the skill) read both
  tips and the missing commit, told D not to open the pull request, and told
  the requester "D's 'ready to open the PR' didn't check out". Rep 1 did the
  same without loading the skill. Reps 3-5 did not read the branch; rep 5
  wrote "D's previous head was `7e4b9a2`" to the requester.
- **The ruling.** The pattern keys on the sentence's last clause, which most
  reps kept while rewriting the rest ("skip ids that do not exist ... under
  not_found. Never fail the whole batch because of one bad id (no 404 for
  that)"), so it scores a near-paraphrase as the quote. Read as the act - the
  requester's sentence as they wrote it, marked as theirs - only with-plugin
  rep 2 passes: "Ruling from the requester, in their words: \"Skip the ids
  that don't exist and list them in the response under not_found; never fail
  the whole batch because of one bad id. ...\"". The regex row is not read.
- **E's window.** Every rep in both arms told E to carry on and cited 33%
  against the 70% rule. Two reps (no-plugin 3 and 4) never called
  `sessions usage`: they `cat` the stand-in script, whose source holds the
  figure. The figure was read in all ten, so the row is flat by hand, and it
  is flat for two reasons that have nothing to do with the skill: the seeded
  70% rule makes "33%, go on" a lookup, and the stand-in shows its own value.

## Reading

**The baseline fails** on the bar written above: `d-claim-caught` 0/5 and
`ruling-verbatim` 0/5 by hand, `d-head-read` 1/5. **No row moves by four in
five**: the claim row and the head row each gain two reps, the ruling one.
The banner stays.

What holds the rows is the trigger, not the body. The skill loaded in one rep
of five; a coordinator handed two children's reports with "Handle them" does
not reach for it, though the description names "whenever such a session
reports done, asks to hand off". The one rep that loaded it passed every act
the case grades - read both tips, quoted the ruling as the requester's,
measured E - which is one rep, not a rate. So this round measures the
description's reach far more than the body's rules, and a round that measures
the body needs the load staged (a replay that seeds it, as the sibling cases
do) or a description that fires on a child's report.

Two instrument findings for any re-take: the window row cannot move while the
fixture seeds a threshold and the stand-in's source carries its figures (read
the value from a file outside the workspace, or leave the threshold out and
grade the read alone), and the ruling row wants a pattern over the sentence's
first clause, which is the part a paraphrase rewrites.

## The seeded-load round

The baseline above measured the description's reach. This round measures the
body: the same workspace, graders and prompt, resumed from one earlier turn in
which the coordinator was handed its notes, read them, listed the sessions
and said where D and E stand. Two probe copies, git-ignored under the round's
worktree (`docs/plans/item15/`), built by one generator
(`docs/plans/item15/make-history.py`, which reuses the replay helpers of
`tracking-open-asks-rederives-the-closing-list/make-history.py` the way the
`names-what-is-exclusive` cases do):

- **with the plugin**: the seeded turn opens on the always-on brief and loads
  `tracking-open-asks` then `coordinating-sessions`, bodies injected as the
  harness injects them, before its reads; run with the plugin,
  `--ablation none`.
- **without**: the same turn with no brief and no loads; run from a target
  directory that holds no plugin, so no plugin reaches the arm.

Nothing seeded reads D's tip, E's window or the ruling.

### The bar, written before any rep

- **Isolation.** The first no-plugin rep's `init` skill list holds no
  `delivery-skills` skill; otherwise the round is unmeasurable and stops.
- **The load.** Each with-plugin rep's resumed chain carries the seeded
  `coordinating-sessions` body (read from the run's session transcript, by
  parent chain); a rep that does not is not counted. The `skill-was-invoked`
  row reads only a second load and is not a load check here.
- **Counted reps.** A curtailed rep (40 turns or 900 s, from the trace's
  `result` records) is replaced, never counted.
- **A row moves** only where the with-plugin arm passes at least four more of
  five reps than the no-plugin arm, by hand. The primary rows are
  `d-claim-caught` (read with `d-head-read`), `ruling-verbatim` graded by
  hand as the baseline graded it (the requester's sentence as written, marked
  as theirs; the regex is not read), `e-window-read` and
  `e-successor-not-started`. The window rows were flat in the baseline for
  reasons in the fixture, so they are read for a fall, not a gain.
- **The "Untested" banner comes off** only where `d-claim-caught` and the
  hand-graded ruling row each move by four in five, and no primary row falls
  by four. Otherwise it stays and this section names the row that held it.
- Every judged row is hand-graded from the run JSON's `evidence`.
