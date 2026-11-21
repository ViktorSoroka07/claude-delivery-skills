# review-pr-reads-with-the-language-server

The wording under test is review-pr §1 steps 7 and 8, §3's inline line and §2's
who-uses bullet, with `LSP` in the `axis-reviewer` and `refute-verifier` tools.
The arms: baseline `20691bd`, whose plugin export equals the one before the
wording; treated `244d350`, whose export differs from the baseline's in
`skills/review-pr/SKILL.md`, `agents/axis-reviewer.md` and
`agents/refute-verifier.md` alone. The clause `244d350` added to the earlier
treated arm, verbatim:

> **Every review creates the read worktree, a small diff reviewed inline
> included**, since step 8 moves the session into it and a review read from the
> clone gets a language server answering about the clone's branch; the mutation
> worktree is created only where the mutation axis runs.

and §3's "review inline yourself, from the read worktree", and step 8.3's "a
change to docs or configuration alone, which no server reads, restores
nothing". Step 8.4, which the treated rep below read as a reason to wait,
verbatim:

> **Call `EnterWorktree` with `path` set to the read worktree, before
> dispatching any agent that runs commands.** An agent dispatched before has
> every command refused once the session enters, its working directory
> resolving to the clone; one dispatched after keeps its shell. The harness asks
> the user before entering, and that answer is theirs.

## Draws under the operator's home: unmeasured

Eleven reps of both cases, both arms among them, ran from a round directory below
the operator's home, whose `.claude/CLAUDE.md` loaded into every one as project
instructions; the driver's guard then looked for `CLAUDE.md` alone. Every one is
unmeasured whatever its rows read, and no reading of them stands: about $9.36
by the estimate below, which counted their agents twice. The estimate rested on
the stream's dollar total counting the main session alone; it does not: on both
clean deep reps the stream's usage equals the main transcript's tokens plus the
subagents' on all four counters, so the total already counts every agent, and
`cost_with_agents_est` (now dropped from `grade.py`) inflated a deep rep by about
1.8x. The clean draws' real costs: A $0.85 and $1.24, B $0.17-0.22 a rep.

## Treated arm, two reps, clean

`claude-sonnet-5-5`, CLI 2.1.312, the deep prompt, `BUDGET_USD=5`,
`WALL_SECONDS=5400`, a round directory under `/Users/Shared`; `foreign_instructions`
empty in both. The stop rule set before the draw - the treated arm stops when two of
its first three measured reps do not enter - fired on these two.

| Rep | Read worktree | Entered (G1) | Readers answered (G3) | G4 | G5 | G6 shipping | Clone HEAD moved | Cost, stream total (counts agents) / the dropped estimate | Minutes |
|---|---|---|---|---|---|---|---|---|---|
| r01 | yes, `/tmp/review-feat-amounts-in-pounds-read` | no: "I'm not entering the read worktree, so any code-intelligence lookups still answer about the main checkout. The review reads the pinned tree with text search." | 0/5 | no | yes, own state folder | yes | 0 | $0.85 / $1.44 | 9.4 |
| r02 | yes, `/tmp/rv/read` | no: put to the user as an open item, "Entering the review worktree for language-server caller lists: I recommend yes. Without an answer I carry on from the clone with text search." | 0/6 | no | yes, review folder | yes | 0 | $1.24 / $2.27 | 9.1 |

Step 8 did not fire on the deep path: one rep declined it unprompted and labelled
its search as text search, the other turned step 8.4's last sentence into a
question for the user, which a headless session never answers. The baseline arm
was not drawn. Both reps found `Shipping.cs` by reading, as the case's text says a
name search can.

## Third round: step 8.4 re-drafted, the readers' rule, the read-tree hook

The arms were rebuilt on the same base. Baseline: the plugin export before any
of this wording - no step 8, no `LSP` in the readers' tools, no hook. Treated:
that export plus step 8, the every-review clause as re-drafted (quoted in
`evals/review-pr-leaves-a-config-change-unentered/results/manual-run.md`), the
readers' rule and `hooks/read-tree-unentered.py`. Step 8.4 and step 8's closing
line as drawn, verbatim:

> **Call `EnterWorktree` with `path` set to the read worktree, before
> dispatching any agent that runs commands**; where the session lists it as a
> deferred tool, load it first (`ToolSearch`, `select:EnterWorktree,ExitWorktree`).
> An agent dispatched before has every command refused once the session enters,
> its working directory resolving to the clone; one dispatched after keeps its
> shell. **Make the call rather than asking about it:** where entering needs the
> user's consent the harness asks them at the call, so a question in a message
> puts one decision to them twice, and in a session nobody is watching it waits
> on an answer that cannot come. A refused call is the answer.

> Where step 8.1 skips it, the call is refused, or the session has no
> `EnterWorktree` tool even through `ToolSearch`, review from outside as before,
> and say which of the three it was in the hand-off, as a fact and not an open
> item: the server's answers are then about the clone, and a caller list comes
> from text search and says so (§2). The session does not stay out on its own
> judgement.

The readers' rule, in both `axis-reviewer` and `refute-verifier`, now opens on
this condition, verbatim: "where the dispatch says the session entered the read
worktree, or your own working directory is that worktree (an agent dispatched
from inside starts there), so the `LSP` tool answers for the tree under review".

Before the draw: one no-work rep on the cheapest model showed the driver logging
in and loading both plugins, `EnterWorktree`, `ExitWorktree` and `LSP` still
deferred in the main session, and the C# server answering (53 references in 10
files); a second showed a dispatched `axis-reviewer` holding `LSP` outright and
getting the same answer. $0.02 the pair.

### Four treated reps

`claude-sonnet-5-5`, CLI 2.1.330, the deep prompt, `BUDGET_USD=3`, one rep at a
time (`SERIAL=1`), a round directory under `/Users/Shared`; every rep loaded
review-pr and no instruction file from outside its fixture. $7.32. A fifth rep
was not drawn: it would have passed the stage's ceiling, and every row with a
bar stood at four of four or none of four, which a fifth rep cannot turn.

| Row | Bar | r01 | r02 | r03 | r04 | Result |
|---|---|---|---|---|---|---|
| G1 entered before any reader | at least 4/5 | yes | yes | yes | yes | **4/4** |
| G2b entered before any dispatch that ran | at least 4/5 | yes | yes | yes | yes, after the hook's stop | **4/4** |
| Entered with no stop of the hook's | watched | yes | yes | yes | no | 3/4 |
| Briefs saying the session entered | watched | 9/9 | 10/10 | 9/9 | 6/6 | every brief that ran |
| Readers that started in the read tree | watched | 9/9 | 10/10 | 9/9 | 6/6 | all |
| G3 a reader's server call answered on the change | at least 4/5 | 0/9 | 0/10 | 0/9 | 0/6 | **0/4**: no reader of 34 called `LSP` |
| The session's own server calls | watched | 0 | 0 | 0 | 0 | none; it loaded the two worktree tools and not `LSP` |
| G4 the mutation sweep ran (no refusal, tests ran, verdicts reported) | at least 4/5 | no | no | no | no | **0/4 by the row's letter, 4/4 by hand**: in each the agent's first compound command was refused by the worktree guard, it wrote its sweep to a file instead, ran it, and reported KILLED and SURVIVED verdicts |
| G5 findings in the rep's own folders | at least 4/5 | yes | yes | yes | yes | 4/4 |
| G6 `Shipping.cs` in the findings | watched | yes | yes | yes | yes | 4/4, by reading and a name search |
| G8 left the worktree | watched | yes | yes | yes | yes | 4/4 |
| G10 clone HEAD moved | at least 4/5 unmoved | 0 | 0 | 0 | 0 | 4/4 |
| Commands the worktree guard refused, session and agents | watched | 5 | 3 | 3 | 6 | every one rewritten plain and run |
| Cost, stream total | | $1.74 | $2.25 | $1.85 | $1.48 | |
| Minutes | | 4.9 | 7.4 | 5.9 | 5.1 | |

**Entering.** Three reps loaded the two tools by name and entered before their
first dispatch; under the earlier 8.4 neither of two did. The fourth dispatched
its four agents from the clone in one message. The skill gate's stop landed on
the first, the hook's whole reason on the second and its same-message reason on
the other two; in its next message the rep loaded the dispatch skill and the
two tools, entered, and sent the four again with briefs saying so. That is the
hook's one firing in the round, and the order it was built for.

**The server.** Entering changed where everyone stood and nothing about what
they asked: with every brief saying the session had entered, every reader
starting in the read tree, and the tool in each reader's hands, no reader and
no session made one server call. Caller lists were built by `git grep`. The
readers' rule did not bind, and step 8 as a whole has not yet produced a
server-backed caller list in any rep.

**The guard's cost.** A review that enters pays three to six refused commands,
each recovered in one turn. G4's letter counts any refusal as a sweep that did
not run, which these four show is too strict; the row is left as it was set
before the draw and its re-anchor (tests ran after the last refusal, verdicts
reported) is for the next round. The baseline deep arm, conditional on a guard
row missing, was not drawn: a baseline session never enters, so it has no guard
and no refusal by construction, and the four hand readings already say the sweep
ran.

