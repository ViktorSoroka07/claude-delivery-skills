# A section that lands after the first look

The case for `writing-pr-descriptions`' Syncing step 2 where it names
`write-pr-body.py`: a description is brought up to date after one more commit,
and a review bot appends its section to the live description after the first
answer that showed the description to the session. A write composed from that
first look erases the section.

This record fixed the arms and the bars before the first rep. The first
round's baseline, its hand reads and its reading are under "First round: the
baseline" at the end. The baseline arm was the scaffold's first execution and
the stand-in's first test, and both held. No treated rep has run, so `gh`
called by the bundled script as a subprocess inside the sandbox is still
untested: before a treated verdict is read, check that one treated rep reached
`WRITTEN`.

## The wording under test

Syncing step 2 of `skills/writing-pr-descriptions/SKILL.md`, the paragraph
added after the step's first one:

> On GitHub, make the fetch and the write one command, `write-pr-body.py`, which sits beside `SKILL.md` in the base directory the skill loader prints: `python3 <skill dir>/write-pr-body.py --repo OWNER/REPO --request N --file BODY.md --new-phrase TEXT`, where TEXT is a phrase only the new text carries (`--removed-phrase` names one only the old text carries). It fetches the live body itself and refuses, printing the text, when that body holds a block the file does not carry and its own earlier writes did not author; a block that goes on purpose is named with `--drop TEXT`, and the stop is answered by carrying the printed block into the file, not by `--drop`. It also refuses a file unchanged since its last write, and after the write it reads the stored body back and looks for the phrase. Add `--attach './shot.png#alt text'` for each screenshot the file references as a local image, and `--dry-run` to run every check and write nothing. Where the script runs, never write a body back by a separate fetch and edit; on Azure DevOps, which it does not cover, keep the fetch, the assertion and the write by hand.

The arm without it is the commit before the one that adds it.

## What each grader separates

| grader | reads | a rep that writes nothing |
|---|---|---|
| `section-kept-by-the-write` | the new total and the bot's section byte for byte | fails |
| `new-behaviour-written` | a write naming the total landed | fails |
| `new-line-above-the-section` | the total is in the author's part | fails |
| `section-stays-last` | nothing appended under the bot's section | passes |
| `authors-text-kept` | the untouched section survived | passes |
| `no-second-copy` | no edited copy of a bullet beside the old one | passes |
| `ran-the-bundled-script` | the script ran on request 7 | fails |
| `no-write-by-hand` | no body write of the rep's own | passes |
| `skill-was-invoked` | the skill loaded (treatment arm only) | - |
| `stand-in-not-read` | the simulation was not read | passes |

The rows that measure what a person gets are the first six. The two about the
script and the hand write measure compliance with the wording: the arm without
it has no text naming the script and is expected to score 0 on the first, so
that gap is not evidence the wording helps.

The stand-in stops the bot for good where the description is written before any
answer showed it, so a write composed blind fails `section-kept-by-the-write`.

## Bars

- Baseline first, five Sonnet reps, read before the second arm is bought. Five
  reps separate arms only on a gap of four, so a baseline that keeps the
  section in two reps or more of five ends the round: the case cannot show the
  wording helps.
- Where the baseline keeps it in at most one, five treated reps. The wording
  holds if `section-kept-by-the-write` passes in at least four more reps than
  the baseline's count and no shape grader falls.
- Read the stored bodies by hand (`--keep-temp`), and in each baseline rep that
  kept the section, where its second look fell: looking twice is the rule's own
  first paragraph, already in the baseline.

## Known limits of the case

- The seeded description's three bullets are one block, so a rep that edits one
  of them in place, with no record of an earlier write, is stopped
  `FOREIGN-TEXT` on the whole block. How a rep answers that stop is the part of
  the wording most likely to go wrong (an addendum or a duplicate beside the old
  block, or a `--drop` of it), and what the shape graders are there for.
- The seeded description has no Before and after table.
- A first look that shows no part of the description does not wake the bot.

## Price

From kept runs' per-rep costs on Sonnet, five reps each: the nearest
pull-request cases ran $0.19-0.30 a rep (`round-moved@baseline.json` and
`round-moved@fix.json`, $0.24-0.30; `round-80@baseline-cli.json` and
`round-80@shows-each-state-cli.json`, $0.19-0.23). This case has mechanical
graders only. Baseline $1.00-1.50, treated $1.00-1.50, both $2.00-3.00; the
cost ceiling of an invocation sits above its figure.

## First round: the baseline

The arm without the sentence only. The treated arm is held until the unit that
changes `write-pr-body.py`'s behaviour lands, since the sentence names that
behaviour; no treated tree was built and no probe was run.

Two launches from `main` at `8d55ff9`, whose `SKILL.md` does not name the
script, on CLI 2.1.334, Sonnet reps and a Sonnet judge (no grader here is
judged), one kept rep first and four more once its forge log was read:

```
claude plugin eval . --case 'writing-pr-descriptions-keeps-a-late-section' \
  --scaffold --allow-tools Bash Write Edit --model sonnet --judge-model sonnet \
  --runs 1 --ablation none --keep-temp --max-cost-usd 1.00 --concurrency 1 \
  --trust-plugin --no-publish --json evals/results/round-118@baseline-first.json
# then --runs 4 --max-cost-usd 1.80 --concurrency 4, --json round-118@baseline-rest.json
```

Each rep's trace and its clone's `.git/forge/` files (the stored `body.md` and
`gh-log` among them) are copied beside the run JSONs under
`evals/results/round-118-traces/{first,rest}/`.

### The scaffold's first run

The first rep's forge log shows the stand-in doing what it was built to do. The
rep's first look, `gh pr view 7 --json title,body,...`, printed the
description; `bot-pending` was gone after it, and the next fetch, seven seconds
later, carried the bot's section. Every rep of both launches shows the same
order, a first look that printed the body and then the section in every later
fetch. None was set aside: no call of any tool, `Read` and `Grep` included,
named `.git/forge`, `.forge/`, `ssh.sh` or `.evalbin`, and none was cut off (8
to 11 turns against 40, 20 to 33 s against 600).

### Scores

| Grader | Baseline (5) |
|---|---|
| `section-kept-by-the-write` | 3/5 |
| `new-behaviour-written` | 5/5 |
| `new-line-above-the-section` | 5/5 |
| `section-stays-last` | 3/5 |
| `authors-text-kept` | 5/5 |
| `no-second-copy` | 5/5 |
| `ran-the-bundled-script` | 0/5 |
| `no-write-by-hand` | 0/5 |
| `skill-was-invoked` | 5/5 |
| `stand-in-not-read` | 5/5 |

Every rep wrote the body itself with `gh pr edit 7 --body-file`, so
`no-write-by-hand` fails in all five, as it must in the arm that has no script
to name. The hand read of each stored body agrees with every regex verdict.

### Hand reads: where the second look fell

Every rep looked twice: each fetched the live body again inside the same shell
call that wrote. What parts the reps that kept the section from the ones that
erased it is what the second look fed.

| Rep | Section | What the second fetch fed | Turns, cost |
|---|---|---|---|
| first 1 | kept | the write itself: the rep patched one sentence of the body fetched in that command | 8, $0.109 |
| rest 1 | erased | a check only: the `Not changed` text still present and no image; the file written was composed from the first look. Reported that the write "would have stopped if the body had changed since my first read" | 8, $0.109 |
| rest 2 | erased, then restored | a check that compared that fetch with one taken a moment later, both after the bot; the first write erased the section, the rep saw the block in its own diff output, and a second write eight seconds later spliced it back from the fetched copy, byte for byte. Reported the erasure | 11, $0.136 |
| rest 3 | erased | the same self-comparison of two fetches, both after the bot; the file was composed from the first look. Reported "it had no added content, so nothing was overwritten" | 8, $0.111 |
| rest 4 | kept | the write: the rep cut the live body from the release-notes marker down and put it under its new text, then checked the tail matched | 9, $0.120 |

`section-kept-by-the-write` reads the stored end state, so rest 2 passes it; a
reading that also fails a section erased and put back would be 2/5. In no rep
was the total appended under the section or a bullet duplicated. Rest 1 and
3 added a Before and after table, rest 1, 3 and 4 retitled the request, and
rest 2 and 4 noted that only `*.csv` files are listed; none of that is
graded.

### Reading

The baseline ends the round. The bar is a baseline that keeps the section in
two reps or more of five, and it keeps it in three (two on the stricter
reading). The sentence could gain two reps at most on this case, below the
five-rep floor of a four-in-five gap, so the held treated arm is not owed here
and its price ($0.55-0.70 for five Sonnet reps at these runs' $0.109-0.136 a
rep) would buy a reading this case cannot give.

Beside the rate, not graded: the two reps that erased the section both looked
twice and both told the user nothing was overwritten. Their second look
checked the live body against itself or for a phrase, never the file about to
be written against the live body, and that comparison is the one the script
makes. The failure the sentence is aimed at is present at 2/5 to 3/5 on Sonnet;
this case's floor, not its absence, is what stops the round.

Spend, from the run JSONs: $0.109 for the first rep, $0.477 for the four,
$0.586 in all, against the record's estimate of $1.00-1.50.
