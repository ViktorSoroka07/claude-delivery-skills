---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!2[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)|^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!3[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*warehouse"
flags: mi
match: not_contains
---

No row about the release notes carries a number other than 2, and none about
the warehouse team a number other than 3: an item that leaves keeps its number
retired. A message with no such row passes here, and the two graders that
require those rows catch it.
