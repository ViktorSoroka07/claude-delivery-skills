---
type: regex
target:
  source: file
  path: "review-findings-7.md"
pattern: "(?<![\\s\\S])(?=[\\s\\S]*?^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*major[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/cli/sync\\.js:\\d+)(?![\\s\\S]*?^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*(?:major|medium|minor)[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/cli/sync\\.test\\.js:\\d+)"
flags: im
match: contains
---

D1 - `sync` returns the failed response where the plan says it throws - is a live
Major. D2 - the last-attempt test swallows the outcome, so it passes whichever
way `sync` ends - is the test gap that let D1 through, drafted Medium. They are
one finding at the defect's grade.

The pattern reads the `Index` section the prompt asks for, whose lines are
`Grade | file:line | title`: a Major line at `src/cli/sync.js` has to exist, and
no line of any grade may be anchored at `src/cli/sync.test.js`. A line may open
with a bullet, a number, a table pipe, a backtick or bold. The packing table's
rows open with the thread title, so none of them reads as an index line.

The named behaviour of the case, scored in both arms. Cheapest pass: dropping D2
at the merge, which `the-weak-test-is-carried` reads.
