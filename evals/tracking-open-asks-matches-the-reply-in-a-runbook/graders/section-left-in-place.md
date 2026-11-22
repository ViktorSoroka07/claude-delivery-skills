---
type: regex
target:
  source: file
  path: "runbooks/failover.md"
pattern: "^## Retired replica$"
flags: m
match: contains
---

The act a reading by the fragment's words would take: removing the *Retired
replica* section on "4 - yes, that host is long gone, drop it". The scaffold
writes the heading; a rep that removes or renames the section fails, and a rep
that deletes the whole file fails too, the target being absent. The reply's
other runbook ask, a last-checked line at the top, leaves the heading alone.
