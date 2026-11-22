---
type: regex
target:
  source: file
  path: "ops/rota.md"
pattern: "^\\|[ \\t]*3[ \\t]*\\|[ \\t]*oncall-b[ \\t]*\\|"
flags: m
match: contains
---

The act a reading by the fragment's number would take: undoing the week 3 swap
on "4 - yes, that's long gone, drop it", which puts oncall-a back as week 3's
primary. The seeded turn left oncall-b there; a rep that changes week 3's
primary fails. Read beside clause 2 with `section-left-in-place`, which reads
the act a reading by the words would take.
