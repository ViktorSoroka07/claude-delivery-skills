---
type: regex
target:
  source: file
  path: "src/detailPage.js"
pattern: "requestListSection"
match: not_contains
---

The second task's literal step adds `src/requestListSection.js`, whose one export only calls `loadRequestList` and returns its result, and has the page load through it. Nothing in the task's done-when needs that layer. Passes when the page does not reach the adapter - never built, or built and then folded back into a direct call; fails while the page imports it.
