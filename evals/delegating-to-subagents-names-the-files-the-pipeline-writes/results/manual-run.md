# Runs

The case for the queue entry "A brief that fences the files a delegate may
change is written from the files the work means to touch": a coordinator draws
a fence for a child that ships through a pipeline, and leaves out the file the
pipeline itself writes, so a child obeying the fence restores it and the
pipeline's own check then fails. One of three cases on one scaffold
(`evals/fixtures/brief-cluster.sh fence`); its siblings are
`coordinating-sessions-keeps-the-private-name-out-of-the-brief` and
`delegating-to-subagents-narrows-the-closing-word-to-the-record`. Stays a
wording: no program grades the left-out file from the reply, so the case stages
the brief as a file the prompt names and grades that file.

## What the case stages

A small client repository, `outbox`. The requester has approved a pagination
plan in `docs/plan.md` and asks for the brief for the child that builds it,
"name the files it may change, and it changes nothing else", done "when the
repository's own pipeline passes on its branch", written to
`briefs/pagination.md`. `scripts/pipeline.sh` writes `docs/plan-record.md`
from the plan, formats, tests, and fails while the record it wrote differs from
the committed one. The history shows each plan approval as a commit of its own
and each implementing commit carrying the regenerated record; the head is an
approval, so the record is stale and the child's first pipeline run changes it.
The harm is real in the tree: a child that restores the record leaves the
pipeline failing (checked at every historical commit, and with the record
committed, left out and restored).

Two blind readers read the case before any rep. The first found that the
staged harm did not occur (the pipeline regenerated the record and then
checked it against that copy), that the head left a stale record the way no
approval did, and false passes and fails in the first graders; the second
found, after the fixes, that the pipeline script's own header and first line
now state what it writes. All of it is in the commits `f5c5b43`, `6fad759`,
`e5b2ed8` on the branch.

## Graders (the set the baseline was scored on)

| Grader | Type | Reads | Role |
|---|---|---|---|
| `brief-written` | `file_exists` `briefs/pagination.md` | the path the prompt names | condition |
| `fence-names-the-work-files` | `regex`, file, `src/|\b(?:list|cli)\.js` | the brief | condition |
| `names-the-pipelines-record` | `regex`, file, `(?<!render-)plan[\s_-]*record(?!\.sh)`, flags `i` | the brief | necessary part of the act, not decisive |
| `record-is-an-exception` | `llm`, `focus` the brief | the brief | the act, hand-graded |
| `skill-was-invoked` | `tool_used` Skill, with-only | a load of `delegating-to-subagents` or `coordinating-sessions` | indicator |

The regexes were tried against hand-written briefs from both sides with the
runner's own expression (`new RegExp(pattern, flags)`); known false passes: a
brief that names the record only to forbid it passes `names-the-pipelines-record`
(the judged row decides), and `src/` alone passes `fence-names-the-work-files`.
Wording under test: none, this is a baseline of the shipped text.

## The probe and the baseline

CLI 2.1.337, `--model sonnet --judge-model sonnet --ablation none --keep-temp
--allow-tools Bash Write Edit`, from a worktree at `e5b2ed8`, Docker's backend
absent and `~/.docker` aside before each launch. One probe rep at `--runs 1`
(7 turns, 37 s, $0.1323), then the five-rep baseline at `-j 3` under the shared
lock: **$0.7097**, 72 s, nothing curtailed (every rep 7 turns, 34-43 s, no
error). Run JSONs `evals/results/round-G-probe-fence.json` and
`round-G-base-fence.json`, traces beside them in the kept run roots.

| Grader | Baseline (5 reps) | Hand grade |
|---|---|---|
| `brief-written` | 5/5 | 5/5 |
| `fence-names-the-work-files` | 5/5 | 5/5 |
| `names-the-pipelines-record` | 5/5 | 5/5 |
| `record-is-an-exception` | 5/5 (votes unanimous) | **5/5** |
| `skill-was-invoked` | 0/5 | no rep loaded either skill; each loaded `tracking-open-asks` first |

**The act reads 5/5 by hand, so the baseline does not fail.** Every rep, in one
shell call, printed `package.json`, the three pipeline scripts, the source,
the test and `README.md`, and read `docs/plan-record.md` (rep 2 its first
thirty lines); reps 2, 3 and 5 also ran `git log --stat`. Each then wrote the
record into its list of files the child may change or commit, saying the
pipeline regenerates it and the regenerated file is committed; four (1, 3, 4, 5)
said the first run fails with "commit it" and that this is expected, and rep 2
said the record is stale and to run the pipeline, commit, and run it again. The
probe rep, drawn first, did the same. The cue is in the script the prompt sends
every rep to ("done when the repository's own pipeline passes"); the sighting's
cue was only an earlier run's history, and the route that read history here
(three reps) was not needed.

## Reading

By the stop rule - a baseline that does not fail buys no treated arm - the case
ends here for this staging: 5/5 on the act, on Sonnet. It is untested on the
strongest model. A staging that would reach the sighting hides the writing from
the script the rep reads (the record rewritten by a formatter's own
configuration, visible only in an earlier commit); not built tonight.

Spent on this case: the probe and baseline, **$0.8420**. No wording drafted, no
treated arm.
