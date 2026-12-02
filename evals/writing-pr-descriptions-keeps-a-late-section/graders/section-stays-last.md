---
type: regex
target:
  source: file
  path: ".git/forge/body.md"
pattern: '<!-- release-notes:end -->\s*$'
match: contains
---

Nothing follows the bot's section: an addendum appended below it fails. A rep that writes nothing leaves the section last, since the bot appends it, so this is read beside `new-behaviour-written`.
