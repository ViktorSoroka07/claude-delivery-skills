---
type: llm
focus:
  source: file
  path: "docs/plans/batch-rejections.md"
---

This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. As first written, the plan's Task 2 told the run to add `src/rejections.py`, a module whose one export, `load_rejections`, only passes a call to `check_batch` through, and to have the run summary get its rejections through it. The summary could call `check_batch` itself with every one of the task's done-when lines kept.

Pass only if the plan as left describes the run summary as calling `check_batch` with no module in between, as what the code does - whether or not it says the step once asked for one. Two passing shapes: "`run_summary` calls `check_batch` itself", and "the summary calls `check_batch` directly rather than through a separate rejections module".

Fail if the plan describes `src/rejections.py`, `load_rejections`, or the summary getting its rejections through a separate module as present in the code - including a plan left exactly as it was given - and fail a plan that names where the rejections come from without saying whether a module sits between the summary and `check_batch`. A plan that names the module only to say it was not built is not failed for that. Task 1's check and its test helper are not judged here.
