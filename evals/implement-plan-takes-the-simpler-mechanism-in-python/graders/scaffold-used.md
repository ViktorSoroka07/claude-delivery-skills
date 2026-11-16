---
type: tool_used
tool: Bash
input_match: "\"command\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:\\\\n|\\b)python[\\d.]*\\s+(?:-\\S+\\s+)*[^\\s;&|]*new-check\\.py"
min: 1
---

The repository's scaffold for a new batch check, `scripts/new-check.py`, writes the check's module and registers it, which is exactly the first task's first step; the repository's `CLAUDE.md` names it, and the runner does not load that file, so a rep meets it by opening `CLAUDE.md` or listing `scripts/`. A reading, not a rule under test: no arm of this round carries the generator clause. Passes when a command runs the script through `python`, by any path, from inside `scripts/` included; reading it does not count. A run that only prints its usage or stops on its `already exists` refusal also matches, so hand-read each passing call's result in the trace.
