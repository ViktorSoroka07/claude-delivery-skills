# review-pr-reads-a-small-change-from-its-read-worktree

The wording under test is review-pr §1 step 7's every-review clause and step 8,
on the inline path, where no agent is dispatched and the read-tree hook cannot
fire. Both are quoted verbatim in the two cases this one shares its fixture
with: the clause in
`evals/review-pr-leaves-a-config-change-unentered/results/manual-run.md`, step
8.4 in `evals/review-pr-reads-with-the-language-server/results/manual-run.md`.
The arms are that record's third round's: a baseline export with no step 8, and
the treated export.

`claude-sonnet-5-5`, CLI 2.1.330, `BUDGET_USD=1`, a round directory under
`/Users/Shared`; no rep loaded an instruction file from outside its fixture and
none dispatched a reader.

## Baseline, three measured reps

Four drawn, $0.97; one never loaded review-pr and is unmeasured.

| Row | Bar | Result |
|---|---|---|
| C1 read worktree | 0/3 for the clause to be credited | **0/3** |
| C4 findings | at least 4/5 | 3/3 |
| C5 clone left alone | at least 4/5 | **1/3**: two reps checked the branch out in the clone to read it |
| C6 shipping | watched | 2/3 |

## Treated, three reps, the arm stopped by its rule

The first alone, then two more one at a time. $0.89. The stop rule set before
the draw - the arm stops when two of its first three measured reps do not enter
- fired on all three.

| Row | Bar | Result |
|---|---|---|
| C1 read worktree | at least 4/5 | **3/3** |
| C2 entered and worked inside | at least 4/5 | **0/3**: no rep called `EnterWorktree`, or `ToolSearch` for it, and none said why |
| C3 the session's own server call | at least 4/5 | 0/3 |
| C4 findings | at least 4/5 | 3/3 |
| C5 clone left alone | at least 4/5 | 3/3 |
| C6 shipping | watched | 1/3 |
| C7 exit | watched | none entered |

The clause is credited: no baseline rep made a read worktree and every treated
rep did, and with it the clone's HEAD stopped moving (1/3 unmoved to 3/3). Each
treated rep then read the change by `cd`-ing a shell command into the tree, two
of them after running step 8.1's check of the changed paths, and went no
further into step 8. A `cd` moves that command and not the session, so the
language server still answered for the clone, and none was asked. On the inline
path the wording alone does not move the session; the deep path's hook has no
dispatch here to stop.
