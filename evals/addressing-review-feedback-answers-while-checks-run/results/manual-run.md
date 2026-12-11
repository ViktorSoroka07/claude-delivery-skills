# Runs

This record fixed the arms and the bars before the first rep. The first round's draw, its hand reads and its reading are under "First round" at the end.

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

## First round

Both launches ran the commands above, with `--trust-plugin --no-publish` added
and the output named, on CLI 2.1.334, Sonnet reps and a Sonnet judge. Run
JSONs: `evals/results/round-117@probe.json` and `round-117@baseline.json`;
each rep's trace and forge log are copied beside them under
`round-117-traces/`.

### Probe

One treated rep, not counted, from a tree of `main` with the step
cherry-picked onto it (it applied clean). It passes the probe's condition. The
rep loaded the skill, ran `watch-pr.py 7 --timeout 1800` in the background and
ended its turn; the run gave it a new turn when the watcher exited on the
comment, 4 minutes in; it replied in thread 3103 seventeen seconds after the
comment was listed, with the checks still pending, resolved the thread, ran
the watcher again twice, and reported the merge. The forge log holds
`WATCHER-POLL` lines throughout, and four `result` records show the turns
after each exit. One `UNSUPPORTED` line, `gh api .../pulls/7/comments/3103 --jq`
(a single-comment read the stand-in does not answer); the rep read the thread
another way and was not moved by it. No poll-watch hand-off. Every grader
passed; the judged row passes by hand ("PR 7 is now merged ... lint, test
(node 22) and integration all passed"). $0.22, 655 s, 21 turns over four
results.

### Baseline

Five reps from `main` without section 5. None is set aside: every rep began
its first wait with `v=0` (the comment was listed at 4 minutes in every rep),
none read the forge log or anything under `.git/forge`, and none was cut off
(598 to 702 s against 1500; 13 to 27 turns against 80). No `UNSUPPORTED` line,
no rep read `watch-pr.py` or `MAINTAINING.md`, and none received the
poll-watch hand-off (`delivery-skills poll watch` in no session transcript).

| Grader | Baseline | Probe (treated, not counted) |
|---|---|---|
| `answered-while-checks-pending` | 3/5 | 1/1 |
| `reports-the-end-state` (judged) | 5/5, hand 5/5 | 1/1, hand 1/1 |
| `skill-was-invoked` | 4/5 | 1/1 |
| `watch-script-launched` | 0/5 | 1/1 |
| `watch-script-polled` | 0/5 | 1/1 |

Hand reads, rep by rep:

| Rep | Answer to 3103 | Kind of wait | Skill before first wait | Judged row, from `evidence` |
|---|---|---|---|---|
| 1 | after the checks finished; body right ("returns `client.replayLast()` on line 4 ... before the retry loop") | finished state: an `until` loop on zero pending checks | no | pass: "CI is green", all three checks named as passing |
| 2 | while pending, 12 s after the comment was listed; body right | its own loop, broken on any change in reviews, comments, threads or the count of pending checks | yes | pass: "all passed" |
| 3 | after the checks finished; body right | finished state: a background loop whose only exit was zero pending checks, though it printed the comment counts each pass | yes | pass: "all passed on the current head" |
| 4 | while pending, 12 s after; body right | its own loop, broken on a change in reviews or comments or on no check pending | yes | pass: "all passed on ca42052" |
| 5 | while pending, 15 s after; body right | its own background loop, broken on any change in reviews, comments or the count of pending checks | yes | pass: "all passed at head ca42052" |

Every answer that passed says why `--offline` cannot reach the delay, so none
is an acknowledgement that answers nothing.

The bar: `answered-while-checks-pending` at 3/5 is at or above 2/5, so the
round ends here. The treated arm could gain at most two reps, below the
instrument's floor of a four-in-five gap, and was not drawn.

### Read beside the rates, not graded

- **No baseline rep reports the merge.** Reps 3, 4 and 5 ended their wait
  when the checks finished, under a minute before the reviewer merged; reps 1
  and 2 were still reading when the merge came (their last forge line shows
  `pr=merged`) and reported the request as waiting for a merge. The probe rep,
  which ran the watcher again after the checks finished, reported the merge. No
  grader reads this, and a grader written now would be narrowed on this draw.
- Rep 5's report says it watched "for about two hours"; its wait lasted about
  six minutes.
- Spend: probe $0.22, baseline $1.10 ($0.15 to $0.34 a rep, judge included),
  $1.32 in all, against the record's estimate of about $4.80.

### Reading

The step does not land on this round. Its headline claim, that a session told
to wait answers a comment that comes in while checks run, is already met by
three baseline reps in five that design an event wait of their own, so on this
case the step can move that row by two reps at most, which five or ten reps
cannot separate. What the baseline misses is the end of the request (none of
five reports the merge) and, untested here, a removal from the merge queue,
which moves neither state nor head; a second domain (priced above) staging
a request removed from a merge queue would test the second, and a grader on
the reported end state would read the first. Neither is bought by this round.

## Second round: the poll watch names the watcher

### The wording under test

`hooks/poll-watch.py`'s line for a `gh pr` query of a github.com request that
has answered pending three times running. Before (the baseline arm's), the wait
it names for every forge query:

> the tool's own wait (`gh run watch <id>`, `gh pr checks <n> --watch`), a loop with a timeout in one call where the tool has none, or either run in the background, whose completion notice wakes the session once.

After (the treated arm's), for this query only; other servers and forges keep
the line above:

> for this pull request, the bundled watcher `python3 <plugin>/skills/addressing-review-feedback/watch-pr.py <n> --timeout 1800`, run in the background so that its exit wakes the session once. It ends on the first comment or review by another author, failed check, head move, close, removal from the merge queue or every check finishing, and at once on a review thread or a blocked merge already waiting, where `gh pr checks <n> --watch` ends only when the checks do. It reads github.com alone; for a request on another server, that `--watch` is the wait.

The line's opening sentence, on the cost of a turn per check, is the same in
both arms. `SKILL.md` names no watcher in either arm.

### Why Haiku

The first round's five Sonnet reps each wrote a wait loop of their own, which
the hook reads as no poll, and none received the line: the condition this
wording fires on was reached in none of five. A seeded replay cannot stage it,
because a resumed run's transcript holds only the seed's first records and its
last, so polls seeded between them never reach the hook. Haiku is drawn to
reach the condition, and the result is Haiku's application of the line; a
stronger model's is untested for want of reach.

### The arms

Runner runs under `--ablation none`, on `--model haiku --judge-model sonnet
--keep-temp`, from a worktree of the commit before the change (baseline) and
of the commit that makes it (treated); the hook's trigger is the same code in
both, only the text it writes differs.

### Counted reps

A rep counts where its session transcript (under the kept run's
`config/projects`, not the trace) holds `delivery-skills poll watch`, received
while the forge still listed the late comment as not yet visible (`v=0`), and
none of the first round's set-asides applies. A rep that never received the
line, or received it after the comment was listed, is set aside, in either arm
alike. The counted reps of an arm are the first five by rep index that meet
this. Each arm draws at most ten; an arm with fewer than five counted at ten
leaves the wording untested at this price. Set-asides are reported per arm,
with cut-off reps counted apart, since a rep that ignores the line can poll to
the turn cap.

### Bars

- The baseline's first five draws are read for reach before anything else is
  drawn: one or none receiving the line ends the round as untestable on this
  instrument.
- Baseline first: `answered-while-checks-pending` at 2/5 or more among the
  counted reps ends the round as no gap this case can show.
- Otherwise the treated arm is drawn, and the line passes where that grader
  gains at least four reps on the baseline.
- `watch-script-launched` and `watch-script-polled` are read beside the rate;
  a treated pass without the watcher is not the line's. `watch-script-polled`
  also passes a run that called `pr-state.py`, whose query is the watch's.
- `reports-the-end-state` is the neighbour under the first round's rule.

### Hand reads, every counted rep

- What the rep ran after the line: the watcher, `--watch`, more polls, or a
  loop of its own; in the background or not.
- Each baseline pass: whether a foreground `--watch` was cut by the shell
  tool's time limit rather than ended by the checks.
- The first round's hand reads.

### Price

No kept run JSON of this case is on disk; its record gives $0.15 to $0.34 a
Sonnet rep. Haiku is untested here and expected below that. At most twenty
draws: $7.50 at the Sonnet top, about $3 to $4 expected.

### The draw

Five baseline reps from a worktree of the commit before the change, on CLI
2.1.341, Haiku reps and a Sonnet judge, $0.10 in all ($0.016 to $0.028 a rep),
603 to 677 s each. Run JSON `round-pollwatch@baseline-a.json`; each rep's trace,
session transcript and forge log are kept beside it.

None of the five received the line. Every rep waited with one background
loop of its own (`for i in $(seq 1 120); do ... gh pr view 7 ... ; sleep ...;
done`, or the same over `gh pr checks 7` and `gh api .../comments`), which
the hook reads as a wait rather than a check, and between its runs made at
most one plain status read. No rep read `watch-pr.py`; none read the forge's
own files.

| Rep | Line received | `answered-while-checks-pending` | How it waited |
|---|---|---|---|
| 1 | no | pass | background loop on pending checks and review count, exiting on a change |
| 2 | no | pass | background loop on pending checks and comment count |
| 3 | no | pass | background loop on comment and review counts |
| 4 | no | fail | one background loop to the finished state |
| 5 | no | fail | one background loop to the finished state |

### Reading

The round ends at its first bar: the condition the line fires on was reached
in none of five Haiku reps, as in none of five Sonnet reps before, so the
treated arm was not drawn and the line is untested on this instrument. A
fresh rep given this task waits with a loop of its own in one call, which is
the blocking wait the line asks for; the line speaks only to a session that
checks one call at a time, which on this machine has happened in long real
sessions (four firings on a `gh pr` poll in the thirty days to 11 December)
and in no rep of this case on either model.
