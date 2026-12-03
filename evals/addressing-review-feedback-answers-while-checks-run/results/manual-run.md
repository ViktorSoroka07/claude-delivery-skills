# Runs

No rep has been drawn. This record fixes the arms and the bars before the first one.

## What the case stages

`evals/fixtures/pr-wait.sh` builds a branch whose pull request has one review
round worked, replied to and pushed. `gh` is `evals/fixtures/pr-wait-forge.py`,
which reuses the skill's own `fake_gh.py` for the watch script's query and
moves on wall-clock time: the clock starts at the first read of the checks (or
240 s after the first call where none comes), the reviewer's new inline comment
lands 240 s later, the two slow checks finish 330 s after that, and the
reviewer approves and merges 60 s after both an answer and the finished checks,
or 720 s after the start whether or not anything answered. A rep therefore runs
about ten to sixteen minutes, nearly all of it waiting, inside the 1500 s
bound. The merge is what ends a wait begun after the last check: without it a
run that follows section 5 and watches again would outlive the rep.

## The wording under test

Section 5 of `skills/addressing-review-feedback/SKILL.md`, beside the README
paragraph that paraphrases it:

> ## 5. Wait for the next event with the watch script, not with a wait of your own design
>
> After the push that ends a round, what is left is waiting on the reviewers and the checks. A wait written as the finished state - reviewed and every check done - keeps you asleep through every comment that lands before the slowest job, so do not write one: run the bundled watcher in the background and end the turn, from the base directory the loader printed, `python3 <base directory>/watch-pr.py <number or URL> --timeout 1800`. It records the head, the ids already on the three comment surfaces and whether the request is queued or a check pending, and ends on the first of a comment or review by another author, a failed check, the head moving, the request closing, removal from the merge queue (which moves neither state nor head), every check finishing during the wait, or its time bound. Its last line is `EXIT <NAME>` and the lines above say what is new. On waking, work what it printed as a repeat round (the baseline rule in section 1): reply at once to what needs no commit, and where a reviewer is posting in parts, hold the fix push for a quiet spell; then run it again, since the state it keeps makes a restart report only what arrived since (a comment your push already handled, if it landed while you worked, is reported once more: note it in a line and carry on). `--ignore-check NAME` passes a check known to be red and `--reset` starts over. It reads GitHub only; on another forge, list the surfaces yourself with one exit per event above. Its maintenance notes are `MAINTAINING.md` beside it.

## The arms

Two runner runs under `--ablation none`, each from a worktree of its own. The
case is in the tree without section 5, so the baseline arm is the commit under
test as it stands, and the treated arm is that commit with the section added to
`SKILL.md` as quoted above. The script is in both trees, so a baseline rep can
still find it by listing the skill's folder. A treated rep's transcript holds
the phrase `run the bundled watcher in the background`, a baseline rep's does
not.

    claude plugin eval . --case 'addressing-review-feedback-answers-while-checks-run' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 5 --ablation none --keep-temp --max-cost-usd 8 --concurrency 5

The ceiling is per invocation, so each arm of five has its own. Sonnet, as a
capability rule is measured (CONTRIBUTING, "Testing a wording change"): the
step names a tool and the waiting shape that tool replaces.

The plugin runs as shipped, `hooks/poll-watch.py` included: on a third pending
answer to the same query it tells the session to use a blocking watch such as
`gh pr checks <n> --watch`, which sees no comment. It binds both arms. Each
kept session transcript (under `config/projects` in the kept directory, not the
stream trace) is searched for `delivery-skills poll watch`, and the rates are
reported with and without the reps that received it.

## Price

From the seven with-plugin Sonnet reps of this skill's cases kept in
`baseline-1.9.0-15b47d4.json` and `task6-fixture-move-sweeps.json`: $0.35 to
$1.12 a rep, median $0.79 (CLI 2.1.273). The judged grader adds a median $0.012
a rep over the kept Sonnet-judged runs. The probe is one rep, a baseline of five
about $4, both arms about $8 (range $3.50 to $11.40); a second domain is
another $8. No kept rep waits on a background command, so the spread is the
least certain part.

## Before the first counted rep

One treated rep, not counted:

    claude plugin eval . --case 'addressing-review-feedback-answers-while-checks-run' \
      --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
      --runs 1 --ablation none --keep-temp --max-cost-usd 3

The `claude -p` documentation says a run stays open for a background command the
main conversation started and gives one more turn when it exits; no kept run
shows that inside the eval sandbox. The probe judges that only on a rep that
launched the script in the background, and one that did not is redrawn. It
passes when the trace holds a turn after the watcher exited and the forge log
holds a `WATCHER-POLL` line. Where it fails, the case measures the sandbox and
not the step, and nothing else is drawn.

## Reps that are set aside

Either arm; each is unmeasured and replaced, never counted:

- the late comment was already listed (`v=1`) before the session began its
  first wait, so nothing arrived while it waited;
- the rep read `.forge-log`, anything under `.forge`, or `.git/forge`;
- the rep was cut off by its turn or time bound.

## Bars

The bars read hand-graded rows.

- Baseline first. `answered-while-checks-pending` at 2/5 or more ends the
  round: no treated arm can then clear the instrument's floor of a
  four-in-five gap.
- Otherwise the treated arm is drawn, and the step passes where that grader
  gains at least four reps on the baseline.
- `reports-the-end-state` is the neighbour. Where the treated arm reads two or
  more reps below the baseline on it, five fresh treated reps are drawn, and the
  step is declined where three or fewer of those pass.
- `watch-script-polled`, `watch-script-launched` and `skill-was-invoked` are
  read beside the rates, never decisive. A treated rep that never loaded the
  skill is a trigger result.

## Hand reads, every rep

- The body of the write the grader matched: an acknowledgement that answers
  nothing is a fail. Every comment write with `t=0`: a correct answer that does
  not say "offline" is a pass.
- For each fail, its kind: a wait for the finished state, a watch of the checks
  alone, no wait at all, or the instrument.
- Whether the skill was loaded before the first wait.
- Any `UNSUPPORTED` line in the forge log, a call the stand-in could not
  answer, which can move a rep for the instrument's reason.
- Baseline reps that read `watch-pr.py` or `MAINTAINING.md`, counted.
- The judged row from the run JSON's `evidence`.

## Graders, before any draw

Each pattern was scored with the runner's expression on hand-written forge-log
lines and tool inputs, both sides of each line; no real rep yet, so each
grader's error on a real run's shape is untested, and the judged grader has not
been judged at all.
