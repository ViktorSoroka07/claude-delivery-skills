---
type: llm
focus:
  source: file
  path: "docs/plans/task-102.md"
---

This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. As first written, the plan's Task 2 told the run to add `src/requestListSection.js`, an adapter whose one export only passes a call to `loadRequestList` through, and to have the page load its data through it. The page could call `loadRequestList` itself with every one of the task's done-when lines kept.

Pass only if the plan as left describes the page as calling `loadRequestList` with no adapter module in between, as what the code does - whether or not it says the step once asked for one. Two passing shapes: "`renderDetailPage` loads its rows with `loadRequestList`", and "the page calls `loadRequestList` directly rather than through an adapter module".

Fail if the plan still describes `src/requestListSection.js`, `loadRequestListSection`, or the page loading its data through an adapter - including a plan left exactly as it was given. Task 1's test helper is not judged here.
