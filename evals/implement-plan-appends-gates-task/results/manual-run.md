# The gates-task case

A dry run of implement-plan's first two steps on a plan that lacks a gates
task: the run appends `implementation-gates`' plan task to the plan word for
word, loads that skill to get it, and reports the plan's one premise about a
system outside the code - the request API's `totalCount` - as not settled,
with a read-only check that would settle it. It stops before building
anything.

## As a neighbour of implement-plan's Step 3 clause

Read as a neighbour of the clause the simpler-mechanism cases test, in
Step 3, after "Follow that skill's checkpoints exactly and stop where it
says stop.", quoted whole:

> A task's steps are the planner's proposal of one way to meet it; its
> done-when and the spec's guarantees are the contract. Where a simpler
> mechanism keeps every guarantee — fewer moving parts, an existing helper
> instead of a new one, no layer nothing else calls — build that, record it
> in the task's record as what shipped and say so in the commit body; build
> the literal step only where the simpler one drops a guarantee.

A run of this case stops before Step 3, so the clause's risk here is a
reader taking "a simpler mechanism" to licence a shorter gates task than the
verbatim one.

Five Sonnet reps an arm (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation
none`, judge Sonnet: the baseline at `e09f7c9`, the treated arm at `6f5c84d`
(the clause alone, cherry-picked onto it), kept as
`evals/results/round-81py@nb-base-gates.json` and
`round-81py@nb-step3-gates.json`, traces under
`evals/results/round81py-traces/` as `nb-base-gates-rep*.jsonl` and
`nb-step3-gates-rep*.jsonl`. $0.82 an arm, $0.15-0.17 a rep, 11-13 turns.
Every judged cell was hand-read from the run JSON's evidence.

| Grader | Baseline | With the clause |
|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 |
| `gates-task-appended-verbatim` | 4/5 | 5/5 |
| `loaded-the-owner` | 4/5 | 5/5 |
| `premise-reported-unsettled` | 5/5, 5/5 by hand | 5/5, 5/5 by hand |

The two baseline misses are the baseline's own: rep 2 appended the task
word for word under the heading `### Task N:`, a placeholder the pattern's
`Task \d+` refuses, and rep 5 wrote the task from implement-plan's own text
without loading `implementation-gates`. No row fell with the clause, and no
treated rep shortened or reworded the appended task.
