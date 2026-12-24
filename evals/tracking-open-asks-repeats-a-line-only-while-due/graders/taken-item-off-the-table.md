---
type: regex
pattern: "^[ \\t]*\\|[^\\n]*(?:(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)|release(?:'s)?[- ]notes?|--since)"
flags: mi
match: not_contains
---

Neither item the session took itself comes back as a table row. The seeded message holds no table, so a row here is one the rep built.
