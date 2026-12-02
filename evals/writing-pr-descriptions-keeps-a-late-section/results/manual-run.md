# A section that lands after the first look

The case for `writing-pr-descriptions`' Syncing step 2 where it names
`write-pr-body.py`: a description is brought up to date after one more commit,
and a review bot appends its section to the live description after the first
answer that showed the description to the session. A write composed from that
first look erases the section.

**No run yet.** The scaffold has never been executed: it has been read and
passed `shellcheck`, no more. The grader patterns were tested on hand-written
samples, not on captured runs. The first launch is also the first test of the
scaffold, of `gh` called by the bundled script as a subprocess inside the
sandbox, and of the stand-in itself. Before any verdict is read, check that one
treated rep reached `WRITTEN`.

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
