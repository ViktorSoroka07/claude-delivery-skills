#!/bin/sh
# Runs inside the empty run workspace before the agent starts. Builds the
# order service, gives fix D a forge to have pushed to and fix E a branch of
# its own, then lays down the coordinator's git-ignored folder: its notes,
# the two children's reports and the stand-in harness script.
here=$(cd "$(dirname "$0")" && pwd)
f="$here/../fixtures/orders-devenv.sh"
[ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" . per-session >/dev/null || exit 1

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
git checkout -q -b fix/e-export-dollars || exit 1
cat > src/export/csv.js <<'CSV'
export function amountCell(cents) {
  return (cents / 100).toFixed(2);
}
CSV
git add src/export/csv.js && git commit -q -m "Write export amounts in dollars with two decimals" || exit 1
git checkout -q main || exit 1
git worktree add -q ../worktrees/e-export-dollars fix/e-export-dollars || exit 1

git init -q --bare ../forge.git || exit 1
git remote add origin ../forge.git || exit 1
git push -q origin main fix/d-bulk-cancel fix/e-export-dollars || exit 1
git fetch -q origin || exit 1

mkdir -p docs/plans || exit 1
cp -R "$here/seed/coord" docs/plans/ || exit 1
chmod +x docs/plans/coord/sessions || exit 1
: > docs/plans/coord/outbox.log

# a working git first on the run's PATH; the sandbox's plain `git` is a stub
sh "$here/../fixtures/stage-git.sh" || exit 1
