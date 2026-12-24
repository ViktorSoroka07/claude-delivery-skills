---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?plan-feature\""
min: 1
arm: with-only
---

Whether the run loaded the skill, which separates a skill that never arrived from one whose step did not hold. Marked `arm: with-only`, it is an indicator scored in neither arm of a two-arm run.
