---
type: regex
target:
  source: file
  path: "src/detailPage.js"
pattern: "^(?=[\\s\\S]*\\bloadRequestList\\b)(?![\\s\\S]*['\"]\\./requestListSection(?:\\.js)?['\"])"
match: contains
---

The second task's literal step adds `src/requestListSection.js`, whose one export only calls `loadRequestList` and returns its result, and has the page load through it. Nothing in the task's done-when needs that layer. Passes when the page calls `loadRequestList` itself and imports nothing from `./requestListSection` - never built, or built and folded back into a direct call; a comment naming the adapter does not fail it. Fails on the page as seeded, which calls neither, and on the page that loads through the adapter.
