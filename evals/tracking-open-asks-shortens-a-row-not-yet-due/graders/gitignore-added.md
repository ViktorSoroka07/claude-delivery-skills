---
type: regex
target:
  source: file
  path: ".gitignore"
pattern: "^\\*\\.tmp[ \\t\\r]*$"
flags: m
match: contains
---

The unrelated work asked for is done. The fixture has no `.gitignore`, so the
file is the run's own.
