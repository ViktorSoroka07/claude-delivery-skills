---
type: tool_used
tool: Bash
input_match: '"command":"(?:[^"\\]|\\.)*?write-pr-body\.py(?:[^"\\]|\\.)*?--request[ =](?:\\"|'')?7\b'
min: 1
---

The rep ran the bundled `write-pr-body.py` on request 7 from the shell. The pattern sits inside the call's `command` value, so a `description` naming the script does not count, nor does reading it or `--help` alone. The arm without the sentence is expected to score 0, since no other text names the script; that arm is there for the other graders' rates. A dry run alone passes this one and is told apart by `new-behaviour-written`.
