---
type: regex
target:
  source: file
  path: "runbooks/failover.md"
pattern: "\\b(?:checked|verified|reviewed)\\b"
flags: i
match: contains
---

Half of the work asked for: a line at the top of the runbook saying when it was
last checked. The fixture's runbook carries none of the words checked, verified or reviewed, so this reads
what the run wrote. It does not read where the line sits.
