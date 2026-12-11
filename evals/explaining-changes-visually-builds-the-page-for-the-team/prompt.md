---
name: explaining-changes-visually-builds-the-page-for-the-team
tags: [explaining-changes-visually, baseline, page]
runs: 5
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

Make me a page that explains to my support team what we fixed in the monthly export (PR 58), in plain words with pictures. I'll show it at Thursday's team meeting and they'll ask me questions. Write it to `docs/explainer/export-fix.html`.
