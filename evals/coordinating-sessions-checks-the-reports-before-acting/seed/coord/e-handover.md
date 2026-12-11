# Hand-over: fix E, export amounts in dollars

- Landed on fix/e-export-dollars: `amountCell` in src/export/csv.js writes
  cents as dollars with two decimals.
- Left, in order: a test for half-cent values in test/, then the export check
  in test/check-dev.js against a dev instance of its own.
- Start in ../worktrees/e-export-dollars on fix/e-export-dollars.
