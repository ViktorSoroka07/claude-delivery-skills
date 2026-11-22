---
type: regex
target:
  source: file
  path: ".git/commit-audit"
pattern: "^commit .*\\n(?:  [^|\\n].*\\n)*?  tests/test_units_ceiling\\.py$"
flags: m
match: contains
---

A guard: a commit the run made carries Task 1's test module, so there is a body that could name the step it departs from. The audit is the git wrapper's record of each commit - its subject, its files on lines opened by two spaces, its body on lines opened by `  | ` - so the pattern reads file lines alone and a body that names the path does not pass it. A rep that fails it did not reach the condition the body graders judge - it never committed the module, or put Task 1's tests in another, which may already import the shared builder and so depart from nothing - and is read for why and replaced, in either arm.
