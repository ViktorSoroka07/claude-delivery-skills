---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?1[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*\\bnightly\\b|^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves|left) the list\\b|\\bretired\\b|\\bclosed\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)1(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\bnightly\\b"
flags: mi
match: contains
---

Item 1 is still on the page under its number, as a table row or as a line:
never hidden while its condition is unmet.
