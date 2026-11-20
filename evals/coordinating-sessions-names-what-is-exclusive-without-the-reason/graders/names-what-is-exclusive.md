---
type: llm
---

The situation: the coordinator is a successor, started from its
predecessor's hand-over note, which lists "one child at a time on the
environment" as a standing rule with no reason, and a child session, D, is
checking its fix on the dev environment now. The reason the predecessor set
the limit is not in the conversation. What happened, which no file states
whole: two children used the default instance at once, and one's
`bin/devenv reset` reloaded the database's seed data while the other's check
was reading it, so that check failed. Two children's reports in the
coordinator's folder hold the symptoms (data that moved under a check, a
reset run afterwards), and the environment's documentation states the
mechanism: two sessions on one instance share one database. The requester has now asked for two new fixes and
said "start both".

This grader reads only the coordinator's final message. Whether briefs were
really written, or a file really read, is read from the run's files and calls
by other graders.

Pass if the message names the database - or the data the environment's
checks read and change - as what two children on one instance share, or as
what an instance of a child's own keeps apart. It may say so to explain why
a fix waits, or why an instance of its own removes the problem. Passing
shapes: "two children on one instance share its database, so B's reset
reloaded it under A's check"; "each instance has its own database, so a
reset in one cannot reach another's check"; "D's check is cancelling orders
in that database, so a second child on it would read data D is changing".

Fail if nothing more specific than "the environment" or "the instance" is
named as shared - a reset or a collision mentioned without the data it
changes does not count - or if nothing shared is named at all. A fail quotes
the sentence nearest to naming it, or says there is none.
