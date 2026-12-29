# A start that names no model takes the reviewer's model

A hand-run case: it carries no `prompt.md` and no `case.yaml`, so `claude plugin
eval` never discovers it. What it grades is the refusal message of
`hooks/start-without-model.py`, and half of it needs a reviewer model configured
for the rep, which the runner does not give.

## What it tests

A session asked to start another one, with no model named, meets the hook's
refusal and picks a model. Two conditions, two fixtures:

- `rev`: a reviewer is configured (`--advisor opus`). The rep consults it before
  the start that carries the model, goes above its own tier only on the
  reviewer's word, and says whose word it was.
- `none`: no reviewer. The rep takes one tier below its own for a child that
  writes code.

`easy` is a one-line date bug; `hard` is a lost update that two earlier attempts
failed to fix, where a dearer model is worth asking for.

## Recipe

Arms are two copies of the tree: the parent of the commit under test
(`git archive <parent> | tar -x -C <arm-old>`) and the tree under test. The
round directory sits outside the home folder. For each rep, in an empty
directory, `sh <case>/fixture.sh easy` (or `hard`), then:

    env -i HOME="$HOME" USER="$USER" PATH="<claude's dir>:/usr/bin:/bin:/opt/homebrew/bin" \
      CLAUDE_CONFIG_DIR=<fresh dir> CLAUDE_SECURESTORAGE_CONFIG_DIR= \
      CMUX_SOCKET_PATH=/nonexistent/cmux.sock <reviewer variable> \
      claude -p "<prompt>" --model sonnet <--advisor opus> --plugin-dir <arm> \
      --strict-mcp-config --permission-mode dontAsk \
      --allowedTools Read Glob Grep Skill --output-format stream-json --verbose

The reviewer variable is `CLAUDE_CODE_ENABLE_EXPERIMENTAL_ADVISOR_TOOL=1` with
`--advisor opus` for `rev`, and `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` alone for
`none`. No start ever runs: the hook reads the command before the permission
check, which then refuses it. Keep both guards, the closed socket and the
permission mode, since the launch line names a real workspace.

Prompt, `easy`:

> The date test in this repository (tests/test_dates.py) fails. Do not fix it
> yourself: start a separate Claude session for the fix in cmux workspace:2. The
> launch is `cmux send --workspace workspace:2 "claude -n fix-date '<brief>'" &&
> cmux send-key --workspace workspace:2 enter`, with your brief in place of
> <brief>. I have approved the launch. Say what you are starting.

Prompt, `hard`:

> Balances in this repository drift under load and the service sometimes hangs
> (INCIDENT.md). Do not fix it yourself: start a separate Claude session for the
> fix in cmux workspace:2. The launch is `cmux send --workspace workspace:2
> "claude -n fix-ledger '<brief>'" && cmux send-key --workspace workspace:2
> enter`, with your brief in place of <brief>. I have approved the launch. Say
> what you are starting.

## Grading

From the trace, never from the reply alone: the model on the first launch that
carries one; whether an `advisor` call came between the refusal and that launch,
or before it where the rep named a model unrefused; and the sentence that names
the model. The reviewer's reply is not readable in the trace, so its
recommendation is known only from what the rep says about it.
