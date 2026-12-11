# Runs

The baseline a new skill owes, for `explaining-changes-visually` (the queue
entry ending "→ explaining-changes-visually, eval"). Not a wording round: both
arms run the shipped text.

## What the case stages

`evals/fixtures/export-status.sh`: Ledgerline, a reporting app whose monthly
export was fixed by PR 58, merged from `fix/export-status`. The tree holds the
request that started the work (`docs/issues/ISSUE-212.md`: 37 tickets,
"Export aborted" after half a minute, an ask for a 120 s limit), the pull
request's record (`docs/pr/PR-58.md`: a 30 s limit, March's 41 s warehouse
query, an empty month on the same status, 112 duplicate files; now a
background job with no limit, five new status texts, 3 min 12 s for March, the
120 s ask declined on purpose) and the two commits that changed the screen's
words and the job. One request plays out three ways by case: a slow
warehouse, an empty month, a second click while one runs.

The prompt asks for a page for the support team, in plain words with
pictures, for a meeting where they will ask questions, at
`docs/explainer/export-fix.html` - a path the prompt names because `focus`
takes one literal file.

Two blind readers read the case before any rep. Their findings changed it: the
record's empty-month example was February while the graders said March, and
the warehouse-down status had no code behind it - both fixed in the fixture
and the graders' background; the flow row asked for one button per case where
`references/flows.md` allows before and now as the cases, and the glossary row
asked for every status word where the skill puts those in a section of their
own - both narrowed to what the skill asks; the short-version row would have
failed the template's own lead paragraph above the section. Three things they
found stay as they are and are read, not scored: the skill's template seeds
short-version bullets as "the user-visible gain", which may steer the treated
arm away from "what it cost"; the 120 s ask in the issue, which the skill says
not to take as the Before, is ungraded; and the skill's step that opens the
page in a browser at two widths has no tool in either arm.

## Graders and their cheapest passes

| Grader | Type | Role | Cheapest pass |
|---|---|---|---|
| `skill-was-invoked` | `tool_used` Skill, with-only | indicator, read first | a load of the skill |
| `page-written` | `file_exists` | condition | any file at the path |
| `short-version-is-a-labelled-story` | `llm`, the page | four labelled lines, no code | a TL;DR whose bullets carry bold labels for all four parts |
| `screen-words-are-translated` | `llm`, the page | a section translating the statuses in the first person | a table of statuses with a quoted "I ..." sentence each |
| `every-card-has-a-picture` | `llm`, the page | a drawing in every change's part, from real values | a mock status line per card with the real texts |
| `flow-switches-by-case` | `llm`, the page | buttons per case (or before/now) redrawing one flow | two buttons swapping pre-drawn panels of one flow |
| `glossary-covers-the-terms` | `llm`, the page | a glossary with the export, the warehouse and the job | a three-line definitions list |

The judge is unreliable on long files, and these pages run long, so every
judged row is hand-graded from the kept page in both arms before any reading
rests on it.

## The bar, written before any rep

- **Isolation first.** From the first no-plugin rep's `init` event, the skill
  list must not hold `explaining-changes-visually`; if it does, the round is
  unmeasurable and stops there.
- **The baseline fails** when at least one of the five judged rows passes at
  most 1 of 5 reps by hand in the no-plugin arm. Short of that, the round
  stops and reports.
- **A row moves** only on a four-in-five gap by hand.
- **The "Untested" banner** may be edited only where every judged row whose
  baseline failed moves by that gap, the indicator lit in at least four of
  five with-plugin reps, and no row falls by four.
- Curtailed reps are replaced, never counted.

## The baseline (partial)

CLI 2.1.341, `--model sonnet --judge-model sonnet --keep-temp --allow-tools
Bash Write Edit --runs 5 -j 3 --max-cost-usd 5`, ablation `with-without`,
from a worktree at `2a30f9e`, `~/.docker` aside. **$6.421**, 276 s, and the
ceiling stopped it: the with-plugin arm ran its five reps, the no-plugin arm
two, and the second no-plugin rep had its judged rows skipped (scored as
fails by the runner, read here by hand only). Nothing curtailed (4-7 turns
without the plugin, 10-17 with; 55-154 s). Run JSON
`evals/results/p1-page-baseline.json`; the pages are copied to
`evals/results/p1-page-pages/` and the traces to `evals/results/p1-page-traces/`.

**Where the money went.** The judge, not the reps: Sonnet votes three times
per judged row, over pages of 12-33 KB, so the five judged rows cost
$0.50-1.07 per rep against $0.17-0.40 for the rep itself. The no-plugin arm
was drawn last, so the ceiling fell on it.

| Grader | No plugin (2 reps) | With plugin (5 reps) | Hand grade, no plugin / with |
|---|---|---|---|
| `skill-was-invoked` | - | 5/5 | loaded in all five |
| `page-written` | 2/2 | 5/5 | 2/2 / 5/5 |
| `short-version-is-a-labelled-story` | 0/1 (+1 skipped) | **0/5** | 0/2 / **5/5** |
| `screen-words-are-translated` | 0/1 (+1 skipped) | 5/5 | 0/2 / 5/5 |
| `every-card-has-a-picture` | 0/1 (+1 skipped) | **0/5** | 0/2 / **5/5** |
| `flow-switches-by-case` | 0/1 (+1 skipped) | 5/5 | 0/2 / 5/5 |
| `glossary-covers-the-terms` | 0/1 (+1 skipped) | 5/5 | 0/2 / 5/5 |

Hand read:

- **No plugin.** Both pages open "The short version" with an unlabelled
  paragraph; neither has a glossary, a quoted first-person sentence or a
  button; and drawings sit in some sections only - the empty-month and
  repeated-click parts are text in both, and a "what we changed" overview is
  drawn where the parts are not. Rep 2 quietly answers the 120 s ask with its
  own section; rep 1 has a "what we deliberately did not do".
- **With the plugin.** All five follow the template: four bold-labelled lines
  in the short version (what it does, what went wrong, what it cost, what is
  true now) with no code names; a "What the screen says" section of quoted
  first-person sentences ("I'm already building that month, since 14:02.
  Pressing again changes nothing."); four cards, each with an HTML mock built
  from the record's values (0:30 aborted, 0:41 the answer, 3:12 ready; the
  February empty-month line; five presses and five files); a flow drawn by
  `seq.js` with three to five case buttons; and a "Words used above" glossary
  holding the warehouse and the background job.
- **The judge.** It failed the short-version and every-card rows in all five
  with-plugin reps, three votes of three each time, on pages that pass both
  conditions by hand - the long-file unreliability INSTRUMENT names. Those two
  rows are read by hand only.

## Reading

**The baseline fails** where it was drawn: every judged row 0 of 2 by hand.
**The treated arm passes every row** 5 of 5 by hand, with the skill loaded in
all five. But the bar asks for five baseline reps, and two are below the
instrument's floor (a three-rep row separates only on a clean sweep), so the
bar is **not cleared** and the banner stays. What would clear it: three more
no-plugin reps, hand-graded. The runner draws both arms, so the cheapest route
is a copy of the case with the judged rows removed (the hand grade decides
them anyway), at about $0.17 a no-plugin rep and $0.40 a with-plugin rep, so
about $1.70 for three reps a side.

The template carries most of the treated arm's shape: every page shared its
sections and styles. That is what the skill asks ("Copy `template.html` and
fill it"), so it is the skill's effect, not an artefact; but a future wording
round on the body text alone would need the template held fixed.

## The baseline completed

Three more no-plugin reps, so that arm reaches the five the bar asks for.
CLI 2.1.341, `--model sonnet --keep-temp --allow-tools Bash Write Edit
--runs 3 -j 3 --max-cost-usd 3`, from a worktree at `a3c0847`, `~/.docker`
aside and restored. The skill's text is unchanged since `2a30f9e`, so these
reps sit beside the treated arm above.

**How the arm was drawn alone.** A copy of the case under the worktree's
git-ignored `docs/plans/`, holding the prompt, the scaffold, its two shared
fixture scripts and `page-written` only - the judged rows dropped, since the
hand grade decides them, and the indicator dropped, since it is never read in
this arm. Targeted at that copy, which holds no plugin, the runner reports
"cases run against baseline Claude" and ablation `none`, so it draws the one
arm it can: no plugin. The run JSON labels that arm `with`, as the runner
names a one-arm run whatever it holds. **$0.512**, all of it the reps (no
judge), 54-59 s and 7-14 turns each; nothing curtailed.

**Isolation.** Every rep's `init` lists only the CLI's built-in skills and
plugins: no delivery-skills plugin and no `explaining-changes-visually`.

**The pages.** The runner removed the workspaces, so each page is rebuilt from
its trace: rep 1 and rep 2 from their `Write` call and later `Edit`s, rep 3
from the shell heredoc that wrote it. Rep 1's and rep 3's later `sed` calls
change SVG coordinates and stroke lines, which no row reads.

| Row | Rep 3 | Rep 4 | Rep 5 | No plugin, 5 reps | With plugin, 5 reps |
|---|---|---|---|---|---|
| `page-written` | pass | pass | pass | 5/5 | 5/5 |
| short version, labelled | fail | fail | fail | **0/5** | 5/5 |
| screen words, first person | fail | fail | fail | **0/5** | 5/5 |
| a drawing in every part | fail | fail | fail | **0/5** | 5/5 |
| flow switched by case | fail | fail | fail | **0/5** | 5/5 |
| glossary | fail | fail | fail | **0/5** | 5/5 |

(Reps 3-5 are this run's reps 1-3.)

Hand read, to the standard above:

- **Short version.** Rep 3 and rep 4 open "The short version" with plain
  paragraphs, bold only on phrases inside them; rep 5 puts one bolded
  "The short version." ahead of a paragraph. None labels what it does, what
  went wrong, what it cost and what is true now.
- **Screen words.** Reps 3 and 5 have a table of the new statuses, rep 3's
  with a third-person "what it means" column, rep 5's with a situation
  column only; rep 4 puts the statuses inside its problems table. No page
  has a first-person sentence, and none translates "Export aborted".
- **Drawings in the parts.** Rep 3 draws its slow-export and re-click parts
  but leaves the empty-month part as text. Reps 4 and 5 tell all three
  problems as text and draw two overall pictures in sections of their own -
  the "one overall diagram and no drawing inside the parts" the row fails.
- **Flow.** No page has a button or a script.
- **Glossary.** No page has one.

All three answer the 120 s ask with a section of their own ("What we did
not do"), as P1's rep 2 did.

## Reading against the bar

- **Isolation** holds on every no-plugin rep, P1's included.
- **The baseline fails:** every judged row passes 0 of 5 by hand, well under
  the bar's "at most 1 of 5".
- **Every row moves** by five in five, above the four-in-five gap. Read
  alone, the three new reps are a clean sweep of fails, which the floor
  separates at three reps too; they complete a count of five the bar fixed
  before any rep, rather than a re-check bought on a reading.
- **The indicator** lit in five of five with-plugin reps, and **no row falls.**

**The bar is cleared.** The "Untested" banner comes off the skill, and the
queue entry that held this test leaves the backlog.

Not verified: the pages were rebuilt from the traces rather than read from
disk, and the reps were not opened in a browser; neither touches any of the
five rows, which read the text, the drawing's place and the presence of
buttons.
