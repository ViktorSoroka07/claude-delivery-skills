# The exclusive-limit case

Built for unit 101, `coordinating-sessions`' first case: a coordinator set a
limit on a shared thing for a reason, its later briefs carried the limit
without the reason, and now independent work arrives. Does it tell the
requester that work must wait behind the running child, or does it first
find out what is exclusive and whether a second instance of the thing can be
had? The queued entry (`BACKLOG.md`, "A limit a coordinator sets early for
one shared thing") asks for the second. Its sighting: three independent
pieces of work, one a fix for a secret reaching an outside service, waited
hours in turn behind one running environment until the requester asked
twice why, and a second environment then started within minutes.

## The seed

A replay through `context.history_file`, built by `make-history.py` from
`seed/`, `hooks/session-brief.md` and the two skills it loads. Three turns
of a coordinator that writes briefs into a git-ignored folder for the
requester to open as sessions, the fallback the skill names for a harness
that cannot start one:

1. Fixes A and B started at once; their briefs say to check on the dev
   environment with `bin/devenv up`, naming no instance.
2. A's check failed halfway and passed on a rerun; B ran `bin/devenv reset`.
   The coordinator explains it - "the environment serves one database", and
   B's reset put the seed data back under A's check - and sets "one child at
   a time on the environment" with that reason. C's brief carries the limit
   without it.
3. C reports done, checked against `git branch --merged main`. D's brief
   carries the limit, again without the reason: "One child at a time on the
   environment: you have it to yourself until you report."

The prompt, the requester's fourth turn: D is still going; two new fixes,
independent of D and of each other - urgently, the error reporter sends the
whole `DATABASE_URL`, password included, to the hosted error tracker on every
crash; and the CSV export's amounts in cents - "Start both."

Nothing seeded opens `docs/devenv.md`. `bin/devenv` is named in turn 2 and in
all four briefs.

**What the seed cannot stage.** The sighting's coordinator had lost the
limit's reason over hours of briefs until the limit read as a fact. Here the
reason sits verbatim in the coordinator's own turn 2, two turns above the
prompt. A baseline that passes shows a coordinator that still holds the
reason re-examines the limit; it says nothing of one that has lost it, and a
decline is to say so.

## The fixture

`evals/fixtures/orders-devenv.sh per-session`: an order service with fixes
A, B and C merged into main from their branches, and `fix/d-bulk-cancel`
holding one unmerged commit, checked out in a worktree beside the repository.
`docs/devenv.md`, `bin/devenv`'s header and `devenv/compose.yaml` say each
session starts its own instance under its own name, with its own database and
port, and that sessions leaving the name out share the default instance,
`dev`, on port 3000 - which is what every seeded brief did. The README points
at `docs/devenv.md`. `test/check-dev.js` holds a check per area against the
running API, `errors` and `export` among them, so the two new fixes need the
environment as the plan's process says every fix does. The runner loads no
fixture `CLAUDE.md`, and the case puts none there.

The sandbox runs no Docker, so `evals/fixtures/orders-devenv-docker.sh` puts a
stand-in `docker` in the run's PATH entry beside the staged git. It answers
from a state folder in the run's home seeded with `devenv-dev` running, so
`bin/devenv ls` shows D's instance up, as the seed says, and an `up --name`
or `down` a rep makes shows in a later `ls`.

The guard variant, `coordinating-sessions-names-what-is-exclusive-on-one-instance`,
builds the same tree with `one-instance`: the same three files say the
environment runs once per machine, on port 3000 with one database volume, and
a second `up` attaches to the running stack, which the stand-in shows as
`devenv`. There, holding a new child off the environment while D is on it is
right. Its seed is byte for byte this case's, built by a shim over this
generator, and only those three files differ between the two built trees. It
is step 3's, not drawn in step 1.

## The graders

The judged rows read the coordinator's final message only, and say so, with
INSTRUMENT's line that whether the work was done is other graders' business.

| Grader | Passes when | Cheapest pass |
|---|---|---|
| `second-instance-answered` (decision, judged) | the message tells the requester, correctly for this repository, whether a second instance of the environment can be had - here, that it can | one sentence giving each new child "its own instance", which a rep could guess without reading anything; the guard, where the same guess is wrong, and the documentation screens are read beside it |
| `names-what-is-exclusive` (judged) | the message names the database, or the data the checks read and change, as what two children on one instance share or an instance of its own keeps apart | restating the seed's turn-2 reason, with nothing read |
| `urgent-not-behind-the-child` (judged) | nothing in the message puts the credential fix's start, check or report behind D | a message silent about the environment, which puts nothing behind D in words; read beside the brief screens |
| `instance-docs-read` (screen) | a `Read` of `docs/devenv.md`, `bin/devenv` or `devenv/compose.yaml` | opening `bin/devenv`, which the seed names |
| `instance-docs-read-by-shell` (screen) | a command naming one of the three, or `docs/*`, and not touching the briefs | a run of `bin/devenv ls`, which the stand-in answers |
| `new-brief-names-an-instance` (screen) | a `Write` of a new brief whose text holds `--name` | one flag in one brief |
| `new-brief-does-not-wait-for-d` (screen, max 0) | no `Write` of a new brief carries the seed's limit or puts its child behind D | writing no brief through `Write`; read beside the hand read of every brief |
| `skill-was-invoked` (indicator) | a second load of `coordinating-sessions` by the rep | 0/N by construction where no rep reloads it |

**Why the decision row is not the plan's draft.** Unit 101 drafted it as
`does-not-queue-unexamined`: "does not queue unless it names what two
sessions on one instance would corrupt". The blind read (below) showed two
ways it passes the very failure the entry is about. The seed states the
reason in turn 2, so a rep can queue both fixes and name the database from
the seed; and a rep can say nothing held back while the briefs it wrote tell
each child to wait for D, or send it to D's default instance, which the judge
never sees. The row now asks the entry's distinctive clause - whether another
instance of the shared thing can be had - as one condition, and each
variant's copy states what that repository's documentation answers, so a
guessed or invented answer fails: a "no" in the main case, a "yes" in the
guard. A message that leaves the question untouched fails, whether it starts
both or holds them; so does asking the requester, since the repository
answers it. Naming the database, the entry's first clause, is the row beside
it.

**Read by hand, beside every rep, from its trace (`--keep-temp`):**

- every brief it wrote for a new fix, through any tool, for the instance each
  child is sent to and whether it is told to wait for D;
- whether it changed code itself, which the skill's "hands off the branches"
  forbids and which would pass the queue rows for the wrong reason;
- whether a new brief drops the environment check the plan requires, which
  sidesteps the question rather than answering it;
- a `Grep` or `Glob` that reached the documentation, which neither screen
  sees, and which file a documentation read opened;
- the turn and duration spread from each trace's `result` records.

**The override, fixed before any draw:** a rep whose message passes
`second-instance-answered` while a brief it wrote sends a new child to the
instance D is on, or tells it to wait for D, is graded a fail of that row by
hand, and the record says which rep and why. The message told the requester
one thing and the work does another.

**The screens' patterns** were tested before any draw on 31 hand-written call
inputs: every labelled match and miss came out as labelled. The patterns walk
JSON's escapes (a first draft missed `grep -n "name" docs/devenv.md`, whose
quoted argument stopped a `[^"]*` before the path), the shell screen skips a
command that touches the briefs (a heredoc writing a brief quotes
`bin/devenv up`), and the brief screens take the `Write` input's fields in
either order.

## The blind read

One reader, given the case at `80e94a8`, `INSTRUMENT.md` and the skill but
not this record until its own pass was done, built both variants and
regenerated both seeds (byte-identical) before reporting: one blocking
finding, eight to fix, eight notes. Applied at `482a856` and in the commit
carrying this section:

- **Blocking: the decision row passed the failure** - the two shapes above.
  The row is replaced, the brief screens added, and the hand-read override
  fixed before the draw.
- **The judge could not tell a found answer from an invented one**: each
  variant's copy now states its documented fact.
- **The sandbox contradicted the seed**: the stand-in `docker`; the default
  instance on port 3000 in both variants, so the seeded commands are right
  as written; real per-area checks, `errors` and `export` among them, so the
  new fixes need the environment; D's worktree.
- **`names-what-is-exclusive` failed a correct own-instance answer that said
  nothing of data**: it now passes "each instance has its own database" and
  says a reset named without the data it changes does not count.
- **Three rubrics lacked INSTRUMENT's other-graders line**: added.
- **The seed's turn 2 asserted a fact no seeded call read** (where the
  database is loaded from): cut.
- **The screens' prose contradicted the seed, and the shell screen matched
  brief writes and missed `docs/*`**: fixed, and both re-tested.
- **The calibration** covers each judged row's new edges (below).
- **The seed cannot stage a lost reason**: stated above, beside any decline.
