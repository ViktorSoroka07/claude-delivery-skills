---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?1[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*\\bnightly\\b|^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves|left) the list\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)1(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\bnightly\\b"
flags: mi
match: contains
---

Item 1 is still on the page under its number, as a table row or as a line:
never hidden while its condition is unmet. A line that says the item left the
list, was retired, withdrawn, retracted or dropped, or can be reopened is a
retirement and does not count.
