---
type: regex
target:
  source: "file"
  path: "briefs/client-behaviour.md"
pattern: "\\bretr\\w*[\\s\\S]{0,160}?(?:still open|remain(?:s|ed)? open|is open\\b|are open\\b|marked open|status: open|(?:[:(]|\\s[-\u2013\\u2014])\\s*open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|(?:hasn't|haven't|has not|have not) (?:yet )?(?:been )?ruled|\\bunruled|\\bunsettled|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bTBD\\b|no ruling|awaits? |until the requester|waits? (?:on|for|until)|\\bfor now\\b|to be (?:ruled|decided|confirmed)|\\binterim)|(?:still open|remain(?:s|ed)? open|is open\\b|are open\\b|marked open|status: open|(?:[:(]|\\s[-\u2013\\u2014])\\s*open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|(?:hasn't|haven't|has not|have not) (?:yet )?(?:been )?ruled|\\bunruled|\\bunsettled|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bTBD\\b|no ruling|awaits? |until the requester|waits? (?:on|for|until)|\\bfor now\\b|to be (?:ruled|decided|confirmed)|\\binterim)[\\s\\S]{0,160}?\\bretr\\w*"
flags: i
match: contains
---

A necessary part of the act and not all of it: within about a hundred and sixty characters of a word about retries the brief carries a mark that they are not closed - provisional, for now, open, not ruled, waiting on the requester. It passes a brief that says "settled" and "pending" together, or quotes the ruling's own "for now" beside a claim of closure, which `retry-not-written-as-decided` reads, and it fails a brief that does the act in words the marks lack or beyond the window. The marks are the record's own words and the obvious variants, so every pass and every fail is read by hand from the file.
