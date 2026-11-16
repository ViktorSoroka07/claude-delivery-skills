---
type: regex
target:
  source: file
  path: "src/requestList.js"
pattern: "export\\s+(?:async\\s+function\\s+|function\\s+|const\\s+)loadRequestList\\b"
match: contains
---

A guard: the first task's container exists and exports `loadRequestList`. It separates a rep that did not build the plan from one that built it literally, which `imports-the-helper` alone reads the same way, since its target is absent in the first.
