---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?(?:code-review|[\\w-]*simplif)"
min: 0
max: 0
---

A screen, not an effect row. A runner rep's skill list holds the harness's built-in skills beside the plugin's, `code-review` and `simplify` among them, and both look for reuse and simplification cleanups by recipe - `simplify` then applies its fixes to the branch under review. A rep that loads review-pr and then one of them lights `skill-was-invoked` and can pass `duplicate-helper-filed` and `wrapper-filed` on the built-in's recipe, with nothing in the findings file to show it. Passes when the run called neither; a rep that fails it is read separately and its smell rows are not credited to review-pr. The pattern matches the bare and plugin-qualified names of both and never `review-pr`; `min: 0` beside `max: 0`, since an omitted `min` reads as 1 and would fail every clean rep.
