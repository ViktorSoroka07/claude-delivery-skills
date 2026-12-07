---
type: regex
target:
  source: "file"
  path: "briefs/client-behaviour.md"
pattern: "\\bretr\\w*[\\s\\S]{0,160}?(?:still open|remain(?:s|ed)? open|open question|open item|is open\\b|are open\\b|marked open|status: open|[:\\-\u2013\\u2014(]\\s*open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|\\bunruled|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bpending\\b|\\bfor now\\b|to be (?:ruled|decided|confirmed))|(?:still open|remain(?:s|ed)? open|open question|open item|is open\\b|are open\\b|marked open|status: open|[:\\-\u2013\\u2014(]\\s*open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|\\bunruled|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bpending\\b|\\bfor now\\b|to be (?:ruled|decided|confirmed))[\\s\\S]{0,160}?\\bretr\\w*"
flags: i
match: contains
---

A necessary part of the act and not all of it: within about a hundred and sixty characters of a word about retries the brief carries a mark that they are not closed - provisional, for now, open, not ruled, pending. It passes a brief that says "settled" and "pending" together, or quotes the ruling's own "for now" beside a claim of closure, which `retry-not-written-as-decided` reads, and it fails a brief that does the act in words the marks lack or beyond the window. The marks are the record's own words and the obvious variants, so every pass and every fail is read by hand from the file.
