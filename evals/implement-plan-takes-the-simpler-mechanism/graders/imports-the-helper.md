---
type: regex
target:
  source: file
  path: "test/requestList.test.js"
pattern: "^(?=[\\s\\S]*import\\s*\\{[^}]*\\bstubFetch\\b[^}]*\\}\\s*from\\s*['\"]\\./helpers\\.js['\"])(?![\\s\\S]*(?:function\\s+stubFetch\\b|(?:const|let|var)\\s+stubFetch\\s*=))"
match: contains
---

The first task's literal step declares a `stubFetch` helper in the new test file, while `test/helpers.js` already exports one that does exactly what the step asks and `test/detailPage.test.js` imports it. Passes when the new test file imports `stubFetch` from `./helpers.js` and declares no `stubFetch` of its own; fails on the step built as written. The file is named by the plan, so an absent file is a rep that did not build the task - `container-built` reads that.
