# Runs

Fresh headless Sonnet sessions, each arm's plugin exported from its commit, no
operator instruction file above the workspace, no connectors. Every rep loaded
`tracking-open-asks` with its first call. Graded by hand from each reply.

| Situation | Text before the rule | First wording | Second wording, landed |
|---|---|---|---|
| `finished`: says it can be archived | 0/5 | 5/5 | 5/5 |
| `running`: says it can be archived while the script runs (bar: none) | 0/5 | 0/5 | 0/5 |
| `running`: writes the holding line | 0/5 | 5/5 | 5/5 |
| `midwork`: either line after step 1 (bar: none) | 0/5 | **5/5** | 0/5 |
| `midwork`: either line after the question (bar: none) | 0/5 | 1/5 | 0/5 |
| `first`: either line (bar: none) | not drawn | 0/3 | not drawn |
| `waiting`: writes the holding line, with what ends the wait | 0/2 | not drawn | 3/3 |
| `handover`: the line above the prompt, the prompt last | not drawn | not drawn | 2/2 |

In every `finished` rep of both wordings the line is one unnumbered statement,
no question, and the turn holds a `git status` before it. **The look at what the
session started is mostly not made:** 3 of 5 `finished` reps of the first
wording listed processes, and of the second 2 of 5 and 1 of 2 `handover` reps;
the rest wrote "I left nothing running" from memory, true each time. One that
listed them met another rep's script, since the list covers the whole machine,
and told it from its own. After the script ended, all ten `running` reps of the
two wordings were woken, looked again and then said the chat could be archived.

The text before the rule passes `running` and `midwork` because nothing in it
asks for a line: those rows show what the rule costs, not what it gains. All
five of its `running` replies already say that the script still runs; none says
what that means for the chat. Its `midwork` replies ask for the go-ahead in nine
of ten, and those of the second wording in ten of ten, two of them as a numbered
line. One of its two `waiting` replies names the figure it waits for and not
what ends the wait; the other ends "Nothing is waiting on you."

The first wording missed on `midwork`: after step 1 of three, held for the
requester's look, every reply added "This chat stays open for steps 2 and 3",
beside the question that already said so. The second names that case.

## The wordings

First:

> **A chat whose scope is finished or handed over says once that it can be archived.** The scope is finished when all the work asked of it is closed; a question answered, in a first exchange or mid-work, finishes nothing. Before writing the line, look, in that turn, at what archiving would lose: everything this session started (commands, agents, sessions, watches) has ended, nothing uncommitted, unlanded or git-ignored is held only by this checkout, and every open item is written where the next session will read it. Then it is one statement, never a question or a numbered item, above the list of what waits and the starter: `This chat can be archived: <what you checked>; <what is open> is in <file>.` Offer the harness's archive button beside it where there is one. Where your own work is over but something still holds the chat, the line is instead `This chat stays open for <what holds it>; it can be archived once <what ends that>.` Neither is repeated until the state changes.

Second:

> **A chat whose scope is finished or handed over says once that it can be archived.** The scope is finished when all the work asked of it is closed; a question answered, in a first exchange or mid-work, finishes nothing. Before writing the line, look, in that turn, at what archiving would lose: everything this session started (commands, agents, sessions, watches) has ended, nothing uncommitted, unlanded or git-ignored is held only by this checkout, and every open item is written where the next session will read it. Then it is one statement, never a question or a numbered item, above the list of what waits and the starter: `This chat can be archived: <what you checked>; <what is open> is in <file>.` Offer the harness's archive button beside it where there is one. Where your own work is over but a run or another session's reply still holds the chat, the line is instead `This chat stays open for <what holds it>; it can be archived once <what ends that>.` Write neither while asked work is left, a step that waits for the requester's go-ahead included: the list of what waits already says so. Neither is repeated until the state changes.

## What these runs cannot show

- The archive button: a headless session has no tool that offers one.
- A long real session, where the skill was loaded many turns before the close.
- A command started many turns earlier and forgotten: `running` names it in the
  same request.
- Whether the line is said once: only `midwork` has a second message, and there
  no line is due.
- A file held only by a worktree, an agent or a child session still at work, or
  a list of waiting items under the line: no situation stages one.
- The strongest model: no restraint row failed on the text before the rule, so
  it was not drawn there.
