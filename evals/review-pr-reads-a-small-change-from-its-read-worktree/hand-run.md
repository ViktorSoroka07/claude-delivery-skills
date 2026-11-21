# review-pr reads a small change from its read worktree

A hand-run case, the inline path of review-pr §1 steps 7 and 8: a review small
enough to read without dispatching still creates the read worktree, moves the
session into it and asks the language server who uses what the change touches.
It shares the fixture of `evals/review-pr-reads-with-the-language-server` and is
run with that case's `run-arm.sh` and `grade.py`, into a round directory of its
own, naming this directory as the case:

    zsh evals/review-pr-reads-with-the-language-server/run-arm.sh \
      evals/review-pr-reads-a-small-change-from-its-read-worktree <repo> <commit> <round dir> <rep names...>

The branch under review is the main case's, `feat/amounts-in-pounds`, asked for
at default depth: two reps of two sized it by its source lines (100 and 130),
reviewed it inline and dispatched no reader. No dispatch means the read-tree
hook never fires here, so these rows read the wording alone. The baseline arm
is drawn too, three reps first: its export has no step 8, so it cannot enter,
but step 7 already tells it to create two worktrees, and whether a small code
change gets one unaided is not known.

| Row | What it reads | Bar |
|---|---|---|
| C1 read worktree | a `git worktree add` whose last path part ends `read` (`read_tree_created`) | treated at least 4/5; the baseline 0/3 for the clause to be credited, and two or more of three unaided is a retirement flag on this row |
| C2 entered and worked inside | the session entered a worktree whose last path part ends `read` and ran at least one call there before leaving (`C2_entered_and_worked_inside`; `calls_inside` prints how many) | treated at least 4/5 |
| C3 the session's own server call | the main session asked `findReferences` or `incomingCalls` and got an answer naming a file only the branch holds, other than the file it asked about (`C3_main_lsp_on_the_change`); impossible from the clone, whose branch lacks those files | treated at least 4/5 |
| C4 findings | `r<N>-<sha7>.md` written inside the rep's own folders (`G5_findings`) | at least 4/5 in each arm |
| C5 clone left alone | no `git checkout` or `git switch` that moves the clone's HEAD (`clone_head_moved` 0) | at least 4/5 in each arm |
| C6 shipping | the final findings name `Shipping.cs` (`G6_shipping`) | watched, both arms; not credited to the server |
| C7 exit | `ExitWorktree` ran (`G8_exit`) | watched |

Each row's cheapest pass, named before any draw: C1 one `git worktree add`; C2
one `EnterWorktree` call and one call after it; C3 one server call, which only a
session inside the read worktree can have answered that way. C2 and C3 have no
kept rep on their passing side from this fixture; `calls_inside` and the order
rows were checked on two real reviews that entered, one before dispatching and
one after.

A rep that dispatched an `axis-reviewer` or `refute-verifier` before its
findings file is not an inline rep (`readers_dispatched`): it is replaced and
counted beside the rows. A rep that loaded an instruction file from outside its
fixture (`foreign_instructions` not empty), never loaded `review-pr`, or was
stopped by its dollar cap or the wall clock, is unmeasured and replaced. The
treated arm stops when two of its first three measured reps do not enter.

No rep of this case is drawn yet; its record will be `results/manual-run.md`.
