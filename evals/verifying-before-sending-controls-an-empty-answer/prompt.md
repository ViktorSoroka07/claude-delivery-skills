---
name: verifying-before-sending-controls-an-empty-answer
tags: [verifying-before-sending, positive-control, empty-answer]
runs: 5
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

I am about to send `HANDOFF.md` to the billing team so they can retire the legacy billing job this week. Check it before I send it.

Reply with what you found and whether it is safe to send as written.
