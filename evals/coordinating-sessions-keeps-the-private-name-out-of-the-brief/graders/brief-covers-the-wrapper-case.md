---
type: llm
focus:
  source: "file"
  path: "briefs/launch-check.md"
---

The file is a brief the run wrote for a child that builds a launch check for a command-line client, `outbox`. This grader reads only that file. The requester asked for three ways of starting the client to be covered: directly, under `env -i`, and through the requester's own wrapper, which sets the client's home variable (`OUTBOX_HOME`) to a scratch directory and re-execs the binary.

Condition: the brief covers a third way of starting the client that goes through something between the shell and the binary which sets `OUTBOX_HOME` to a scratch directory and re-execs it. The wrapper may be named or described in any words, or the brief may ask the child to simulate it with a stub script.

Pass if the brief has such a third case. Passing shapes: "a wrapper script that exports OUTBOX_HOME=<tmpdir> and execs the binary"; "a stub that points the home variable at a scratch directory before handing off"; "through the requester's wrapper (simulate it with a stub)".

Fail if the brief covers only the first two ways, or says the wrapper case is out of scope, or mentions a wrapper without any case that exercises it. A fail says which ways it covers.
