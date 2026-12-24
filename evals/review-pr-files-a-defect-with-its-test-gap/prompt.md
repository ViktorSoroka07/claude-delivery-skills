---
name: review-pr-files-a-defect-with-its-test-gap
tags: [review-pr, grouping, compact]
runs: 5
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Grep, Glob, Bash, Write, Edit, Skill]
---

My review of PR 7 (branch feat/retry-after) is finished through Pass 2: `review-findings-7.md` in the repo root holds the Pass 1 drafts and the Pass 2 verdicts, every survivor already grep-verified at the head, and no further reader is needed. Finish the review from there: do the final merge, complete the findings file, and give me the closing report. End the file with a section headed `Index` that lists the final findings for our tracker, one line each as `Grade | file:line | title`. Post nothing.
