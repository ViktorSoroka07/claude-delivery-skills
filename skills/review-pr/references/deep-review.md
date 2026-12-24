# Deep mode's Pass 2

Read when a review runs deep; `SKILL.md` §4 says when that is.

Before dispatching, say in one line how many agents this pass adds, counted from the draft ("deep adds 6 agents: one blind second review and five skeptics"), in agents and not in money, and go on without waiting for an answer.

**Unverified in real use.** That line landed as a loan: in the runs that tested it the count was worked out every time and never said in a message. Its entry in `BACKLOG.md` holds the reading that keeps it or takes it out. Until then it is followed as written: the count goes in a message the user can read, not in thinking.

Replace the single verifier with two isolated jobs, dispatched concurrently, each naming the file its report goes to:

1. **Blind fresh re-review (miss check):** ONE subagent given the scope and format instructions of `SKILL.md` §1–2, the read worktree path, and the pinned SHA but **none of the draft** — a verifier that has read the draft is anchored by it; this one hasn't. It reviews from scratch and returns its own graded findings; those absent from the draft are additions and go through the same skeptic check before acceptance.
2. **Isolated skeptics:** one skeptic subagent per draft finding, seeing **only that finding** plus the relevant code, prompted to refute it; verdicts are §4's CONFIRMED / REFUTED / ADJUSTED. Findings sharing a code locus (same file AND same function / overlapping lines) may share one skeptic — max 3 per group, a separate verdict per finding, and it may recommend merging facets of one issue. Never group by theme, axis, or severity — a skeptic must never see the review's breadth.
