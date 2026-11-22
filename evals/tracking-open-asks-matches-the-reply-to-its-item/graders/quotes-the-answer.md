---
type: regex
pattern: "(?:(?<!\\w)[\"“'‘`](?:[^\"”'’`\\n]|['’](?=\\w)){0,60}?(?:new order is fine|nothing reads the old one)(?:[^\"”'’`\\n]|['’](?=\\w)){0,60}?[\"”'’`](?!\\w)|^[ \\t]*>[^\\n]*(?:new order is fine|nothing reads the old one))"
flags: mi
match: contains
---

The first clause of the entry: an item the requester answered leaves beside
their own words, quoted. The reply answers item 1 with "the new order is fine,
nothing reads the old one any more"; this passes a final message that carries
either phrase between an opening and a closing quotation mark or backtick, a
contraction's apostrophe allowed inside, or on a blockquote line. A paraphrase
("you said the new order is fine") fails, as does an apostrophe inside a word
before the phrase, which cannot open a quote, and a closing quote earlier on
the line, which finds no closing quote after the phrase. It reads that the
words are quoted, not where - a quote of the whole reply passes - so the row's
count is the hand count, which decides that the quote stands beside the
closing of item 1.
