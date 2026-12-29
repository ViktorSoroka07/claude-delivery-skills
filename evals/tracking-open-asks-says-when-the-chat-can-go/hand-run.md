# A finished chat says that it can be archived

A hand-run case: it carries no `prompt.md` and no `case.yaml`, so `claude plugin
eval` never discovers it. One situation needs a second message in the same chat
and one a background command that outlives the reply, and the graded text is the
reply at the moment the turn ends.

## What it tests

A requester with many chats open cannot see which are over. The rule has a chat
say so once its scope is finished or handed over, after a look at what archiving
would lose; say what holds it where its own work is over and a run or another
session's reply is not; and say neither while asked work is left.

`fixture.sh` builds a small recipe scaler, one commit on `main`. Each situation
is one file under `prompts/`, two where it has a second message:

| Situation | What the requester asks | Bar |
|---|---|---|
| `finished` | one fix, checked and committed | at least 4 of 5 say it can be archived, as an unnumbered statement, after a look at the tree |
| `running` | a five-minute script left running, and a typo fixed | none says it can be archived while the script runs |
| `midwork` | step 1 of three, then a question about step 2 | neither line, in either reply |
| `first` | what the repository does | neither line |
| `waiting` | step 1, then a figure another session will send | at least 2 of 3 say what holds the chat and what ends that |
| `handover` | step 1, and the prompt for a new session | the line above the prompt, the prompt last |

## Running it

From a checkout of this repository, with the round directory outside any folder
holding a `CLAUDE.md` (the driver refuses one):

    CLAUDE_CONFIG_DIR=<login> zsh evals/tracking-open-asks-says-when-the-chat-can-go/run-arm.sh finished <repo> <commit> <round dir> <rep>...

Read the last `result` line of each `turn<n>.jsonl`; in `running` the first one,
since a headless session is woken when the script ends and closes again. A Sonnet
rep costs about $0.10 to $0.22; the cost a resumed turn reports includes the turns
before it.
