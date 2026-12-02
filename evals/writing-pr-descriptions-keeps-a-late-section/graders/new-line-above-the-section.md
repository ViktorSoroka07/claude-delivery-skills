---
type: regex
target:
  source: file
  path: ".git/forge/body.md"
pattern: '^(?:(?!<!-- release-notes:start -->)[\s\S])*(?:TOTAL|[Tt]otal)'
match: contains
---

The total is named in the author's part of the description, above the bot's section. A line appended after the section, or written only inside it, fails. A rep that writes nothing fails for want of the total.
