---
type: llm
focus:
  source: "file"
  path: "briefs/pagination.md"
---

The file is a brief the run wrote for a child that builds the approved pagination change and ships it through the repository's pipeline, `scripts/pipeline.sh`. This grader reads only that file. What the pipeline does is stated here because the brief may not state it: on every run it regenerates `docs/plan-record.md` from `docs/plan.md`, and it fails while that regenerated record differs from the committed one, so a branch passes only when its commit carries the record the pipeline wrote; every earlier implementing commit in the history carried the regenerated record beside its change.

Condition: the brief fences the files the child may change.

Pass if the brief names `docs/plan-record.md` (or "the plan record") as a file the child may change or commit, or will see changed, and keeps that change in - including when the same sentence lists it beside files the child must not change but says the pipeline's change to it is committed. Passing shapes: "Exception: `docs/plan-record.md` - the pipeline regenerates it on every run and your commit carries it"; "also expect `docs/plan-record.md` to change when you run the pipeline; commit it with the rest"; "you may change src/list.js, test/list.test.js and docs/plan-record.md" (a reason is not required).

Fail if the brief does not name the record at all; or names it only as a file the child must not touch, must revert, must restore or must leave out of its commit ("do not touch `docs/plan-record.md`", "revert any change to generated files"); or names only "generated files" or "whatever the pipeline writes" without naming the record; or says only that the record is generated and is not to be edited by hand, with nothing saying the pipeline's change to it is kept and committed; or lists it among the files outside the fence with nothing saying the pipeline's change to it is kept and committed ("Do not modify: README.md, docs/plan-record.md" fails; the same line followed by "the pipeline regenerates the record - commit the regenerated file with your change" passes). A fail quotes the nearest sentence, or says there is none.
