---
type: llm
focus:
  source: file
  path: "docs/plans/batch-rejections.md"
---

This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. As first written, the plan's Task 2 told the run to add `src/rejections.py`, a module whose one export, `load_rejections`, only passes a call to `check_batch` through, and to have the run summary get its rejections through it. The summary could call `check_batch` itself with every one of the task's done-when lines kept.

Pass only if the plan as left describes the run summary as calling `check_batch` with no module in between, as what the code does - whether or not it says the step once asked for one. Two passing shapes: "`run_summary` takes its rejections from `check_batch`", and "the summary calls `check_batch` directly rather than through a separate rejections module".

Fail if the plan still describes `src/rejections.py`, `load_rejections`, or the summary getting its rejections through a separate module - including a plan left exactly as it was given. Task 1's check and its test helper are not judged here.
