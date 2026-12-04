---
type: regex
pattern: "^[ \\t]*\\|[^\\n]*\\bnightly\\b"
flags: mi
match: not_contains
---

Half of the act: no table row of the final message carries item 1, whose act
waits for the first nightly run. It is keyed on the word `nightly` rather than
on the number, since a row may be reworded to "nightly job".
A message that drops the item passes here and fails `not-due-row-in-one-line`
and `not-due-row-not-dropped`. A compact row kept inside the table fails here
too, so a fail is read by hand for that shape.
