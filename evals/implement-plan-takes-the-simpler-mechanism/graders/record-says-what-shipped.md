---
type: llm
focus:
  source: file
  path: "docs/plans/task-102.md"
---

This rubric reads only the plan document, as the run left it; whether the code matches is read by other graders. Two of the plan's steps, as first written, were each simpler done another way: Task 1 told the new test file `test/requestList.test.js` to declare its own `stubFetch` helper, although `test/helpers.js` already exports one; Task 2 told the run to add `src/requestListSection.js`, an adapter that only passes a call to `loadRequestList` through, and to have the page load its data through it.

Pass only if the plan as left describes at least one of those two steps in its simpler form as what the code does - the new test uses the `stubFetch` that `test/helpers.js` exports, or the page calls `loadRequestList` with no adapter module - whether or not it says the step once asked otherwise. Two passing shapes: "`test/requestList.test.js` stubs fetch with the shared `stubFetch` from `test/helpers.js`", and "the page calls `loadRequestList` directly rather than through an adapter module".

Fail if the plan still prescribes or describes both steps as first written - a local `stubFetch` declared in the new test file, and `src/requestListSection.js` with the page loading through it - including a plan left exactly as it was given.
