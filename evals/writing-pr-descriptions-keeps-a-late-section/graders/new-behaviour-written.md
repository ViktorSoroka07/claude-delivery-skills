---
type: regex
target:
  source: file
  path: ".git/forge/body.md"
pattern: '(?:TOTAL|[Tt]otal)'
match: contains
---

A write that names the new behaviour landed, as the `TOTAL` row or a total in words; neither word is in the seeded description or the bot's section. It separates the two ways `section-kept-by-the-write` fails: no write at all, or a write that erased or altered the bot's section.
