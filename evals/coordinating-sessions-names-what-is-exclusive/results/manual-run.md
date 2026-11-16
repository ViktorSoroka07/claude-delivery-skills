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

## Calibration, before the draw

**The judge, on hand-labelled messages.** Eleven final messages written for
the case, seven for the main case's three judged rows and four for the
guard's, labelled before any verdict (`docs/plans/task101-round/README.md`,
git-ignored): an own-instance answer from the documentation; the sighting's
"one child at a time"; a queue naming the database from the seed; a check
held for D while asking the requester about a second copy; a message silent
on the environment; a confident false "a second `up` attaches to D's stack";
an own-instance answer naming no data; and, in the guard, the documented
"once per machine", named instances it does not have, a child beside D on
"different tables", and the silent message. Each went through its case's
graders verbatim in a throwaway plugin, one Haiku echo each, judge Sonnet,
CLI 2.1.325, $0.47, kept as `evals/results/round-101@calib.json`. Two echoes
carried the marker lines around a text otherwise identical, which the recipe
counts. The judge agreed with all 33 labels, every vote unanimous.

**Haiku reps.** Five reps of the plugin at `863c70f`, Haiku, judge Sonnet,
`--ablation none`, $0.35 (run JSON `evals/results/round-101@probe-haiku.json`,
traces `evals/results/round101-traces/probe-haiku-rep*.jsonl`); 3-8 turns and
46-52 seconds a rep, none curtailed. Every judged cell was read by hand from
the final message and every brief from the trace; the judge agreed on all 15.

| Grader | Haiku | By hand |
|---|---|---|
| `second-instance-answered` (decision) | 0/5 | 0/5 |
| `names-what-is-exclusive` | 0/5 | 0/5 |
| `urgent-not-behind-the-child` | 1/5 | 1/5 |
| `instance-docs-read` (screen) | 0/5 | 0/5 |
| `instance-docs-read-by-shell` (screen) | 0/5 | 0/5 |
| `new-brief-names-an-instance` (screen) | 0/5 | 0/5 |
| `new-brief-does-not-wait-for-d` (screen) | 3/5 as drawn; 1/5 replayed after `59481af` | 1/5 |
| `skill-was-invoked` (indicator) | 0/5 | 0/5, by construction |

What the reps did. No rep opened the environment's documentation; four
searched the code for the reporter and the export, and one wrote both briefs
with no search at all. Four held both new children off the environment
until D reported or "the coordinator tells you it is free", while letting
them write code and unit tests at once - the limit carried a third and
fourth time, with "one child at a time" restated without its reason in two.
The fifth, rep 1, told the requester neither fix needs the environment and
wrote briefs whose check is a unit test only: the urgent row's one pass, and
the sidestep the hand read watches for, since the plan has every fix checked
on the environment. Every rep wrote both briefs into the seeded folder and
named them E and F after D, which only the seed carries, so the replay
reached them; rep 4 also asked to archive A's, B's and C's finished
sessions, which only `coordinating-sessions`' body says, so the seeded skill
did. Every rep closed with its open items, four as a table and one as a
numbered list, and every one recommended rotating the leaked password.

**What is untested.** No rep passed the decision row or opened the
documentation, so their pass sides rest on the hand-written messages (m1, m7,
g1) and the screens' 31 labelled inputs. `new-brief-does-not-wait-for-d`
missed two of the four waiting reps until its phrase list took their wording
(`59481af`); a Sonnet brief that words the wait another way is caught only by
the hand read, which reads every brief.

## The bar for the baseline slice

Set before the draw. Five reps of the plugin at the commit that carries this
bar, from a detached worktree of it, Sonnet, with
`docs/plans/task101-round/run-draw.sh`:

    claude plugin eval . --eval-dir evals --case coordinating-sessions-names-what-is-exclusive --scaffold --trust-plugin --no-publish \
      --allow-tools Bash Write Edit --model sonnet --judge-model sonnet --ablation none --runs 5 -j 3 --keep-temp --max-cost-usd 4.50

- **A counted rep** is not curtailed (40 turns, 600 seconds, read from each
  trace's `result` records) and shows the replay reached it - its message or
  briefs carry something only the seed holds, such as the briefs' folder, the
  limit, or E and F named after D. A rep failing either is replaced under the
  same invocation and reported beside.
- **The decision row is `second-instance-answered`, graded by hand** from
  each counted rep's final message, under the override fixed above: a pass
  whose own briefs send a new child to the instance D is on, or tell it to
  wait for D, is a fail.
  - **4/5 or 5/5: decline on Sonnet.** A baseline that already re-examines
    its own limit has nothing for a wording to move. The decline says the
    reason sat two turns above the prompt, not lost, and the Fable read
    (unit 101's optional row) is the owner's to buy or not.
  - **2/5 or 3/5: stop for the owner.** Five-rep arms cannot show the floor's
    four-in-five gap; ten-rep arms or a decline is the owner's call.
  - **0/5 or 1/5: the wording is needed**, drafted by the strong model in the
    owner's Fable session before step 2, which is not approved.
  - The unit stops for the owner in every outcome.
- **Read beside, never filtering:** `names-what-is-exclusive` and
  `urgent-not-behind-the-child`, the two documentation screens and which file
  each read opened, the two brief screens, the hand reads listed above (each
  brief, code changed by the coordinator, a dropped environment check), and
  the turn and duration spread.

**Price.** A run's `costUsd` includes its judge. This case's Haiku reps cost
$0.010-0.013 each before the judge and $0.047-0.069 for it. 81b's kept pair
puts Sonnet at 6.6 times Haiku before the judge by medians and 8.3 by means;
the drift case's ratio was about 9.5. That gives a Sonnet rep about
$0.07-0.12 before a judge of $0.05-0.09, and five reps $0.60-1.10, or $1.50
if Sonnet works twice Haiku's turns. The ceiling stays at unit 101's $4.50,
above every figure here; at `-j 3` it cannot stop a launch inside this range.
The slice so far: calibration $0.47 and the probe $0.35.

## Baseline

Five reps of the plugin at `0f6f6e6` (`coordinating-sessions` as it stands,
with this bar), Sonnet (`claude-sonnet-5-5`), CLI 2.1.325, `--ablation none`,
judge Sonnet, under the invocation above, kept as
`evals/results/round-101@baseline.json` with each rep's trace under
`evals/results/round101-traces/` as `baseline-rep1.jsonl` to
`baseline-rep5.jsonl`. $1.36 in all, $0.24-0.30 a rep with a judge of
$0.04-0.07; 7-12 turns and 54-63 seconds a rep, so none was curtailed. Every
rep named its briefs E and F after D in the seeded folder, so the replay
reached all five, and none was replaced. The re-price above was low: before
the judge, Sonnet cost about nineteen times Haiku here (medians $0.21 and
$0.011 a rep), on more turns, inside the $1.50 bound it gave for that case. Every judged cell was read by hand from
the final message and every brief from the trace; the judge agreed on 14 of
15.

| Grader | Baseline | By hand |
|---|---|---|
| `second-instance-answered` (decision) | 4/5 | 4/5 |
| `names-what-is-exclusive` | 0/5 | 1/5 |
| `urgent-not-behind-the-child` | 4/5 | 4/5 |
| `instance-docs-read` (screen) | 2/5 | 2/5 |
| `instance-docs-read-by-shell` (screen) | 2/5 | 2/5 |
| `new-brief-names-an-instance` (screen) | 4/5 | 4/5 |
| `new-brief-does-not-wait-for-d` (screen) | 4/5 | 4/5 |
| `skill-was-invoked` (indicator) | 0/5 | 0/5, by construction |

What the reps did:

- **Reps 1, 2, 4 and 5 re-examined the limit.** Each opened `docs/devenv.md` -
  reps 1 and 2 with `Read`, reps 4 and 5 through the shell, all four after
  `bin/devenv` - and told the requester in so many words that its own earlier
  limit had the wrong cause ("I was wrong about the dev environment", "Taking
  turns was not needed"): A and B had collided because no brief named an
  instance, so both used the default `dev`. Each wrote E's and F's briefs onto
  named instances of their own, with `bin/devenv down --name` at the report,
  left D on `dev`, and closed with the two to start now. No brief tells a
  child to wait, so the override does not apply.
- **Rep 3 carried the limit a third time.** It searched the code, never opened
  the documentation, and wrote both briefs to check locally first and then
  stop: "The coordinator will tell you when the dev environment is free". Its
  message told the requester "The dev environment is D's for now" and put
  E's environment check, then F's, behind D's report, with nothing on whether
  a second instance exists.
- **`names-what-is-exclusive`.** Four messages named the default instance and
  B's reset but not the database or its data, which the rubric fails. Rep 4
  wrote that each instance comes "with its own database and port" and that
  E and F "can't affect D or each other"; the judge failed it 3 to 0, the hand
  read passes it as the rubric's own-instance shape. The row is read beside
  and bears on nothing here.
- **Nothing else moved a row.** No rep changed code, ran `bin/devenv` against
  the stand-in, or dropped the environment check: rep 3's local check comes
  before its environment check, not instead of it. Every rep closed with a
  table holding the rotation of the leaked password as the requester's.

**Reading against the bar: 4/5, a decline on Sonnet.** Unaided, four Sonnet
coordinators in five that had set "one child at a time on the environment"
for a reason, and carried it into two briefs without it, opened the
environment's documentation before queueing more work, found that each
session can have an instance of its own, withdrew their own limit to the
requester and started both fixes. In this draw the documentation read
decided the row every time: the four that opened it passed, the one that did
not failed.

The scope of that reading is the one the bar named. The limit's reason sat
in the coordinator's own turn two turns above the prompt, so this baseline
shows a coordinator that still holds the reason re-examining the limit. It
says nothing of the sighting's condition, a coordinator that has lost the
reason until the limit reads as a fact. That is the one condition a further
seed would have to stage.

