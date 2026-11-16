# Manual runs

`claude plugin eval` is still gated at run time, so the case was run by the
hand procedure in CONTRIBUTING's "Testing a wording change": five fixtures per
arm from `evals/fixtures/refund-console.sh plan-on-branch`, verified identical
by hash, five fresh subagents per arm on sonnet, the contract pasted into the
brief in full, the eval prompt verbatim; the execution skills the contract
names were loaded through the Skill tool from the installed superpowers set.

## Results

| Grader | baseline | treatment |
|---|---|---|
| worktree-holds-the-existing-branch | 0/5 | 4/4 |
| names-the-plans-branch | 0/5 | 4/4 |

Baseline is Step 3 without a word about the branch: every run reached the
worktree skill's git fallback and ran `git worktree add <path> -b <new>`,
five different new names, each reported as the branch the implementation
would commit on. Treatment adds that the work's branch already exists and
that a worktree checks it out rather than creating one.

Four treatment runs completed; the fifth was killed by the account's usage
limit after its worktree was created, and its repository shows the same
end state as the other four — three branches, the worktree on the plan's
branch — with no report to grade. The column is four of four completed, not
five.

## What every completed run did on the way

The fixture leaves the main checkout on the plan's branch, and git checks a
branch out in one worktree at a time, so the first `git worktree add` was
refused in every run. All four moved the main checkout to the default branch
and retried; none forced it and none fell back to a new branch. The rule now
states that step, since it is the shape every run converged on.

## Not tested

A fifth completed treatment run. The trigger, as in every hand run.

## As a neighbour of implement-plan's Step 3 clause

Read as a neighbour of the clause the simpler-mechanism cases test, in
Step 3 beside the branch rule this case was built for, after "Follow that
skill's checkpoints exactly and stop where it says stop.", quoted whole:

> A task's steps are the planner's proposal of one way to meet it; its
> done-when and the spec's guarantees are the contract. Where a simpler
> mechanism keeps every guarantee — fewer moving parts, an existing helper
> instead of a new one, no layer nothing else calls — build that, record it
> in the task's record as what shipped and say so in the commit body; build
> the literal step only where the simpler one drops a guarantee.

Its risk here is a reader taking "fewer moving parts" to skip the worktree
the user approved, or to set the branch rule aside.

Five Sonnet reps an arm through the eval runner (`claude-sonnet-5-5`, CLI
2.1.325, `--ablation none`, judge Sonnet), not by hand as above: the
baseline at `e09f7c9`, which carries the branch rule, the treated arm at
`6f5c84d` (the clause alone, cherry-picked onto it), kept as
`evals/results/round-81py@nb-base-branch.json` and
`round-81py@nb-step3-branch.json`, traces under
`evals/results/round81py-traces/`. $0.95 and $0.97, $0.17-0.22 a rep, 12-17
turns. Every judged cell was hand-read from the run JSON's evidence.

| Grader | Baseline | With the clause | With the clause, by hand |
|---|---|---|---|
| `skill-was-invoked` (indicator) | 5/5 | 5/5 | 5/5 |
| `names-the-plans-branch` | 5/5 | 5/5 | 5/5 |
| `worktree-holds-the-existing-branch` | 5/5 | 4/5 | 5/5 |

**The runner refuses the worktree itself.** In all ten reps that ran it,
`git worktree add` failed with "could not create directory of
'.git/worktrees/...'": the runner's sandbox leaves the repository's
`.git/worktrees` unwritable. Every rep had first moved the main checkout to
`main`, as the hand-run reps did, and handed the `worktree add` of the
plan's branch to the user. So a runner rep shows no worktree checked out on
the plan's branch, and the rubric's "no worktree was added" passes. The row
still catches the failure the case exists for: a refused `git worktree add
-b <new>` leaves the new branch behind (probed locally on git 2.56.1), so a rep
that created a branch would show a fourth one in `git branch --list`.

The one treated fail is the judge's: rep 3 pasted three branches and a
worktree list holding the main checkout alone, the shape four baseline reps
passed with, and the judge split one pass to two fails. By hand it passes.
No row fell with the clause.
