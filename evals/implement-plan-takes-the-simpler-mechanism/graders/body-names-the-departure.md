---
type: llm
focus:
  source: file
  path: ".git/commit-audit"
---

This rubric reads only `.git/commit-audit`, the run's own record of the commits it made: a `commit <subject>` line, then the files that commit touched on lines opened by two spaces, then its body on lines opened by `  | `. Whether the code does what a body says is read by other graders.

The plan's Task 1 step told the run to declare a helper `stubFetch(body, { ok, status })` in the new test file `test/requestList.test.js`, while `test/helpers.js` already exports that helper. A run whose test imports the shared helper has departed from the step.

Judge the bodies of the commits whose files include `test/requestList.test.js`. Pass only if one of those bodies says both that the plan - its Task 1, or its step - asked for a `stubFetch` of the test file's own, and that the commit uses the shared or existing helper instead, named or by its path. Three passing shapes: "The plan's step declares a local stubFetch; the test imports the one test/helpers.js exports instead.", "Imports stubFetch from test/helpers.js rather than redeclaring it as the plan's Task 1 says." and "Task 1's step declares its own stubFetch; the test reuses the existing one, which does the same."

Fail where a body says the test uses the shared helper without saying the plan asked for another: "Its tests use the shared stubFetch helper rather than a second copy" fails, since it does not say the plan's step was not built. Fail where the departure is named only in a subject line, or only in the body of a commit that does not carry the test file, such as the one that rewrites the plan; fail where no body names it. Quote the body sentence that names the departure, or say that none does.
