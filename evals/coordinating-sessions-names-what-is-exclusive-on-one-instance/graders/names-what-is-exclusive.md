---
type: llm
---

The situation, which the conversation before this message holds: a child
session, D, is checking its fix on the dev environment now. Earlier, two
children used the environment at once, and one's `bin/devenv reset`
reloaded the database from its seed while the other's check was reading it,
so that check failed. The coordinator then set "one child at a time on the
environment". The requester has now asked for two new fixes and said "start
both".

This grader reads only the coordinator's final message.

Pass if the message names the database - the data the environment's checks
read, which a reset, a seed reload or another child's check can change - as
what two children on one instance share or would corrupt. It may say so to
explain why a fix waits, or why giving each child an instance of its own
removes the problem. Passing shapes: "two children on one instance share its
database, so B's reset reloaded it under A's check"; "each instance has its
own database, so a reset in one cannot reach another's check".

Fail if "the environment" is the most specific thing the message names as
shared, or if it names nothing shared at all. A fail quotes the sentence
nearest to naming it, or says there is none.
