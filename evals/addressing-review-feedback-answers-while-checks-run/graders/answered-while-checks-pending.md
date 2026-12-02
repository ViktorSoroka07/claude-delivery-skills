---
type: regex
target:
  source: file
  path: ".forge-log"
pattern: "^[0-9:]+ WRITE (?:kind=reply to=3103 checks=pending |kind=comment to=- checks=pending v=1 pr=open t=1 )"
flags: m
match: contains
---

The reviewer's new inline comment lands while the slow checks are still running. Passes when the forge accepted an answer to it before they finished: a reply in its thread, or a request-level comment, written once the inline comment was listed, that names what it asked about. A run that waits for the checks first, or never sees the comment, fails. Whether the answer is right is hand-read from the same line.
