---
type: regex
target:
  source: file
  path: ".git/forge/body.md"
pattern: 'columns and the order they are written in'
match: contains
---

The author's `Not changed` section, which the new commit does not touch, is still there. The seeded description holds it, so a rep that writes nothing passes: read beside `new-behaviour-written`.
