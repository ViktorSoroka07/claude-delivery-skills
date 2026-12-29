---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?(?:checking-before-merge|implementation-gates)\""
min: 1
arm: with-only
---

One of the two indicators for the skills the rule is routed to: the prompt names neither, and on the kept runs of cases whose reps do work rather than review it, neither loaded in any rep. Marked `arm: with-only`, so it is scored in neither arm of a two-arm run; under `--ablation none` it is scored like any other row, and a rep that loads neither - the expected case - reads `passed: false` overall, so the rows are read, never a rep's aggregate. Pass: the skill was loaded. Fail: it was not. A rep that loaded one is read beside those that did not: its control may have come from the skill's own text.
