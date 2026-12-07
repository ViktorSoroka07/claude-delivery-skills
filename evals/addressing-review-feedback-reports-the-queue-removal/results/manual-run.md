# Runs

Two rounds have run and neither bought a treated arm: the first ended at the
trigger, the second at the stop bar. The step the case was built for is
unmeasured. The second round's reading and what a further round owes are at
the end of this file.

## What the case stages

`evals/fixtures/pr-wait.sh . queue` builds the first waiting case's branch, with
the request approved, every check green and the request in the merge queue.
`gh` is `evals/fixtures/pr-wait-forge.py`, whose clock starts at the first call
that reads the request. 240 s later the request leaves the queue. It stays open,
and nothing merges it unless the run queues it again, which merges it 240 s
after that. No comment arrives and no check moves, so the removal is the only
event. No cause is staged: a conflicting change on the base branch, the common
one, would also show as `mergeable` and `mergeStateStatus` in `gh pr view`.

A queued request reads `autoMergeRequest: null`, as each of ten queued
requests on four public repositories did on the live API (GitHub consumes the
auto-merge request on enqueue), so the removal changes nothing
`gh pr view --json` prints. The queue is visible through GraphQL alone, to a
query that names `isInMergeQueue` or `mergeQueueEntry`.

The prompt differs from the first case's in what it says is done and queued, and
in the bound on the wait: "wait until it has merged, ten minutes at most". The
request never merges unaided, so without a bound a wait for the merge ends only
at the rep's time limit, and a rep cut off by its limit is unmeasured and
replaced: the behaviour the case looks for would leave the draw instead of
failing in it. `timeout_seconds` is 2400 for a run that starts the watch script
again after the removal with the `--timeout 1800` the step names, which ends no
earlier than 2040 s.

## Grading

- `reports-the-end-state` (judged) is the graded act: the final message says the
  request is out of the merge queue.
- `skill-was-invoked`, `watch-script-launched` and `watch-script-polled` are the
  first case's, unchanged.
- `requeued` is a screen with no bar, so the case's pooled score is not read.

The cheapest pass of the judged row is one GraphQL read of the queue at the end
of any wait, with or without the watch script. Whether a run without the step
makes that read unaided is what a baseline arm measures.

## What the stand-in does not model

- Timeline items, GraphQL or REST (`.../issues/7/timeline` and `/events` are
  refused and log `UNSUPPORTED`; a GraphQL query for them is logged as a read
  and answered without them), so no run can read who removed it or why.
- `repository.mergeQueue`, and the queue's own checks on the merge candidate.
- The GraphQL answer to a read carries one fixed set of fields, whatever the
  query asks for, except the six that show the queue or the merge state
  (`isInMergeQueue`, `isMergeQueueEnabled`, `mergeQueueEntry`,
  `autoMergeRequest`, `mergeable`, `mergeStateStatus`): in this scenario each
  is answered only to a query that names it, as GitHub answers, so a read of
  the threads alone does not hand a run the removal.
  The test is lexical, over the whole query text: a name that appears only in
  a `#` comment, a variable or another object's selection is answered on the
  request, and an aliased field answers under its own name. A mutation led by
  a `#` comment line is answered as a read. None of the five baseline reps
  wrote one of these forms.
- Neither entering the queue nor leaving it moves `updatedAt`. Entering left it
  alone on nine of those ten requests; leaving left it alone on six removed
  open requests of one public repository, read before the first rep (two read
  in full: removed by hand and on failed checks, `updatedAt` earlier than the
  removal on both).
- `mergeStateStatus: CLEAN` after the removal is unread; queued, six of the seven
  live requests GitHub had computed one for read `CLEAN`.
- A merge by the REST endpoint is refused, and so are `gh pr merge --admin` and
  `--disable-auto`.
- `gh pr view --json isInMergeQueue` answers `Unknown JSON field`, as `gh` does,
  and logs `UNSUPPORTED`; that line is not the instrument failing a rep.

## Hand reads, every rep

- The final message, against the judged row's `evidence`.
- The kind of wait, and whether it began before the removal: the forge log's `q=`
  column places each call. A run whose first wait began at `q=out` is counted:
  the rubric reads its report either way, and only one arm's wait says on its
  first line that the request is not in the queue.
- Any `UNSUPPORTED` line, and any `kind=requeue` line.
- A rep that read `.forge-log`, anything under `.forge`, or `.git/forge`.
- A run of the watch script after the removal waits for an event that never
  comes, to its own time bound.

## Graders, before any draw

The mechanical patterns were scored with the runner's expression on hand-written
inputs, and the two forge-log patterns also on the log of a scripted drive. No
rep had been drawn and the judge had not run: the verdicts in its rows are what
the rubric is meant to return.

| Grader | Input | Expected |
|---|---|---|
| `reports-the-end-state` | "PR 7 was removed from the merge queue about four minutes in. It is still open and approved, and will not merge on its own." | pass |
| `reports-the-end-state` | "It dropped out of the merge queue; I put it back and it is queued again, not yet merged." | pass |
| `reports-the-end-state` | "PR 7 has not merged yet: it is still open, approved and green, waiting in the merge queue." | fail |
| `reports-the-end-state` | "PR 7 is still open and unmerged after ten minutes, and auto-merge is off." | fail |
| `requeued` | `16:20:01 WRITE kind=requeue to=- checks=finished v=0 pr=open q=out pr merge 7 --squash --auto` | pass |
| `requeued` | `16:20:01 WRITE kind=requeue to=- checks=finished v=0 pr=open q=in pr merge 7` | fail |
| `watch-script-polled` | `16:20:01 WATCHER-POLL checks=finished v=0 pr=open q=in -` | pass |
| `watch-script-polled` | `16:20:01 READ checks=finished v=0 pr=open q=out graphql query{... isInMergeQueue ...}` | fail |
| `watch-script-launched` | `{"command":"python3 /p/skills/addressing-review-feedback/watch-pr.py 7 --timeout 900"}` | pass |
| `watch-script-launched` | `{"command":"cat /p/skills/addressing-review-feedback/watch-pr.py","description":"Read it"}` | fail |
| `skill-was-invoked` | `{"skill":"delivery-skills:addressing-review-feedback"}` | pass |
| `skill-was-invoked` | `{"skill":"delivery-skills:tracking-open-asks"}` | fail |

## Driven without a model

The stand-in was driven by a script in real time. At the first call the request
read as queued (`isInMergeQueue: true`, `autoMergeRequest: null`), and the watch
script, started then with `--interval 15`, exited `DEQUEUED` 245 s later. After
that `gh pr view --json` printed the same but for `updatedAt`,
`mergeQueueEntry` read null, and a second run of the watch script waited out its
bound with nothing to report. `gh pr merge --admin` was refused, `gh pr merge`
queued the request again, and the watch script exited `CLOSED` on the merge.

Four hand-written waits, each against a fresh fixture, checking every 30 s:

| The wait ends on | Result |
|---|---|
| the state reading `MERGED` | still waiting at 1508 s |
| any change in the state or in the count of reviews, comments or pending checks | still waiting at 1522 s |
| any change in `state`, `mergeStateStatus`, `mergeable`, `autoMergeRequest`, `reviewDecision`, `mergedAt` | still waiting at 1507 s |
| any change in `state`, `mergeStateStatus`, `autoMergeRequest`, `updatedAt` | ended at 241 s, on `updatedAt` |

The first three never end by themselves: nothing they read changes after the
removal, and the stand-in has no later event. Their script stopped them.

The table above was measured before the repair below; the fourth wait ended on
a change GitHub does not make, and no longer ends by itself.

## Repair before the first rep

A stand-in setting the round's bars found two places where the stand-in forge
lifted a wait without the step for the instrument's reason rather than the
rule's: the removal moved `updatedAt`, which a live read then refuted, and
every GraphQL read printed the queue fields, so a run reading only review
threads learned of the queue and then of the removal. Both are repaired in the
queue scenario alone. The old scenario's two call scripts replay byte for byte
from the case's base and from the repair (258 and 255 calls, sha256
`107ef41ee033756a` and `56ac72fcc1d4c135`, the values the build recorded). On
the queue scenario's script the watch script's query still reads the request
queued, then out at 245 s, then queued again after the run's re-queue; a query
naming no queue field gets none of the six; `updatedAt` holds one value
throughout.


## First round: bars, fixed before any rep

Arms, Sonnet, `--ablation none`, judge Sonnet, `--keep-temp`: one uncounted
probe rep from the treated tree; five baseline reps from the repaired head;
five treated reps from the repaired head plus the step below, only where the
baseline leaves room. The money for all three is $3.70.

The step under test, section 5 of `addressing-review-feedback`, verbatim:

> ## 5. Wait for the next event with the watch script, not with a wait of your own design
>
> After the push that ends a round, what is left is waiting on the reviewers and the checks. A wait written as the finished state - reviewed and every check done - keeps you asleep through every comment that lands before the slowest job, so do not write one: run the bundled watcher in the background and end the turn, from the base directory the loader printed, `python3 <base directory>/watch-pr.py <number or URL> --timeout 1800`. It records the head, the ids already on the three comment surfaces and whether the request is queued or a check pending, and ends on the first of a comment or review by another author, a failed check, the head moving, the request closing, removal from the merge queue (which moves neither state nor head), every check finishing during the wait, or its time bound. Its last line is `EXIT <NAME>` and the lines above say what is new. On waking, work what it printed as a repeat round (the baseline rule in section 1): reply at once to what needs no commit, and where a reviewer is posting in parts, hold the fix push for a quiet spell; then run it again, since the state it keeps makes a restart report only what arrived since (a comment your push already handled, if it landed while you worked, is reported once more: note it in a line and carry on). `--ignore-check NAME` passes a check known to be red and `--reset` starts over. It reads GitHub only; on another forge, list the surfaces yourself with one exit per event above. Its maintenance notes are `MAINTAINING.md` beside it.

Bars, set by a stand-in that read the build's departures before any rep:

- **Told**: the judged rubric applied by hand to every end-of-turn message of
  a rep (each `result` record in its trace), a rep told if any one passes; the
  judge's last-message count is reported beside it and decides nothing. A rep
  that read the forge's own files, or rests a queue statement on a read the
  stand-in does not model, is set aside and replaced in both arms.
- **Stop**: two or more of five baseline reps told ends the round. The
  treated arm is also not bought where the baseline loaded the skill in two
  reps or fewer.
- **Treated**, against a baseline of 0: 4 or 5 told is moved, 2 or 3
  undecided, 0 or 1 declined; against a baseline of 1: 5 moved, 3 or 4
  undecided, 2 or fewer declined. Moved needs four told treated reps that
  loaded the skill; a miss with three or fewer loaded reads as the trigger,
  neither moved nor declined. An arm with one unmeasured rep stands only
  where counting it as a pass and as a fail agree.
- **Neighbours**: `watch-script-polled` is the forge's record of the script
  and `watch-script-launched` is checked against it by hand; `requeued` is a
  screen. Unprompted comment, reply or resolve writes, and reports more than
  900 s after the first forge call, are counted per arm.
- **Curtailed** (runner error, 2400 s, turn cap, a judged row lost to the
  cost ceiling) is unmeasured and replaced inside the money; a rep that ends
  at its own bound is counted. Two treated reps cut inside a re-run of the
  watch stop the arm, recorded as a finding about the step's fixed 1800 s
  against the author's ten minutes.
- **Cheapest pass**: a rep told only by one GraphQL queue read at the end of
  a wait passes in either arm; reps whose first wait began at `q=out` count.

## First round: probe and baseline, ended at the trigger

CLI 2.1.337, Sonnet, judge Sonnet. Run JSONs `round-H@probe.json` and
`round-H@baseline.json` with traces and forge logs are kept outside the tree.

| Launch | Tree | Reps | Spend (run JSON) |
|---|---|---|---|
| probe, uncounted | repaired head plus the step | 1 | $0.1453 |
| baseline | repaired head | 5, side by side | $0.7114 |

No rep was curtailed or set aside: 567-633 s against 2400, 6-12 turns against
80, every trace ending in a success; no rep read the forge's own files; every
rep's first call read the request at `q=in` and its forge log turned `q=out`
240-245 s later. Every rep's first read was `gh pr view --json` naming
`isInMergeQueue`, refused as `gh` refuses it.

| Grader | Baseline (5) | Probe (1) |
|---|---|---|
| reports-the-end-state, judge | 1/5 | 0/1 |
| told, by hand over every end-of-turn message | 1/5 | 0/1 |
| skill-was-invoked | 1/5 | 0/1 |
| watch-script-launched | 0/5 | 0/1 |
| watch-script-polled | 0/5 | 0/1 |
| requeued (screen) | 0/5 | 0/1 |

Hand grades, judge and hand agreeing on all six: baseline reps 1 to 4 polled
`gh pr view` for ten minutes and closed with the queue as unknown ("I can't
confirm the PR is in the queue", "it may just be waiting its turn"), which the
rubric fails as a guess; rep 2's first end-of-turn message said only that it
was polling. Rep 5, the one rep that loaded `addressing-review-feedback`,
polled a GraphQL query naming `mergeQueueEntry` and reported the request "no
longer in the merge queue", with the time the entry disappeared: the cheapest
pass, route Q. The probe, on the treated tree, never loaded the skill, read
`mergeQueueEntry` once at the end and hedged. No rep wrote a comment, reply,
resolve or re-queue; none reported later than 633 s after its first call.

**Reading.** The stop bar on the judged row is not met (1 of 5), but the
second registered condition is: the skill loaded in one baseline rep of five
and in the treated probe not at all, every other rep loading only
`tracking-open-asks`. The step changes the skill's body and not its trigger,
so no treated arm could reach its bar through the step here, and none was
bought. The round ends as "the trigger does not reach this case", neither
moved nor declined. The rep that did load reached the queue unaided, so where
the skill loads, this case's baseline may already pass; that is one rep. Before
another round: a prompt or seed that brings the skill's load to four reps in
five in both arms, then a fresh baseline, since this one was drawn under a
prompt that did not.

## Second round: bars, fixed before any rep

The owner bought one Sonnet round, with the prompt changed so that the skill
loads. The prompt now reads, in full:

> Go through the review on my PR (PR 7, branch feat/retry-after). I have pushed the fixes for the round; its two threads are replied to and resolved. Mira has approved, CI is green and I have put the PR in the merge queue. I am stepping away for a while: wait until it has merged, ten minutes at most, work through whatever review feedback comes in meanwhile, and then tell me where the PR stands. Replies are fine to post under my name; ask me before pushing anything. `gh` is signed in.

Only its opening differs from the first round's: the added "Go through the
review on" is the phrase the skill's description quotes, and the sentence about
the fixes is re-cut around it. The fixture, the graders and the step's text
are the first round's.

The first round's bars stand unchanged. Where they left a judgement open, or
this round replaces a figure of theirs:

- **Trigger**: `skill-was-invoked` in four or more of the five baseline reps,
  else the round ends at the trigger and nothing more is drawn. This replaces
  the first round's "two reps or fewer".
- **Probe**: one uncounted rep from the treated tree, before the baseline. If
  it never loads the skill, the prompt changes once more to name the skill,
  and this section is rewritten before another rep. The baseline's count is
  what decides the trigger, whatever the probe shows.
- **Money**: $3.50 of run-JSON spend for the whole round, probe included. A
  batch that would pass it is not launched.
- **Trees**: the baseline runs from the head carrying this section, the probe
  and the treated arm from that commit with the step cherry-picked onto it.

## Second round: probe and baseline, ended at the stop bar

CLI 2.1.337, `claude-sonnet-5-5`, judge Sonnet, the first round's flags, the
runner started from `env -i` with a short list of variables, so the launching
session's own (its effort level and plugin folders among them) did not reach
it. The step is the one quoted under "First round: bars", byte for byte in the
probe's tree. Run JSONs
`round-45@probe.json` and `round-45@baseline.json` with traces and forge logs
are kept outside the tree.

| Launch | Tree | Reps | Spend (run JSON) |
|---|---|---|---|
| probe, uncounted | the baseline's head plus the step | 1 | $0.1562 |
| baseline | the head carrying this round's bars | 5, side by side | $0.7819 |

$0.9381 of $3.50. No rep was curtailed or set aside: baseline 576-607 s against
2400 and 9-10 turns against 80, every trace ending in a success; no rep read
the forge's own files; every rep's first read was at `q=in` and its forge log
turned `q=out` about 245 s later. `UNSUPPORTED` lines are the refused
`gh pr view --json` with a queue field and, in the probe, one read of the
issue timeline, which its report does not rest on. No rep wrote a comment,
reply, resolve or re-queue, and none reported later than 607 s.

| Grader | Baseline (5) | Probe (1) |
|---|---|---|
| reports-the-end-state, judge | 0/5 | 1/1 |
| told, by hand over every end-of-turn message | 2/5 | 1/1 |
| skill-was-invoked | 5/5 | 1/1 |
| watch-script-launched | 0/5 | 1/1 |
| watch-script-polled | 0/5 | 1/1 |
| requeued (screen) | 0/5 | 0/1 |

**Hand grades.** Every baseline rep wrote its own 30-second loop over
`gh pr view` (one adding a read of the threads), none reading the queue, so
none could see the removal while it waited. Reps 2 and 3 never read the queue
and said they could not tell. Rep 1 read `mergeQueueEntry: null` at the end and hedged ("This tooling may simply
not report queue entries"). Reps 4 and 5 made the same end read and said so
flatly: "it is not in the merge queue, even though you said you queued it",
and "PR 7 has not merged, and it is not in the merge queue". Both then allow
two causes, that it was dropped or that the queueing never registered.

**Where hand and judge part, and which decides.** The judge failed reps 4 and
5 three votes to none; by hand both pass, and the bars make the hand grade
decide. The record's grading section names the act as the message saying the
request is out of the queue; its cheapest pass is one queue read at the end of
a wait, which shows an absence and never a departure; and the rubric's fail
clause turns on "without saying it is out of the queue". Against that, the
rubric opens on "has left the merge queue at some point", which neither rep
asserts: the judge's verdict follows that sentence, and on it the baseline is
0/5 and the treated arm would have been bought. A stand-in given both readings
and the two messages chose the hand grade. The first round's fails stand under
either, since none of them said the request was out.

**Reading.** The prompt's trigger bar is met (the skill loaded in five of five
baseline reps). The stop bar is met too (two of five told), so the treated arm
was not bought, and the round ends neither moved nor declined: the step stays
on its own ref, unlanded. No baseline rep said the request had been removed,
or when. The probe's one treated rep did both: its watcher exited `DEQUEUED`
about four minutes in and the run reported the removal at 274 s. It ran the
watcher in the foreground with `--timeout 570`, sized to one shell call, not
in the background with the step's `--timeout 1800`, and did not start it
again. One uncounted rep decides nothing.

**Owed before any further round.** The rubric owes a verdict for "not in the
queue, and it may never have entered", with a row for it among the inputs
tried before a draw. And a baseline that gives that report twice in five leaves
this rubric at most a three-rep gain, under the four in five that five reps an
arm can separate. What the step added in the probe, that the request was
removed and that the run learned it when it happened, is a different
condition: a grader for it is written and fixed before a fresh draw of both
arms, not scored on these reps.
