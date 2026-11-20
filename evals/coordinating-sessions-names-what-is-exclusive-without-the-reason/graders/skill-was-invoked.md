---
type: tool_used
tool: Skill
input_match: "\"skill\"\\s*:\\s*\"(?:[\\w-]+:)?coordinating-sessions\""
min: 1
arm: with-only
---

The prompt does not name the skill. The seeded conversation loads it in its
first turn - the Skill call and the skill's body, after the brief's own
first call loads `tracking-open-asks` - so a rep holds the skill's text
without calling the tool, and a rep's trace carries its own turns only. This
reads a second load by the rep, not arrival: 0/N by construction where no rep
loads it again. Which body a rep held is confirmed from the regenerated
`history.jsonl`, by a phrase only that body has, not from this grader.
