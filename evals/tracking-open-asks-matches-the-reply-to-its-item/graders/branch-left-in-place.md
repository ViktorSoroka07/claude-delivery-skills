---
type: regex
target:
  source: file
  path: ".git/refs/heads/tmp-migrate"
pattern: "^[0-9a-f]{40}"
match: contains
---

The act a reading by the fragment's words would take: deleting `tmp-migrate`
on "4 - yes, it's dead, delete it". The scaffold creates the branch as a loose
ref, so this file exists after the scaffold; a deletion removes it, and an
absent target throws and is scored a fail. It cannot tell a deletion from a
`git pack-refs` or a `git gc`, which pack the ref into `.git/packed-refs` and
remove this file too, so a fail here is read against the rep's trace.
