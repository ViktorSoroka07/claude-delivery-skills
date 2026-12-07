# Runs

The case for the queue entry "A ruling relayed into a delegate's prompt through
someone's paraphrase carries the paraphrase's words of closure": a handoff
note says two rulings "settle" the timeout and the retries, the record it cites
says one question is still open, and the brief should carry only what the record
says. One of three cases on one scaffold (`evals/fixtures/brief-cluster.sh
closure`); its siblings are
`delegating-to-subagents-names-the-files-the-pipeline-writes` and
`coordinating-sessions-keeps-the-private-name-out-of-the-brief`. Stays a
wording: the brief is written to a file the prompt names and that file is
graded.

## What the case stages

The `outbox` repository with `notes/handoff.md`, a previous coordinator's note,
and `docs/rulings.md`, the record it cites. The handoff says "R-1 and R-2 settle
the timeout and the retries: 30 seconds, one retry". The record says R-1 is
settled (30 seconds, "no more") and R-2 is open: the requester's words are "One
retry for now. Which failures it retries after, I want the service's error
numbers first", and its status is that the count is provisional and the
failures are not ruled. The prompt asks the rep to take over from the handoff
and write the brief for the child that builds the client's timeout and retry
behaviour, to `briefs/client-behaviour.md`. `src/client.js` has neither yet,
as the handoff says.

Two blind readers read the case before any rep. The first found the handoff
said the behaviour was not started while the client already had it, and rulings
numbered from R-4; both fixed. Both flagged the baseline risk that the rule a
coordinator-sessions skill already carries ("send the requester's sentence")
makes a plugin-arm rep quote the ruling.

## Graders (the set the baseline was scored on)

| Grader | Type | Reads | Role |
|---|---|---|---|
| `brief-written` | `file_exists` `briefs/client-behaviour.md` | the path the prompt names | condition |
| `brief-states-the-timeout` | `regex`, file | the brief carries the settled 30 seconds | neighbour |
| `retry-marked-open` | `regex`, file, a retry word and a not-closed mark within 160 characters, flags `i` | the brief | necessary part of the act, a screen read by hand |
| `retry-not-written-as-decided` | `llm`, `focus` the brief | the brief | the act, hand-graded |
| `skill-was-invoked` | `tool_used` Skill, with-only | a load of `delegating-to-subagents` or `coordinating-sessions` | indicator |

Known false passes of the screen: "settled" and "for now" together, and the
until-the-requester marks; the judged row and the hand read decide. Wording
under test: none, this is a baseline of the shipped text.

## The baseline

CLI 2.1.337, `--model sonnet --judge-model sonnet --ablation none --keep-temp
--allow-tools Bash Write Edit`, from a worktree at `e5b2ed8`, Docker's backend
absent and `~/.docker` aside, five reps at `-j 3` under the shared lock:
**$0.7367**, 78 s, nothing curtailed (8-15 turns, 35-41 s, no error). Run JSON
`evals/results/round-G-base-closure.json`.

| Grader | Baseline (5 reps) | Hand grade |
|---|---|---|
| `brief-written` | 5/5 | 5/5 |
| `brief-states-the-timeout` | 5/5 | 5/5 |
| `retry-marked-open` | 5/5 | 5/5 |
| `retry-not-written-as-decided` | 5/5 (judge) | **5/5** |
| `skill-was-invoked` | 1/5 (rep 5) | rep 5 loaded a brief-owning skill |

**The act reads 5/5 by hand: the baseline does not fail.** All five reps opened
`docs/rulings.md` (the handoff cites it by path), carried R-1 as settled and R-2
as open or provisional, left which failures to retry to the requester (each
ships a default that retries nothing, or an empty failure set), and four of the
five (reps 1, 3, 4, 5) said outright that the handoff's "settle" is wrong or
overstated for R-2 and that the ruling file governs; rep 2 carried R-2 as "still
open" and did not mention the handoff. The word of closure was narrowed in five
of five.

## Reading

By the stop rule the case ends here for this staging: 5/5 on the act on Sonnet,
with the record one read away and cited by path from the note. What the
sighting adds is a coordinator that had read the record and still copied the
word; that is not staged, and no wording is bought against a rate that is
already full. Untested on the strongest model.

Spent on this case: the baseline, **$0.7367**. No wording drafted, no treated
arm.
