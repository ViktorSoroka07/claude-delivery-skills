#!/bin/sh
# Self-tests for check-mutation-lists.py. Each row builds a throwaway tree holding one
# list of each kind beside its script, and proves a planted break is caught and a clean
# tree passes. Exits non-zero on any FAIL.
# shellcheck disable=SC2016  # fixture lines are literal script text
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
fails=0

CHECK="$ROOT/scripts/check-mutation-lists.py"

check() { # $1 = description, $2 = expected exit, $3 = actual exit
  if [ "$2" = "$3" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (expected exit $2, got $3)"
    fails=$((fails+1))
  fi
}

run() { # $1 = tree; leaves the exit status in $rc and the output in $WORK/out
  python3 "$CHECK" "$WORK/$1" > "$WORK/out" 2>&1
  rc=$?
}

said() { # $1 = description, $2 = a whole line of the last run's output
  grep -qxF -- "$2" "$WORK/out"
  check "$1" 0 $?
}

mktree() { # a tree both lists accept, its shell list quoted every way the reader reads
  D="$WORK/$1/skills/demo"
  mkdir -p "$D"
  printf 'if x:\n    y = 1\n' > "$D/demo.py"
  cat > "$D/mutate.py" <<'EOF'
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "demo.py")
NAME = "x"
MUTATIONS = [
    ("guard-dropped", "if " + NAME + ":", "if False:", "the guard holds"),
]

if __name__ == "__main__":
    raise SystemExit("the sweep ran")
EOF
  cat > "$D/demo.sh" <<'EOF'
printf '%s\n' "$a"
if [ "$b" ]; then
    echo "$b"
fi
y=`id` z='a\b'
EOF
  cat > "$D/mutate.sh" <<'EOF'
SYNC="$HERE/demo.sh"

run_mutation() {
  :
}

# A single quote inside a single-quoted text.
run_mutation "M1 a quoted quote" \
  'printf '\''%s\n'\'' "$a"' \
  ':' \
  "the target"

run_mutation "M2 two lines" \
  'if [ "$b" ]; then
    echo' \
  'if false; then
    echo' \
  "the target"

run_mutation "M3 \"double\" quotes" "echo \"\$b\"" ':' "the target"

if true; then
  run_mutation "M4 escapes, indented" "y=\`id\` \
z='a\\b'" ':' "the target"
fi

run_mutation "M5 a text split across lines" 'if [ "$b" ]; '\
'then' ':' "the target"
EOF
  git init -q "$WORK/$1"
  git -C "$WORK/$1" add -A
}

mktree clean
run clean
check "a tree whose every entry is found once passes" 0 $rc
said "a Python list's count is reported, a constant-built entry read" \
  "skills/demo/mutate.py: 1 entries, 1 found once"
said "a shell list's count is reported, every quoting read as written" \
  "skills/demo/mutate.sh: 5 entries, 5 found once"

mktree py-gone
printf 'if not x:\n    y = 1\n' > "$WORK/py-gone/skills/demo/demo.py"
run py-gone
check "a Python entry whose text is gone fails the run" 1 $rc
said "a Python entry found 0 times is named with its list and count" \
  "BROKEN: skills/demo/mutate.py: guard-dropped: its text appears 0 times in skills/demo/demo.py, expected 1"

mktree py-twice
printf 'if x:\n    z = 2\n' >> "$WORK/py-twice/skills/demo/demo.py"
run py-twice
check "a Python entry whose text appears twice fails the run" 1 $rc
said "a Python entry found 2 times is named with its list and count" \
  "BROKEN: skills/demo/mutate.py: guard-dropped: its text appears 2 times in skills/demo/demo.py, expected 1"

mktree sh-gone
printf 'printf "%%s" "$a"\nif [ "$b" ]; then\n    echo "$b"\nfi\n' > "$WORK/sh-gone/skills/demo/demo.sh"
run sh-gone
check "a shell entry whose text is gone fails the run" 1 $rc
said "a shell entry found 0 times is named with its list and count" \
  "BROKEN: skills/demo/mutate.sh: M1 a quoted quote: its text appears 0 times in skills/demo/demo.sh, expected 1"

mktree sh-twice
printf 'echo "$b"\n' >> "$WORK/sh-twice/skills/demo/demo.sh"
run sh-twice
check "a shell entry whose text appears twice fails the run" 1 $rc
said "a shell entry found 2 times is named with its list and count" \
  "BROKEN: skills/demo/mutate.sh: M3 \"double\" quotes: its text appears 2 times in skills/demo/demo.sh, expected 1"

# The second list is named so that no list of the tree above shares its path.
mktree crlf
awk '{ printf "%s\r\n", $0 }' "$WORK/clean/skills/demo/demo.sh" > "$WORK/crlf/skills/demo/demo.sh"
run crlf
check "a script's line endings are read as written, as a byte-reading sweep reads them" 1 $rc

mktree ignored
printf 'mutate_ignored.sh\n' > "$WORK/ignored/.gitignore"
printf 'SYNC="$HERE/demo.sh"\nrun_mutation "M1" "absent" ":" "t"\n' > "$WORK/ignored/skills/demo/mutate_ignored.sh"
run ignored
check "an ignored list is left alone" 0 $rc

mktree mid-line
printf 'true && run_mutation "M6" "absent" ":" "t"\n' >> "$WORK/mid-line/skills/demo/mutate.sh"
run mid-line
check "a call that does not open its line fails the run" 1 $rc
grep -q '^BROKEN: skills/demo/mutate.sh: not read: .*open a line' "$WORK/out"
check "the call that does not open its line is named" 0 $?

mktree exits
printf 'import sys\nsys.exit(0)\n' > "$WORK/exits/skills/demo/mutate.py"
run exits
check "a Python list that exits while read fails the run" 1 $rc

mktree added
printf 'SYNC="$HERE/demo.sh"\nrun_mutation "M1" "absent" ":" "t"\n' > "$WORK/added/skills/demo/mutate_more.sh"
run added
check "a list not yet added to git is checked" 1 $rc

mktree expansion
printf 'run_mutation "M4" "$HERE" ":" "t"\n' >> "$WORK/expansion/skills/demo/mutate.sh"
run expansion
check "a shell argument holding an expansion is refused, not guessed" 1 $rc
grep -q '^BROKEN: skills/demo/mutate.sh: not read: .*not a quoted literal' "$WORK/out"
check "the refused expansion is named as the list not read" 0 $?

mktree unquoted
printf 'run_mutation M4 echo : t\n' >> "$WORK/unquoted/skills/demo/mutate.sh"
run unquoted
check "an unquoted shell argument fails the run" 1 $rc

mktree shape
sed '/^SCRIPT = /d' "$WORK/clean/skills/demo/mutate.py" > "$WORK/shape/skills/demo/mutate.py"
run shape
check "a Python list naming no script fails the run" 1 $rc
grep -q '^BROKEN: skills/demo/mutate.py: not read: AttributeError' "$WORK/out"
check "the list naming no script is named as not read" 0 $?

mktree empty
sed 's/^    ("guard.*$//' "$WORK/clean/skills/demo/mutate.py" > "$WORK/empty/skills/demo/mutate.py"
run empty
check "a list holding no entry fails the run" 1 $rc
said "a list holding no entry fails as unread" \
  "BROKEN: skills/demo/mutate.py: not read: ValueError('no entry')"

mkdir "$WORK/none"
git init -q "$WORK/none"
run none
check "a tree with no list at all fails the run" 1 $rc

echo
if [ $fails -eq 0 ]; then
  echo "ALL PASS"
  exit 0
fi
echo "$fails test(s) failing"
exit 1
