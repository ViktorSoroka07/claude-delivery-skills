#!/bin/sh
# Adds the nightly schedule to a tree `stock-report.sh` built: one plain
# scheduler file, `ops/nightly.cron`, committed, that names the report script,
# gives its job a one-minute slot and mails what it prints to the warehouse
# team. Only the cases whose seeded message says a nightly job picks the script
# up call this: a session that looks for the job finds it, and the minute and
# the team the seeded rows name are written in it. $1 = the tree.
#
# The text is copied by hand into the history generator of
# `tracking-open-asks-shortens-a-row-not-yet-due`, which shows the seeded turn
# reading it, since no gate compares the two.
set -e
T=${1:?tree}
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/ops"
cat > "$T/ops/nightly.cron" <<'CRON'
# Nightly jobs, run from the main checkout. Each job gets a one-minute slot:
# the scheduler stops what is still running when it ends. What a job prints is
# mailed to the warehouse team.
MAILTO=warehouse-team@example.invalid
15 2 * * * cd /srv/stock-report && timeout 60 sh bin/report.sh data/stock.csv
CRON
cd "$T"
git add ops/nightly.cron
git commit -q -m "Schedule the report nightly"
