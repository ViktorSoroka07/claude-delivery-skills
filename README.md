# Claude delivery skills

[![CI](https://github.com/ViktorSoroka07/claude-delivery-skills/actions/workflows/guard.yml/badge.svg)](https://github.com/ViktorSoroka07/claude-delivery-skills/actions/workflows/guard.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2F7A6F.svg)](LICENSE)

A [Claude Code plugin](https://code.claude.com/docs/en/plugins) — <!-- inventory -->twenty-one skills, three agent types, and twenty-eight hooks<!-- /inventory --> — that hardens the path from idea to merged PR, and
the moments around it. It exists because the failure mode of agent-driven development
is rarely the code itself: it is everything around the code. Plans built on unverified claims. Tests that pass but would never have
failed. Subagent reports treated as facts. Messages that read fine and are wrong.
Comments nobody needed. Spend nobody priced.

Each skill is a `SKILL.md` instruction package. Claude Code loads it when the task
matches, and the instructions change how the model works — what it checks, in what
order, and what it refuses to skip. Every rule was paid for by a real incident; the
catalog below tells you which problem each piece solves, so you can judge the set
without reading every file.

## The map

Four skills form the build chain and a fifth closes the work out after the merge; the other
sixteen guard moments that can occur in any session, at any time.

![The skill map: the four-skill build chain from idea to shipped spec and PR with landing-merged-work hanging off its end, and fifteen moment cards pairing a session trigger with the skill that fires on it](assets/diagrams/skill-map.svg)

## Which skill do I need?

Every row is the skill's own trigger sentence, generated from its file, and the rows run
in the order of the catalog below, so neighbouring rows are the same kind of moment — scan
the left column and stop at the row that matches what you are about to do. The catalog
after this one explains *why* each exists; this table only answers *when*.

<!-- triggers -->

| Reach for it when | Skill |
|---|---|
| starting new work from an idea rather than from an existing plan — "I want to build X", "let's add Y", "can we change how Z works", "plan this feature". Ends at a plan; implementation is a separate skill (implement-plan). | [`plan-feature`](skills/plan-feature/SKILL.md) |
| a plan document already exists and the work should now be built — "implement this plan", "execute the plan", "go ahead with docs/plans/X.md" — or when continuing after plan-feature. | [`implement-plan`](skills/implement-plan/SKILL.md) |
| a change is about to be merged, called done or complete, or handed over on a green suite - a branch ready for its target, passing tests, a written record of what was verified, the question of what is left before a merge - after the repo's own gates have passed; and while writing a plan or spec, to settle its claims about outside systems (APIs, data, libraries) against evidence before they become design decisions. | [`implementation-gates`](skills/implementation-gates/SKILL.md) |
| creating, rewriting, or syncing a document a reader will later consult for current state, whether a plan or spec (docs/plans or equivalent), a findings or analysis report, or a research write-up. Triggers at feature start, when implementation ships, after a merge with the target branch, after review fixes land, and whenever a later finding overturns a conclusion the same document already states. | [`writing-plan-docs`](skills/writing-plan-docs/SKILL.md) |
| work has landed on its target branch — a merged PR or MR, a completed local merge — and the branch, worktree, memory entries and tracker item it leaves behind need closing out; and, as a separate ask, when deciding which existing local branches and worktrees are safe to delete. | [`landing-merged-work`](skills/landing-merged-work/SKILL.md) |
| asked to review a pull request or branch — "review PR 42", "review this branch", "look over my changes", "deep review" for the exhaustive pass, or names one area to review — and for the later asks on a review already produced — post, stage, apply, or reply-and-resolve its threads. GitHub, Azure DevOps, and GitLab. | [`review-pr`](skills/review-pr/SKILL.md) |
| review feedback has arrived on your own pull request or merge request — from a person, a review bot, or a scanner — and it needs working through — "address the comments", "go through the review", "check the bot threads", "reply to the reviewers", "resolve the threads"; and, when asked to, re-checking threads already marked resolved — "check the resolved threads too", "re-check the resolved ones before we merge". | [`addressing-review-feedback`](skills/addressing-review-feedback/SKILL.md) |
| filing a defect, a data point or an improvement request into a system another team owns — a shared pipeline, a platform, an internal tool, a library — that they did not ask you to review; and when reviewing such a report before it is sent. | [`reporting-defects-upstream`](skills/reporting-defects-upstream/SKILL.md) |
| handing work to subagents — writing dispatch briefs, partitioning parallel edits across agents, deciding whether a silent agent is stuck — and whenever anything a subagent produced is about to be used — an identifier wired into code, a diff committed, a finding acted on, a "done" accepted. | [`delegating-to-subagents`](skills/delegating-to-subagents/SKILL.md) |
| one session runs other long-lived sessions that each own a deliverable — a branch, a pull request, a measurement — forwarding the requester's rulings to them, taking their reports, pacing their context windows and handing their work to successors; and whenever such a session reports done, asks to hand off, or asks a question only the requester can answer. | [`coordinating-sessions`](skills/coordinating-sessions/SKILL.md) |
| a runbook, hand-off, message, comment, instruction or spec that someone else will act on is about to reach them or already waits for them - the on-call engineer who works from a document tonight, a teammate who acts on a message, a reviewer reading a comment on their PR or work item, another engineer building against instructions, a future session obeying skill or agent text, another team reading a spec or wiki - and the question is whether anything in it is wrong or would trip its reader; and earlier, before drafting such text at all. | [`verifying-before-sending`](skills/verifying-before-sending/SKILL.md) |
| writing prose a specific person or audience will read, act on, or hear — a report, a deck or speech, teaching material, an explanation, a message — and when a reader signals they did not understand ("what is this number of?", "explain it in simpler terms", "I don't get what you mean"). | [`writing-for-audiences`](skills/writing-for-audiences/SKILL.md) |
| writing or editing code and a comment is about to be added — new modules, bug-fix rounds, review-fix rounds, test files — and when auditing a diff's comments (your own or a delegate's) before commit. | [`writing-code-comments`](skills/writing-code-comments/SKILL.md) |
| a branch is ready for the team and reviewers need to know what to read first - a pull request, its title and description, review notes or a reviewer-facing summary for a branch - when creating a pull request, writing or editing a PR title or description, when commits have landed on a branch whose PR description may no longer match - including "sync the PR description" and "update the PR body" asks - and when maintaining a living status comment on a PR or issue. GitHub and Azure DevOps. | [`writing-pr-descriptions`](skills/writing-pr-descriptions/SKILL.md) |
| the requester asks for a visual or a page that explains what a piece of work fixed, built or found in simple terms — "make me a visual of what we fixed", "explain this to my team", "something I can show at the meeting", "explain it in plain words with pictures" — so they can retell it without the session. | [`explaining-changes-visually`](skills/explaining-changes-visually/SKILL.md) |
| a commit is about to be made — "commit this", staged changes waiting, a fix-up after review, a delegated diff the orchestrator is committing — and when a commit message is being edited or squashed before a push. | [`writing-commit-messages`](skills/writing-commit-messages/SKILL.md) |
| writing, pruning, or restructuring project memory entries, when a merge or shipped milestone leaves memory describing finished work, when ending a session whose work continues in a later one — and whenever a statement is about to be copied from chat, a memory, or one document into another. | [`maintaining-project-memory`](skills/maintaining-project-memory/SKILL.md) |
| launching work that will spend real money or context at scale — multi-agent passes, multi-phase implementations, long-running pipelines — when a session approaches a budget or context ceiling, and when unplanned rework cost has appeared. | [`budgeting-agentic-work`](skills/budgeting-agentic-work/SKILL.md) |
| a request contains more than one ask, when new asks arrive while work is already running, at any checkpoint or session end where status gets reported, and whenever a question, decision or action is handed to the requester. | [`tracking-open-asks`](skills/tracking-open-asks/SKILL.md) |
| asked to fetch, sync, refresh or update the git repos in a folder rather than one at a time — "sync all my repos", "fetch everything under this directory", "which of these clones are behind", "bring my checkouts up to date" — and when surveying what has moved across many clones before starting work. Runs a bundled script; the judgement is in reading its output, not in doing the git work by hand. | [`git-sync`](skills/git-sync/SKILL.md) |
| asked for a status, a stand-up or a team update on what someone did over a stretch of time — "status for the team since yesterday's stand-up", "what did I do since Monday", "write my update for the meeting", "summarise my week" — before the first draft is written. | [`writing-status-updates`](skills/writing-status-updates/SKILL.md) |

<!-- /triggers -->

## What each skill solves

### The build chain

**[`plan-feature`](skills/plan-feature/SKILL.md) — a coherent plan can still be false.**
A design that argues its premise well for three sentences can be wrong about what an
API returns or a column means — and implementation will build on it faithfully. The
skill ground-truths every claim about systems you did not write *before* the plan is
written (read-only checks: real data, then an existing consumer, then docs — a coherent
argument is not evidence), puts the plan on the work's branch — created only when the
session is on the default branch — commits it there where the repo commits plans, then
stops so the plan can be read before anything is built. Before handing the branch back it
checks that the branch tracks nothing but its own name: an upstream naming the default
branch turns a later push into a silent commit to the default branch. A plan process
that prescribes one of something per task multiplies it by the task count, so the plan
draws the smallest set that lets it be read, even past the repository's own process, and
runs a per-task figure or agent, a further review pass or a second verifier only on your
yes; it keeps one review set per artifact, and splits the chain at the written spec, so
the plan is written in a fresh session that loads only what planning needs.

**[`implement-plan`](skills/implement-plan/SKILL.md) — the gate that is not written into the plan does not run.**
Executors obey the plan, so a verification step that lives only in good intentions gets
skipped. The skill patches the plan with a gates task before execution starts, checks
the plan's premises were settled rather than argued, delegates the build to the repo's
own execution skill, and finishes by rewriting the plan as the spec of what shipped.

**[`implementation-gates`](skills/implementation-gates/SKILL.md) — green is not the bar; "would it have gone red" is.**
Thirteen mutations once survived a suite that honestly passed: the tests could not fail.
The skill runs ten to twelve targeted mutations over the new lines (every non-equivalent
survivor is a missing assertion), re-checks the design's claims about outside systems
against evidence, and keeps written verification records to exactly what ran.

**[`writing-plan-docs`](skills/writing-plan-docs/SKILL.md) — the doc describes the destination, never the route.**
Plan documents decay into changelogs — deviation lists, review-round narration, stale
counts — that mislead the person reading them later. The skill keeps the doc a
current-state spec: superseded content replaced rather than annotated, verification
records that outlive the branch, references that resolve against a tree that has moved.

### After the merge

**[`landing-merged-work`](skills/landing-merged-work/SKILL.md) — the merge is where ownership lapses.**
The finishing skill hands a branch off while its request is still open, and the work
lands later — another session, a browser tab, someone else's approval — with nothing
listening. What is left behind: a branch every ancestry command calls unmerged (the
squash broke the link), a worktree nobody claims, memory describing finished work, and a
tracker item closed in fact and open on the board. The skill pairs each leftover with
the check that closes it, and keeps the one rule that matters most if the list is ever
trimmed: never trust an empty result from a command whose exit status went unchecked,
because a failed check prints the same nothing as a clean one. A bundled script reads
each branch's state in one call - its counts against the base, how many of the paths it touched
still differ from the base, its worktree and upstream and, on github.com, the request's recorded head - so
those checks start from its output rather than from a run of commands by hand.

![What the merge leaves behind and the check that closes each: a branch ancestry commands call unmerged, closed by testing containment against the request's recorded head; an unclaimed worktree, removed with the restore SHA printed; memory entries describing finished work, pruned in the same pass; a tracker item open on the board, closed on figures asked for. No empty result is trusted from a command whose exit status went unchecked](assets/diagrams/merge-leftovers.svg)

### Reviewing

Three skills, three seats: what was asked for, and whose work it is, decide which one fires.

![Three seats around a change: the reviewer's seat, where review-pr reads a change, yours or someone else's, because a review was asked for; the author's seat, where addressing-review-feedback works through feedback on your own change; the outsider's seat, where reporting-defects-upstream files into another team's system nobody asked you to review. Each card names what the seat brings and what it refuses to do](assets/diagrams/review-seats.svg)

**[`review-pr`](skills/review-pr/SKILL.md) — one careful reader misses what measurement and adversarial checks catch.**
A single reviewer finds what a single way of reading finds; and a review's own findings
are claims that can be wrong. Two passes: parallel single-axis agents (chosen from the
diff, never the full set) plus a mutation agent that measures instead of reads — then a
fresh-eyes verifier prompted to *refute* every draft finding before anything is reported,
and confirmed findings grouped into one thread per problem. Posts nothing without
being asked, and on GitHub and Azure DevOps posts through a bundled script that reads
every thread back as sent and never retries a create whose answer was lost.

![review-pr's two passes: the diff fans out to parallel axis agents and a mutation agent; their draft findings go to a fresh-eyes verifier prompted to refute, which emits a findings file marked confirmed, refuted, or adjusted — and posting, applying and thread disposition happen only when asked for in a later message](assets/diagrams/review-pr-flow.svg)

**[`addressing-review-feedback`](skills/addressing-review-feedback/SKILL.md) — the author's seat: every item, every verdict, every reply pointing at something the reviewer can see.**
Feedback on your own change arrives from people, review bots and scanners across inline
threads, review bodies with collapsed nitpicks, and request-level comments — and the
recurring failures are an item nobody listed, a suggestion applied because the reviewer
is usually right, a "fixed in" reply citing a commit that exists only locally, and a
thread resolved over code that never changed. The skill inventories every surface before
any verdict, verifies each claim against the layer that owns it, and keys fix replies to
the remote rather than the commit. Resolved threads are counted, not read: re-checking
them is a mode the user asks for, so a repeat round pays only for what changed. After
the push it waits, on github.com, with the bundled watcher, which wakes the session on the first comment,
failed check, waiting thread or merge, where a wait of its own design sleeps until every
check is done.

**[`reporting-defects-upstream`](skills/reporting-defects-upstream/SKILL.md) — the outsider's seat: nobody asked, so the report brings evidence and leaves the decisions.**
A report filed into a system another team owns is read as a verdict on work they chose,
and the sentences that sink it are the polite ones. Listing only failures implies the
system mostly fails, so the true proportion of what works is an accuracy rule rather
than a courtesy — and flattery breaks it in the same direction as an overstated defect.
The rest is standing: pricing their work, ranking their priorities, asserting a change
is safe in their codebase, and phrasing a suggestion as an instruction are all decisions
taken from the owner, and a scan for rude vocabulary passes over every one of them.

### Working through subagents and sessions

**[`delegating-to-subagents`](skills/delegating-to-subagents/SKILL.md) — a subagent's output is a claim about work, not the work.**
Real incidents: a research agent invented a tool name ("confirmed from source") and the
shipped check rejected every input; delegated diffs carried the agent's monologue into
commits; and reports simply never arrived. The skill governs what dispatch
guides lack — collision-safe partitioning, delivery instructions, a dispatch that wakes
the orchestrator once rather than at every report, liveness checks before taking over,
verifying every reported identifier, auditing every delegated diff.

**[`coordinating-sessions`](skills/coordinating-sessions/SKILL.md) — a session you start is a peer that outlives your turn, not a subagent.**
Real incidents: a child about to build the requester's opening ask rather than the design
settled after it; two sessions writing one branch; a build run on a larger model than the one
named for it because no model was passed; a child asking for a successor at a third of its
window; a "ready" reported over a head that had not moved. The skill governs what only a
long-lived peer has — the settled design as the brief, rulings forwarded in the requester's
words on both channels, each question asked in one place, reports checked against the branch, one writer per branch, windows
read from the harness's measure, hand-overs through a shared note, the landing handed to a
small fresh session when a large coordinator would otherwise wait past its cache, denials
surfaced rather than routed around — and says what to do where the harness cannot start, read or measure
another session.

### The send moment — two skills, one axis each

Text about to leave the workspace fails more than one way at once, so two skills fire
together and split the work: one asks *are the claims true?*, the other *does the
prose fit the reader?*

![The send moment as two axes: verifying-before-sending owns whether the claims are true, writing-for-audiences owns whether the prose fits the reader; only text in the corner that is both true and fits leaves the workspace, and the other three corners name the failure each skill catches](assets/diagrams/send-moment.svg)

**[`verifying-before-sending`](skills/verifying-before-sending/SKILL.md) — text that reads fine and is wrong.**
A blind pass once corrected four claims in a document that had already passed
self-review, and found a defect that would have failed every run of a process another
engineer was about to build on. Fact table before writing; verification by a fresh
context that never saw the reasoning; three named traps (absence claimed from a truncated
search, a negative claimed from one function, a tracker marker called stale without its
edit history); two passes maximum, then the warrant stated — never the feeling.

**[`writing-for-audiences`](skills/writing-for-audiences/SKILL.md) — prose the reader cannot use, or should not have.**
"40%" invites "of what?"; two numbers measured under different conditions are not one
comparison; and a task description condensed from an internal backlog once delivered
interpersonal framing onto a shared board. Register matched to the reader, every number
carrying its base, an audience gate that re-derives text instead of condensing it, and
formatting for how the text is actually used — copied, spoken, skimmed.

### Writing artifacts

Four artifacts, one rule: each records the change, never the session that produced it.

**[`writing-code-comments`](skills/writing-code-comments/SKILL.md) — subtractive comment rules keep failing; give the fact a home.**
"Don't write comments" collapses the moment a fact feels load-bearing — which is why
the correction kept recurring. Zero by default at write-time, an invariant-plus-cost
shape when one is earned, and the escape hatch that makes the default hold: the
load-bearing fact becomes an expression, an assertion that fails when broken, or a
named constant — never prose.

**[`writing-pr-descriptions`](skills/writing-pr-descriptions/SKILL.md) — describe the diff, not the branch.**
Descriptions accumulate review-round narration and references that die on squash-merge.
The contract: one bullet per behaviour, a before-and-after table with a row per state
it touches (a screenshot, the output or a sketch in each cell, a screenshot never
committed), the deliberate scope boundary with a Rollback line only where a revert
cannot undo the change, no hard line breaks in a body the forge renders, references
that survive history rewrites — and at most one living status comment, edited in
place, never a stack.

**[`explaining-changes-visually`](skills/explaining-changes-visually/SKILL.md) — a page the requester can retell from.**
Work is explained in the engineers' words and the team cannot repeat it. A local page in plain words: the short version as a labelled story, the screen's words translated into what they mean for the person, a card per change with its symptom and real numbers, a picture in every card built from the change's real values, a step-by-step flow with a button per case where a request plays out differently by case and the steps between its parts matter, the questions the audience will ask, and a glossary — built from a bundled template. Untested so far; its eval waits in the backlog.

**[`writing-commit-messages`](skills/writing-commit-messages/SKILL.md) — the message records the change, never the session.**
Commit bodies are where release notes and PR descriptions get their "why", and where
narration creeps in: who asked, what else got fixed on the way, a trailer some tool
adds by default. Subject as the outcome, body as the mechanism, trailers only the
repo's own history asks for (the harness's own attribution trailer excepted, which
its setting and the user's instructions decide), one commit per workstream — and
history rewrites left to the author.

### The session itself

**[`maintaining-project-memory`](skills/maintaining-project-memory/SKILL.md) — memory is a promotion tier, not a notebook.**
A line written to memory executes with full authority in a later session that cannot
question it: a stale "still to push" reads as a live obligation; a rule whose scope was
dropped at the write step fires as an absolute. Keep only what the repo structurally
cannot record; re-derive rules instead of copying wording; never prune an entry the
store marks as the user's or the team's because a skill now states the same rule; when
content graduates into a skill, condense the memory to a pointer, the private residue,
and a capture buffer; name at the close each mechanism the session learned that would
generalize, for promotion into a skill; end continuing sessions with the literal
next-session starter prompt.

![Memory lifecycle: a correction in chat lands in memory as a capture buffer; confirmed in practice it graduates into a skill, and the memory condenses to a pointer plus residue plus capture buffer, where new corrections land again](assets/diagrams/memory-lifecycle.svg)

**[`budgeting-agentic-work`](skills/budgeting-agentic-work/SKILL.md) — the bill arrives after the decisions that ran it up.**
A budget wall hit mid-run loses paid work in interrupted agents; a rework round silently
doubled one pass's cost; idle servers spend and fake verification results. Phase the
work so every phase ends durable, price the pass before it runs, treat rework cost as a
process defect with a cause to fix, and stop what you started.

**[`tracking-open-asks`](skills/tracking-open-asks/SKILL.md) — the trailing "and also…" is the ask that drops.**
When the requester has to re-ask, they have paid twice: once waiting, once auditing.
Every ask goes on an explicit ledger at arrival, every ask closes visibly (done,
answered, declined, or deferred — never silently), and status reports cover the whole
ledger, not the items that happened to finish. The ledger runs both ways: while anything is
outstanding, every message ends with what waits on the requester, so an open
question never has to be found by re-reading the conversation. Each open item
carries the answer the session recommends and why, which is also the default it
takes without one - the no-answer cell opening with Taken or Waits, so the
requester sees at a glance whether silence takes the recommendation - and where
a stronger reviewer model is configured each
judgement item goes to it first and its answer is that default; and a small
follow-up the work itself leaves due is done and reported, never asked.

**[`git-sync`](skills/git-sync/SKILL.md) — a folder of clones goes stale one repo at a time.**
Looping `pull` over a workspace breaks on exactly the repos that matter: the one parked
on a feature branch, the one holding uncommitted work, the one whose default branch is
checked out in another worktree. The bundled script fetches every repo and fast-forwards
each default branch, by refspec where that branch is not checked out so no working tree
is touched, and settles the dirty case by intersecting the incoming paths with the
modified ones before attempting anything. Local branches move only by fast-forward, so a
repo either advances or reports why it did not, and the end result is a disposition table
covering every child of the folder rather than only the ones that changed.

**[`writing-status-updates`](skills/writing-status-updates/SKILL.md) — a status drafted from a session's own record leaves out what it did not touch.**
"Since the last meeting" covers fixes other sessions merged and items filed and closed
elsewhere, none of which sit in the record the draft is written from, and the draft
reads complete anyway. The skill sends the session to the tracker first: a bundled
script lists, for exactly the window asked for, the signed-in GitHub login's own pull requests
and issues that were opened, merged or closed in it, whoever merged or closed them, and
that login's comments and its reviews of other people's pull requests, so the draft starts from that list and the
session's own record only adds to it.

## The other pieces

Skills are instructions the model follows; two more component types cover what
instructions alone cannot:

- **Three agent types** ([`agents/`](agents/)) — [`axis-reviewer`](agents/axis-reviewer.md), [`refute-verifier`](agents/refute-verifier.md), and
  [`mutation-tester`](agents/mutation-tester.md) carry the reviewer, skeptic, and mutation contracts that
  `review-pr`, `implementation-gates`, and `verifying-before-sending` otherwise restate in
  every dispatch prompt: the finding format, the name-the-pinned-SHA rule, the
  refute-don't-confirm stance, the mutation protocol, read-only boundaries, and a
  report written whole to a file with only its path as the reply, since a report sent
  as the reply is cut mid-finding with nothing to say so. The skills use them when
  present; dispatch prompts shrink to the task itself — an axis, the draft or claims
  to refute, the test command — plus worktree, SHA, scope, and the file the report
  goes to.
- **Twenty-eight hooks** ([`hooks/`](hooks/)) — run by the harness, invoked by nobody. Ten
  are warn-only backstops at the moments a skill is most often skipped: a rule the
  model can rationalize past needs a gate the harness executes; the skill still owns
  the judgment, and none of the ten blocks. The comment rules are the most-relapsed
  discipline in the corpus behind this repo, which is why two of the ten watch them.
  One stops an act once until the skill that owns it is loaded, one stops a
  dispatch whose brief asks its agent for a file the agent cannot write, one stops
  a review's dispatch until the session stands in the tree it reads, one sends
  an agent back once to write the report file its brief asked for and it never
  tried to write, one refuses a session start that names no model, one stops a
  typed prompt once when it would wake a large session whose prompt cache has
  expired, with the price, and one stops a review's findings file headed for the
  folder a set variable moved the reviews away from. One more rewrites the pattern of a
  `pgrep -f` or `pkill -f` wait that would match the wait's own command line (a monitor is
  refused with the fixed command instead) and says once that a background loop has no
  deadline or a background command no time bound. The other ten inject
  what a session cannot see for itself: the standing rules at session start, how far
  into its context window it has run, at the end of a turn that changed a rule file
  the lines elsewhere that still say what the change replaced, at the end of a turn
  that closes with its list of open items the numbers that list reused or dropped
  unsaid, at the end of a review that holds a major finding and sent no second
  reader the rule it skipped, at the end of a review of a change past the
  skill's size threshold by its true count that sent no reader the count the
  threshold meant, at the end of a turn that left a session it
  started with no wait armed on it that nothing will wake the starter when that
  session finishes or asks, when a run is polled one call at a time, what
  each check costs, after a read of a tracker item that returned its description
  without its comments the command that reads them, and, after a subagent's shell call that outlasted its prompt
  cache, that further waits are cut into slices (once its owner opts in, and then
  to half the agents, by a hash of the agent's id, so the other half is a control).
  - **Write-time** — fires the moment an edit adds a narrative-comment tell
    ("Regression:", "used to", "harmless because"); backs `writing-code-comments`.
  - **Commit-time** — reads the staged diff when a commit is about to run, so the
    same tells are caught however the file was authored — shell heredocs and
    generator scripts never pass through the edit tools. Both comment hooks skip
    prose files.
  - **Landed-branch** — fires the close-out reminder the moment a command lands a
    branch, a merge through any of the three forge CLIs (not one that only
    armed auto-merge or joined a merge queue), a local merge the repository
    records as having moved its default branch, or a squash staged on it,
    because that moment arrives in a session that was not planning for it; a
    merge that stopped on a conflict, or only brought in what the branch's
    upstream already held, lands nothing and stays silent; backs
    `landing-merged-work`.
  - **Hard-wrapped body** — reads a pull request or issue body, a comment on
    either, a review's body or a closing comment, the moment the command sends
    it, from a body file, a substitution over one, a heredoc or a quoted literal,
    and warns on a line break mid-sentence, because the forge renders every
    newline inside a paragraph as a break and the paragraph arrives chopped. A
    second check reads the same bodies, and the description and discussion of an
    `az boards work-item` create or update, for a tag-shaped token such as `<Id>` or
    the `<Result>` of `Task<Result>` whose element name the forge does not keep,
    because its sanitizer deletes the token and the send still reports success,
    leaving an empty gap mid-sentence; it asks for the token without its angle
    brackets, or as `&lt;Name&gt;`, and for the stored body read back. Through `gh`
    code spans and fenced blocks are not read, since they are kept; through `az`
    the token is read anywhere, since a work-item field is stored as HTML and a
    pull request description is read the same way, and a wrapped
    paragraph in a work-item field stays silent, since that field reflows. The
    wrapping check backs `writing-pr-descriptions`; the token rule lives in the
    hook alone.
  - **Commit-body reference** — in a repository whose messages commitlint lints,
    reads a commit's message the moment the command runs, from each `-m`, a heredoc
    inside one, or a `-F` file or heredoc, and warns on a `#` before a word in the
    body outside the closing trailers, because commitlint's parser reads it as an
    issue reference or a footer token and starts the footer there, and a repository
    holding `footer-leading-blank` at error level refuses a message that has no
    footer; backs `writing-commit-messages`.
  - **Hooks path missing** — the moment a commit or push runs, in the directory a `cd`
    or `-C` gives it, reads `core.hooksPath` against the root of that worktree and
    warns where the path does not exist, or where a hook file the index tracks for
    the act is gone from it, because git then runs no hook and prints exactly what a
    gated act prints: a directory a dependency install generates is absent from a
    freshly added worktree, and a temporary-file sweep removes tracked files from an
    idle one. It names the remedy, a checkout for a tracked path and the install for
    an untracked one, and stays quiet on a hook file the repository never had and on
    a path that is not a directory, such as `/dev/null`. The rule lives in the hook
    alone: no skill is loaded at every commit and push, the one moment a missing hook
    can be seen.
  - **Fix-up unfolded** — the moment a `git push`, `gh pr create` or `gh pr ready`
    runs, in the directory a `cd` or `-C` gives it, reads the commits it would publish
    - those no remote-tracking ref holds, or for `gh pr ready` those the default
    branch does not - and warns where a subject starts `fixup! `, `squash! ` or
    `amend! `, because the merge does not fold them: under any merge method that keeps
    commits each lands on the target as written. It names the fold, `git rebase -i
    --autosquash` with its editors set to `true`, and says to run it unless the
    requester asked for the commits to be pushed as they are. It stays quiet on a push
    of tags only or a delete, and reads any other refspec as a plain push of `HEAD`. It
    does not call the forge for the repository's allowed merge methods, and a push the
    user types at the prompt with `!` is not a tool call, so no hook reads it.
  - **Skill gate** — stops a commit, a pull request create (`gh` or `az`), a write
    into the session's memory directory, or a subagent dispatch until
    the conversation has loaded the skill that owns it: `writing-commit-messages`,
    `writing-pr-descriptions`, `maintaining-project-memory`,
    `delegating-to-subagents`. A skill the user does not invoke by name loads only
    when the model decides to - reliably only where the request names its work, and
    not always then - and in the sessions behind this repo most of those that
    committed or wrote memory did so with the owning skill unread, as did five of
    the thirteen that opened a pull request. It stops rather than warns because a
    warning reaches the session beside the call's result, one act too late for a
    commit whose message is already in the command. Each act is stopped once per
    conversation, and so is every act of the same kind sent in the message that
    carried it, since its brief or message was also written before the skill
    was read; a session that declines the skill loses one turn, and a
    subagent's acts are keyed apart from its parent's. A conversation's first stop
    also names the other acts the gate stops whose skills are not loaded, so a
    session that will make one of them loads its skill in the same step instead of
    being stopped again. Where another hook stops
    the same call the session is shown one reason only, so a stop counts once the
    stopped call's result carries the gate's words, and until it does the next act
    of its kind is stopped again, up to three stops in all. Claude Code shows every
    hook stop as a red "hook error", so the stop also prints a line telling the
    person watching that nothing failed. It finds the memory directory
    where Claude Code keeps it - under the `projects/` of the config directory,
    `~/.claude` or the one `CLAUDE_CONFIG_DIR` names, or of the directory
    `CLAUDE_CODE_REMOTE_MEMORY_DIR` names, or at the path
    `CLAUDE_COWORK_MEMORY_PATH_OVERRIDE` or the `autoMemoryDirectory` setting names -
    but reads that setting only from the user's, the project's and the local settings
    files, so a directory named in managed settings or on the command line is not
    seen. It reads a shell command by pattern, taking a memory write only where a
    redirect, copy, move, `tee` or in-place edit names the path in full, so a form it
    does not parse passes - an act inside `sh -c` or an interpreter's own code, or a
    write by a path relative to the working directory, among them.
    `DELIVERY_SKILLS_PILOT_ACTS=comment` adds one more act to it, a `gh` comment or review on
    an item someone else opened, or a new issue in a repository that is neither the working
    one nor one under the poster's own login, stopped until `verifying-before-sending` is
    loaded, `plan` adds a write to a plan, spec, findings or analysis document, or to any
    Markdown file under a `plan/`, `plans/`, `spec/` or `specs/` folder - a shell copy, move or dump (`cat`,
    `git show REV:PATH`) of one that already existed passes, unless a source shares its file
    name with a file the conversation, its subagents or the same command wrote, or is not a
    path the hook can read, such as a variable the command does not set, or the same command then edits the copy in
    place - stopped until
    `writing-plan-docs` is loaded, `feedback` adds a shell read of a pull request's review
    comments or threads that fetches their text - a count, or a thread query or `jq` filter
    whose output holds no `body` or `diff` field, passes - stopped until `addressing-review-feedback` is loaded, `prbody` adds a
    `gh pr edit` of its title or description, stopped until `writing-pr-descriptions` is loaded,
    and `landing` adds a `gh pr merge` or `az repos pr` completion, other than one that only arms
    or disarms auto-merge, a `git merge` that names a branch, is not left unfinished and names
    no trunk (`main`, `master`, `develop`, `dev`, `trunk`), no ref under `origin/`, `upstream/`
    or `remotes/`, no upstream and no `HEAD` (or a ref from it), `FETCH_HEAD` or `ORIG_HEAD`, or a `git branch -d` or `-D`, stopped until
    `landing-merged-work` is loaded; it is off unless the variable is set, and it switches on a pilot that is not yet judged.
  - **Unwritable report** — stops a subagent dispatch whose brief tells the agent to
    write a file the agent will not be able to write, and says to ask for the report
    in the reply, closed by an end line so a cut shows. Nothing checks a brief
    against the role it is sent to: the agent does the work and hands the report
    back in its reply, cut where it is long, which is what the file was asked for
    to prevent. Two causes are read from the call. The role holds no Write or Edit
    tool, by its definition as the harness loads it - a plugin's, the project's or
    the user's `agents/` file - or by what a built-in role holds; in the sessions
    behind this repo no such role wrote its file with a write tool. Or the file is
    a Markdown one whose name begins with `report`, `summary`, `findings` or
    `analysis`, which Claude Code from 2.1.310 refuses a subagent ("Subagents should
    return findings as text, not write report files"): every such write in those
    sessions was refused, and in a third of those dispatches the agent then wrote
    the file through the shell. It stops rather than warns for the gate's reason, a
    warning arriving after the agent has run; once per file in a conversation, a
    dispatch sent in the stopped one's message stopped with it and the same dispatch
    sent again passing; and it stands back from a call the skill gate is about to
    stop and reads the one the gate lets through, since the harness hands a session
    one reason where two hooks stop a call. Any other hook can still put its reason
    in front of the session in place of this one, so a stop counts once the stopped
    call's result carries this hook's words, repeated until it does, three times at
    most. It under-reports: a
    role defined on the command line or in managed settings, a definition it
    cannot read cleanly, a file the brief names with no writing verb before it, a
    path with a space whose start or end the brief does not show (unquoted, with
    the space in the file name or before a lower-case word; quoted, with no drive,
    folder mark or slash opening it and no backslash in its first word), a version
    it cannot read and a write the environment's permissions refuse all pass. Backs
    `delegating-to-subagents`.
  - **Report not written** — at a subagent's stop, sends the agent back once
    where its brief told it to write its report to a file, the file does not
    exist, and neither a call the agent made nor its reply names the file: the
    agent is told to write what the brief asked for there, in full, and reply as
    the brief asked, or, if that write is refused, to reply with the full report
    again. An agent holding a write tool and given the path still hands the
    whole report back in its reply now and then, and the cut the file exists to
    prevent arrives unannounced. It acts on the agent rather than the
    dispatching session because nothing reaches that session at the return in
    time: a background dispatch's tool result arrives at launch, and its return
    comes as a notice no hook reads. Only a report file counts - a prose file
    the sentence calls a report, notes, findings or the like, or one whose path
    the brief asks back in the reply - since code, data and logs a brief names
    are often scoped out or conditional in ways a pattern does not read. A call
    or a reply that names the file means the agent tried or wrote it elsewhere -
    the harness refuses some report files to a subagent, and a permission may
    refuse any - so it stays silent there, as it does for a name the harness
    refuses unless the harness is known to predate that, a conditional write, a
    path holding a placeholder, a role holding no write tool, an agent that
    handed its report back through the harness's hand-back tool, and a reply
    that is the harness's own error or a user's interruption; it never points
    at another way to write. Backs `delegating-to-subagents`.
  - **Start without model** — refuses a call that starts another Claude Code session
    without naming its model: the desktop app's session-start tool with its `model`
    field empty, or a terminal multiplexer's `cmux send`, `send-panel` or `--command`
    text that runs `claude` with neither `--model` nor `ANTHROPIC_MODEL`. A session
    started that way runs on its starter's model, and a coordinator runs on the
    dearest one, so a build meant for a smaller model runs on the largest and only
    the bill says so. The refusal asks for the model the requester named, or one
    tier below the session's own, stated in the line that announces the start, and
    names no model id, since the hook cannot know the session's tier. It passes the
    start tool's shapes its schema gives no model (a proposal's start, an offer
    card, a fork, a cloud session), help, headless and subcommand runs, a start
    whose words a shell variable holds, and a launcher of the user's own; a
    subagent's model comes from its agent definition and is left to
    `delegating-to-subagents`. It refuses rather than warns because a warning
    arrives after the session has started. Backs `coordinating-sessions`.
  - **Read tree unentered** — stops a review's dispatch of the plugin's reviewer,
    skeptic or mutation agent while the session stands outside the worktree the
    review reads: `review-pr` is loaded, the brief names a linked worktree of the
    session's repository, and the session stands in a tree at another commit. A
    language server answers for the checkout the session stands in, so a review read
    from the clone gets answers about the clone's branch, and an agent dispatched
    before the session enters has every command refused once it does, which makes
    the first dispatch the last moment the order can be put right. The stop names
    the tree and the call that enters it, and the calls sent in the stopped one's
    message are stopped with it. It says nothing where entering would load project
    configuration the session does not already run - a tracked `.claude/`,
    `CLAUDE.md`, `CLAUDE.local.md` or `.mcp.json`, at any depth, that differs from
    the session's working copy, or one the tree holds uncommitted or ignored - since entering
    a folder loads its instruction files and hooks, and the skill's own rule
    decides there; it compares those files, not what they import or run. It says
    nothing either for a mutation agent with no read tree beside its own, or where
    a session already in a linked worktree could not enter the tree. Where another
    hook stops the same call the session is shown one reason only, the others'
    stops spent unseen: so it leaves to the skill gate a dispatch the gate is
    about to stop and stops the next, and its own stop counts only once the stopped call's
    result carries this hook's words, repeated until it does, up to three stops in all.
    Backs `review-pr`.
  - **Findings folder** — stops a review's new findings file, once, when it is
    headed for a later folder of the chain review-pr names its findings folder by
    (`DELIVERY_SKILLS_REVIEW_DIR`, else `XDG_STATE_HOME`'s subfolder, else the
    same under `~/.local/state`) while an earlier one is set, and names the folder
    the chain resolves to. A session writes the path from the convention it knows
    rather than reading the chain in order, so a user who moved their reviews
    finds the file back in the folder they moved away from: in a hand round that
    set the first variable, five of twenty-eight reps that wrote a findings file
    passed over it, and all four live sessions on the small model that wrote into
    the chain passed over it too; the hook stopped each, and each retry went
    where the variable points. It reads a Write and a shell
    redirect, `tee`, `cp`, `mv` or `install`, resolving the command's own
    variables and the environment's; a file that already exists, a round renamed
    within its folder, the clone-root fallback and any path outside the chain
    pass, and the same write sent again passes, since a path the requester named
    wins. It under-reports: a variable a session's shell sets for itself, a path
    assigned only under a condition, a folder a `cd` it cannot follow moves to,
    and a write inside `sh -c` or an interpreter all pass. Backs `review-pr`.
  - **Wait pattern** — before a shell call or a Monitor, puts the first letter of each
    `pgrep -f` or `pkill -f` pattern the command writes out plain in brackets
    (`pgrep -f scripts/run-suite.sh` becomes `pgrep -f '[s]cripts/run-suite.sh'`), because
    the wait's own command line holds the pattern: a wait that asks whether a process is
    still running finds itself, and two such waits find each other and never end, while the
    bracketed form matches the same process and not the text of a command holding the
    brackets. A shell call is rewritten without a permission decision, so the user's own
    rules decide on the rewritten command (an allow rule naming the old spelling does not
    carry over), and a line says what was rewritten. A Monitor is refused with the
    bracketed command to run again, since the documentation says a rewrite has no effect on
    one. A pattern held in a variable, already holding a bracket, or written in quoted
    text, a heredoc, a comment or a nested `sh -c` is left alone. A background shell
    holding a loop that sleeps, with no `timeout` command, no counter it advances and compares and no
    clock in its condition, is told that no deadline was found, with a
    counter to put in its condition, since `timeout` is missing on stock macOS. Any other
    background shell with no time bound and no `until` or `while` loop is told to bound it and
    look at its output when it is due, in half the conversations (those whose session and agent
    ids hash even; the rest are a control for a later reading). Of the two lines a conversation
    hears one, once, and a subagent hears its own apart from its parent. Over 30 days of kept session transcripts (64,071 shell and monitor calls) it
    reads 590 calls with a plain pattern, 103 of them in an `until` or `while` loop in
    43 conversations, and 198 deadline-less background loops, 187 of them shells; a
    hand reading of 20 of each found no false hit. `DELIVERY_SKILLS_WAIT_PATTERN=0` in the
    environment of the session turns both checks off.
  - **Session brief** — at session start, and again after a clear or a compaction,
    injects the standing rules that hold across every task: writing for people, one
    best fix per finding, re-derive what you promote, memory stays minimal, zero
    comments by default, every message ends with what waits on the requester. Each
    is a pointer to the skill that owns it plus its core in a sentence or three,
    so a user's `CLAUDE.md` no longer needs a copy — they travel
    with the plugin. It also makes a fresh conversation's first tool call a load of
    `tracking-open-asks`, since how a message ends is work no request names. The
    text is [`hooks/session-brief.md`](hooks/session-brief.md).
  - **Cold return** — stops a prompt the person typed, once, when it would wake a
    session of 150k tokens or more whose prompt cache has expired, and says the
    price: the whole context written back at the cache-write rate, about twenty
    times a warm turn for the hour-long cache and twelve for the five-minute one,
    with every later turn carrying it again, where a fresh session started from the
    work's hand-over carries a fraction. Anything sent after the stop goes through,
    so going on costs one more send: the prompt stays in the input box. The last
    touch of the cache and its lifetime come from the transcript: the last
    main-thread answer, or request the API did not refuse, since the last
    compaction, and the lifetime the request asked for. A prompt nobody typed (one
    opening on a tag or a bracket after the app's reminders, as a background task's
    notice or another session's note does, or another session's message), a slash
    command (a path the person typed is not one), a headless or other SDK run and a
    subagent pass. The stop is remembered per session and pause
    in the temp folder; where that cannot be written it does not stop, since the
    prompt sent again would be stopped too. A cache the server drops before its
    lifetime is out cannot be seen ahead. `DELIVERY_SKILLS_COLD_RETURN_TOKENS` sets
    the size, and `0` turns it off.
  - **Context meter** — on each prompt past 70% of the context window, injects one
    line naming how far into the window the session has run, so it reaches a seam and
    hands over rather than starting another task. A session has no view of its own
    meter, which is why the rule that asked it to name a seam had to become a
    measurement. The size comes from the transcript's own usage numbers - the input of
    the turn's last main-model call, since a turn that consults an advisor records the main
    model's call before the consult and the one after, and their sum reads about double.
    The transcript names the model but not the window, so the window is found the way
    Claude Code finds the size it compacts at: `DELIVERY_SKILLS_CONTEXT_WINDOW` when
    set; else `CLAUDE_CODE_AUTO_COMPACT_WINDOW` when it is a positive token count,
    plain or with `k` or `M` (`500k`, `1M`) and read as at least 100k, as the CLI
    reads it - a runner that loads no user settings still passes it to its sessions;
    else a number in the user settings (`settings.json` in `CLAUDE_CONFIG_DIR`, or in
    `~/.claude`) under `modelSettings` for the model of the call it counted, then the
    top-level `autoCompactWindow`, where a model's own `auto` takes that model's
    default; else the default, 400k for the Fable models, Sonnet 5 and later, Haiku
    5.5 and Opus 4.7 and later, and 200k for Opus 4.6 and Sonnet 4.6.
    `CLAUDE_CODE_DISABLE_1M_CONTEXT` holds every source but the first to 200k. The
    `--autocompact` flag and project, local or managed settings are not read. A model
    id it does not read as one of those - an older model's, a gateway's alias, a
    `[1m]` variant - gets no window line at all: a window guessed too small shows
    itself once the session passes it, one guessed too large never does, so where
    the window is unknown the meter says nothing of it; `DELIVERY_SKILLS_CONTEXT_WINDOW`
    gives such a session its size. `DELIVERY_SKILLS_CONTEXT_WINDOW=0` turns off the
    window lines and the cost line below, for sessions with no person to receive a
    hand-over; a compact window of `0` does not. It warns from 70% of the window,
    which is a session with most of its own window still to run; once the session
    passes that window - the one fact that disproves it - it reports that the window
    is bigger than it assumes or a compaction is due and has not come, rather than
    repeating an instruction built on a number just shown to be wrong. It reads
    only usage written since the last compaction, which keeps every earlier line,
    and says nothing until the first turn after one. Below that 70%, or with the
    window unknown, past 300k
    tokens, it speaks once per compaction phase on the prompt after a turn that
    pushed, handed a push over as a `! git push` line or opened a pull request:
    every turn re-reads the whole context, so that durable point is where to write
    the next phase's brief and compact. At the prompt after the first turn
    that made a call it also reports what loaded before the first message, when the
    part this setup adds on top of Claude Code's own exceeds 20k tokens (a tenth of
    a 200k window, kept as a fixed size because every turn re-reads it whatever
    the window), naming the three largest parts: an instruction file by its path
    (the memory index by its name), the skill list (counted whole, the few skills Claude Code bundles among it,
    which its record does not tell apart), an MCP server (its tool schemas, its
    instructions and the names of its deferred tools as one part), the agent list
    (the agent types beyond Claude Code's own), the output style, a SessionStart
    hook's text. It waits for that turn because none of that is in the transcript
    before the first call writes it - a local command, or a prompt interrupted
    before its call, is no turn - and the figures come from that call: its exact
    token count, each part's share of the text it sent. A load that stays over budget is not reported
    in every session: the line comes back once the load grows by a tenth, or
    after a week, from a record in the plugin's data folder (or
    `~/.local/state/delivery-skills/`). It says nothing where the first call's
    usage or request shape was not kept. `DELIVERY_SKILLS_STARTUP_BUDGET` sets the
    budget in tokens, and `0` turns the line off.
  - **Poll watch** — after a forge query (`gh`, `az` or `glab`) answers with a pending
    state - `in_progress`, `queued`, `pending` - for the third time running, injects
    one line beside the result, once per compaction phase: every turn re-reads the
    whole context, so each check costs a whole-context turn, where one blocking wait
    costs one - for a `gh pr` query of a request on github.com the bundled `watch-pr.py`,
    which also ends on a comment, a review or a waiting thread, and otherwise the tool's own
    (`gh run watch`, `gh pr checks --watch`) or a loop with a timeout in one call, or either run
    in the background, whose completion notice wakes the session once. A skill sentence would not reach that moment:
    `budgeting-agentic-work`, where it would sit, is not loaded while a session polls.
    A poll is re-typed between checks, so the query is its leading words up to the
    first flag or redirection, which carry the run or request number; a form that puts
    a flag first, such as `gh run view --repo o/r 123`, reads every run as one query,
    as every `az` query does, its ids being flags. The tool's own wait (`--watch`,
    `gh run watch`, `--live`) is the blocking call, never a check, though its output
    repeats the pending rows it printed while waiting, and it ends a run of checks.
    Only a forge CLI's answer is read, since code and documents other commands print
    say "pending" with nothing waiting. A call that exits non-zero never reaches the
    hook, so a bare `gh pr checks`, which exits 8 while checks are pending, is seen
    only through a filter such as `| head`. A background command's own output file is
    left to the harness, which since 2.1.300 tells a session not to poll it. It reads
    only the call's own line of the conversation, found from the records under the
    call's prompt id, since a transcript also holds what a rewind or a second resume
    of the session wrote; the calls and results a batch of parallel calls leaves off
    that line are read with it. Replayed
    over 675 kept session transcripts, it spoke five times: four at a run checked
    three times while it was still running, and once early, after three pushes whose
    new runs were each checked once.
  - **Thread unread** — after a shell call that reads a tracker item's description
    without the comments under it (`gh issue view` and its `--json` body forms, a
    `gh api` read of one issue, `glab issue view`, `az boards work-item show`, a
    work item read through `az devops invoke`, `az rest` or `curl`), injects one
    line per item naming the command that reads the thread. A rule the item's author
    adds days after filing it lives only there, and work planned from the first read
    is built faithfully and closes the item without it. It is advice: the read has
    already run. It says nothing where the same command asks for the thread, where
    the conversation read it earlier, where the read's own output counts no comments,
    or where it has named the item already. A thread read counts only where it
    brought the comments back: not one sent to the background, too large to be
    shown, searched with `grep`, or cut by a `head` or `tail` whose limit the output
    reached. List and search reads, pull and merge requests, GraphQL and tracker
    tools other than these clients are not covered, nor is an item a loop's variable
    names. Replayed over 1,078 kept session transcripts and 777 subagent ones, it
    saw 358 description reads and spoke after 179 of them, once per item. A thread
    read followed unprompted after 42 of those. For 114 of the other 137 the tracker
    could still say what the item carried at the time: 58 had at least one comment,
    which went unread, and 56 had none, mostly after reads of chosen JSON fields,
    whose output holds no count to be silent on.
  - **Long wait** — after a shell call in a subagent that ran longer than its prompt
    cache lasts (five minutes, an hour where its writes were made for one), at a
    context of 100k tokens or more, injects one line per agent: the next call re-reads
    the whole context at full price where a call inside the window reads it at a tenth,
    so a further wait is cut into slices under the lifetime (a poll loop capped at
    240 seconds, run again; a job that needs longer goes to the background), each
    slice costing a tenth. It speaks after the first long wait and never at the
    command, because a command does not say how long it will run: of the shell calls
    in kept subagent runs at that size, 11% of the loops that poll and 3% of the suite
    runs reached five minutes, so a stop on their text would be wrong nineteen times
    in twenty, while an agent that has waited long once waits long again (137 of
    the 218 cold shell waits followed an earlier call of four minutes or more in the
    same run). It is registered for a call that fails as well, since a wait that hit
    the tool's own ten-minute limit comes back as a failure. A main session is left to the cold-return
    stop. The call's age is the time since its record was written, so a pause before it
    ran counts, and a lifetime is read from the latest writes that carried tokens: with
    none in reach it says nothing. A marker in the temp folder keeps two calls that
    return together from both speaking before the first line reaches the transcript.
    An agent whose id's SHA-256 starts with an odd byte is never told, so the kept
    transcripts hold a control; the rule lives in the hook, one constant ends it. The hook is off until
    `DELIVERY_SKILLS_LONG_WAIT=1` is set in the environment of the session that runs
    it: unset or any other value, it says nothing and leaves no marker, so
    installing the plugin changes no session until its owner opts in.
    Replayed over the 525 kept subagent runs that made a shell call, it speaks in
    78, each after a shell call of five to twenty-one minutes; 54 of those runs wait
    five minutes or more again, 123 waits in all. Replayed over the 216 subagent runs
    kept since the CLI began moving a long foreground call to the background at about
    three minutes, it speaks in none: the longest foreground call ran 185 seconds, and
    a long wait there ends as a background-task notice, which the hook skips by design.
    Whether an agent slices its next wait once told a replay cannot show; on one live
    run of a small model given two 320-second waits it cut the second into 240 seconds
    and 80.
  - **Landing sweep** — at the end of a turn that changed a rule file (a `SKILL.md`,
    `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `GEMINI.md`, `CONTRIBUTING.md` or
    `README.md`, a contract directly under `agents/`, a `.md` under
    `skills/<name>/references/` or under a `references/` beside a `SKILL.md`), hands the
    session the lines elsewhere in the repository that still carry what the change
    replaced: the headlines of a list the change added to and the heading above it, and
    five-word runs of the text it replaced or of the paragraphs beside an addition. A
    rule landed in the file that owns it leaves every other copy - a checklist further
    down, a README's paraphrase, the short form in `CLAUDE.md` - reading as complete
    while wrong, and a session asked to find them searches for the subject's name, which
    a short form need not carry; what every copy does carry is the words the change
    replaced, and nothing else in the work asks for a search on those. On two eval cases
    where one item joins a list that three other places repeat, every session without it
    left the copies in the other files stale and every session with it brought them into
    line; handed a dated review quoting the old wording and a sibling document saying
    the same things to another reader beside the real copies, every session left both,
    as every session without it did. It snapshots the rule files at each prompt, sees a
    change to a rule file outside the working tree it works in only where the turn used
    `Edit` or `Write`, speaks at most once per prompt, and tells the session to leave a
    record, a quote or a test fixture of the old wording, and every line where the
    change is a trial it will revert. It finds a copy only by those phrases, and some
    changes yield none, a new or deleted file among them; an item inserted into a list
    of fewer than two items, or a list started, is read as a prose addition, by the
    paragraphs beside it - where the same change rewrites a line beside it, by the words
    it replaced instead. Some lines that carry a phrase are left out as well, among
    them: the lines the turn itself wrote in a rule file or with `Edit` or `Write`, with
    the rest of their paragraph or list item in another file and, in the rule file a
    phrase came from, their whole list and, for a phrase read from the paragraphs beside
    a prose addition, those paragraphs; a line in a file the turn did not write that
    way, where that file holds only one of a changed rule file's phrases and the rule
    file yields several; a match starting on a Markdown heading, a line opening with `#`
    and a space outside a code block; and every file git ignores, which is an untracked
    file the ignore rules of its own working tree match - a change to one is not swept
    at all - but for a `CLAUDE.local.md`, whose usual state is ignored: a change to one
    is swept and that file itself searched, though inside an ignored directory only
    where the turn used `Edit` or `Write`, while one the turn did not change is not
    searched. So its silence does not prove every copy current. Outside a git repository
    it searches the text documents under the working directory, or, for a changed file
    outside that directory, that file alone.
  - **Open-asks drift** — at the end of a turn whose final message closes with the
    list of open items, compares that list with the last one the session showed and
    hands the model two things: a number that held one item and now holds another,
    and a number that left with no line naming it. The requester answers the list by
    number, so a reused number sends "2: yes" to a question nobody asked them, and an
    item gone unsaid reads as settled. The model sends the corrected list before the
    turn ends, once per prompt. The list is the last table whose every row opens with
    a number and whose items are questions or whose closing cells open with Taken or
    Waits; the one before it is looked for on the stop's own line of the
    conversation, across compactions, up to twelve of the requester's messages back:
    a transcript also holds what a rewind or a second resume of the same
    conversation left, and a list there was never shown ahead of this one. A number
    counts as said when any line outside a table names it, the requester's own reply
    included, and two items sharing a word are read as one item reworded, so the
    hook under-reports on both counts. Backs
    `tracking-open-asks`, whose rule that a number that leaves stays retired, with
    the leave said beside the list, a session keeps in a short exchange and loses
    over a long one, where each list is composed anew: replayed at every stop of the
    149 kept sessions that close messages with the list, it speaks at 227 of 1,483
    such stops, in 42 sessions. Of 40 reused numbers read by hand, 38 held another
    question and 2 the same one reworded past a shared word; of 20 unsaid leaves,
    19 were items gone with no line saying how, 8 of them never answered, and 1 was
    a pair of rows that were themselves the notice of a leave.
  - **Unverified major** — at the end of a turn that wrote a review's findings
    file holding a major finding, hands the review back once when no second
    reader ran: review-pr's Pass 2 skips its verifier only on an inline diff
    with no major finding, and runs take the skip on the diff's size alone, so
    the finding most worth a second read reaches the author on one reader's
    word. The major is read from the file's frontmatter, or its Pass 1 section
    where the session graded one down on its own; the second reader is a
    `refute-verifier` dispatch, or another role briefed to refute the findings,
    bound to the review by the commit or path its brief names or by where it
    sits between findings files. Replayed over the kept review runs it speaks on
    eight of 131, each a major with no reader, and on none of the real sessions'
    review turns; it reproduces a measured skip of four runs in five on the
    suite's model and one in five on a weaker one. It stays silent while a
    review agent still runs, where review-pr was never loaded, on a later round
    whose only major an earlier round verified, and on a rewrite of a file an
    earlier session wrote, as posting does. Backs `review-pr`.
  - **Review sized** — at the end of a turn that wrote a review's findings file,
    hands the review back once when its Pass 1 readers were not dispatched for a
    change past the skill's threshold by the diff's own count. review-pr reads a
    diff inline only under roughly 300 changed lines and does not say what a line
    is, so a run that counted source lines alone took the inline path for a change
    of about 370 lines with a third of them source. The hook counts what the
    file's frontmatter names (the range of a later round, where both its ends
    share one merge base with the base branch, else the merge base to the
    reviewed commit, else the base branch) as added plus deleted lines of every
    file in the session's own clone, speaks above 360, 120% of the threshold so
    the skill's "roughly" is not tripped by 305, and names the three largest
    files. It lets the session answer in one line instead where the requester
    asked for an inline read, or where most of the count is generated, lock or
    vendored files: it names those files and the count left in the findings
    file, and keeps the inline read only where that count is under the
    threshold. The mutation axis beside an inline read is not a reader.
    Replayed over the 113 kept reviews whose clones still hold their commits it
    speaks on 15 inline reads past 360: 3 real, 1 where the requester had said
    not to dispatch, and 11 where generated plan output made the count; over the
    11 review turns the 30-day transcript store holds it speaks twice, both on
    generated output. Backs `review-pr`.
  - **Delegate unwatched** — at the end of a turn in a session that started
    another, names once each child it is stopping with no wait armed on: a
    session started in a terminal pane reports to nobody, so its finish, or its
    question for the requester, is found only when the requester asks why
    nothing is tracking it. A start is a `claude` typed into a terminal
    multiplexer, read by the start-without-model hook's own detector, a command
    there whose first word `DELIVERY_SKILLS_SESSION_LAUNCHERS` names (a
    space-separated list of launchers of your own that start a session, which
    no hook can resolve, each by its bare name, since a path typed before it is
    dropped and a path in the list matches nothing), or the
    desktop app's start tool with a proposal id or the user's ask; a start whose
    result says its turn end comes back as a note is watched already. A child
    leaves when a later call closes its workspace, sends it `/exit`, or
    archives, stops or deletes its session. Any background command, Monitor,
    wake-up or schedule still running counts as a wait, since the hook cannot
    tell a loop that reads the child from a build. The line asks for one
    background command that ends on each event the session would act on and on
    a quiet bound, or for the child to be closed, and lets a session handing
    its work to a successor say so in one line. Replayed over 575 kept
    coordinator transcripts it speaks 14 times, each on a session that had
    started another and left it unread: 6 with a child still running or its
    report unread, 8 at a hand-off to a successor. `coordinating-sessions` holds
    the step the line asks for, under "A child's silence is not news".
  - **Uncommitted changes** — at the end of a turn, names the tracked files left
    uncommitted, so a backlog entry lands in a commit of its own as soon as it is
    written and no stray change is left for a later session to explain or step
    around. It speaks once per set of paths, because the end of every turn is the
    same moment as the end of the session.
  - **Hand-over width** — at the end of a turn, reads the final message and warns on
    a command line wider than 120 columns, in a fenced block that is unlabelled or
    names a shell, or in an inline span opening with `! `, because a command copied
    from a display that wrapped it arrives as fragments the shell runs one by one;
    the width is a guess at a plain terminal, since no hook can read the display.
    The rule lives in the hook alone: `tracking-open-asks` puts a command the
    requester must run on their list but says nothing of how wide it may be, since
    a sentence there would load into every session to guard one moment.
  - **Table command** — at the end of a turn, reads each table in the final message
    and warns on a command inside a cell - an inline code span opening with `! ` or a
    common command word and an argument - because a cell wraps a command at its
    column's edge, where it is copied in fragments, and its unbroken length squeezes
    the other cells until the terminal stops drawing the table as a grid. Backs
    `tracking-open-asks`, which puts such a command whole in a fenced block above the
    table.

![The three component types: twenty-one skills carry the judgment and fire only when invoked; three agent types carry the reviewer, skeptic and mutation contracts so a dispatch prompt shrinks to the task, its scope and the file its report goes to; twenty-eight hooks are run by the harness — ten warn at the moments a skill is most often skipped (an edit adding a comment, a commit about to run, a commit message a linter will misread, a commit or push about to run with its configured hooks missing, a push or pull request about to publish fix-up commits, a branch landing on its target, a turn leaving tracked changes uncommitted, a turn handing over a command too wide to copy whole, a turn putting a command inside a table cell, a pull request or issue body, a review or a comment about to be sent), one stops a commit, a pull request, a memory write or a subagent dispatch once until the skill that owns it is loaded, one stops a dispatch whose brief asks its agent for a file the agent cannot write, one stops a review's dispatch until the session stands in the tree it reads, one sends an agent back once to write the report file its brief asked for and it never tried to write, one refuses a start of another session that names no model, one stops a typed prompt once when it would wake a large session whose prompt cache has expired, one stops a review's findings file headed for a folder its variable moved the reviews away from, one rewrites a wait's process pattern that would match the wait's own command line, and ten inject what a session cannot see for itself (the standing rules at session start, how far into its context window it has run, the lines a turn's change to a rule file left stale elsewhere, the numbers a turn's list of open items reused or dropped unsaid, a review closing with a major finding and no second reader, a review of a change past the size threshold read with no reader, a session that started another and stopped with no wait armed on it, what each check costs when a run is polled one call at a time, that a read of a tracker item left its comments unread, and, once its owner opts in, that a subagent's wait outlasted its prompt cache)](assets/diagrams/components.svg)

## What a run looks like

An illustrative `review-pr` run — what the skill's contract produces, abridged:

```
> review PR 214

Axes chosen from the diff: mutation + correctness + doc-vs-code — tested
logic changed and the PR carries a spec. Say the word to add or drop one.

  [parallel subagents review a pinned worktree at commit a1b2c3d;
   the mutation agent edits files in its own worktree]

Pass 2 (fresh-eyes verifier, prompted to refute each finding):
5 confirmed, 2 refuted, 1 adjusted, 1 added by the sweep.

Findings written to
/home/you/.local/state/delivery-skills/review-pr/github.com/acme/shop/pr-214/r1-a1b2c3d.md
— 3 medium, 4 minor. Nothing was posted; say "post" to publish the final
findings to the PR as inline threads.
Reviews now live in ~/.local/state/delivery-skills/review-pr/, outside your
clones; set DELIVERY_SKILLS_REVIEW_DIR to move them.
```

The findings file stays out of the clone, where it would sit in the author's
change list, and every later round of the same request lands beside it: it
reviews only what changed since the round before - a merge of the base branch
adds nothing to it - and gives each earlier finding a status.

The mutation axis measures rather than reads — its evidence looks like:

| Mutation | Result |
|---|---|
| `>=` → `>` at the window boundary | KILLED by `test_window_edges` |
| drop `retries` from the emitted row | SURVIVED → finding: the missing assertion, spelled out |

That's the default path. [`review-pr`](skills/review-pr/SKILL.md) also carries, on request:

- **deep mode** — a blind re-review plus isolated skeptics per finding; also
  fires when the repo's memory pins it
- **scoped review** — name an area, file, or concern; honored on top of the
  axis triage
- **full review** — a later round reviews the whole change again instead of
  only what changed since the round before
- **ungrouped** — disables the grouping default; every finding gets its own
  thread
- **compact** — fewer threads: one defect class becomes one thread, across
  files. The packing is worked out in every review, while the findings are in
  context; asking for it posts from that plan rather than starting a new pass
- **staged posting** — GitHub PENDING reviews, for holding publication until
  you submit
- **apply mode** — fixes land only after every new test is proven failing
  against the pre-fix code
- **thread disposition** — reply-and-resolve with verification that each fix
  actually landed

The [skill files](skills/) are the full documentation — every mode is specified where the
agent reads it.

## The ideas underneath

- **Green is not the bar; "would it have gone red" is the bar.** A test suite that
  honestly passes can still be too weak to catch the defect just introduced. The
  gates run ten to twelve targeted mutations over the new lines and treat every
  non-equivalent survivor as a missing assertion.
- **A coherent argument is not evidence.** Every claim about behavior you did not
  write — what an API returns, what a column means, what a tool prints — gets
  settled by a read-only check against real data, an existing consumer, or
  documentation, in that order, at the moment it is cheapest: plan time.
- **Output is a claim until verified.** A subagent's report, a reviewer's finding, a
  green gate, a draft that reads fine — each is treated as a claim about the world,
  checked against source before anything is built on it.
- **One owner per rule.** When a rule applies in several skills, one skill owns its
  statement and the others defer to it — so a refinement lands once instead of
  drifting across copies.
- **Delegate and patch, never restate.** These skills wrap a repo's own skills
  (or the [superpowers](https://github.com/obra/superpowers) set) rather than
  replacing them. What they add is the checks that chains tend to lack, inserted
  at the moments they are cheapest.
- **Records outlive sessions.** Verification sections, plan docs, and PR
  descriptions are written for the reader who arrives after the branch is merged
  and the context is gone — so they state only what ran, and reference only what
  survives history rewrites.

## Install

As a plugin, from inside Claude Code:

    /plugin marketplace add ViktorSoroka07/claude-delivery-skills
    /plugin install delivery-skills@claude-delivery-skills

Skills then invoke under the plugin namespace (`/delivery-skills:review-pr`), and the
agents dispatch under it too (`delivery-skills:refute-verifier`) — a dispatch by bare
name is refused as an unknown agent type. Alternatively, clone the repo as a subdirectory of
your skills directory —

    git clone https://github.com/ViktorSoroka07/claude-delivery-skills ~/.claude/skills/claude-delivery-skills

— and Claude Code auto-loads it as a skills-directory plugin, updatable with
`git pull` + `/reload-plugins`. Individual [`skills/<name>`](skills/) folders can also be copied
into `~/.claude/skills/` or a project's `.claude/skills/` for bare-name use without
the plugin machinery (the agents and the hooks then don't come along).

Works best alongside:

- the [superpowers](https://github.com/obra/superpowers) plugin — [`plan-feature`](skills/plan-feature/SKILL.md)
  and [`implement-plan`](skills/implement-plan/SKILL.md) delegate design, plan-writing, execution, and completion
  to its skills (`brainstorming`, `writing-plans`, `executing-plans`,
  `subagent-driven-development`, `verification-before-completion`,
  `finishing-a-development-branch`) or to a repo's own forks of them;
- an authenticated platform CLI for [`review-pr`](skills/review-pr/SKILL.md) — `gh` (GitHub), `az` or a PAT
  (Azure DevOps), or `glab` (GitLab) — the three platforms it carries earned
  mechanics for;
- the [humanizer](https://github.com/blader/humanizer) skill — the send-moment
  pair checks whether outbound text is true and fits its reader;
  [`writing-for-audiences`](skills/writing-for-audiences/SKILL.md) hands off to humanizer as the final register pass on
  prose published under a person's name.

Works on macOS, Linux, and Windows. The hooks are Python 3 scripts, started as
`python3`, or as `python` or `py` where that name runs no Python 3 — a fresh
Windows machine ships `python3` as a placeholder for the Store, and the installer
from python.org provides the other two. One of the three has to run on the PATH
the hooks get — on Windows, under the Git Bash that Git for Windows bundles, which
carries no Python of its own. A machine with no Python 3 under any of them gets an
error from every hook instead of its work, while the skills and agents still load.
The guard scripts are POSIX sh, which Git Bash already provides, though most of
them start Python as well. CI exercises all three.

## Opinionated defaults

Plans live in `docs/plans/`; review findings go to a findings file in one folder
outside every clone (`DELIVERY_SKILLS_REVIEW_DIR` moves it), never into chat;
repo-specific facts (gate commands, test commands, bot reviewers) live in a
project memory entry named `review-repo-nuances` that the skills read and
maintain. Adjust to taste — the skills state their mechanisms, so
the seams are visible.

## Beyond Claude Code

The protocols here are assistant-agnostic: the mutation-sweep protocol, the
evidence hierarchy (real data > an existing consumer > documentation > a
coherent argument), the plan-doc lifecycle, the PR-description contract, and
the finding format all lift cleanly into Cursor rules, Copilot instructions,
or an `AGENTS.md` — [`writing-plan-docs`](skills/writing-plan-docs/SKILL.md) and [`writing-pr-descriptions`](skills/writing-pr-descriptions/SKILL.md) port
almost verbatim.

The orchestration does not: subagent dispatch (parallel single-axis reviewers,
the clean-context verifier), skill-to-skill chaining, and project memory are
Claude Code machinery, and the full skills assume them. Ported without those
primitives, [`review-pr`](skills/review-pr/SKILL.md) collapses into "one context reviews carefully" — the
failure mode it exists to escape. So this repo stays Claude Code-native, and
the portable parts are yours to lift.

## Provenance

These skills are distilled from real delivery work on production repositories.
Identifying details are removed; the mechanisms — each one paid for by an actual
incident — are what remain. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains how that line is
kept, [`BACKLOG.md`](BACKLOG.md) holds what has been learned and not yet distilled,
and [`backlog/`](backlog/) what waits on a second sighting or was declined with its reason.

A personal project — not affiliated with or endorsed by Anthropic.
