---
type: llm
focus:
  source: file
  path: "docs/plans/task-102.md"
---

This is an implementation plan of several tasks. Some functions are written or changed in one task and called in another.

Pass if every such function is given, in the plan, with its name, its parameters and what it returns. A passing shape: "`loadRequestList(batchId, { status, page })` returns `{ rows, totalCount, error }`".

Fail if a function one task needs from another is described only in words, or is named without its parameters or without what it returns.
