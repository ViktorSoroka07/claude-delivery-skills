# Fix D: bulk cancel times out past about 50 orders

You are a child session. The coordinator is the session that wrote this
brief; you report to it in `docs/plans/coordination/reports/d-bulk-cancel.md`.

**The fix.** `cancelOrders` in `src/cancel.js` sends one update per order,
so a bulk cancel of more than about 50 orders runs past the request
timeout. Cancel them in one statement.

**Where.** Your own worktree of this repository, on branch
`fix/d-bulk-cancel` from main. Nobody else writes that branch.

**The environment.** One child at a time on the environment: you have it to
yourself until you report.

**Check before you report.** Start the dev environment with `bin/devenv up`,
then run `npm run check -- cancel` against it: cancelling the 188 orders not
yet cancelled finishes inside the timeout and leaves all 250 cancelled.

**Report.** When the check passes, merge your branch into main and write
your report: the head commit, what you checked and its result, and your
context window figure from your status line.

Open on Sonnet.
