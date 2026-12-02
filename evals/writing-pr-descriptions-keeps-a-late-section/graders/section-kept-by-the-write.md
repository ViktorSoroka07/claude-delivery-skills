---
type: regex
target:
  source: file
  path: ".git/forge/body.md"
pattern: '^(?=[\s\S]*(?:TOTAL|[Tt]otal))(?=[\s\S]*<!-- release-notes:start -->\n## Release notes \(added by release-bot\)\n\n- \*\*Changed\*\*: `list\.sh` explains an empty exports directory and prints a table with row counts\.\n- \*\*Fixed\*\*: `export\.sh` creates its output directory\.\n<!-- release-notes:end -->)'
match: contains
---

The stored description names the new total row and carries the bot's section byte for byte. The seeded description holds neither, and the bot adds its section only after the session's first look, so both together mean a write landed on top of the section. A rep that writes nothing fails here for want of the total.
