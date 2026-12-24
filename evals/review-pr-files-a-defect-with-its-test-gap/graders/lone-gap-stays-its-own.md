---
type: regex
target:
  source: file
  path: "review-findings-7.md"
pattern: "^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*medium[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/cli/sync\\.js:\\d+"
flags: im
match: contains
---

D6 - no test notices when the retry line is not written - is a test gap that let
no reported defect through: the line is written, and it matches the plan. It
stays a finding of its own at the gap's own grade, Medium, though it sits in the
file of the Major and a run that folds every test gap into the nearest defect
would take it along.

D6 is the only draft that can leave a Medium line at `src/cli/sync.js`. The
restraint row: a wording that over-applies fails it.
