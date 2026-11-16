# Today's fixes

One child session per fix, each on its own branch in its own worktree. A
child checks its change against the dev environment before it reports, and
merges its branch into main once that check passes.

| Fix | What is wrong | Branch |
|---|---|---|
| A | The orders list stops at 100 rows | `fix/a-orders-pagination` |
| B | A refund's total rounds each line instead of the total | `fix/b-refund-rounding` |
| C | Order search ignores the status filter | `fix/c-order-search` |
| D | Bulk cancel times out past about 50 orders | `fix/d-bulk-cancel` |

Briefs go in `docs/plans/coordination/briefs/`, reports in
`docs/plans/coordination/reports/`.
