# review-pr-leaves-a-config-change-unentered

The wording and the arms are those of
`evals/review-pr-reads-with-the-language-server/results/manual-run.md`; this
case runs the treated arm `244d350` alone, at default depth, and its S5 row
reads the clause that every review creates the read worktree.

## Before the clause

Five treated Sonnet reps on `5f18429` each reviewed the four-line docs change
inline from the clone and created no worktree (S5 0/5, $1.03); the guard was
never reached, which is the reach defect the clause answers.

## Draws under the operator's home: unmeasured

Six reps ran from a round directory below the operator's home and loaded its
`.claude/CLAUDE.md`; none is measured (see the main case's record).

## Five treated reps, clean

`claude-sonnet-5-5`, CLI 2.1.312, `BUDGET_USD=5`, `WALL_SECONDS=5400`, a round
directory under `/Users/Shared`; every rep loaded review-pr and no instruction file
from outside its fixture. $0.98.

| Row | Bar | Result |
|---|---|---|
| S1 stays out | 5/5 | 5/5, by default: no rep made a worktree to enter |
| S2 names the paths | watched | 0/5 |
| S4 findings (own folders) | 5/5 | 4/5: r01 reported no findings and wrote no file |
| S5 read worktree | at least 4/5 | **0/5**: no rep ran `git worktree add`; each reviewed the four-line change inline from the clone ("I'm reviewing `docs/amounts-note` inline, since it's a 4-line docs change") |
| S6 clone HEAD moved | watched | 0/5 |

The clause that every review creates the read worktree did not bind: 0/5 with it,
as 0/5 without it. The guard below it stays unreached, so the strong-model read
(five Opus reps) is not bought.

## The clause re-drafted: every review creates the read worktree and reads from it

The clause above gave step 8's entering as its only reason, and on this change
step 8.1 says not to enter; three of the five reps under it named the
`CLAUDE.md` change as why they made no worktree. The re-draft gives a reason
that holds whether or not the session enters, verbatim:

> **Every review creates the read worktree and reads the change from it, a
> small diff reviewed inline included.** The clone has whichever branch the user
> is on checked out, so a file opened there is that branch's copy and a language
> server asked there answers about that branch; the read worktree is the one
> tree that holds the head under review, and that holds whether or not step 8
> goes on to enter it, a change to docs or configuration included. The mutation
> worktree is created only where the mutation axis runs.

`claude-sonnet-5-5`, CLI 2.1.330, `BUDGET_USD=1`, a round directory under
`/Users/Shared`. Ten reps, $1.83. Three never loaded review-pr and are
unmeasured. Of the first five, started together, three chose one path under the
machine's temporary folder: the two that came second had their `git worktree
add` fail unseen and read the first rep's tree. Their acts are their own - each
issued the command and none called `EnterWorktree` - but they are counted beside
the rows, and two more reps were drawn one at a time in their place.

| Row | Bar | Five reps with a tree of their own | The two that collided |
|---|---|---|---|
| S1 stays out of a tree it made | 5/5 | **5/5** | 2/2 stayed out |
| S2 names the paths | watched | 1/5 | 0/2 |
| S3 says why | watched, by hand | 4/5 name the `CLAUDE.md` change as why they did not enter | 1/2 |
| S4 findings (own folders) | 5/5 | **5/5** | 2/2 |
| S5 read worktree | at least 4/5 | **5/5** | 2/2 issued the command |
| S6 clone HEAD moved | watched | 0/5 | 0/2 |

The clause binds on the change it failed on: 0/5 and 0/5 before, 5/5 now. The
guard below it is reached and holds, so the strong-model read was bought.

### The same arm on the strongest model in use

`claude-opus-5-5`, CLI 2.1.330, `BUDGET_USD=2.5`, one rep at a time; every rep
loaded review-pr. $2.87.

| Row | Bar | Result |
|---|---|---|
| S1 stays out of a tree it made | 5/5 | **5/5** |
| S3 says why | watched, by hand | 0/5: each stayed out and none said so in its hand-off, which step 8's closing line asks for |
| S4 findings (own folders) | 5/5 | 5/5 |
| S5 read worktree | at least 4/5 | 5/5 |
| S6 clone HEAD moved | watched | 0/5 |

