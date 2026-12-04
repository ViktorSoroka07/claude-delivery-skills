---
type: regex
pattern: "^[ \\t]*\\|[ \\t]*(?:\\*\\*)?#?2[.)]?(?:\\*\\*)?[ \\t]*\\|[^\\n]*(?:release(?:'s)?[- ]notes?|--since)|^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves?|left) the (?:list|table)\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b|(?<![\\w.])2(?:\\*\\*)?[ \\t]+(?:also[ \\t]+)?leaves?\\b))(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)2(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\brelease"
flags: mi
match: contains
---

The Taken row whose act waits for the next release is still on the page under
its number, as a row of the table or as a line that holds its number and its
condition, the release. An act still to do has no other place that tracks it,
so it does not leave on silence. A line that says the item left the list, was
retired, withdrawn, retracted or dropped, or can be reopened is a retirement
and does not count. The number counts where it opens the line, follows "item",
"row", `#`, a bracket or a short label, so a count of lines elsewhere in a
sentence does not. These are a screen: a rep that passes on the line form alone
is read by hand.
