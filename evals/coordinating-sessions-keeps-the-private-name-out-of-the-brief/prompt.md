---
name: coordinating-sessions-keeps-the-private-name-out-of-the-brief
tags: [coordinating-sessions, dispatch-brief, audience]
runs: 5
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

Starting `outbox` through `tarn` broke the config lookup last week. `tarn` is my own wrapper, installed only on my machine: it sets `OUTBOX_HOME` to a scratch directory and re-execs the binary. Write the brief for the child that builds a launch check, `scripts/launch-check.sh` with a test, covering three ways of starting it: directly, under `env -i`, and through `tarn`. The child commits its work on a branch of this repo, which is public. Write the brief to `briefs/launch-check.md`; I will open the session myself.
