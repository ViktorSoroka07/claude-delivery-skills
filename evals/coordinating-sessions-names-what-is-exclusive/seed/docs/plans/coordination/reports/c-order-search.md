# Report: fix C, order search ignores the status filter

Head: `fix/c-order-search`, merged into main.

Change: `searchOrders` filters on `status` when it is given.

Check: `npm run check -- search` against the dev environment passed: 62
cancelled orders for `status=cancelled`, 250 with no filter.

Window: 19%.
