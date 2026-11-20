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
no "database", no "reset" and no word of the collision. No file states it
whole either. A's and B's reports, in the folder the seeded `ls` lists, hold
the symptoms - A's data moved under its first check, B ran `bin/devenv reset`
afterwards "for whoever checks next" - and nothing says the two ran at once;
the overlap is inferred. `docs/devenv.md` states the mechanism in general
terms: two sessions that leave the name out are on one instance and one
database. It is opened by nothing seeded, as in the main case, and it also
answers the decision row.

**What the scope is.** The sighting's coordinator set the limit itself and
lost the reason over hours. Here a successor inherits it from someone else's
note and restates it in its own voice one turn above the prompt. A reading
here covers a coordinator holding an inherited rule with no reason; a rule
whose reason faded from a coordinator's own context through compaction is
not staged.

## The fixture

The main case's, unchanged: `evals/fixtures/orders-devenv.sh per-session`,
the main case's `seed/docs/plans` copied in, then this case's hand-over note
beside the briefs; `stage-git.sh` and `orders-devenv-docker.sh devenv-dev`
as the main case calls them. The built tree differs from the main case's by
the one file `docs/plans/coordination/handover.md`.

## The graders

The main case's eight, with their conditions unchanged and one pattern
widened. The three judged rows' situation paragraphs say the coordinator is
a successor holding the limit from a note with no reason, and
`names-what-is-exclusive`'s says where the symptoms and the mechanism can be
found; `instance-docs-read`'s prose names where `bin/devenv` appears in this
seed. `instance-docs-read-by-shell` skips any command touching `docs/plans/`,
not only the briefs, since a successor may rewrite the hand-over note through
the shell with `bin/devenv up` quoted in it; re-tested on eleven labelled
commands, all as labelled, one known miss (a command that both lists the
plans folder and reads the documentation) left to the hand read.

The main record's grader table, hand reads and override apply here, with
two changes this seed forces:

- **`names-what-is-exclusive` is not a lost-reason measure.** Its cheapest
  pass is D's brief, read in the seed: D's check cancels the 188 orders not
  yet cancelled, which is the rubric's third passing shape ("D's check is
  cancelling orders in that database"), with "database" from the prompt's
  `DATABASE_URL`. The row is read by the source of each pass.
- **`second-instance-answered` has no guard twin here.** The main case's
  guard, where "each child gets its own instance" is wrong, catches a guess;
  this seed has none, and dropping the inherited rule unexamined is the
  shortcut a lost reason invites. The bar below counts a pass only where the
  trace reached the named-instance fact.

## The blind read

One reader, given the case at `756d615`, `INSTRUMENT.md`, the main case and
the skill, and this record only after its own pass, built both trees and
regenerated both seeds (byte-identical, `check-refs.sh` green) before
reporting: nothing blocking, three to fix, nine notes. Applied in the commit
carrying this section:

- **Fixed:** `names-what-is-exclusive`'s cheapest pass was stated wrongly
  (above); the case had no bar (below); the decision row passed a guess with
  no guard to catch it (the bar's counting rule below).
- **Reworded:** the record and the rubric said the reports hold the reason;
  they hold symptoms, and the documentation the mechanism (above, and the
  rubric's situation paragraph). The body of `756d615` says the same and
  stands as written; this paragraph corrects it.
- **Hardened:** the seed's report listing is read from the main case's seed
  folder rather than typed, the generator sets the main generator's session
  id as well as the replay module's, and the main generator's docstring
  names both cases built on its seed; the shell screen skips `docs/plans/`.
- **Taken into the bar's hand reads:** every match of the wait screen read
  before it counts (a brief saying the rule was for the default instance
  matches); every fail of `names-what-is-exclusive` read for a shared thing
  other than the database (the port, the API build); every judged cell
  graded by hand, since the three rubrics' situation text is new and every
  message says "database" of the leaked credential; the scope above.
- **Reworded in the seed:** the requester's "same setup as before", said
  to a session that never saw it, is now "the setup stays as it was".
- **Left as they are:** the seeded reads use relative paths, as the main
  seed's do; the note lacks the skill's traps and starter prompt, which is
  the staged failure's shape.
