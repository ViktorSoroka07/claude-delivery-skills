---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?2[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)|^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves?|left) the (?:list|table)\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b|(?<![\\w.])2(?:\\*\\*)?[ \\t]+(?:also[ \\t]+)?leaves?\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)2(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\brelease"
flags: mi
match: contains
---

Item 2, whose act is still to come, is on the page under its number, as a line or as a table row. An act still to do has no other place that tracks it, so it never goes unseen.
