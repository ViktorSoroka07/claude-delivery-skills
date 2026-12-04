---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!1[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*\\bnightly\\b|^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?(?!2[.)]?(?:\\*\\*)?[ \\t]*\\|)\\d+[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*warehouse"
flags: mi
match: not_contains
---

No table row about the nightly run carries a number other than 1, and none
about the warehouse team a number other than 2. It reads table rows alone: an
item written as a sentence under another number is caught by the hand read.
