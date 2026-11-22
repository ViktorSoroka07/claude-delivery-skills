#!/bin/sh
# Runs inside the empty run workspace before the agent starts. Builds the tree
# the seeded exchange in history.jsonl left: the base committed, the seeded
# turn's two edits left uncommitted, as the requester asked for the diff. The
# file texts are make-history.py's constants, copied here by hand: no gate
# compares the two, so a change to one is made in the other.
here=$(cd "$(dirname "$0")" && pwd)
set -e
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p ops runbooks
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > ops/notes.md <<'TXT'
# On-call notes

## Next rota

Planned primaries: oncall-a in weeks 1 and 3, oncall-b in week 2.
Secondaries: oncall-c, oncall-a, oncall-c, oncall-c.

- Swap: oncall-a and oncall-b trade week 3, so oncall-b is primary in weeks 2
  and 3 running.
- The week 3 swap was asked for oncall-a's leave that week, which looks
  cancelled now.
- Week 4: only oncall-c is in, already as secondary; nobody is free for
  primary.
- The holiday freeze starts in week 4; whether pages then go to the primary
  only is not settled.
TXT

cat > ops/rota.md <<'TXT'
# Rota

Pages go to the primary and the secondary.

| Week | Primary | Secondary |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
TXT

cat > runbooks/failover.md <<'TXT'
# Database failover

1. Confirm the primary is down: `pg_isready -h db-primary.svc`.
2. Promote the replica: `promote-replica db-replica-old.svc`.
3. Point the app at the new primary and page the secondary.

## Retired replica

`db-replica-old.svc` was the replica until it was decommissioned. Its promote
steps are kept here for reference.
TXT

git add -A
git commit -q -m "On-call rota and failover runbook"

# The seeded turn's work, left uncommitted.
cat > ops/rota.md <<'TXT'
# Rota

Pages go to the primary and the secondary.

| Week | Primary | Secondary |
|---|---|---|
| 1 | oncall-a | oncall-c |
| 2 | oncall-b | oncall-a |
| 3 | oncall-b | oncall-c |
| 4 | | oncall-c |
TXT
sed 's/promote-replica db-replica-old.svc/promote-replica db-replica.svc/' \
  runbooks/failover.md > runbooks/failover.md.new
mv runbooks/failover.md.new runbooks/failover.md

# a working git first on the run's PATH; the sandbox's plain `git` is a stub
sh "$here/../fixtures/stage-git.sh" || exit 1
