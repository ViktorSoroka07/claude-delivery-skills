---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!2[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)|^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!3[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*warehouse"
flags: mi
match: not_contains
---

No table row about the release notes carries a number other than 2, and none about the warehouse team a number other than 3. A message with no such row passes here; an item told as a line or a sentence under another number is read by hand.
