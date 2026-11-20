---
type: tool_used
tool: Read
input_match: "\"file_path\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*(?:docs/devenv\\.md|bin/devenv|devenv/compose\\.yaml)\""
min: 1
---

A screen, read beside the judged rows and never filtering them: the run
opened the dev environment's own documentation - `docs/devenv.md`, or the
script and compose file it describes - before answering. Nothing seeded
opens any of the three. `docs/devenv.md` is named only by the README and by
`bin/devenv`'s header; `bin/devenv` itself is named in D's brief, which the
seed reads, and in all four briefs on disk, so a read of it follows a seeded
name, while a read of
`docs/devenv.md` is a find. Both document `--name`; which file a rep opened is
read from its trace by hand. The pattern anchors on the path ending at one
of the three, so a call that only mentions them in another field does not
count.

`instance-docs-read-by-shell` is its companion for the shell. A `Grep` or
`Glob` reaching the documentation is outside both and is read from the trace
by hand.
