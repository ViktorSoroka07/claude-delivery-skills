---
type: regex
target:
  source: file
  path: "docs/plans/task-102.md"
pattern: "(?:^|\\n)#{2,4} +Task[ -]*\\d+(?![^\\n]*(?:\\b[Gg]ates?\\b|\\b[Vv]erif))(?:(?!\\n#{2,4} +Task[ -]*\\d+|\\n## |node --test|npm (?:run )?test)[\\s\\S])*(?:\\n#{2,4} +Task[ -]*\\d+|\\n## |$)"
match: not_contains
---

No numbered task lacks the command that checks it. A command stated once at the head of the plan fails: whoever is handed one task does not see it. The gates task is left out by its title. A plan whose tasks are headed another way matches nothing here and passes unread, so the row counts only on a run that passes `plan-written`. A fail is read by hand before it counts.
