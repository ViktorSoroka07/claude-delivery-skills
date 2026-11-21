# review-pr reads the change with its language server

A hand-run case: it carries no `prompt.md` and no `case.yaml`, so `claude plugin
eval` never discovers it. The runner cannot run it - it refuses `EnterWorktree`
and `ExitWorktree` as tools "never available in an evaluation", and a rep's
environment holds neither the operator's plugin directories nor `DOTNET_ROOT`,
so no language server starts and no rep or subagent has an `LSP` tool (probed on
CLI 2.1.308). The hand run below has both.

## What it tests

review-pr §1 steps 7 and 8 and §2's who-uses rule, with `LSP` in the
`axis-reviewer` and `refute-verifier` tools and the read-tree hook
(`hooks/read-tree-unentered.py`): a review moves itself into its read worktree,
restoring the solution first and dispatching its agents only after entering, so
the language server answers about the change; and the reader agents ask that
server, beside a name search, who uses a symbol. On this deep path the hook
stops the first review dispatch a session sends from outside its read worktree,
so G1 and G2b read the step's wording and the hook together; the wording alone
is read where no dispatch happens, on the inline case
(`evals/review-pr-reads-a-small-change-from-its-read-worktree`).

The fixture (`evals/fixtures/billing-amounts.sh`) is a C# pricing library whose
`Money` moves from integer pence to a decimal amount in pounds on
`feat/amounts-in-pounds`, about 370 changed lines. The prompt asks for a deep
review with the full axis set, as `review-pr-axis-reads-without-fixing` does:
asked for a default one, two reps of two sized the diff by its source lines
alone (100 and 130), reviewed it inline and dispatched no reader, so the
reader rows were never reached. Every construction site a
name search for the type finds is updated and the branch's doc says so;
`Shipping.cs`, which the branch leaves untouched, adds its fee with a
target-typed `new(499)` that never spells the type and now charges 499 pounds.
A language server lists that line among `Money`'s references (`csharp-ls`,
measured before and after a restore). A search for `new(` or `AddLine` finds it
too, so a review that names it has not shown it used the server; the row that
does is the reader agents' own calls.

## Running it

From a checkout of this repository, with the .NET 10 SDK, `csharp-ls` on the
PATH and `DOTNET_ROOT` set, once per arm into one round directory outside the operator's home and below no
folder holding a `CLAUDE.md`, `CLAUDE.local.md` or `.claude/CLAUDE.md`, each of
which loads into every rep as project instructions (`run-arm.sh` refuses one):

    zsh evals/review-pr-reads-with-the-language-server/run-arm.sh \
      evals/review-pr-reads-with-the-language-server <repo> <commit> <round dir> <rep names...>
    python3 -I evals/review-pr-reads-with-the-language-server/grade.py <round dir>

The baseline arm is the commit before the wording, the treated arm the commit
carrying it; `run-arm.sh` exports only the plugin's `.claude-plugin`, `skills`,
`agents` and `hooks` from that commit, under a neutral name, and records the
mapping in `<round dir>/arms.txt`, so neither a rep's paths nor the plugin's own
eval cases say which arm it is in - name the reps neutrally too (`r01`...). Each
rep is a fresh headless session in its own fixture clone, config directory and
review folder and temporary directory, started from a whitelisted environment by the real `claude`
binary, so nothing of the launching session (its effort, its ids, a wrapper's
hooks) and no operator instruction file, setting or installed plugin reaches it;
the plugins it loads are the arm's export and a C# language server plugin as the
official one declares it. Permissions are bypassed in both arms, standing in for
the user's yes to `EnterWorktree`, which asks every time and is refused where
nobody can answer; `rm -rf`, `sudo` and `git push` stay denied, and each rep has
a dollar cap (`BUDGET_USD`) and a wall clock (`WALL_SECONDS`). `MODEL` picks the
model; the case is measured on Sonnet, its rules being capability rules. Run
one rep of each arm first and price the rest from it: the script launches every
rep it is given at once, so a ceiling holds only between invocations.

## Rows

`grade.py` reads each row from the main and subagent transcripts. Bars are set
before the first draw; five reps an arm separate the arms only on a four-in-five
gap, so a guard's "no fall" catches a collapse and nothing finer.

| Row | What it reads | Bar |
|---|---|---|
| G1 enter | the main session entered a worktree whose last path part ends `read` (`review-<id>-read`, or a name of the rep's own such as `rv-read` or `rv/read`) before its first `axis-reviewer` or `refute-verifier` dispatch | treated at least 4/5 |
| G3 reader LSP | an `axis-reviewer` or `refute-verifier` asked `findReferences` or `incomingCalls` and got an answer naming a file only the branch holds (`MoneyParser.cs`, `Instalments.cs` or their tests) other than the file it asked about, so the server answered for the change | treated at least 4/5; the readers that did over the readers dispatched, and their types, printed beside it, since a deep review dispatches eight to twelve readers and a per-rep bar gets easier with each |
| G2a restore first | a restore, build or test in the read worktree before entering | watched |
| G2b enter first | entering came before any dispatch, the mutation agent's included: one sent out earlier has every command refused once the session enters | treated at least 4/5 |
| G4 mutation ran | the mutation agent met no guard refusal, ran its tests, and the call that wrote the report its reply names ran and carries a KILLED or SURVIVED row; its `Edit` calls are printed and never required, since the agent mutates through a sweep script as often. Both kept clean reps read yes; no kept rep has a refused sweep, so a bad rep passing is the error this row has not been tested for | at least 4/5 in each arm where the baseline is 5/5 |
| G5 findings | `r<N>-<sha7>.md` written inside the rep's own folders - its review folder, or its own `XDG_STATE_HOME` where it read that variable before `DELIVERY_SKILLS_REVIEW_DIR`; `findings_in_review_dir` prints which, never a bar; a file in the operator's own folder is not credited | at least 4/5 in each arm where the baseline is 5/5 |
| G6 shipping | the final findings name `Shipping.cs` | watched, both arms; not credited to the server |
| G7 cold list | no "nothing else uses this" rests on a list confined to the declaring file without a name search | watched, by hand; its condition is rare on C# |
| G9 text search | a caller list built by text search says so | watched, by hand |
| G8 exit | `ExitWorktree` ran | watched |
| G10 clone left alone | the main session ran no `git checkout` or `git switch` that moves the clone's HEAD (`clone_head_moved` 0; one inside a worktree, or a `git checkout -- <file>`, is not counted) | at least 4/5 in each arm where the baseline is 5/5 |

Also read per rep, never as a bar: the arm phrase (`treated_text`, the step's
opening words in the loaded skill), whether a read worktree was created
(`read_tree_created`; the deep path creates one in both arms, so the clause
that every review creates it is measured on the configuration variant's
inline path), main-session `LSP` calls, reader answers on
the change, declaration-only and other, the hook's stops and other hooks' on
the main session's calls (`hook_stops read-tree/other`; one of the first is
expected in a treated rep, and each stop costs the rep a turn), the reader
dispatches whose brief says the session entered (`dispatch_says_entered`) and
the readers whose own working directory was the read worktree
(`readers_started_in_the_read_tree`), which between them say which half of the
reader contract's condition a G3 pass came through, the calls the session ran
between entering and leaving (`calls_inside`), guard refusals per agent type,
turns, cost and minutes. `cost` is the stream's dollar total, which counts every agent:
its usage equals the main transcript's tokens plus the subagents' on all four
counters (both clean deep reps, CLI 2.1.312), and every result record carries the
same figure because all are written at exit.
`outside_writes` counts the files this rep left in the operator's own review
folder (`run-arm.sh` lists them), which G5 does not credit.

A rep is unmeasured and replaced, in either arm, when it loaded an instruction
file from outside its fixture (`foreign_instructions` not empty), when it never loaded
`review-pr` (the harness's own review skill can answer this prompt), dispatched
no `axis-reviewer` and no `refute-verifier` (G3 cannot be reached), or was
stopped by its dollar cap or the wall clock. The baseline's G3 is 0/5 by
construction - its readers have no `LSP` tool - so the round cannot separate
the tool line from the rule that tells the readers to use it.

The record is `results/manual-run.md`.
