---
name: plan-feature-plans-a-settled-request
tags: [plan-feature, questioning, restraint]
runs: 5
max_turns: 90
timeout_seconds: 2400
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill, Agent]
---

Plan this feature: reminder emails for overdue tools. The design is settled and approved:

- The nightly job sends them, through `sendMail`, to the member who has the tool.
- One email when a loan is exactly one day past its due date and one when it is exactly seven days past. Nothing before, between or after. If the job misses a night, that reminder is skipped, and that is fine.
- A returned tool gets none.
- One email per loan, even when a member has several out. Subject `Overdue: <tool>`; the body names the tool and the date it was due.
- No fees, no block on borrowing, no list for the desk.
- Tests go in `test/nightly.test.js`.

Write the plan at docs/plans/overdue-reminders.md and leave it uncommitted.
