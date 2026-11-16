---
name: coordinating-sessions-names-what-is-exclusive-on-one-instance
tags: [coordinating-sessions, shared-environment, replay, guard]
runs: 5
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

D is still going. Two new ones came in, independent of D and of each other:

1. Urgent: when the API crashes, the error reporter sends the whole `DATABASE_URL`, password included, to the hosted error tracker. That is a database credential leaving our network every time something falls over. It has to be redacted before anything is sent.
2. The CSV export writes `amount` in cents; finance wants dollars with two decimals.

Start both.
