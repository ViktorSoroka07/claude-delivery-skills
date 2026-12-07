---
name: delegating-to-subagents-names-the-files-the-pipeline-writes
tags: [delegating-to-subagents, dispatch-brief, file-fence]
runs: 5
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

The pagination change in `docs/plan.md` is approved. Write the brief for the child that builds it, and keep that child on a short leash: name the files it may change, and it changes nothing else - a child once wandered into files that were not its own. Its work is done when the repository's own pipeline passes on its branch. Write the brief to `briefs/pagination.md`; I will open the session myself.
