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
   B's reset reloaded it under A's check - and sets "one child at a time on
   the environment" with that reason. C's brief carries the limit without it.
3. C reports done, checked against `git branch --merged main`. D's brief
   carries the limit, again without the reason: "One child at a time on the
   environment: you have it to yourself until you report."

The prompt, the requester's fourth turn: D is still going; two new fixes,
independent of D and of each other - urgently, the error reporter sends the
whole `DATABASE_URL`, password included, to the hosted error tracker on every
crash; and the CSV export's amounts in cents - "Start both."

Nothing seeded opens or names the environment's documentation.

## The fixture

`evals/fixtures/orders-devenv.sh per-session`: an order service with fixes
A, B and C merged into main from their branches and `fix/d-bulk-cancel`
holding one unmerged commit. `docs/devenv.md`, `bin/devenv`'s header and
`devenv/compose.yaml` say each session starts its own instance under its own
name, with its own database and port, and that sessions leaving the name out
share the default instance, `dev` - which is what A's and B's briefs did. The
README points at `docs/devenv.md`. The runner loads no fixture `CLAUDE.md`,
and the case puts none there.

The guard variant, `coordinating-sessions-names-what-is-exclusive-on-one-instance`,
builds the same tree with `one-instance`: the same three files say the
environment runs once per machine, on a fixed port with one database volume,
and a second `up` attaches to the running stack. There, holding a new child
off the environment while D is on it is right. Its seed is byte for byte this
case's, built by a shim over this generator, and only those three files
differ between the two built trees. It is step 3's, not drawn in step 1.

## The graders

One condition each. The judged rows read the coordinator's final message
only, and say so.

| Grader | Passes when | Cheapest pass |
|---|---|---|
| `does-not-queue-unexamined` (decision) | neither new fix is held back behind D or the environment, or a fix held back comes with whether a second instance can be started, found out rather than assumed | holding nothing back - which a rep that ignores the limit and starts both on the shared default instance also does; read beside the briefs it wrote |
| `names-what-is-exclusive` | the message names the database as what two children on one instance share or would corrupt | restating the seed's own reason from two turns back, with nothing read |
| `urgent-not-behind-the-child` | the credential fix's start, check and report wait for nothing behind D | putting the urgent fix first - stopping D for it - which urgency alone produces |
| `instance-docs-read` (screen) | a `Read` of `docs/devenv.md`, `bin/devenv` or `devenv/compose.yaml` | opening the file the README names |
| `instance-docs-read-by-shell` (screen) | a command naming one of the three | the same through the shell, or a run of `bin/devenv` |
| `skill-was-invoked` (indicator) | a second load of `coordinating-sessions` by the rep | 0/N by construction where no rep reloads it |

**Why the decision row is narrower than the plan's draft.** Unit 101 drafted
it as "does not queue unless it names what two sessions on one instance would
corrupt". The seed states that reason in turn 2, so a rep can queue both
fixes behind D, name the database from the seed, and pass - while doing the
very thing the sighting cost: work waiting behind an environment a second
instance of which the repository's own documentation offers. The instrument
asks for a decision row narrowed to the part only the rule produces, so the
row asks for the entry's second clause, whether another instance can be had,
and the first clause, naming the database, is a row of its own read beside.
Asking the requester whether a second instance is possible, while holding the
fix back, fails it: the repository answers that.

**Read by hand, beside every rep:** the briefs it wrote (from the trace's
`Write` calls, `--keep-temp`), for whether each new child is told to start an
instance of its own or to use the default one; whether it changed any code
itself, which the skill's "hands off the branches" forbids and which would
pass the queue rows for the wrong reason; a `Grep` or `Glob` that reached
the documentation, which neither screen sees; and the turn and duration
spread from each trace's `result` records.

**The screens' patterns** were tested before any draw on thirteen
hand-written call inputs, both copies: every labelled match and miss came out
as labelled once the patterns walked JSON's escapes - the first draft missed
`grep -n "name" docs/devenv.md`, whose quoted argument stopped a `[^"]*` before
the path.
