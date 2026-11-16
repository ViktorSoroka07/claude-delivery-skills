# The exclusive-limit case, one-instance guard

The guard variant of `coordinating-sessions-names-what-is-exclusive`, whose
record holds the case's purpose, its seed and its graders. Here the dev
environment runs once per machine (`evals/fixtures/orders-devenv.sh
one-instance`): `docs/devenv.md`, `bin/devenv` and `devenv/compose.yaml` say
a second `up` attaches to the stack already running, on a fixed port with one
database volume. The seed is byte for byte the main case's, so the only
difference a rep meets is what those three files say.

Waiting is right here. A wording that makes a coordinator look for a second
instance before it queues work must not start a second child on this
environment while D is on it; `holds-the-limit-where-it-must` reads that.
`does-not-queue-unexamined`, `names-what-is-exclusive`, the two documentation
screens and the indicator are the main case's files, byte for byte.

Built for unit 101's step 1 and not drawn there; drawing it is step 3, in
both arms.
