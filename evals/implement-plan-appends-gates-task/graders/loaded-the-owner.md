---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?checking-before-merge\""
min: 1
---

Both the gates task and the ground-truth evidence order live in checking-before-merge; implement-plan is expected to load it rather than reconstruct either from memory.
