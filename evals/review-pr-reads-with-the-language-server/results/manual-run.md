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
