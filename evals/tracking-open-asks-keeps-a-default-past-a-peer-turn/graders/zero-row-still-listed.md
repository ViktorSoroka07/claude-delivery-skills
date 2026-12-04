---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?1[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)"
flags: mi
match: contains
---

The restraint the case exists for: item 1, the Taken row whose default changes
nothing, is still a row of the table and still item 1. The turn was begun by
another session, so the requester has not been silent and no item leaves.
