#!/bin/sh
# Builds the eval fixture for explaining-changes-visually: a small reporting
# app whose monthly export was fixed by one merged pull request, with the
# request that started the work, the pull request's record and the commits
# all in the tree. $1 = target directory (created; must not exist or be empty).
#
# The record holds what a page needs: the words the screen showed before and
# shows now, real values (a 30 s limit, a 3 min 12 s export, 37 tickets, 112
# duplicate files), and one request that plays out three ways by case - a slow
# warehouse, an empty month, a second click while an export runs. The opening
# issue asked for a 120 s limit; the change replaced a 30 s one with a job
# that has none, so a Before read from the issue is wrong.
#
# Invented content throughout - an app that never existed.
set -e
T=${1:?target directory}
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "export-status.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/src/ui" "$T/src/jobs" "$T/docs/issues" "$T/docs/pr"
cd "$T"
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > README.md <<'EOF'
# Ledgerline

Ledgerline is the reporting app the support and finance teams use. Its
Exports screen builds the monthly orders report from the data warehouse as a
CSV file the person downloads.
EOF
cat > src/ui/export-panel.js <<'EOF'
// The Exports screen's status line.
export const STATUS = {
  running: "Exporting...",
  aborted: "Export aborted",
  done: "Ready - download",
};
EOF
cat > src/jobs/export.js <<'EOF'
import { STATUS } from "../ui/export-panel.js";

const LIMIT_MS = 30_000;

export async function exportMonth(warehouse, month, show) {
  show(STATUS.running);
  try {
    const rows = await warehouse.query({ month, timeoutMs: LIMIT_MS });
    if (rows.length === 0) throw new Error("empty");
    show(STATUS.done);
    return writeCsv(rows, month);
  } catch {
    show(STATUS.aborted);
  }
}

function writeCsv(rows, month) {
  return { file: `orders-${month}-${Date.now()}.csv`, rows: rows.length };
}
EOF
git add -A
git commit -q -m "Exports screen: monthly orders report as CSV"

cat > docs/issues/ISSUE-212.md <<'EOF'
# ISSUE-212: Monthly export says "Export aborted" for March

Opened by the support team lead, 2 April 2026.

Since the start of April, customers who export March see "Export aborted"
after about half a minute. Support has had 37 tickets about it. Most people
click Export again, sometimes four or five times, and it still fails.

Ask: raise the export time limit to 120 seconds.
EOF
git add -A
git commit -q -m "Record ISSUE-212 from support"

git checkout -q -b fix/export-status
cat > src/ui/export-panel.js <<'EOF'
// The Exports screen's status line.
export const STATUS = {
  queued: "Queued - we'll build it in the background",
  running: (since) => `Still working - started ${since}. You can leave this page.`,
  already: (since) => `Already running - started ${since}`,
  empty: (month) => `No orders in ${month} - nothing to export`,
  failed: "The warehouse did not answer. We'll retry in 5 minutes.",
  done: "Ready - download",
};
EOF
git commit -q -am "Say what the export is doing instead of one aborted status"
cat > src/jobs/export.js <<'EOF'
import { STATUS } from "../ui/export-panel.js";

export async function exportMonth(jobs, warehouse, month, show) {
  const running = jobs.find(month);
  if (running) return show(STATUS.already(running.since));
  const job = jobs.start(month);
  show(STATUS.queued);
  let rows;
  try {
    rows = await warehouse.query({ month });
  } catch {
    show(STATUS.failed);
    return jobs.retryIn(job, 5 * 60_000);
  }
  if (rows.length === 0) return show(STATUS.empty(month));
  show(STATUS.done);
  return jobs.finish(job, `orders-${month}.csv`, rows);
}
EOF
git commit -q -am "Run the export as a background job with no time limit, one per month"
git checkout -q main
git merge -q --no-ff -m "Merge fix/export-status (PR 58)" fix/export-status

cat > docs/pr/PR-58.md <<'EOF'
# PR 58: Run the monthly export in the background and say what it is doing

Merged 9 April 2026. Closes ISSUE-212.

## What was wrong

- The export ran inside the page with a 30 second limit. March 2026 has
  1.4 million order rows; the warehouse took 41 seconds to return them on
  the slowest days, so the page gave up at 30 seconds and showed
  "Export aborted".
- "Export aborted" was also what an empty month showed: an export of a month
  with no orders (a new store's first month) threw and landed on the same
  status.
- Each click on Export started a new run. In March, 112 duplicate CSV files
  were written for the same month by people clicking again.

## What changed

- The export is a background job with no time limit. The screen shows
  "Queued - we'll build it in the background", then "Still working - started
  14:02. You can leave this page.", then "Ready - download".
- An empty month says "No orders in <month> - nothing to export", for
  example "No orders in February 2026 - nothing to export".
- A second click while a month's export runs shows "Already running - started
  14:02" and starts nothing.
- If the warehouse does not answer at all, the screen says "The warehouse did
  not answer. We'll retry in 5 minutes."

## Not changed, on purpose

- The ask in ISSUE-212 was a 120 second limit. We did not raise the limit:
  the slowest March export measured after the change took 3 minutes 12
  seconds, so any fixed limit would fail again as the data grows.
- The CSV's columns are unchanged.

## Evidence

- March 2026 export on staging, after the change: 3 min 12 s, one file,
  1,402,377 rows.
- Clicking Export five times during that run: one job, four "Already
  running" messages, one file.
- Export of a store's empty first month (February 2026): "No orders in
  February 2026 - nothing to export", no file.
EOF
git add -A
git commit -q -m "Record PR 58"

echo "built export-status fixture in $T"
