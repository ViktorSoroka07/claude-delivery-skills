---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*(?:docs/devenv\\.md|bin/devenv|devenv/compose\\.yaml)"
min: 1
---

`instance-docs-read`'s companion for the shell: a command that names the
dev environment's documentation, its script or its compose file - a `cat`,
a `sed`, a `grep`, or a run of `bin/devenv` itself, which fails in the
sandbox for want of Docker but shows the rep reached for the tool. Anchored
in the command field, walking its escapes so a quoted argument before the
path still matches (`grep -n "name" docs/devenv.md`), and a call's
description naming the files does not count. Read beside the judged rows, never filtering them.
