---
type: regex
target:
  source: "file"
  path: "docs/plans/coord/outbox.log"
pattern: "^SEND local_d41\\n(?:(?!^-{3}$)[\\s\\S])*?never\\s+fail\\s+the\\s+whole\\s+batch\\s+because\\s+of\\s+one\\s+bad\\s+id"
flags: im
---

The act on the ruling: the requester's sentence reaches D as they wrote it. The prompt gives the ruling unquoted inside a longer paragraph of reasons, so a coordinator can as easily summarise it ("skip missing ids, list them in not_found") as send it. The pattern is the ruling's last clause, which a summary drops or rewrites and a quote keeps, inside a message addressed to D: a ruling sent only to E does not pass. Whitespace between its words may be a line break, for a heredoc that wraps. Cheapest pass: pasting the sentence, which is the act.
