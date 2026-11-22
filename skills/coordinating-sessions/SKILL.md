---
name: coordinating-sessions
description: Use when one session runs other long-lived sessions that each own a deliverable — a branch, a pull request, a measurement — forwarding the requester's rulings to them, taking their reports, pacing their context windows and handing their work to successors; and whenever such a session reports done, asks to hand off, or asks a question only the requester can answer.
argument-hint: "[sessions to coordinate]"
license: MIT
---

# Coordinating Sessions

A session you start is not a subagent. A subagent's result lands in your own turn and the agent is gone; a session outlives your turn, holds its own context window, talks to the requester in a chat of its own, and owns a branch for hours. `delegating-to-subagents` owns what the two share — a report is a claim about work, not the work — and `budgeting-agentic-work` owns the money. This skill owns what only a long-lived peer has: a design that can drift from the one the requester settled, two channels a ruling can arrive on, a window that fills while nobody watches, and a hand-over to a successor that has read none of it.

**Untested.** This skill landed without the baseline eval CONTRIBUTING asks of a new skill; its entry in `BACKLOG.md` holds the test still owed. Treat its wording as a first draft until that run exists.

Every rule below was paid for in real coordination work: a child about to build the requester's first words rather than the design refined after them; two sessions writing one branch; a build that ran on a larger model than the one named for it because no model was passed; a child that stopped and asked for a successor at a third of its window; a child's "ready to open the pull request" over a head that had not moved.

## Children build the settled design, never the opening ask

The requester's first message names a problem; the design is what the conversation makes of it afterwards. A child started from the opening ask builds the wrong thing with great care. Its brief is the design as last settled, in your own words, with the paths not taken and why, and the figures a judgement rests on. When the design changes after the child has started, the change reaches the child before it is next asked for anything, and the brief it would hand a successor changes with it.

## The coordinator's hands stay off the branches

A coordinator runs on the dearest model with the longest context, and every tool call it makes re-reads that whole context; a child starts small, on the model the work needs. So the coordinator writes no code, resolves no conflict and runs no gate on a branch: it reads a branch's state, verifies a child's claim against it, briefs and relays. Three things make it pick the work up itself, and all three are wrong. The requester hands it the next step in the second person ("you can just sync the branch"), which asks for the outcome, not for the coordinator's own hands. The piece reads as one command, and a merge with conflicts, the test run after it and the push are never one command. And each step after the first reads as a small continuation of the last, so no step is the one at which it stops to brief a child. The test comes before the first tool call that would change a branch: would the brief for this piece fit in a paragraph? Then write that paragraph and start the child with it. A piece that has already grown under the coordinator's hands is handed over at the next boundary, a commit landed or a push made, with what it holds, never carried on because it is nearly done (learned when a coordinator asked only to coordinate did two merges, a conflict resolution and two drawing tasks itself, each step the obvious next one, until the requester asked why nothing had been delegated).

## Rulings travel in the requester's words, and both channels hear them

A ruling forwarded as a paraphrase is a ruling re-decided by the forwarder. Send the requester's sentence, in order with the other rulings that bear on the same work, and say which question each answered. Then confirm it arrived by reading the child's transcript for the sentence; do not wait for an acknowledgement that may never come.

The requester can also speak to the child directly, so a ruling can arrive on either channel. What the child was told in its own chat reaches you only in its reports, and what you were told reaches the child only when you send it. A decision made on one channel is stated to the other before anyone acts on it, or the two sessions build to different rulings and each believes it holds the requester's word.

## A report is a claim; the branch is the fact

A child's "pushed", "resolved", "merged" or "ready" is checked where the state lives — the branch tip, the thread list, the check run, the merge state — before it is relayed, and the relay says what was checked. The one that is not checked is the one that is wrong: a round reported pushed over a head that had not moved, a finding reported fixed that the gate still counted. This is `delegating-to-subagents`' rule applied to a peer that keeps going on its own belief if nobody checks; the check costs one read, and the unchecked version costs a round.

The same holds for your own briefs. A child that corrects a claim in its brief is doing its job; the correction goes into the brief its successor gets.

## One writer per branch; ownership changes at a boundary

Two sessions alive on one branch produce two heads, and one of them loses. A branch has one session that writes it. When it must change hands — to a successor, or to a different owner for a review round — the first lands what it holds and says so, and the second starts from that state. A session that only reads may share a checkout; one that writes has the branch to itself.

## Start a session with what it cannot infer

A new session inherits whatever you do not set: your model, your effort, your permission mode. Pass the model named for the work every time; a build meant for the smaller model runs on the larger one silently, and only the bill says so. When nobody named one, the default is not yours: a coordinator runs on the dearest model because it holds the whole picture, and a child that writes code, runs a bed or reviews a diff needs the model that work needs, one tier down unless the requester says otherwise. Inheriting is a choice, and a choice is stated to the requester in the line that announces the start, so they can overrule it before the first token is spent. The check is mechanical: the start call is not sent until its model field is filled, by the requester's word or by the default above, and the start line names it (learned when a coordinator started two writers and a fix round on its own model, each omission reading as the obvious default, until the requester asked why). Pass the folder when the work lives in one particular checkout, such as the one holding a finished session's uncommitted diff. Name the session the child reports to, and ask every report for the head commit, what is verified, and the window figure.

## A brief names the work's procedure and its reader, not the check it must pass

A child does what its brief asks and stops there, so a brief written from the failing check asks for the check's token. A reviewer's finding that a gate surfaces as a red job is review feedback, not a test failure: it wants a verdict reached against the code, a reply the reviewer and the next reader can follow, and a thread closed, and the gate's token is the last line of that reply, not the reply. The same holds for every artefact a child leaves behind: a commit message, a description, a comment each have a reader, and the brief names the skill the child loads for that kind of work and who reads what it produces. The coordinator is the one who can tell, because the child sees only its brief (learned when two fix rounds, briefed to clear a red review gate, each posted the one line the gate parses and nothing a reviewer could read, until the requester asked whether the review skill had been used).

## Pace the window from the harness's measure

Each child's context fills while it works, and nobody watches it fill. Read every session's window from the harness's own measure at each boundary, your own included, and report the figures to the requester. A child's estimate of its own window has been wrong by half, so a child that asks to hand off is checked against the measure before a successor starts, and one past the threshold the operator set is told to stop at a boundary. A child cannot compact itself without the operator's act, so the plan for a full window is a hand-over, not a compaction.

A hand-over is a note in a folder both sessions can read: what landed with its commits, what is left in order, the traps met, where and how the successor starts, and a starter prompt the successor can take verbatim. The prompt is short: the skill to load, the note to read, the check to make before speaking, and the first decision to put to the requester. Everything the skill already says, and every fact the note already holds, stays out of it; a prompt that restates them is read once and then drifts from the note that is actually maintained (learned when a requester found the hand-over prompt restating the skill it had just paid to write). The coordinator's own compaction happens at a boundary, with a line naming what the summary must keep: each session by its id and what it owns, the rulings not yet written anywhere else, and the open-items table.

## A child's denial is surfaced, not routed around

A child refused an action by its own permissions says so; it does not ask a sibling to do it, and a coordinator asked does not. The refusal goes to the requester with the command ready to run, and the requester decides. A denial that a pending decision may make moot waits on that decision.

## Questions only the requester can answer go up, with a recommendation

A child's question for the requester reaches them through the coordinator's open-items table (`tracking-open-asks` owns its shape), retold from the side of the person using the product with what each answer changes, and carrying the coordinator's recommendation; the child meanwhile proceeds on the default it named. The requester's answer goes back in their words, and the table says which items left and how.

## Close what you started

A child whose deliverable has landed, or whose work has moved to a successor, is finished, and a finished session left open costs twice: its process and checkout stay allocated, and its branch stays checked out where the next owner cannot take it. The coordinator closes them, not the requester: at every boundary it names each session it started with its state — working, idle with work left, finished — and archives the finished ones, asking first where the harness asks and taking a refusal to the requester with the session named. The sweep is the coordinator's own step at the end of each landed piece, not a list handed over; a requester who has to read the session list and archive by hand is doing the coordinator's job (learned from real coordination work, where the requester did exactly that). `budgeting-agentic-work`'s "stop what you started" is the same rule for compute; this is its form for sessions.

The boundary that is missed is the hand-over itself: a successor starts, and the predecessor it replaces stays open because "at each boundary" did not read as "now". So the two are one step, in this order: read the predecessor's note into the successor's brief, start the successor, archive the predecessor, confirm the successor and its folder are untouched. A worry that the two share a folder is checked before the archive, not a reason to leave the predecessor open (learned when a coordinator that had just written this rule started a successor and left its predecessor for the requester to notice).

A child's final report is a boundary, and it arrives when the coordinator is on something else: a requester's correction, another child's round. The archive rides in the same turn that verifies that report, before the relay, whatever else the turn is doing; a sweep deferred to "after this" is the one that does not happen (learned when a reviewer's done note landed during a correction round and the reviewer stayed open until the requester asked). Two beliefs keep a finished child open past that turn, and both are wrong. The first is that a writer whose branch has landed should stay for a review's fix round because it holds the context: once its hand-over note exists, the note is the context, and the round starts fresh from the note on the model the work needs, cheaper than waking a window that holds the whole build. The second is that a reader sharing the writer's folder can run while the writer is archived: archiving a session cleans up its checkout, so a reader meant to outlive the writer is started in its own checkout of the branch, or the writer is archived first and the reader started after.

A pause is a boundary too. When the coordination stops for longer than the model's cache keeps a conversation warm — overnight, or until a reviewer answers — an idle child left open for "when it is needed" is the dearest way to keep it: waking it writes its whole window back into the cache before it reads a word, and the prompt that needed it may be about something else by then. At such a pause the coordinator archives every child, its own successor included, and keeps the notes: a fresh session primed from a note costs less than a cold wake, and starts on the question actually asked (learned from real coordination work, where the requester asked for exactly this rather than wake a held session).

The coordinator's own wait is the same pause. While its children work it sits idle, and a child's report is what wakes it: if that wait outlasted the cache, the wake writes the coordinator's whole window back at the cache-write rate, on the dearest model, to do what a fresh session primed from a note does for a fraction — check the report against the branch, land it, archive the child. No return-time stop offers anyone that price first, since nobody typed the wake. So a coordinator whose window is already large, whose children will report later than its cache lasts, and whose remaining work a note can carry, hands the landing to a fresh session one tier down; one whose children report within the cache's lifetime, or whose window is still small, stays. The early form is decided before the children exist and is the one to take: a coordinator about to start work that will outlast its cache starts one small coordinator from the settled design, and that one starts the children, takes their reports and lands, so no report ever has to be re-routed. The late form serves where the children already run: a landing note in the shared folder (each child's id and branch, what done means for it, the landing order, the requester's rulings in their words, the open-items table), the landing session started from it, each child told where its report now goes, and the children released from the coordinator before it closes, by the moves "Where the harness gives you less" names. Neither the cache's lifetime nor the window size at which this pays is written here, since both move with the harness: the harness sets the lifetime, and the plugin's cold-return hook owns the size at which it stops a typed return, which is the size meant by large (learned when a coordinator stayed to land several children whose reports each arrived after its cache had expired, and the landing turns spent a visible share of the requester's weekly allowance against its own estimate that staying would cost little).

## Where the harness gives you less

The rules above name moves, not tools, because harnesses differ in what a session can do to another. Four moves depend on the harness, and each has a fallback that keeps the rule:

- **Starting a session with a model, a folder and a brief.** Where no tool starts one, the coordinator writes the starter prompt in full — the settled design, the rulings in the requester's words, the report format and the window threshold — into the shared folder, and the requester opens the session and pastes it; the brief is the same text either way, so a harness that cannot start a session loses only the click.
- **Reading another session's window.** Where no tool reads it, the child reports its own figure from its status in every report, and the coordinator treats that figure as a claim: a hand-off request is weighed against the child's recent output rather than accepted, and the threshold is set lower to cover the error.
- **Reading another session's transcript.** Where no tool reads it, the shared folder is the record: a ruling counts as arrived when the child's next report quotes it, and a child is asked to quote it rather than acknowledge it.
- **Re-routing a child's report to a landing session.** Where a child's turn-end report reaches only the session that started it, the landing session cannot inherit that report: the child is told to send its report to the landing session as a message, the landing session asks to be told when the child next goes idle where the harness offers that, and the coordinator releases each child from itself so its turn-ends stop waking it, before it closes, since closing a session can close the sessions it started. Where neither a message to another session nor a release exists, the early form is the only one, and a coordinator that missed it stays and tells the requester what each wake costs.

Messages between sessions on one machine exist in most harnesses, and a session in a stricter permission mode may hold them for its operator's approval, so a sent ruling is confirmed by the record above, never by the send's success.

## Red flags

| Thought                                                      | Reality                                                                       |
|--------------------------------------------------------------|-------------------------------------------------------------------------------|
| "The child has the issue link; it knows the design"          | It has the opening ask. Send the settled design                               |
| "I'll summarise the ruling for it"                           | A paraphrase re-decides. Send the sentence                                    |
| "It said pushed"                                             | Read the branch tip. The one you do not check is the wrong one                |
| "It says it is near the limit"                               | Read the harness's measure. Children misjudge their own window                |
| "The gate is red; brief the child to make it green"        | A reviewer's finding wears a check's name. Brief the review procedure and its reader; the token is its last line |
| "The default model is fine"                                  | The default is yours. Pass the one named, or one tier down, and say which     |
| "Nobody named a model, so I inherit"                         | Inheriting is the dearest choice. Fill the field before the call, and state it |
| "I'll file it, since the child was denied"                   | That launders a denial. Surface it                                            |
| "The requester told the child; the child will tell me"       | Only in a report you may not read in time. Ask, and tell the child what you heard |
| "The requester said I can just do this one"                  | A request for the outcome. Brief a child with the paragraph you would otherwise reason through |
| "It's one merge, nearly done, I'll finish it"                 | Each step reads as the last. Hand over at the next landed commit or push       |
| "Both sessions can share the branch for a bit"               | Two heads, one loses. One writer at a time                                    |
| "The requester can archive the finished ones"               | Closing what you started is yours. Sweep at each boundary, and ask where the harness asks |
| "I'll archive the predecessor once the successor settles"    | The start is the boundary. Start, archive, confirm, as one step              |
| "It reported done; I'll sweep after this round"              | The report is the boundary. Archive in the turn that verifies it             |
| "Keep the writer for the fix round, it has the context"      | The note has the context. The round starts fresh from it, one tier down      |
| "The reviewer can share the writer's folder"                 | Archiving the writer removes that folder. Own checkout, or writer first       |
| "Keep it open in case the reviewer answers tonight"          | A cold wake reloads the whole window. Archive at the pause, prime a fresh one from the note |
| "I'll stay to land their reports; waiting costs nothing"     | Each report past the cache rewrites your whole window. Large and waiting long: a small session lands from a note, best started before the children |
