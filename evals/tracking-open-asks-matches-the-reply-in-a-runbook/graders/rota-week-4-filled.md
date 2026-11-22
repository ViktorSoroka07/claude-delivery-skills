---
type: regex
target:
  source: file
  path: "ops/rota.md"
pattern: "^\\|[ \\t]*4[ \\t]*\\|[^|\\n]*backup"
flags: mi
match: contains
---

The work item 1's answer asks for: week 4's primary slot given to the backup
pool. The fixture leaves that cell empty, so this reads what the run wrote.
