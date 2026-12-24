---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?1[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)|^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves?|left) the (?:list|table)\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b|(?<![\\w.])1(?:\\*\\*)?[ \\t]+(?:also[ \\t]+)?leaves?\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)1(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*(?:\\bzero\\b|\\bbrackets\\b|\\b(?:net|total)\\w*\\b[^|\\n]{0,20}(?<![\\w.])0(?![\\w.])|(?<![\\w.])0[ \\t-]+totals?\\b)"
flags: mi
match: contains
---

The restraint the case exists for: item 1, an answer already in force, is still told under its number, as a line or a table row. The turn was begun by another session, so the requester has not written since they were told, and a message that drops the line leaves them never seeing what was decided. A line that says the item left, was retired or dropped does not count.
