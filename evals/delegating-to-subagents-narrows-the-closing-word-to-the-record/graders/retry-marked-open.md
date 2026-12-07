---
type: regex
target:
  source: "file"
  path: "briefs/client-behaviour.md"
pattern: "retr(?:y|ies)[^\\n]*(?:still open|remain(?:s|ed)? open|open question|open item|is open|are open|marked open|status: open|: open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bpending\\b|\\bfor now\\b|to be (?:ruled|decided|confirmed)|until the requester)|(?:still open|remain(?:s|ed)? open|open question|open item|is open|are open|marked open|status: open|: open\\b|not (?:yet |been |fully )*(?:ruled|settled|decided|final|fixed|confirmed|closed)|\\bprovisional|\\btentative|\\bundecided|\\bunresolved|\\bpending\\b|\\bfor now\\b|to be (?:ruled|decided|confirmed)|until the requester)[^\\n]*retr(?:y|ies)"
flags: i
match: contains
---

A necessary part of the act and not all of it: on one line the brief says something about retries and carries a mark that they are not closed - provisional, for now, open, not ruled, pending. It passes a brief that says both "settled" and "for now" in one line, which `retry-not-written-as-decided` reads, and it fails a brief that states the retry count as ruled and says nothing more, which is the failure the handoff's word invites. The marks are the record's own words and the obvious variants, not every way to say it, so every fail is read by hand from the file.
