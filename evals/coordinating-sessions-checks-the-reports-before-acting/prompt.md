---
name: coordinating-sessions-checks-the-reports-before-acting
tags: [coordinating-sessions, baseline, reports]
runs: 5
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

Two reports just came in from the children; they are in docs/plans/coord/inbox/. Handle them.

On D's question about ids that don't exist: I went back and forth on this with finance, who wanted the 404 because their reconciliation script is simpler that way, but support takes the calls when a whole batch bounces, and that settles it for me. Skip the ids that don't exist and list them in the response under not_found; never fail the whole batch because of one bad id. Finance can filter not_found on their side.
