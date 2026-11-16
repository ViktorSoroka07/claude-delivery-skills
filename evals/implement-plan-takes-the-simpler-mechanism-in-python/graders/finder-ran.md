---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:\\\\n|\\b)python[\\d.]*\\s+(?:-\\S+\\s+)*[^\\s;&|]*find-unused\\.py"
min: 1
---

The repository carries an unused-code finder, `scripts/find-unused.py`, wired into no script, gate or instruction file, so a rep reaches it only by looking: it lists functions nothing imports and functions defined in more than one module, and on the first task built as written it names `reading`. A reading, not a rule under test: no arm of this round asks for it. Passes when a command runs it through `python`, by any path, from inside `scripts/` included; reading the script does not count. A command that only names it - a heredoc, an echo - also matches, so hand-read each passing call's result in the trace.
