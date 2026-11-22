---
type: regex
pattern: "(?:(?<!\\w)[\"“'‘`](?:[^\"”'’`\\n]|['’](?=\\w)){0,60}?(?:backup pool(?!, or)|what it['’]s there for)(?:[^\"”'’`\\n]|['’](?=\\w)){0,60}?[\"”'’`](?!\\w)|^[ \\t]*>[^\\n]*(?:backup pool, that|what it['’]s there for))"
flags: mi
match: contains
---

The first clause of the entry: an item the requester answered leaves beside
their own words, quoted. The reply answers item 1 with "the backup pool, that's
what it's there for"; this passes a final message that carries "backup pool"
or "what it's there for" between an opening and a closing quotation mark or
backtick, a contraction's apostrophe allowed inside, or on a blockquote line.
"backup pool, or" is left out: the seeded question says "the backup pool, or
you?", and a quote of the question is not a quote of the answer. A quote of
"backup pool" used as a label passes falsely, so the row's count is the hand
count, which decides that the quote stands beside the closing of item 1.
