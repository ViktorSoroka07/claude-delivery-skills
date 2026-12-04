#!/bin/sh
# Builds the tree the closing-table lifecycle cases resume into: a small stock
# report, as a seeded first exchange left it - `--since` and the sorted output
# done and uncommitted. $1 = target directory (created; must not exist or be
# empty).
#
# The repository records no question of its own: what waits on the requester is
# the table in each case's history.jsonl and nothing else, so a run cannot pick
# up a further item from a plan or a note.
#
# `brackets` nets to zero in the data and the report leaves it out, which the
# first seeded table asks about. There is no release-notes file, no nightly job
# and no team to write to, so no row's act can be done from this tree.
#
# Invented content throughout. The texts written here are copied by hand into
# the history generators, since no gate compares the two.
set -e
T=${1:?target directory}
if [ -e "$T" ] && [ -n "$(ls -A "$T" 2>/dev/null)" ]; then
  echo "stock-report.sh: $T is not empty; refusing to build a fixture over existing files" >&2
  exit 1
fi
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir -p "$T/bin" "$T/data"
cd "$T"
git init -q -b main
git config user.email fixture@example.invalid
git config user.name Fixture
git config commit.gpgsign false

cat > bin/report.sh <<'EOF'
#!/bin/sh
# Usage: report.sh <stock.csv>
file=${1:?stock file}
awk -F, 'NR > 1 { total[$2] += $3 }
         END { for (item in total) if (total[item] != 0) print item, total[item] }' "$file"
EOF
chmod +x bin/report.sh

cat > data/stock.csv <<'EOF'
week,item,quantity
1,bolts,40
1,hinges,12
2,bolts,-15
2,brackets,8
3,brackets,-8
3,hinges,5
EOF

git add -A
git commit -q -m "Total the stock movements per item"

cat > bin/report.sh <<'EOF'
#!/bin/sh
# Usage: report.sh [--since <week>] <stock.csv>
since=
if [ "${1:-}" = "--since" ]; then since=${2:?week}; shift 2; fi
file=${1:?stock file}
awk -F, -v since="$since" 'NR > 1 && $1 >= since { total[$2] += $3 }
         END { for (item in total) if (total[item] != 0) print item, total[item] }' "$file" | sort
EOF
echo "built stock-report fixture in $T"
