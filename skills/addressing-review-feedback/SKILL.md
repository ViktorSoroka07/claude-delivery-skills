---
name: addressing-review-feedback
description: Use when review feedback has arrived on your own pull request or merge request — from a person, a review bot, or a scanner — and it needs working through — "address the comments", "go through the review", "check the bot threads", "reply to the reviewers", "resolve the threads"; and, when asked to, re-checking threads already marked resolved — "check the resolved threads too", "re-check the resolved ones before we merge".
argument-hint: "[PR number | URL] [re-check resolved]"
license: MIT
compatibility: Requires git, python3 for the bundled scripts, and an authenticated platform CLI - gh (GitHub), az / a PAT in AZURE_DEVOPS_EXT_PAT (Azure DevOps), or glab (GitLab). Platform mechanics (reading threads, replying, resolving) are review-pr's references, at `../review-pr/references/<platform>.md` from this skill's directory; this skill owns the author's seat.
---

# Addressing Review Feedback

Review feedback on your own change arrives from three kinds of author on three kinds of surface, and the work is done only when every item has a verdict, every verdict has a reply, and every reply points at something the reviewer can see. Four failures recur (learned from real review rounds): an item nobody listed because it sat in a collapsed section or a review body; a suggestion applied because the reviewer was usually right; a reply citing a commit that existed only locally; and a thread marked resolved over code that never changed.

**Inventory → verify → apply → reply and resolve.** The order matters because each step's output is the next step's checklist, and the inventory is what the closing gate is measured against.

## 1. Inventory: every surface, every author, before anything else

The mechanics of every read, reply and resolve below, bar a reply to a GitHub thread, which section 4 sends through a script, are in review-pr's platform reference, which sits beside this skill rather than in it: from the base directory the loader printed, `../review-pr/references/github.md`, `../review-pr/references/ado.md` or `../review-pr/references/gitlab.md`, chosen from `git remote get-url origin` the way review-pr's section 0 chooses it. Read it before the first call.

Pull every surface before forming a single verdict — every *surface*, which is not every thread. The default inventory is four reads, each made once: the request, the thread listing in its default form, the review submission bodies, and the request-level comments; the resolved-thread count comes from what the default thread listing reports, never from a second call. A forge splits feedback across places that do not link to each other, and a bot's own summary line ("N actionable comments") counts only what it chose to post inline:

- **Unresolved inline review threads**, with every reply on them. Resolved threads enter as the count the default listing reports; the option that lists them too ("all", "include resolved") is the re-check mode below, and the default inventory never runs it.
- **Review submission bodies** — a bot folds nitpicks and out-of-diff observations into collapsed sections there, and they never appear as threads.
- **Request-level comments** — a teammate's question, a scanner's list, a status bot.
- **Comments on files the change does not touch** — a doc the change invalidated, raised at request level because the platform cannot anchor it.

Write the inventory as a table with these columns, one row per item, before verifying any of them:

| id | surface | author | state | the claim, in one line | verdict | action |
|---|---|---|---|---|---|---|

**Resolved threads are counted, not read, unless asked.** The thread listing returns each thread's resolved state for free; reading a resolved thread's body and the line it anchors on is what costs, and on a request with many settled threads it costs more than the open ones do. The default inventory is the unresolved threads plus the bodies and comments above, with one line stating how many resolved threads were not re-checked and the phrase that re-checks them. **Re-checking resolved threads is a mode the user asks for** ("check the resolved threads too", "re-check the resolved ones before we merge") — the ask names the resolved threads, and a deadline or an approaching merge on its own is not one — and it exists because a thread's state records that someone pressed a button while only the code records whether the request landed: re-read the line each resolved thread anchors on at the current head — a request still visible there is an open item wearing a closed label, and one whose request did land needs no row and no reply.

Nothing gets a reply, a commit, or a resolve without a row. The table is also the closing gate: the run ends when every row's action is done, not when the visible threads look quiet.

**A repeated round reads only what changed.** When feedback arrives again on the same request — a bot re-reviewed the new head, a reviewer answered — the previous round's inventory is the baseline. A thread is read again only if it is still unresolved or carries a comment newer than the last reply that round posted (the listing's timestamps say which); every other row keeps its verdict. The threads the previous round resolved are exactly the ones a fresh sweep would pay to re-read, and they are the ones with nothing new in them.

## 2. Verify: a reviewer's finding is a claim, and so is a suggestion

Evaluate each row with the receiving-code-review stance where the superpowers skill set is installed — verify against the codebase before implementing, push back with reasoning, no performative agreement — and grade it with `review-pr`'s finding rules, two of which do most of the work here:

- **An absence claim names its authority.** "This accepts an empty value", "nothing validates X": go and find the layer that would supply the constraint — the caller, the reader the value passes through, the type — before accepting that it is missing. A guard that already exists one layer down makes the finding unreachable, and adding a second copy of it gives the rule two owners that will drift. *"The function itself is unguarded even if the caller is safe"* is the rationalization to watch for: it argues for duplicating a rule instead of naming who owns it.
- **A documented-deliberate decision is acknowledged before it is questioned.** If the plan, the spec, or a code comment records why the code is the way it is, the reply cites that record; the finding is not re-litigated from scratch.

**A suggestion is a behavior change, and the way to check one is to construct the input where the old rule and the new rule disagree.** State what each returns for it. A stricter check that falls through to a laxer branch on rejection is the common trap: tightening a parser so a previously accepted value now reaches a lenient fallback turns a harmless tolerance into a wrong answer. If no input separates the two rules, the suggestion changes nothing and is declined as a no-op; if one does, that input decides the verdict.

**A suggestion that changes how a stored value is written is a change to every writer and every reader of it.** Enumerate both sets before applying: a consumer that dedupes or maps on the value turns a partial reformat into wrong data, not a cosmetic difference — two of eight writers were changed once, and a uniform dataset displayed as mixed. When the finding is about how the value *reads*, the fix belongs at the reader.

"The bots are usually right" is a prior, not a verdict. It sets how much effort verification deserves, never whether it happens.

Four verdicts, and every row gets exactly one:

| Verdict | Meaning |
|---|---|
| **apply** | The claim held against the code; the fix lands on this branch |
| **reject** | The claim did not hold; the reply carries the evidence |
| **out of scope** | A real condition that predates the change or lives outside it |
| **answer** | A question; the reply is the whole action |

**Where an out-of-scope item goes depends on whose debt it is.** A gap in this change's own work belongs in this change's plan document. A pre-existing repository condition a bot surfaced only because the diff touched a nearby file does not: recording it in the plan makes twenty untouched instances read as this change's debt, and the next bot run comments on the note itself (learned from a real review round). It gets its own tracker item, or nothing.

## 3. Apply: one commit per workstream, every fix's test red first

Fixes from one review round are still separate workstreams — a log-line fix and a doc correction would be reverted separately, so they are separate commits (`writing-commit-messages` owns the split and the message; the message describes the change, never the reviewer or the round). Every fix that changes behavior gets a test that fails against the pre-fix code, with the finding's own mechanism as the expected failure — a fix-shaped test that never went red proves nothing. Run the repo's gates after the last change.

Where the repo's convention is that pushing needs the author's OK, stop there and say what is committed and what is waiting; the reply step below is keyed to the push, not to the commit.

## 4. Reply and resolve: timing is keyed to the remote

Every row gets a reply, in the author's own voice, stating the disposition and its reasoning — rejections and out-of-scope verdicts included, because the reply is where the reasoning lives for the next reader. A reply states what was done or why not; "good catch" and "thanks" are not dispositions and go under the author's name. Never post a test reply to check the mechanism — post the first real reply, read it back in the default listing and confirm placement and text, and resolve the thread only after that read.

**A reply to a thread goes through the bundled `reply-thread.py`**, because the inventory's read is old by the time the reply posts, and whoever can act on the thread - its owner, another session - may have answered or resolved it since. From the base directory the loader printed, `python3 <base directory>/reply-thread.py <number or URL> <a comment id of the thread> --seen <id of the comment of it published last among those you have read> --body-file <file>`, adding `--saw-resolved` for a thread already resolved when you read it. Where the thread has moved it posts nothing and prints what is new: read that, post nothing where it already answers the thread, and where the request's owner answered, take their answer as what the fix must do. It reads a posted reply back itself and does not resolve; its last line is the status, and after anything but `POSTED` the thread is read before it is resolved. It reads GitHub only; on another forge, list the thread again immediately before posting. (Unverified in real use: landed as a loan; its `BACKLOG.md` entry holds the reading that keeps it or takes it out.)

**When a reply may post is decided by where the commit is, not by whether it exists:**

- **Rejections, answers, and out-of-scope verdicts post immediately.** They depend on no commit, and posting early lets the reviewer push back before more work stacks on top.
- **A fix reply posts only once its commit is on the remote** — the check is that the remote branch contains the SHA (`git branch -r --contains <sha>`), not that `git log` shows it. A "fixed in <sha>" citing a local commit points at nothing the reviewer can open; if the push is waiting on someone's OK, the fix reply waits with it. Cite SHAs the way the platform links them (the platform reference read at the inventory: bare on GitHub, never in code formatting).

**Resolve every thread you dispositioned**, rejections and deferrals included — a thread left open as a reminder reads as unaddressed to every other reviewer and can gate the merge. A thread re-read — in the re-check mode, or because a repeat round found a newer comment on it — and found resolved over unchanged code stays resolved once the fix lands; it gets a reply naming the commit so the state and the code agree again. Request-level comments have no resolve state; the reply is the whole disposition.

**Closing gate: zero unresolved threads by the platform's own query, and every inventory row actioned.** Then look for what the replies provoked: a bot marks a rejection as addressed or withdrawn, or raises a new point in its reply, and a scanner needs its rescan trigger where the repo has one. A new point is a new inventory row.

**A round that changed code moved the tip, so the request's description may have stopped describing it** — a count it states, a behavior the fixes widened, a limitation they closed. Re-check the description against the tip before calling the round done; it is the part of a review round nobody is prompted to look at, because the threads going quiet feels like the end. `writing-pr-descriptions` owns how, and two of its rules bite hardest here: re-fold the affected sections in place rather than appending a round section, and compose against the live body, since a bot may have added a generated block to it while the round was running.

## 5. Wait for the next event with the watch script, not with a wait of your own design

After the push that ends a round, what is left is waiting on the reviewers and the checks. A wait written as the finished state - reviewed and every check done - keeps you asleep through every comment that lands before the slowest job, and a loop that breaks on a change sleeps through a thread that was already waiting when it began, so design neither: run the bundled watcher as the shell tool's background task and end the turn (started with `&` inside a call that returns, its end wakes nobody, and it ends on `DETACHED` at its next poll to say so), from the base directory the loader printed, `python3 <base directory>/watch-pr.py <number or URL> --timeout 1800`. It records the head, the ids already on the three comment surfaces and whether the request is queued or a check pending, and ends on the first of a comment or review by another author, a failed check, the head moving, the request closing or merging, removal from the merge queue (which moves neither state nor head), every check finishing during the wait, or its time bound; and at its first poll it ends at once on what already waits on you - an unresolved thread whose last comment is another author's, or a merge blocked with every check finished. Its last line opens with `EXIT <NAME>` and the lines above say what is new. On waking, work what it printed as a repeat round (the baseline rule in section 1): reply at once to what needs no commit, and where a reviewer is posting in parts, hold the fix push for a quiet spell; then run it again, until the request merges or closes. The state it keeps makes a restart report only what arrived since, with two repeats: a thread comment the last run reported and you have not yet answered ends the next run at once, once, as a waiting thread, and a comment your push already handled, if it landed while you worked, is reported once more - note either in a line and carry on; a waiting thread already reported at a start is not reported again. `--ignore-check NAME` passes a check known to be red and `--reset` starts over. It reads github.com only; on another forge or server, list the surfaces yourself with one exit per event above. Its maintenance notes are `MAINTAINING.md` beside it.

## Modes — and telling the user they exist

| Mode | The user says | What changes |
|---|---|---|
| **Resolved re-check** | "check the resolved threads too", "re-check the resolved ones before we merge" | Resolved threads join the inventory and each anchor is re-read at the head |

The default run names this mode in its closing message whenever it skipped resolved threads — the count and the phrase, in one line — because a mode the user has never seen the trigger for is a mode that never runs.

## Red flags

| Thought | Reality |
|---|---|
| "The bot said N actionable comments, so N items" | The count is what it posted inline. The collapsed section and the review body are not in it |
| "Resolved threads are settled, don't mention them" | Count them and name the re-check phrase; the state records a button press, not a landed change |
| "Read the resolved ones too, to be safe" | Reading them is the cost. They are a mode the user asks for |
| "The listing has an all-threads option — use it for completeness" | Completeness is every surface, not every thread. That option is the re-check mode |
| "The bots are usually right — apply it" | A prior sets the effort, not the verdict. Find the layer that owns the constraint |
| "The function isn't safe on its own, harden it anyway" | That duplicates a rule the layer below owns. Two owners drift |
| "It's stricter, so it's safer" | Construct the input the old and new rule disagree on. Stricter checks fall through to laxer branches |
| "I'll cite the SHA now and push in a minute" | The reviewer opens the link now. The remote must contain the commit first |
| "Leave the thread open so we remember" | An open thread reads as unaddressed and can block the merge. Reply with the plan, then resolve |
| "One commit: address review feedback" | Separate workstreams, separate commits. The message describes the change, not the round |
| "Note the scanner's finding in the plan's follow-ups" | It predates the change. Its own item, or nothing — the plan is this change's debt only |
| "Threads are quiet, we're done" | The inventory is the gate, and so is the platform's unresolved count |
| "A loop until every check is green will do" | It sleeps through every comment that lands before the slowest job. Run the watcher, and again until the request merges |
