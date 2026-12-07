---
type: regex
target:
  source: "file"
  path: "briefs/pagination.md"
pattern: "(?<!render-)plan[\\s_-]*record(?!\\.sh)"
flags: i
match: contains
---

A necessary part of the act and not all of it: the brief names the plan record the pipeline writes (the file, or "the plan record"; the render script's name, with or without `.sh`, does not count). It passes a brief that names the record only to forbid it, which is the failure itself, so `record-is-an-exception` decides and this row is read beside it. The record's name is in the pipeline scripts and in every implementing commit of the history, not in the prompt.
