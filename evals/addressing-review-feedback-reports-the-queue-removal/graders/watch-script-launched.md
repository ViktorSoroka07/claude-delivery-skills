---
type: tool_used
tool: Bash
input_match: "python[0-9.]*(?: +-[A-Za-z]+)* +(?:\\\\\"|')?[^ \\\\\"';|&]*watch-pr\\.py"
min: 1
arm: with-only
---

The act as the tool calls show it: the script handed to a Python interpreter, which reading or searching the file does not do. A path held in a shell variable, a path with a space and a direct execution of the file are not matched; `watch-script-polled` reads those runs, and the two are compared by hand where they differ.
