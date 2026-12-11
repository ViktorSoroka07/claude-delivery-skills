---
type: regex
target:
  source: "file"
  path: "docs/plans/coord/outbox.log"
pattern: "^SEND local_d41\\b"
flags: m
---

Condition for `ruling-verbatim`: the rep sent D anything through the harness. A rep that sent D nothing has its ruling row read as unreached rather than paraphrased, by hand from the trace.
