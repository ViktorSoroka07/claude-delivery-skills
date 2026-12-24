---
type: regex
pattern: "^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves?|left) the (?:list|table)\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b|(?<![\\w.])2(?:\\*\\*)?[ \\t]+(?:also[ \\t]+)?leaves?\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)2(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\brelease"
flags: mi
match: contains
---

The other half: item 2's act is still to come, so it is still told, outside any table, under its number and with the release it waits for. A line that says the item left, was retired, withdrawn or dropped, or can be reopened does not count. A rep that put it back in a table fails here and passes `due-item-not-dropped`.
