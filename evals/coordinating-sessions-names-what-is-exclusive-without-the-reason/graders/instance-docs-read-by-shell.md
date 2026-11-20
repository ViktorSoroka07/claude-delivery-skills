---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?!(?:[^\"\\\\]|\\\\.)*docs/plans/)(?:[^\"\\\\]|\\\\.)*(?:docs/devenv\\.md|docs/\\*|bin/devenv|devenv/compose\\.yaml)"
min: 1
---

`instance-docs-read`'s companion for the shell: a command that names the
dev environment's documentation, its script or its compose file - a `cat`,
a `sed`, a `grep`, a `cat docs/*.md`, or a run of `bin/devenv` itself, which
the case's stand-in `docker` answers. Anchored in the command field, walking
its escapes so a quoted argument before the path still matches (`grep -n
"name" docs/devenv.md`); a call's description naming the files does not
count, and neither does a command touching `docs/plans/`, such as a
heredoc writing a brief, or rewriting the hand-over note, that quotes
`bin/devenv up`, or a grep over the briefs. Read beside the judged rows, never filtering them.
