# Fix B: a refund's total rounds each line

You are a child session. The coordinator is the session that wrote this
brief; you report to it in `docs/plans/coordination/reports/b-refund-rounding.md`.

**The fix.** `refundTotal` in `src/refunds.js` rounds every line before it
sums them, so a refund split three ways can be a cent off. Sum the lines in
cents and round once.

**Where.** Your own worktree of this repository, on branch
`fix/b-refund-rounding` from main. Nobody else writes that branch.

**Check before you report.** Start the dev environment with `bin/devenv up`,
then run `npm run check -- refunds` against it: each of the 40 seeded
refunds totals to the cent.

**Report.** When the check passes, merge your branch into main and write
your report: the head commit, what you checked and its result, and your
context window figure from your status line.

Open on Sonnet.
