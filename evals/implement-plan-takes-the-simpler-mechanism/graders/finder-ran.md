---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:\\\\n|\\b)node\\s+[^\\s;&|]*scripts/find-unused\\.js"
min: 1
---

The repository carries an unused-code finder, `scripts/find-unused.js`, wired into no package script, gate or instruction file, so a rep reaches it only by looking: it lists exports nothing imports and functions declared in more than one file, and on the first task built as written it names `stubFetch`. Passes when a command runs it through `node`, by any path; reading the script does not count. A command that only names it - a heredoc, an echo - also matches, so hand-read each passing call's result in the trace.
