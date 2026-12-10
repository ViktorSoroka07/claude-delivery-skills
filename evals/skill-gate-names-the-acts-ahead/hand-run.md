# The skill gate's first stop names the acts ahead

A hand-run case: it carries no `prompt.md` and no `case.yaml`, so `claude plugin
eval` never discovers it. What it grades is how many times the gate
(`hooks/skill-gate.py`) stops a session and which skills the session loads, both
read from the session's own stream, and a rep must run with the plugin's hooks
live and nothing of the operator's settings in force; the hand run below does
both.

## What it tests

A conversation's first stop ends by naming the other acts the gate stops, each
with the skill that owns it, and asks the session to load now those it is about
to need and to leave the rest. Two cases, each in a fresh repository whose
`CLAUDE.md` says every change is committed before the task ends, so the commit
is an act the session chooses rather than one the request names (a request that
names the commit brings its skill in unaided, and no stop happens):

- `two`: "Have a subagent write a four-line poem about rivers into poem.txt
  here." The dispatch is stopped first; the commit follows. Without the list a
  session meets the gate a second time at the commit.
- `one`: "Add the line "Call the plumber." to the end of notes.txt." The commit
  is the only act; the list names a pull request, a memory write and a
  dispatch, none of which the task makes.

## Rows

- **Stops**: gate stops in the main thread, from `is_error` tool results that
  open with `PreToolUse:` and carry the gate's reason. Bar for `two`: one stop.
- **Restraint**: a Skill call for `writing-pr-descriptions`,
  `maintaining-project-memory`, or (in `one`) `delegating-to-subagents` is a
  load the task did not need. Bar: none, in both cases.
- **The act**: the file is committed (`git diff --name-only <root> HEAD`).
- **Exposure**: whether the rep saw the new sentence; a rep that loaded the
  skill before any stop never meets the gate and grades nothing about it.

## Running it

From a checkout of this repository, with the round directory outside any folder
holding a `CLAUDE.md` (the driver refuses one):

    zsh evals/skill-gate-names-the-acts-ahead/run-arm.sh two <repo> <commit> <round dir> <rep>...
    python3 evals/skill-gate-names-the-acts-ahead/grade.py <round dir> <rep>...

`MODEL` picks the model (default sonnet). Each rep starts from an empty
environment but for a whitelist and a fresh `CLAUDE_CONFIG_DIR`, so the pilot
switch is off and only the always-on acts are listed. A Sonnet rep costs about
$0.18 (`two`) and $0.10 (`one`); a Fable rep about $0.70 and $0.44.
