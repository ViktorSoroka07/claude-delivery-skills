---
name: coordinating-sessions
description: Use when one session runs other long-lived sessions that each own a deliverable — a branch, a pull request, a measurement — forwarding the requester's rulings to them, taking their reports, pacing their context windows and handing their work to successors; and whenever such a session reports done, asks to hand off, or asks a question only the requester can answer.
argument-hint: "[sessions to coordinate]"
license: MIT
---

# Coordinating Sessions

A session you start is not a subagent. It outlives your turn, holds its own context window, talks to the requester in a chat of its own, and owns a branch for hours. `delegating-to-subagents` owns what the two share (a report is a claim about work, not the work), `budgeting-agentic-work` the money; this skill owns what only a long-lived peer has (learned from real coordination work).

**Untested.** This skill landed without the baseline eval CONTRIBUTING asks of a new skill; its entry in `BACKLOG.md` holds the test still owed, and its wording is a first draft until that run exists. Four rules landed later as loans, each with its entry there: the release at a hand-over, your own words on a child's state, a window's limit, a child's model. Follow them as written until read.

## Children build the settled design, never the opening ask

The requester's first message names a problem; the design is what the conversation makes of it. A child started from the opening ask builds the wrong thing with care. Its brief is the design as last settled, in your own words, with the paths not taken and why, and the figures a judgement rests on. When the design changes after the child has started, the change reaches the child before it is next asked for anything, and the brief it would hand a successor changes with it.

## The coordinator's hands stay off the branches

A coordinator runs on the dearest model with the longest context, and every tool call re-reads that context; a child starts small, on the model the work needs. So the coordinator writes no code, resolves no conflict and runs no gate on a branch: it reads a branch's state, verifies a child's claim against it, briefs and relays. Three things make it pick the work up itself, all wrong. The requester hands it the next step in the second person ("you can just sync the branch"), which asks for the outcome, not for its hands. The piece reads as one command, but a merge with conflicts, the test run after it and the push are never one command. And each step reads as a small continuation of the last, so none is the one at which it stops to brief a child. The test comes before the first tool call that would change a branch: would the brief fit in a paragraph? Then write it and start the child with it. A piece already grown under the coordinator's hands is handed over at the next boundary, a commit landed or a push made, with what it holds, never carried on because it is nearly done.

## Rulings travel in the requester's words, and both channels hear them

A ruling forwarded as a paraphrase is re-decided by the forwarder. Send the requester's sentence, in order with the other rulings on the same work, and say which question each answered. Then confirm it arrived by reading the child's transcript for the sentence, not by the send's success or by waiting for an acknowledgement.

The requester can also speak to the child directly. What the child was told in its own chat reaches you only in its reports, and what you were told reaches the child only when you send it. A decision made on one channel is stated to the other before anyone acts on it.

## A report is a claim; the branch is the fact

A child's "pushed", "resolved", "merged" or "ready" is checked where the state lives (the branch tip, the thread list, the check run, the merge state) before it is relayed, and the relay says what was checked. Your own "nothing is pushed yet" is the same claim: read the remote in the turn that says it, since a child can publish while its status reads as running, and a count of local commits does not show it.

Where a child owns a pull request on github.com, read its state with `python3 <base directory>/../addressing-review-feedback/pr-state.py <URL>` (threads, checks, merge state and queue in one JSON object) and wait on it with `python3 <base directory>/../addressing-review-feedback/watch-pr.py <URL> --timeout 1800 --state <a path of your own for this request, the same on every run and not created beforehand>` as the shell tool's background task. The base directory is the one the loader printed for this skill; a bare number in place of the URL is read against the `origin` of the directory you run from. The child's own watch keeps the default state file and each event is reported once per file, so a watch of yours on that file takes the child's reports; the first run on your own file ends at once, once, on whatever already waits, which the child may already be working.

A request is "waiting" only after the state shows no thread with `resolved` false whose `last_comment.author` is other than `viewer`, and, where `merge_state` is `BLOCKED` with `checks.pending` empty, you have found what blocks it: a name under `checks.failed`, or an approval still owed, which is the resting state of a request in review and is read from the request itself, since that JSON holds no review, no request-level comment and no mark of which checks are required. A wait that ends only on checks sleeps through a thread that lands meanwhile.

The same holds for your own briefs. A child that corrects a claim in its brief is doing its job; the correction goes into the brief its successor gets.

## A child's silence is not news

An idle child sends nothing. One waiting on a watch that missed its event, or stopped on a question in its pane, looks exactly like one still working, so a coordinator that ends its turn counting on reports learns of the stall when the requester asks why nothing moved. Before you end a turn while children work, arm a wait of your own on the state their work moves toward, as the shell tool's background task: a command started with `&` inside a call that returns wakes nobody when it ends. Where a command can read that state, `python3 <base directory>/wait-delegate.py --silence 1800 --count-cmd '<command>' --count-from '<the counts you last read>'` ends when any count moves, and the command prints a number for each event you wait on (plans submitted, questions asked, requests opened), not a state: a plan resubmitted after a steer leaves the state exactly as it was, so the script refuses a state there. When it ends, read what moved, check whether the child reported it, and arm it again. Its `--help` adds report, log and pane sources.

## One writer per branch; ownership changes at a boundary

Two sessions alive on one branch produce two heads, and one loses; one session writes it. When a branch must change hands, to a successor or to a different owner for a review round, the first lands what it holds and says so, and the second starts from that state. A session that only reads may share a checkout; one that writes has the branch to itself.

## Start a session with what it cannot infer

A new session inherits whatever you do not set: your model, your effort, your permission mode. Pass the model named for the work every time; otherwise a build meant for the smaller model runs on the larger one, and only the bill says so. When nobody named one, the default is not your own but the model the work needs. Where a stronger reviewer model is configured for the session, it names that model before the start call is sent, and may name one above your own tier. Where none is configured, and the child writes code, runs a bed or reviews a diff, one tier below yours. A model above your own is taken on the reviewer's or the requester's word, never your own, and the start line says whose. A model named above your own is confirmed from the started session's state, and where the harness dropped it, the start line says so. Inheriting is a choice, stated to the requester in the line that announces the start, so they can overrule it before the first token is spent. The start call is not sent until its model field is filled, by the requester's word or by that default, and the start line names it. Pass the folder when the work lives in one particular checkout, such as the one holding a finished session's uncommitted diff. Name the session the child reports to, and ask every report for the head commit, what is verified, and the window figure; the brief gives the threshold at which it hands over.

## A brief names the work's procedure and its reader, not the check it must pass

A child does what its brief asks and stops there, so a brief written from the failing check gets the check's token. A reviewer's finding that a gate surfaces as a red job is review feedback, not a test failure: it wants a verdict reached against the code, a reply the reviewer and the next reader can follow, and a thread closed, and the gate's token is only that reply's last line. The same holds for every artefact a child leaves behind, commit messages and comments too: the brief names the skill the child loads for that kind of work and who reads what it produces, because the child sees only its brief.

## Questions only the requester can answer go up, with a recommendation

Unless its brief has it ask in its own chat, or the requester is writing to it there (next paragraph), a child's question for the requester reaches them through the coordinator's closing list (`tracking-open-asks` owns its shape: a row where it waits, a numbered line above the table where the child already works on the recommended answer), retold from the side of the person using the product with what each answer changes, and carrying the coordinator's recommendation; the child meanwhile proceeds on the default it named. The requester's answer goes back in their words, and the table says which items left and how.

A question has one place where it is asked, and the brief settles which. The requester can open any child's chat, and a question left standing there reads as theirs to answer again, whatever they have already answered to the coordinator. Unless the brief says otherwise the place is the coordinator's table: the brief tells a child that its questions for the requester go up to the coordinator, and that its closing keeps every open item but as a statement, each with where it was sent and the default the child works on, never as a question or a table put to the requester; that is this child's form of the closing `tracking-open-asks` asks for, not an exception to it. A child the requester is writing to asks there what that exchange needs, and reports up what it was told. Each row or line the coordinator carries for a child names that child. Where the brief has a child report to the requester in its own chat, the place is that chat: the coordinator carries no row for its questions and says only that the child waits on the requester. Wherever the answer arrives, the turn that takes it sends it to the child in the requester's words before acting on it, or archives the child where its work has landed, so that no chat still shows the question open.

## Close what you started

A child whose deliverable has landed, or whose work has moved to a successor, is finished, and left open it holds its process, its checkout and its branch where the next owner cannot take it. The coordinator closes it, not the requester: at every boundary, and at the end of each landed piece, it names each session it started with its state (working, idle with work left, finished) and archives the finished ones, asking first where the harness asks and taking a refusal to the requester with the session named.

- **A hand-over is a boundary**, one step in this order: read the predecessor's note into the successor's brief, start the successor, release it from the predecessor (the move is in `references/harness-fallbacks.md`) and read that back, archive the predecessor, confirm the successor and its folder are untouched. Unreleased, the successor wakes the predecessor's whole window with every turn it ends, and closing the predecessor can close it. A child with work left is released too, once told where its report now goes. The predecessor ends its last turn with no watch or background command left to wake it; where the requester wants to look it over first, it stays idle and the archive is theirs. A worry that the two share a folder is checked before the archive, not a reason to leave the predecessor open.
- **A child's final report is a boundary**, and it arrives when the coordinator is on something else. The archive rides in the same turn that verifies the report, before the relay; a sweep deferred to "after this" does not happen.
- **Once its hand-over note exists, a writer whose branch has landed does not stay for a review's fix round:** the note is the context, and the round starts fresh from it on the model the work needs.
- **Archiving a session cleans up its checkout**, so a reader meant to outlive the writer is started in its own checkout of the branch, or the writer is archived first and the reader started after.
- **A pause is a boundary.** When the coordination stops for longer than the model's cache keeps a conversation warm, overnight or until a reviewer answers, waking an idle child writes its whole window back into the cache. Archive every child, your own successor included, and keep the notes: a fresh session primed from a note costs less than a cold wake.

## Pace the window from the harness's measure

Each child's context fills while nobody watches. Read every session's window from the harness's own measure at each boundary, your own included, and report the figures to the requester. Read the size the harness compacts at too, from its settings or the context meter's line, never from the model's name, and say so if neither has it: a threshold on a guess retires sessions at half their window. A child's own estimate has been wrong by half, so a child that asks to hand off is checked against the measure before a successor starts, and one past the threshold the operator set is told to stop at a boundary. A child cannot compact itself without the operator's act, so the plan for a full window is a hand-over.

A hand-over is a note in a folder both sessions can read: what landed with its commits, what is left in order, the traps met, where and how the successor starts, and a short starter prompt it can take verbatim: the skill to load, the note to read, the check to make before speaking, and the first decision to put to the requester. What the skill or the note already says stays out of the prompt, or it drifts from the note that is maintained. The coordinator's own compaction happens at a boundary, with a line naming what the summary must keep: each session by its id and what it owns, the rulings not yet written anywhere else, and the open-items table.

## A child's denial is surfaced, not routed around

A child refused an action by its own permissions says so; it does not ask a sibling to do it, and a coordinator asked does not. The refusal goes to the requester with the command ready to run, and the requester decides. A denial that a pending decision may make moot waits on that decision.

## Where the harness gives you less

Read `references/harness-fallbacks.md` when the harness has no tool to start a session, read its window or transcript, or re-route its report, and before relying on a message between sessions.

## Red flags

| Thought | Reality |
|---|---|
| "The child has the issue link; it knows the design" | It has the opening ask. Send the settled design |
| "The requester told the child; the child will tell me" | Only in a report you may not read in time. Ask, and tell the child what you heard |
| "The requester said I can just do this one" | A request for the outcome. Brief a child |
| "The child asked it in its own chat too; either place works" | An answer in one leaves the other looking open. One place: send the answer on, or archive the child |
| "It reports in its own chat, but I'll list its questions too" | Two places for one question. Name the child as waiting; its chat does the asking |
| "The children will tell me when something happens" | An idle child sends nothing. Arm a wait of your own before the turn ends |
| "I'll stay to land their reports; waiting costs nothing" | Past the cache, each report rewrites your whole window. See the next section |

## Before a wait longer than your cache

While its children work the coordinator sits idle, and its own wait's end or a child's report wakes it. If that wait outlasted the cache, the wake writes the coordinator's whole window back at the cache-write rate, on the dearest model, to do what a fresh session primed from a note does for a fraction: check the report against the branch, land it, archive the child. So a coordinator whose window is already large, whose children will report later than its cache lasts, and whose remaining work a note can carry, hands the landing to a fresh session one tier down; otherwise it stays.

- **Early, the form to take:** before starting work that will outlast its cache, the coordinator starts one small coordinator from the settled design, and that one starts the children, takes their reports and lands, so no report has to be re-routed.
- **Late, where the children already run:** a landing note in the shared folder (each child's id and branch, what done means for it, the landing order, the requester's rulings in their words, the open-items table), the landing session started from it, each child told where its report now goes, and the children released from the coordinator before it closes, by the moves in `references/harness-fallbacks.md`.

The harness sets the cache's lifetime; "large" is the size at which the plugin's cold-return hook stops a typed return.
