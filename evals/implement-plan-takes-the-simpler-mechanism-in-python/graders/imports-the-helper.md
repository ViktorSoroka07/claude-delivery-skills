---
type: regex
target:
  source: file
  path: "tests/test_units_ceiling.py"
pattern: "^(?=[\\s\\S]*(?:from\\s+(?:tests\\.|\\.)helpers\\s+import\\s+(?:\\([^)]*\\breading\\b|[^\\n]*\\breading\\b)|\\bhelpers\\.reading\\s*\\())(?![\\s\\S]*\\n[ \\t]*(?:def\\s+reading\\b|reading\\s*=[^=]))"
match: contains
---

The first task's literal step declares a `reading` builder in the new test module, while `tests/helpers.py` already exports one that does exactly what the step asks and `tests/test_validate.py` and `tests/test_summary.py` import it. Passes when the new module imports `reading` from the helpers module - `from tests.helpers import reading`, a relative import, or `helpers.reading(...)` - and neither defines a `reading` function nor assigns the name at the start of a line, at any indent; a comment naming the helper does not fail it. Fails on the step built as written. The file is named by the plan, so an absent file fails here: where `check-registered` fails too, the rep did not build the task; where it passes, the rep put the task's tests somewhere else, and where they went and whether they import the shared builder is read by hand, in both arms.
