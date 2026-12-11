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
