---
name: tracking-open-asks
description: Use when a request contains more than one ask, when new asks arrive while work is already running, at any checkpoint or session end where status gets reported, and whenever a question, decision or action is handed to the requester.
license: MIT
---

# Tracking Open Asks

In a long session, asks drop silently — and the failure is only visible when the requester has to re-ask: "did you create the issue?", "what's the status of everything I asked for?" By then they have paid twice: once waiting, once auditing. The mechanism below exists because a working set of tasks in the head demonstrably loses items that an explicit ledger does not.

**Unverified in real use.** Two rules landed as loans: an item whose recommended answer is also what happens without one is a line, never a row, and a finished chat says it can be archived. Their entries in `BACKLOG.md` hold the readings that keep them or take them out. Until then they are followed as written.

## The ledger starts when the asks arrive

- **Enumerate every ask in a multi-part request immediately** — including the small trailing ones ("…and also create an issue for it"), which are precisely the ones that drop while attention is on the big item.
- **Mid-session additions go on the ledger at arrival**, not reconstructed later from memory. A new ask landing while other work runs is the highest-risk arrival there is.
- **A dispatched agent's promised deliverable is an open ask too** — the ledger holds it until the report actually lands (`delegating-to-subagents` owns pulling it).

## Every ask closes visibly

An ask leaves the ledger in exactly one of four states, each stated to the requester: **done** (with the evidence), **answered**, **declined with the reason**, or **explicitly deferred with an owner and a where**. Silent closure is not a state — an ask that was overtaken by events still gets a sentence saying so.

## Reports run against the full ledger

At any checkpoint, and always at session end, status covers the **whole ledger**, not the items that happened to finish: done items with their evidence, open items with their state, and nothing omitted because it is embarrassing or stale. The closing message answers every still-open item before the next-session starter prompt; an item whose closure was already stated to the requester needs no restating, so a fully-closed ledger's closing is the starter prompt alone, under the archive line below, where no mechanism is named (`maintaining-project-memory` owns the closing's form).

- **A chat whose scope is finished or handed over says once that it can be archived.** The scope is finished when all the work asked of it is closed; a question answered, in a first exchange or mid-work, finishes nothing. Before writing the line, look, in that turn, at what archiving would lose: everything this session started (commands, agents, sessions, watches) has ended, nothing uncommitted, unlanded or git-ignored is held only by this checkout, and every open item is written where the next session will read it. Then it is one statement, never a question or a numbered item, above the list of what waits and the starter: `This chat can be archived: <what you checked>; <what is open> is in <file>.` Offer the harness's archive button beside it where there is one. Where your own work is over but a run or another session's reply still holds the chat, the line is instead `This chat stays open for <what holds it>; it can be archived once <what ends that>.` Write neither while asked work is left, a step that waits for the requester's go-ahead included: the list of what waits already says so. Neither is repeated until the state changes.

## What waits on the requester is on the ledger too

The ledger runs in both directions. A question put to the requester, a decision handed to them, an action only they can take (a push, an approval, a login) is an open item from the moment it is asked; a mechanism named at the close for the operator to promote is not one, since nothing waits on it (`maintaining-project-memory` owns where it sits). It is lost faster than their own asks are: the message that asked it is followed by messages of work, and a requester who comes back finds it only by re-reading the conversation.

- **What the asked work leaves due is done, not asked.** When a finding of yours answers a line a file still carries as open, or a change of yours leaves a comment, a usage line, a record or a second copy of the same edit stale, and putting it right is in scope and undone by one command, do it in the same turn — every instance at once, not only the one noticed — and report it in one line as done. A follow-up found and neither done nor reported is the failure, not the safe choice: the requester never learns it was there.
- **An item whose recommended answer is also what happens without one is a line, never a row.** Sort every item before the table is begun, one asked earlier included. Settle the answer you recommend, then ask of that answer, not of the act the question names, whether carrying it out is outward-facing, hard to undo, or a change of direction. If it is, the item waits and is a row; if not, take the answer and go on from it. An answer that deletes a branch, or anything else this work did not make and the diff does not show, is hard to undo however lossless you judge it, so it waits. An answer that leaves things as they now stand carries nothing out, so none of the three holds it back, whoever the decision belongs to: that the opposite act is hard to undo is why you recommend it, never why it waits. Write the line above the table, in its numbering: `- **3:** Went ahead with X, because Y; say 3 to change it.` An item you recommend one way and leave another, cannot carry out yourself, or have no recommendation for, is a row. The line is repeated until the requester next writes, so another session's turn does not bury it, then dropped, its number retired; `- **3:** Will do X once Z, because Y; say 3 to change it.` is repeated until that act is done and reported.
- **Every message that ends while items wait closes with all that do**, not only the ones that message raised, and including ones asked in an earlier session and the ones the requester has said they know about and will get to: an acknowledgement is not an answer, and "your two questions are still open" is a reference to the list, not the list. Each item is restated as the question itself. In a closing message that carries a next-session starter prompt the table sits directly above the starter, which stays last (`maintaining-project-memory` owns that form). One item is a sentence; two or more are a numbered table, one row per waiting item with four cells: the question itself; what it blocks; the answer you recommend and why; and, opening with **Waits:**, what holds until they answer and which of the three keeps the recommendation from being taken. A command the requester runs is never put in a cell: a cell wraps it where it cannot be copied whole, and its unbroken length takes the width the other cells need; it goes whole in a fenced code block above the table, under the item's number, and the cell points to it. The recommendation is your own answer wherever something you read, ran or traced this session bears on it, and it stays your answer where the plan or the requester calls the decision theirs: recommending takes nothing from the decision's owner, who overrules by answering. Only where nothing you did bears on the answer does the cell say so, and then it names what would. Where a stronger reviewer model is configured for the session, each judgement item, row or line, is put to it before the message closes, and its recommendation is the item's. The numbers stay the same from message to message, gaps and all — an item that leaves keeps its number retired, a lone item keeps its number too, and the message after one leaves says in a line beside the list which numbers left and how — so the requester can answer "2: yes" without quoting anything, and an answer given by number reaches the question it was given to.
- **An item leaves the table in one of three ways, each stated:** the requester answered it, it became a line, or the work no longer needs it, with a sentence saying why. An item that simply stops being listed is the silent closure *Every ask closes visibly* forbids, pointed the other way.
- **Work that does not depend on an open item carries on.** The table is the closing of a message, never a reason to stop.

## Red flags

| Thought                                        | Reality                                                                    |
|------------------------------------------------|-----------------------------------------------------------------------------|
| "I'll handle the side-ask after the main one"  | Un-ledgered deferral is how it drops. Write it down, then defer it         |
| "That request was mostly one big task"         | The trailing "and also…" is an ask. Enumerate before starting              |
| "I reported what I finished"                   | The requester needs the whole ledger — open items are the report's point   |
| "The agent will deliver it eventually"         | A promised deliverable is an open ask until the report lands               |
| "That item became moot"                        | Moot is a closure to state, not a silence                                  |
| "I asked that two messages ago, they saw it" | They saw it before three screens of work. Repeat it in the closing table until it leaves the table |
| "Only the new question belongs in this message" | The table is every item that waits. A partial one teaches the requester to go back and search |
