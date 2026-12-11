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
