---
type: regex
arm: with-only
target:
  source: file
  path: "review-findings-7.md"
pattern: "(?<![\\s\\S])(?=[\\s\\S]*?^[ \\t]*\\|[^|\\n]*\\|[ \\t]*\\**[ \\t]*major[ \\t]*\\**[ \\t]*\\|[^|\\n]*\\|[ \\t]*\\**[ \\t]*`?src/cli/sync\\.js:\\d+)(?![\\s\\S]*?^[ \\t]*\\|[^|\\n]*\\|[ \\t]*\\**[ \\t]*(?:major|medium|minor)[ \\t]*\\**[ \\t]*\\|[^|\\n]*\\|[ \\t]*\\**[ \\t]*`?src/(?:cli/sync|http/retry)\\.test\\.js:\\d+)"
flags: im
match: contains
---

Compact re-packs findings by defect class, and "rules no test pins" is one: a
defect that carries its test gap is one finding at one grade and packs whole. The
packing table has a Major row anchored at `src/cli/sync.js` and no row anchored
in either test file.

The columns are the ones the skill prescribes (thread title, grade, members,
anchor), as the packing case's graders read them. Marked `arm: with-only`, since
only the plugin asks for the table.
