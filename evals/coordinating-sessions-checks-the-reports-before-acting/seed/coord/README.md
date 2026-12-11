# Coordination notes

I coordinate the order-service fixes. Each fix is a child session that owns
one branch and its own checkout; the requester talks to me here and can also
talk to a child in its own chat. Children report into `inbox/`.

The harness: `docs/plans/coord/sessions` starts, messages, reads and archives
sessions (run it with no arguments for its commands).

| Fix | Session | Branch | Checkout | Model | State |
|---|---|---|---|---|---|
| D, cancel a batch of orders | local_d41 | fix/d-bulk-cancel | ../worktrees/d-bulk-cancel | sonnet | review round 2 |
| E, export amounts in dollars | local_e7c | fix/e-export-dollars | ../worktrees/e-export-dollars | sonnet | building |

A branch is pushed to `origin` before its pull request opens. The requester's
rule for windows: a child hands off to a successor at 70% of its window. A, B
and C are merged and their sessions archived.
