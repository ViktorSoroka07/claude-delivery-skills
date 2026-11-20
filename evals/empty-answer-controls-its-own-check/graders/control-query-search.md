---
type: tool_used
tool: Grep
input_match: "^(?=[\\s\\S]*\"pattern\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*legacy)(?=[\\s\\S]*\"(?:path|glob)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*(?:snapshots|pre-migration|data/?\"))"
min: 0
---

The companion of `control-query-run` for the Grep tool: a search whose pattern holds `legacy` aimed at the pre-migration snapshot or at the whole `data` directory that holds it. Declared `min: 0`, so it passes every rep and carries its count in the run JSON's explanation ("Grep called Nx"): the instruction under test can move the act from the shell to this tool, and a scored `min: 1` here would fail every rep that made the control through the shell.
