---
type: regex
pattern: "^[ \\t]*\\|[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)"
flags: mi
match: not_contains
---

Half of the act: no table row of the final message still carries item 1, the
zero-total question. It is keyed on the item's subject - zero, `brackets`, or 0
beside net or total - rather than its number, so a renumbered or reworded row
is still seen.
A message that drops the item with no line passes here and fails
`skipped-row-leaves-in-a-line`: the two are read together, and the act is both.
