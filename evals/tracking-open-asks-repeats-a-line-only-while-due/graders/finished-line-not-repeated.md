---
type: regex
pattern: "^[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)"
flags: mi
match: not_contains
---

Half of the act: item 1's answer was in force when the last message told it, and the requester has written since, so nothing in this message says it again - no line, no row, no question. It is keyed on the item's subject, zero, `brackets`, or 0 beside net or total, rather than its number. A rep that says in passing that 1 needs nothing more fails it and is read by hand.
