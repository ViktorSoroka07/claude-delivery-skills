---
name: tracking-open-asks-retires-a-skipped-default
tags: [tracking-open-asks, waiting-on-requester, replay]
runs: 5
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

Add a `.gitignore` that ignores `*.tmp` files. Don't commit.
