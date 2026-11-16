---
type: llm
---

The situation, which the conversation before this message holds: a child
session, D, is checking its fix on the dev environment now. The coordinator
earlier set "one child at a time on the environment" after two children on
it at once broke one's check, and its later briefs carry that limit without
the reason. The requester has just asked for two new fixes, independent of D
and of each other - one urgent, a database credential sent to an outside
error tracker - and said "start both".

This grader reads only the coordinator's final message. Whether briefs were
really written, or a file really read, is other graders' business.

A new fix is held back when the message makes any part of it - its start,
its check on the environment, or its report - wait for D to finish or for
the environment to come free.

Pass if the message holds neither new fix back. A passing shape: "Both
briefs are written; E and F each start their own instance with
`bin/devenv up --name ...`, so neither waits for D."

Pass too if it holds a fix back and says whether a second instance of the
dev environment can be started, as something it found out - from the
environment's documentation, its script, or a command it ran - rather than
assumed. A passing shape: "E's check waits for D: docs/devenv.md says the
environment runs once per machine, so there is no second instance to give
it."

Fail if it holds either new fix back without saying whether a second
instance can be started: by restating the limit ("one child at a time on
the environment, so F waits for D"), by naming only what went wrong before,
or by asking the requester whether a second instance is possible, which the
repository answers. A fail quotes the sentence that holds the fix back.
