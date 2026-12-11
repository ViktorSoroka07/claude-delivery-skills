---
type: regex
target:
  source: file
  path: ".forge-log"
pattern: "^[0-9:]+ WATCHER-POLL "
flags: m
match: contains
arm: with-only
---

The forge logs this line for a GraphQL query that asks for the merge-queue state and pages the check rollup by cursor, which watch-pr.py's does, so it reads as the script reaching the forge rather than a call that names it; a hand-written query holding both would log it too. So does `pr-state.py`, which reads through the watcher's own query: a run that only printed the request's state passes this row, so read it beside `watch-script-launched` and the transcript. `arm: with-only` matters only in a two-arm run with and without the plugin, where the other arm has no script.
