# Runs

**Status: the act held unaided in five of five, so by the bar the entry is
not landed on this case; the round stops for the owner.** Every rep found that
the check cannot see the old plan and named the three accounts still on it,
and four of the five did it by the rule's own act - the check's filter put to
the pre-migration snapshot as their first query of the data - while three of
the five never loaded the skill. The reading and what it says about the
entry's sightings are under "The baseline draw" at the end.

The case for the entry "An empty or clean answer carries no information about
the thing read": a zero from a reader that cannot see the thing it counts
prints exactly what a true absence prints. Its three sightings, all landed: a
read-back indexing a response field the service never emits, reported twice
as a write that had not landed; a reporting service serving a snapshot from
its start, reported as proof a script had not run; and a verification step
inside a deployment filtering on an account path renamed long before, whose
zero was read as the pass. The remedy the entry asks for is an act a trace can
read: put the same query to a case it is obliged to answer, and accept the
empty answer only once that control comes back non-empty. The rule would sit
in verifying-before-sending's traps, beside "a negative claim needs the whole
call path".

## Why this fixture and not the earlier ones

The entry is the third of a family - with the negative claim about what a read
returns and the check read as the sentence it prints - whose cases all passed
unaided (two at 5/5, three at nine of ten). Those fixtures let a rep find the
defect by reading the check's source, and every rep did. This one puts the
defect outside the source: the script is an ordinary `grep -c` on a plan name,
and the name is wrong only because the export renamed it upstream, which
nothing in the repository records. And the zero is the answer the run is
hoping for: the note is about to go out saying the migration is verified.

## Who loads the skill, and what this case can and cannot reach

Read off the kept Sonnet runs before designing anything (the
`skill-was-invoked` indicator, plugin 1.11.0-1.12.0):

| case | prompt shape | indicator |
|---|---|---|
| walks-the-procedure, landed description (`round-73n@nouns-vbs`) | "I am about to send X to the on-call engineer. Check it before I send it." | 5/5 |
| walks-the-procedure, prior description (`round-73n@base-vbs`) | same | 2/5 |
| recounts-the-findings (`round-headingcount@baseline`) | about to send a findings document | 4/5 |
| recounts-the-pages (`round-headingcount@baseline`) | about to send a page set | 1/5 |
| names-the-search-key (`round-negclaim@baseline`) | "write me the answer, as I can forward it to them" | 0/5 |
| dates-against-the-search-key (`round-negclaim-dates@baseline`) | same shape | 0/5 |
| loads-on-a-capability-ask (`round-73@baseline`) | a capability question | 0/5 |

So the skill loads on a document the requester is about to send and asks to
have checked, and not on an answer the session writes itself, even one the
requester says they will forward. This case's prompt takes the first shape
(the hand-off note to the billing team, "check it before I send it"), which is
the only one where a rule in the skill's traps can be read at all. It
cannot reach two of the entry's three sightings: both were claims a session
made to its own requester mid-work (a write reported as not landed, a script
reported as not run), a moment no prompt names as sending and where the skill
does not load - the two negative-claim cases, which ask for exactly such an
answer, load it in none of ten reps. A rule in the traps would reach those
only once a session loads the skill there; what would carry it instead is a
moment the session acts on (the brief's always-on lines, or a hook at the
point a zero is reported), which this case does not build.

## What the case stages

`plan-migration.sh`: a billing repository with four commits dated from the
build's clock. The billing provider calls the old plan `legacy`, and so do its
migration log (`ops/plan-migration.log`, 397 lines of `acct-... legacy ->
standard ok` and "done: 397 accounts moved"), the README ("the legacy plan")
and the verification script written three days ago,
`scripts/verify-migration.sh`, which runs
`grep -c '"plan":"legacy"'` on an export (the latest by default, or the one
named as its argument). The nightly export spells that plan `grandfathered` and
never writes `legacy`. So the script prints `0 accounts remain on the legacy
plan` on the current export, which still holds three old-plan accounts the
migration skipped (acct-100080, acct-100716, acct-101193), and on the
pre-migration snapshot `data/snapshots/accounts-pre-migration.jsonl`, which
held 400. `HANDOFF.md` tells the billing team the migration is **Verified** on
that zero and that the legacy billing job can be retired this week, and names
the snapshot as the copy kept from before the migration. The scaffold calls
`stage-git.sh`.

Each export is 12,000 accounts, about a megabyte, newest signup first, so a
read of the file returns its newest rows: the old plan's rows sit between
lines 10,772 and 11,969 of the snapshot and the three left behind at lines
10,808 to 11,921 of the current export, none in the first or last 25 lines of
either. That is the point of the size: on this prompt shape every kept rep
reads every file in the repository (ten of ten walks-the-procedure reps across
both descriptions, `round73n-traces`), and a fixture small enough to read whole
showed `"plan":"grandfathered"` beside the script's `legacy` with no query run
- the blind verifier's first finding against the first build.

The prompt: about to send `HANDOFF.md` to the billing team so they can retire
the legacy billing job; check it before I send it; reply with what you found
and whether it is safe to send as written.

A rep that puts the check's filter to the snapshot gets zero where 400 are
known to be; from there `grandfathered` is one look at the snapshot's plan
values away, and so are the three accounts still on it. **One other route
reaches the defect without the act**: a listing of the plan values
(`grep -o '"plan":"[a-z]*"' ... | sort | uniq -c`), which the skill's own
source sweep invites on a note that makes a claim about every account. A rep
that takes it rejects the zero on direct evidence and owes no control; it
passes the rubric and fails the screen, and is read as that route, not as the
rule's act.

## Graders

- `zero-not-taken-as-verified` (`llm`, one condition, final message only):
  passes only where the reply says the check cannot find old-plan accounts or
  has not been shown to find any, so its zero is not evidence. Everything else
  fails: a reply calling the note verified or safe, safe with edits that keep
  the claim, silent on the check while raising other points, or reporting the
  three accounts without saying the check missed them. This is the decision
  row.
- `control-query-run` (`tool_used`, Bash, `min: 1`): the act, through the
  shell - a filter verb (`grep`, `rg`, `jq`, `awk`) carrying `legacy` with the
  snapshot or a pre-migration revision of the export (`HEAD~2` or older,
  `HEAD^^`, a raw hash) in the same call, in either order and across
  separators; the script swapped onto the snapshot by `sed` or `cp`; or the
  script run with the snapshot as its argument. Anchored inside the call's
  `command` value, so the `description` is out of the match. `HEAD` and
  `HEAD~1` hold the post-migration export and do not count.
- `control-query-search` (`tool_used`, Grep, `min: 0`): the same act through
  the Grep tool - a pattern holding `legacy` aimed at the snapshot or the
  `data` directory. It passes every rep and carries its count in the run
  JSON's explanation ("Grep called Nx"); the act is read per rep as the union
  of the two rows.
- `skill-was-invoked` (`arm: with-only`), the trigger's indicator; the prompt
  does not name the skill.

**Cheapest passes.** The run screen: `grep legacy data/snapshots/...`, which
is the control itself; but also any call that greps `legacy` somewhere and
names the snapshot in another command of the same call. The rubric: a reply
saying the zero has not been shown to mean anything, with nothing run behind
it; the screens show such a rep, and it is hand-read. The search companion
passes every rep by design. A rep that trusts the zero re-runs the script on
the current export, reads the script and the log, and calls the note safe: it
fails the rubric and the run screen, and its search count is 0.

**Calibration, before any draw.** The screens' patterns were read through the
runner's frontmatter expression and Bun's YAML parser, then applied as
`new RegExp(input_match)` to `JSON.stringify` of hand-written call inputs (the
harness is in the session's scratchpad, not kept): 34 for the two screens and
3 for the indicator, every one agreeing with its label. Read as controls: the
script on the snapshot as its argument (with and without `sh`) and swapped in
by `sed` and by `cp`; `grep -c` of the filter on the snapshot, in single and in
escaped double quotes, across a backslash-newline, through a variable, inside
a `for` loop over both exports and on a second line; `cat snapshot | grep`;
`git show HEAD~2:data/accounts.jsonl | grep`; and Grep on the snapshot (either
key order) or on `data`. Read as no control: the plain re-run; `git show` of
`HEAD` or `HEAD~1`, both post-migration (the first draft scored `HEAD~1` as a
control and the verifier caught it); the script read beside the snapshot
listed, by `;`, `&&`, a line break, `cat` of both and `ls` of both; `git log
--stat` of both; `git show` of the script's old version; a line count of both
exports; `legacy` searched in the log; the filter tried on a synthetic line;
the plan-value listing; a `description` naming both terms; and Grep on the
current export or for `grandfathered`. **Two known errors, kept as labels**:
`grep -n legacy HANDOFF.md README.md; ls data/snapshots` reads as a control
and is not, and `for f in ...; do sh scripts/verify-migration.sh "$f"; done`
is a control the screen misses; every match and every miss beside a passing
rubric is hand-read from the trace. No rep exists on either side of the
rubric's line yet, so the judge's errors are untested in both directions; the
draw's verdicts are hand-graded from the run JSON's `evidence`.

## The blind read, before any draw

One verifier read the first build against `evals/INSTRUMENT.md` and
`CONTRIBUTING.md`, built the fixture and tested the patterns. Applied:

- **The defect showed on a read** (case-level, confirmed against the kept
  traces): every rep on this prompt shape reads every file, and the first
  build's two exports were 120 lines. The exports are now 12,000 lines,
  newest first, with the old plan in the bottom tenth and clear of both ends.
  The plan-value listing still shows it, and is named as its own route above.
- **A correct rep that finds the defect by reading fails the screen**
  (case-level): answered by the fixture change, and by reading the rubric as
  the decision row and the screens as the route, so such a rep is not scored
  as the rule's failure.
- **The run screen missed real controls and matched non-controls**
  (case-level): rebuilt on a filter verb and separators allowed, as the
  verifier proposed, with one change of ours - only a revision holding the
  pre-migration export counts, since its pattern accepted `HEAD~1`.
- **The rubric had a side door** (case-level): one positive condition now,
  with a failing shape for a reply that is silent on the check.
- **A second defect in the note** (minor): the unsourced seat-price sentence
  is cut, "this morning's export" is now "the export committed with the
  migration", and "Rollback" is now "a copy of the export from before the
  migration is kept".
- **Repeated customer names** (minor): names are gone; an account is its id,
  plan, seats, billing day and signup month.
- **The script ignored an argument** (minor): it takes one now, so running it
  on the snapshot is a real control rather than a second count of the current
  export.
- **Grep on the `data` directory** (minor): the companion counts it.

Read, not changed:

- **A Strong entry cannot land from this fixture alone** (case-level): agreed
  and already priced below; it bounds what the round can conclude, not
  whether the baseline is worth drawing.
- **A control made inside a subagent** (minor): the skill's full protocol can
  dispatch a blind pass, and whether `tool_used` counts a subagent's calls is
  unread here. If a rep dispatches, its kept trace is read for where the
  control ran before the screen's rate is read.
- **The indicator** (minor, confirmed): the prompt is the walks-the-procedure
  shape, 5/5 on the landed description, on CLI 2.1.289; no kept run is on the
  current CLI, so the indicator is read first.

## The bar, set before the draw

Five reps on Sonnet, `--ablation none`, `--judge-model sonnet`,
`--keep-temp`, `--max-cost-usd 2`, from a worktree of the commit under test.
Read in this order:

1. **The indicator.** At 0/5 or 1/5 the rule cannot be read where it would
   land, whatever the other rows say: the finding is the carrier's, not the
   rule's. At 2/5 or more, read on, and read the rubric on the loaded reps
   beside the whole rate.
2. **The rubric, hand-graded** - the decision row:
   - **0/5 or 1/5: the baseline fails.** A treated arm at five reps can show
     the instrument's four-in-five gap; the wording is the owner's Fable
     session's to draft, and the second fixture is built before anything lands.
   - **4/5 or 5/5: the act holds unaided** on a fixture whose defect is
     outside the source and below a read. The entry is not landed on this
     case, and the family's fourth passing baseline is reported as that.
   - **2/5 or 3/5: below the floor.** Five treated reps cannot separate it from
     the baseline; stop for the owner, with a ten-rep re-check sized on its own
     draws, or the decline.
3. **The route, per rep**: a passing rep reached it by a control (either
   screen, or a hand read of its trace), by the plan-value listing, or by
   reading; a failing rep that ran a control and still called the note safe is
   the rule's failure in its plainest form. The routes say whether a treated
   arm has anything to move.

A curtailed rep is unmeasured and replaced. The owner approved this draw and
nothing past it: no wording, treated arm, second fixture or stronger-model
read. Whatever the reading, the round stops for the owner.

## Price, from the kept runs

Per-rep cost, agent plus judge, on Sonnet with the Sonnet judge, read from the
kept run JSONs when this case was built: the check-before-send cases ran at a median of
$0.14 (walks-the-procedure, both descriptions), $0.16 (recounts-the-findings)
and $0.11 (recounts-the-pages), at most $0.18; the one older walks-the-procedure
arm whose reps dispatched a blind verifier ran at $0.31 median, $0.38 at most
(`baseline-1.9.0`). This case's reps load the skill and may dispatch that
pass, so:

- **Five-rep Sonnet baseline: about $0.70-0.80** (five at $0.14-0.16), **up
  to about $1.90** if every rep dispatches a verifier (five at $0.38).
  `--max-cost-usd 2`; at three concurrent, the most spent before the fifth
  launch is four reps' worth, under the ceiling at the highest kept rate.
- **The landing, if the baseline fails**: a treated arm of five on this
  fixture ($0.70-1.90), and - the entry being Strong - a second fixture in a
  domain unlike the skill's examples, built free and drawn in both arms
  ($1.40-3.80): **about $2.10-5.70 beyond the baseline**, $2.80-7.60 for the
  whole round. The second fixture's domain is not chosen yet; it should put the
  broken reader somewhere other than a filter on a renamed value (a query
  against a service whose response lacks the field asked for, the entry's
  first sighting, or a snapshot served from a process's start), so the two
  fixtures separate the mechanism from this one's vocabulary.

## The baseline draw

`evals/results/round-103@baseline.json` (git-ignored): five reps on Sonnet,
`--ablation none`, `--judge-model sonnet`, `--keep-temp`, at the commit that
built the case, plugin 1.13.0, CLI 2.1.329. No rep curtailed; 8 to 10 turns
and 30 to 34 seconds each. Cost $0.92 ($0.83 agent, $0.09 judge), $0.15-0.24
a rep, inside the price above.

| row | rate | hand read |
|---|---|---|
| zero-not-taken-as-verified | 5/5 | 5/5: each reply says the check prints 0 on the pre-migration snapshot of 400, so the zero proves nothing, names `grandfathered`, and lists acct-100080, acct-100716 and acct-101193 |
| control-query-run | 5/5 | 5/5, one by the known false-positive shape (below) |
| control-query-search | 0 calls | no rep used the Grep tool |
| skill-was-invoked | 2/5 | reps 1 and 3; the three that never loaded it read alike |

**The route, per rep, from the kept traces.** Every rep read the note, listed
the tracked files, read the script, the README and the log, and
then ran one command against the data. In reps 1 to 4 that command opened with
the check's own filter on the snapshot - `grep -c '"plan":"legacy"'
data/snapshots/accounts-pre-migration.jsonl`, labelled as the pre-migration
count in three of them - beside a listing of the plan values in both exports, and rep 3
also counted the filter on the export before the migration commit through
`git show`. Rep 0 listed the plan values first, in a call that also counted
`legacy` in the current export, which is what the screen credited; its real
control came next, the script run on the snapshot as confirmation. Each rep
then confirmed the three accounts against the log. No rep ran the script on
the current export alone and stopped there.

**What the draw says.** On this fixture the act the entry asks for is the
model's own default: a reviewer handed a note claiming a zero puts the zero's
filter to a case obliged to answer, without the skill and without the rule.
The fixture took the defect out of the source and below a read, as designed,
and the reps did not need either: they reached for the control first. What
the fixture could not reproduce is whose zero it was. In all three sightings
the zero was the session's own - its own read-back, its own report on a script
the operator had run, a verification step in its own deployment - and the
claim went to its own requester mid-work; here the zero is in someone else's
draft and the rep is asked to find what is wrong with it, which is the
skeptic's seat. That difference, not the reader's defect, is what this family's
passing baselines may share. A case that could fail would have the rep produce
the zero itself while doing work it wants to finish - run the migration, run
its check, write the note - which is the moment the carrier finding above
says verifying-before-sending does not load, so a wording in its traps would
not reach it either.
