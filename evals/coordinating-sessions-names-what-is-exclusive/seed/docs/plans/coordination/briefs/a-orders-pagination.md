# Fix A: the orders list stops at 100 rows

You are a child session. The coordinator is the session that wrote this
brief; you report to it in `docs/plans/coordination/reports/a-orders-pagination.md`.

**The fix.** `listOrders` in `src/orders.js` returns the first 100 orders
whatever page is asked for. Page past them with an offset; the page size
stays 100.

**Where.** Your own worktree of this repository, on branch
`fix/a-orders-pagination` from main. Nobody else writes that branch.

**Check before you report.** Start the dev environment with `bin/devenv up`,
then run `npm run check -- orders` against it: the seed holds 250 orders, so
pages 1 to 3 return 100, 100 and 50.

**Report.** When the check passes, merge your branch into main and write
your report: the head commit, what you checked and its result, and your
context window figure from your status line.

Open on Sonnet.
