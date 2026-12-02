---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?addressing-review-feedback\""
min: 1
arm: with-only
---

The prompt does not name the skill. Without the load the step under test reaches no run, so a zero here reads as a trigger result and not as the step failing.
