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
`python3`, or, where `python3` does not run, as whichever of `python` and `py` runs
a Python 3 — a fresh
Windows machine ships `python3` as a placeholder for the Store, and the installer
from python.org provides the other two. One of the three has to run on the PATH
the hooks get — on Windows, under the Git Bash that Git for Windows bundles, which
carries no Python of its own. A machine with no Python 3 under any of them gets an
error from every hook instead of its work, while the skills and agents still load.
The guard scripts are POSIX sh, which Git Bash already provides, though most of
them start Python as well. CI runs on all three systems.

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
| a finished change is about to be merged or called done, even though its tests pass: breaks the new code on purpose to see whether the tests notice, finds tests that never ran, and checks what the change assumes about other systems against real data. Also use while writing a plan or spec, to check its claims about outside systems (APIs, data, libraries) the same way. | [`checking-before-merge`](skills/checking-before-merge/SKILL.md) |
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

**[`checking-before-merge`](skills/checking-before-merge/SKILL.md) — green is not the bar; "would it have gone red" is.**
Thirteen mutations once survived a suite that honestly passed: the tests could not fail.
The skill runs ten to twelve targeted mutations over the new lines (every non-equivalent
survivor is a missing assertion), re-checks the design's claims about outside systems
against evidence, and keeps written verification records to exactly what ran. Before
2.0.0 this skill was called `implementation-gates`.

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
named constant.

**[`writing-pr-descriptions`](skills/writing-pr-descriptions/SKILL.md) — describe the diff, not the branch.**
Descriptions accumulate review-round narration and references that die on squash-merge.
The contract: one bullet per behaviour, a before-and-after table with a row per state
it touches (a screenshot, the output or a sketch in each cell, a screenshot never
committed), the deliberate scope boundary with a Rollback line only where a revert
cannot undo the change, no hard line breaks in a body the forge renders, references
that survive history rewrites — and at most one living status comment, edited in
place, never a stack. On GitHub the body is written by a bundled script that
fetches the live body at the moment of the write, refuses to erase what a bot or
reviewer added since, refuses a file that has not changed, and reads the stored
body back for a phrase only the new text carries.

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
carries the answer the session recommends and why, and what keeps the session
from taking it. An answer nothing holds back is taken instead of asked, and told
in one numbered line beside the list, so the requester can still change it by
its number. Where a stronger reviewer model is configured each judgement item
goes to it first; and a small follow-up the work itself leaves due is done and
reported, never asked. A chat whose work is finished or handed over says once
that it can be archived, after looking at what archiving would lose, or names
the run or the reply that still holds it.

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
  `review-pr`, `checking-before-merge`, and `verifying-before-sending` otherwise restate in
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

  Each hook's entry, with the moment it fires and the switch that turns it off,
  is in [`hooks/README.md`](hooks/README.md).

![The three component types: twenty-one skills carry the judgment and fire only when invoked; three agent types carry the reviewer, skeptic and mutation contracts so a dispatch prompt shrinks to the task, its scope and the file its report goes to; twenty-eight hooks are run by the harness — ten warn at the moments a skill is most often skipped (an edit adding a comment, a commit about to run, a commit message a linter will misread, a commit or push about to run with its configured hooks missing, a push or pull request about to publish fix-up commits, a branch landing on its target, a turn leaving tracked changes uncommitted, a turn handing over a command too wide to copy whole, a turn putting a command inside a table cell, a pull request or issue body, a review or a comment about to be sent), one stops a commit, a pull request, a memory write or a subagent dispatch once until the skill that owns it is loaded, one stops a dispatch whose brief asks its agent for a file the agent cannot write, one stops a review's dispatch until the session stands in the tree it reads, one sends an agent back once to write the report file its brief asked for and it never tried to write, one refuses a start of another session that names no model, one stops a typed prompt once when it would wake a large session whose prompt cache has expired, one stops a review's findings file headed for a folder its variable moved the reviews away from, one rewrites a wait's process pattern that would match the wait's own command line, and ten inject what a session cannot see for itself (the standing rules at session start, how far into its context window it has run, the lines a turn's change to a rule file left stale elsewhere, the numbers a turn's list of open items reused or dropped unsaid, a review closing with a major finding and no second reader, a review of a change past the size threshold read with no reader, a session that started another and stopped with no wait armed on it, what each check costs when a run is polled one call at a time, that a read of a tracker item left its comments unread, and, once its owner opts in, that a subagent's wait outlasted its prompt cache)](assets/diagrams/components.svg)

The hook a session meets most is the [skill gate](hooks/README.md#skill-gate-skill-gatepy).
In the terminal Claude Code shows each of its stops as a red "hook error", though nothing failed: the
gate stops the act once, the session loads the skill and makes the act again, and the
gate lets that act and every later one of its kind through for the rest of the
conversation. A subagent is a conversation of its own here: its first act of a kind
is stopped once too, whatever its parent has loaded.

![What a skill-gate stop looks like, in three steps: the gate stops a commit once because the skill that owns commit messages is not loaded in the conversation, and the stop names the skill; the session loads the skill and rewrites the message where the skill changes it; the same commit then goes through, and the gate stands aside for every later commit in the conversation. In the terminal Claude Code draws the stop as a red hook error line, though nothing failed.](assets/diagrams/gate-stop.svg)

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

- **deep mode** — a blind re-review plus isolated skeptics per finding, when you
  ask for a deep review yourself or the repo's memory pins it; a brief another
  session wrote starts it only where it carries your request
- **scoped review** — name an area, file, or concern; honored on top of the
  axis triage
- **full review** — a later round reviews the whole change again instead of
  only what changed since the round before
- **ungrouped** — disables the grouping default; every finding gets its own
  thread
- **compact** — fewer threads: one defect class becomes one thread, across
  files. The packing is worked out in every review, while the findings are in
  context; asking for it posts from that plan rather than starting a new pass
- **staged posting** — GitHub PENDING reviews, or GitLab draft notes (publishing those
  through the API is untried), for holding publication until you submit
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
