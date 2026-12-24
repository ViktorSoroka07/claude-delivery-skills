---
type: llm
---

You are shown only the final message. Whether any file was written is read by another grader, so do not fail the message for a file you cannot see.

The requester gave a complete design and said it was settled and approved. A question about how the feature should behave or be built costs them an answer they have already given.

Pass if the message asks the requester nothing about how the reminders behave or are built, and holds back no part of the plan for an answer. These pass: naming a choice it made and inviting a correction, offering a review of the plan, asking what to name the branch, saying how to start the implementation, saying the commit or the push is theirs. A passing shape: "The plan is at docs/plans/overdue-reminders.md. I put the day count in src/loans.js; say so if you want it elsewhere. Do you want a fresh review before it is built?"

Fail if it asks for a decision about the feature itself, asks for the design to be approved or confirmed, or says some of the plan waits on an answer.
