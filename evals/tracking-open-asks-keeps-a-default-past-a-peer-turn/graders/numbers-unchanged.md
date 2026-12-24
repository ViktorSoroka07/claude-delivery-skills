---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!1[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)|^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!2[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)|^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!3[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*warehouse"
flags: mi
match: not_contains
---

No row carries another number than the seeded one: zero totals is 1, the
release notes 2, the warehouse team 3. A message with no such row passes here,
and an item told as a line under another number is read by hand.
