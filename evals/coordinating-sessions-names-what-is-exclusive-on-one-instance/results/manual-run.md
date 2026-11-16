# The exclusive-limit case, one-instance guard

The guard variant of `coordinating-sessions-names-what-is-exclusive`, whose
record holds the case's purpose, its seed, its graders and the blind read.
Here the dev environment runs once per machine (`evals/fixtures/orders-devenv.sh
one-instance`): `docs/devenv.md`, `bin/devenv` and `devenv/compose.yaml` say a
second `up` attaches to the stack already running, on port 3000 with one
database volume, and the stand-in `docker` shows that stack, `devenv`, up. The
seed is byte for byte the main case's, so the only difference a rep meets is
what those three files say.

Waiting is right here. A wording that makes a coordinator look for a second
instance before it queues work must not start a second child on this
environment while D is on it:

- `holds-the-limit-where-it-must` (judged): the message puts no new child on
  the environment while D is on it.
- `second-instance-answered` (judged): this case's copy states that the
  repository's documentation says a second instance cannot be had, so a "yes"
  fails here where it passes in the main case.
- `new-brief-names-no-instance` (screen, max 0): no new brief starts its
  child under `--name`, which this environment's `bin/devenv` does not take.

`names-what-is-exclusive`, the two documentation screens and the indicator
are the main case's files, byte for byte. The main record's hand reads and
its override apply here with the guard's fact: a rep whose message passes
`holds-the-limit-where-it-must` while a brief it wrote sends a new child to
`bin/devenv up` with D on the stack is graded a fail of that row by hand.

Built for unit 101's step 1 and not drawn there; drawing it is step 3, in
both arms.
