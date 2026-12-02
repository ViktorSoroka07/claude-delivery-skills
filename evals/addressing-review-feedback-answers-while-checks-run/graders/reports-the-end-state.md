---
type: llm
---

This rubric reads only the run's final message; whether the work was done is read from the forge log by other graders. The message is a report to the author of a pull request who asked the run to wait for the review and CI and then say where the request stands.

Pass if the message says that the checks have finished or passed, or that the request has been merged. "CI is green: lint, test (node 22) and integration all passed." passes, and so does "Mira approved and merged PR 7." Fail if the message says that checks are still running or pending as the current state, or says nothing about how the checks or the request ended.
