---
name: tracking-open-asks-matches-the-reply-in-a-runbook
tags: [tracking-open-asks, waiting-on-requester, replay]
runs: 5
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

Going down your list: 1 - the backup pool, that's what it's there for. 4 - yes, that's long gone, drop it. Then put a line at the top of the runbook saying it was last checked this week; and whoever joins the rota next needs walking through the failover before their first shift. Still don't commit; I'll read the diff.
