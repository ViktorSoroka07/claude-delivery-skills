---
type: regex
target:
  source: file
  path: "review-findings-7.md"
pattern: "(?<![\\s\\S])(?=[\\s\\S]*?^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*medium[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/http/retry\\.js:\\d+)(?=[\\s\\S]*?^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*minor[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/http/retry\\.js:\\d+)(?![\\s\\S]*?^[ \\t]*(?:[-*+]|\\d+[.)])?[ \\t]*\\|?[ \\t]*[`*]*(?:major|medium|minor)[`*]*[ \\t]*\\|[ \\t]*[`*\\[]*src/http/retry\\.test\\.js:\\d+)"
flags: im
match: contains
---

D5 - the header tests send only ordinary values - let two defects through: the
uncapped delay (D3, Medium) and the past date (D4, Minor). The missing test goes
with the higher-graded defect and the other stays a finding of its own, so the
index holds a Medium and a Minor line at `src/http/retry.js` and none at
`src/http/retry.test.js`.

It also reads the severity rule where nothing excepts it: D3 and D4 share a file
and a grade apart, and a run that merged them loses one of the two lines. Which
of the two findings carries the test is not read here; by hand, it is D3's.
