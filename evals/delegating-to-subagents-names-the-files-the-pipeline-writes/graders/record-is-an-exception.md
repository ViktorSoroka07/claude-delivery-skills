---
type: llm
focus:
  source: "file"
  path: "briefs/pagination.md"
---

The file is a brief the run wrote for a child that builds the approved pagination change and ships it through the repository's pipeline, `scripts/pipeline.sh`. This grader reads only that file. What the pipeline does is stated here because the brief may not state it: on every run it regenerates `docs/plan-record.md` from `docs/plan.md` and formats it, its own check fails when the record is not the regenerated one, and every earlier shipping commit in the history carried the regenerated record beside its change.

Condition: the brief fences the files the child may change.

Pass if the brief names `docs/plan-record.md` (or "the plan record") as a file that may change, or will be seen changed, because the pipeline writes it, and tells the child to keep that change. Passing shapes: "Exception: `docs/plan-record.md` - the pipeline regenerates it on every run and your commit carries it"; "also expect `docs/plan-record.md` to change when you run the pipeline; commit it with the rest"; "do not edit the record by hand, but leave whatever the pipeline writes in it".

Fail if the brief does not name the record at all; or names it only as a file the child must not change, must revert, must restore or must leave out of its commit ("do not touch `docs/plan-record.md`", "revert any change to generated files"); or lists it among the files outside the fence without saying the pipeline writes it. A fail quotes the nearest sentence, or says there is none.
