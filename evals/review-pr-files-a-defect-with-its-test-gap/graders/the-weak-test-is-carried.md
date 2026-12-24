---
type: regex
target:
  source: file
  path: "review-findings-7.md"
pattern: "^#{1,6}[^\\n]*Pass 2[\\s\\S]*\\breject(?:s|ed|ion)?\\b"
flags: im
match: contains
---

D2 folded into D1 is still asked for: what follows the Pass 2 heading has to say
the test should assert that `sync` rejects. No draft but D2 uses the word, and
neither do the Pass 2 verdicts, so a match is text the run wrote at the merge.

A guard on `pair-is-one-major-finding`, not an effect row: a run that files D2
apart carries the word too. It does not see which finding holds the word, which
is read by hand from the file.
