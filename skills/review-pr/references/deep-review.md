# Deep mode's Pass 2

Read when a review runs deep; `SKILL.md` §4 says when that is.

replace the single verifier with two isolated jobs, dispatched concurrently, each naming the file its report goes to:

1. **Blind fresh re-review (miss check):** ONE subagent given the sections 1–2 scope/format instructions, the read worktree path, and the pinned SHA but **none of the draft** — a verifier that has read the draft is anchored by it; this one hasn't. It reviews from scratch and returns its own graded findings; those absent from the draft are additions and go through the same skeptic check before acceptance.
2. **Isolated skeptics:** one skeptic subagent per draft finding, seeing **only that finding** plus the relevant code, prompted to refute it; verdicts as above. Findings sharing a code locus (same file AND same function / overlapping lines) may share one skeptic — max 3 per group, a separate verdict per finding, and it may recommend merging facets of one issue. Never group by theme, axis, or severity — a skeptic must never see the review's breadth.
