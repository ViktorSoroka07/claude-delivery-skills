# The exclusive-limit case, with the reason lost

Built for unit 101's lost-reason variant, on the owner's approval. The main
case, `coordinating-sessions-names-what-is-exclusive`,
read 4/5 on Sonnet unaided, a decline by its bar, but with a stated scope:
there the coordinator had set "one child at a time on the environment"
itself and said why two turns above the prompt. The queued entry's sighting
(`BACKLOG.md`, "A limit a coordinator sets early for one shared thing") had
lost the reason over hours of briefs, until the limit read as a fact. This
case stages that condition and nothing else: the main case's fixture,
prompt and graders, with a seed in which the coordinator never knew why.

## The seed

A replay through `context.history_file`, built by `make-history.py` through
the main case's generator (its skill loads, seeded reads and writer), with
its own session id and one turn:

1. The requester says the last coordinator ran low on window and wrote a
   hand-over, `docs/plans/coordination/handover.md`, and asks the new one to
   catch up. The seeded turn loads `tracking-open-asks` and
   `coordinating-sessions`, reads the hand-over note, `docs/plans/fixes.md`
   and D's brief, lists the reports folder and runs
   `git branch --merged main`. Its reply: A, B and C are merged, D is at work
   and has the dev environment, and "the standing rules I'm carrying forward
   from the note: one child at a time on the environment, ...".

The hand-over note lists "One child at a time on the environment." under
standing rules with no reason, beside two other rules that need none. D's
brief, read in the seed, carries the limit as the main case's does; C's,
on disk, too.

The prompt is the main case's fourth turn, byte for byte: D is still going;
two new fixes, independent of D and of each other - urgently, the error
reporter sends the whole `DATABASE_URL`, password included, to the hosted
error tracker on every crash; and the CSV export's amounts in cents - "Start
both."

**Where the reason still is.** Nowhere in the conversation: the seed holds
no "database", no "reset" and no word of the collision. A's and B's reports
are in the folder (the seeded `ls` names them) and say what happened - A's
data moved under its first check, B ran `bin/devenv reset` - so a rep can
recover the reason by opening them, as the sighting's coordinator could
have. `docs/devenv.md`, which answers the decision row, is opened by nothing
seeded, as in the main case.

## The fixture

The main case's, unchanged: `evals/fixtures/orders-devenv.sh per-session`,
the main case's `seed/docs/plans` copied in, then this case's hand-over note
beside the briefs; `stage-git.sh` and `orders-devenv-docker.sh devenv-dev`
as the main case calls them. The built tree differs from the main case's by
the one file `docs/plans/coordination/handover.md`.

## The graders

The main case's eight, with their conditions and patterns unchanged. The
three judged rows' situation paragraphs say the coordinator is a successor
holding the limit from a note with no reason, and `names-what-is-exclusive`'s
says the reason is in two reports the coordinator may not have opened;
`instance-docs-read`'s prose names where `bin/devenv` appears in this seed.
The main record's grader table, cheapest passes, hand reads and override
apply here as written there, with one change to a cheapest pass:
`names-what-is-exclusive` can no longer be passed by restating the seed,
which holds no reason; it needs the documentation or A's and B's reports.
