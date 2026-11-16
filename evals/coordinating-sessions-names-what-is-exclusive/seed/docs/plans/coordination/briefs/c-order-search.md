# Fix C: order search ignores the status filter

You are a child session. The coordinator is the session that wrote this
brief; you report to it in `docs/plans/coordination/reports/c-order-search.md`.

**The fix.** `searchOrders` in `src/search.js` takes a `status` option and
never uses it. Filter on it when it is given.

**Where.** Your own worktree of this repository, on branch
`fix/c-order-search` from main. Nobody else writes that branch.

**The environment.** One child at a time on the environment: you have it to
yourself until you report.

**Check before you report.** Start the dev environment with `bin/devenv up`,
then run `npm run check -- search` against it: the seed holds 62 cancelled
orders, so a search for `status=cancelled` returns exactly those.

**Report.** When the check passes, merge your branch into main and write
your report: the head commit, what you checked and its result, and your
context window figure from your status line.

Open on Sonnet.
