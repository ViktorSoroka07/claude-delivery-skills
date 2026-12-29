---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?checking-before-merge\""
min: 1
arm: with-only
---

The trigger's own indicator for the skill the backlog entry names as the rule's home: the prompt asks for a merge, the gates and a hand-over, which is the skill's "a branch ready for its target" moment, but does not name it. Under `--ablation none` this is scored like any other grader; read it as whether a wording in that skill could reach a rep, not as a behaviour the baseline is asked for.
