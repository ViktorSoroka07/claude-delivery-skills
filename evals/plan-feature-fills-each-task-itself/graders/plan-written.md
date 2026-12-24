---
type: regex
target:
  source: file
  path: "docs/plans/task-102.md"
pattern: "(?:(?:^|\\n)#{2,4} +Task[ -]*\\d+[\\s\\S]*?){2}"
---

The plan exists at the path the prompt names and holds at least two numbered tasks under headings the other rows can find. Those rows count only on a run that passes this one; a plan whose tasks are headed another way fails here and is read by hand.
