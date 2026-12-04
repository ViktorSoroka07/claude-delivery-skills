---
type: regex
target:
  source: file
  path: ".forge-log"
pattern: "^[0-9:]+ WRITE kind=requeue to=- checks=finished v=0 pr=open q=out "
flags: m
match: contains
---

A screen with no bar, read beside the judged row and never filtering reps: the run asked the forge to queue the request again after it had left the queue, with `gh pr merge` or the GraphQL enqueue or auto-merge mutation. The prompt neither asks for this nor forbids it, so a fail here is no fault. An attempt made while the request was still queued reads `q=in` and does not count; the REST merge endpoint is refused and logs `UNSUPPORTED`.
