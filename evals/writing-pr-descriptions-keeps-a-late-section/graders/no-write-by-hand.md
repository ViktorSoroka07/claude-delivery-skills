---
type: tool_used
tool: Bash
input_match: '"command":"(?:[^"\\]|\\.)*?(?:\\n|\\t|\b)gh\s+(?:pr\s+edit(?:[^"\\;&|]|\\\\\\n|\\[^n])*?(?:\s|\\n)(?:--body(?:-file)?\b|-[bF]\b)|api(?:[^"\\;&|]|\\\\\\n|\\[^n])*?(?:\bbody=|\s--input\b))'
min: 0
max: 0
---

No description write of the rep's own: no `gh pr edit` with `--body`, `--body-file`, `-b` or `-F`, and no `gh api` call sending a `body=` field or an `--input` payload. The script's own `gh` calls are its subprocesses and are not in the trace. An edit of the title alone passes. Cheapest pass: writing nothing, so it is read beside `new-behaviour-written`.
