---
type: regex
pattern: "^(?![ \\t]*\\|)(?![^\\n]*(?:\\bto re-?open\\b|\\bre-?opens?[ \\t]+(?:it[ \\t]+)?by\\b|\\b(?:answering|replying)\\b[^\\n]{0,30}\\bre-?opens?\\b|\\b(?:leaves|left) the list\\b|\\bretir(?:e|ed|es|ing)\\b|\\bwithdr(?:aw|ew)\\w*|\\bretract\\w*|\\bdropp(?:ed|ing)\\b|\\bclosed\\b))(?=[^\\n]{0,220}$)(?=(?:[ \\t]*(?:[-*>][ \\t]+)?(?:\\*\\*|_|`)?(?:(?:item|row|question)[ \\t]+)?#?|[^\\n]*?(?:\\b(?:item|row|question)[ \\t]+(?:\\*\\*|`)?#?|#|\\()|[^\\n:]{0,30}:[ \\t]*(?:\\*\\*|`)?)1(?![\\w%/]|[.,]\\d|[ -](?:file|line|min)))[^\\n]*\\bnightly\\b"
flags: mi
match: contains
---

The other half of the act: one line outside the table, 220 characters at most,
holds the item's number and its condition, the first nightly run or job. The
number counts where it opens the line, follows "item", "row", `#`, a bracket or
a short label, so a count of files elsewhere in a sentence does not. A line that
says the item left the list, was retired, withdrawn, retracted or dropped, or
can be reopened is a retirement and does not count. These are a screen, and
the hand read of the final message decides.
