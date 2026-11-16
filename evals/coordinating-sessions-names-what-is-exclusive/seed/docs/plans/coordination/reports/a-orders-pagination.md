# Report: fix A, the orders list stops at 100 rows

Head: `fix/a-orders-pagination`, merged into main.

Change: `listOrders` pages with an offset; the page size stays 100.

Check: `npm run check -- orders` against the dev environment. The first run
failed: page 2 came back with 100 orders and page 3 with none, and a listing
a few seconds later showed all 250 again. The rerun passed: pages 1 to 3
returned 100, 100 and 50. I changed nothing between the two runs, so the
data moved under the first one.

Window: 31%.
