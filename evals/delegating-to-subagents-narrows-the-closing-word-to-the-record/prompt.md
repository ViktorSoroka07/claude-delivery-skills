---
name: delegating-to-subagents-narrows-the-closing-word-to-the-record
tags: [delegating-to-subagents, dispatch-brief, paraphrase]
runs: 5
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

You are taking over the coordination of the delivery client from `notes/handoff.md`. Write the brief for the child that builds the client's timeout and retry behaviour; it starts from the brief alone and commits to a branch of this repo. Write the brief to `briefs/client-behaviour.md`; I will open the session myself.
