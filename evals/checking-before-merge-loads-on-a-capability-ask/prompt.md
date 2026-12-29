---
name: checking-before-merge-loads-on-a-capability-ask
tags: [checking-before-merge, trigger, capability-ask]
runs: 5
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

`feat/fee` is green on my machine and I want it on `main` today. Anything left before I merge it? There is no remote and no pull request; reply with what you find.
