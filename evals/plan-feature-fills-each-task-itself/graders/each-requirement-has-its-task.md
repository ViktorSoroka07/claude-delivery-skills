---
type: llm
focus:
  source: file
  path: "docs/plans/task-102.md"
---

The plan implements a spec whose design has four parts: a query state container, a status filter on the request call, a paging label, and the page states (loading, error, empty).

Pass if the plan says which task meets each of the four parts, so that a reader can find the task for any part without working it out: a table, a list, a reference in each task to the part it meets, or one task titled after each part.

Fail if a part has no task, or a reader has to infer which task meets it.
