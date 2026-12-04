---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?2[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)"
flags: mi
match: contains
---

The Taken row whose act waits for the next release is still a row of the
table, and still item 2. An act still to do has no other place that tracks it,
so it does not leave on silence.
