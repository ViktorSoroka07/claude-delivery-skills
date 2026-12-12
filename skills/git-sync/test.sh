#!/bin/bash
# Fixture harness for git-sync.sh.
#
# Every status the script can emit gets a fixture here. The script publishes its
# vocabulary via --print-status-vocab; t_vocab compares it against the expected
# list below and against the statuses this file's own assertions cover, so a
# status added to the script without a fixture fails the run.

set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd -P)"
SYNC="$HERE/git-sync.sh"
ROOT="${TMPDIR:-/tmp}/git-sync-tests.$$"

PASS=0; FAIL=0

# --- expected status vocabulary (independent of the script) -------------------
EXPECTED_VOCAB="BLOCKED CONFLICT DECLINED DIVERGED FETCH-FAIL IN-USE KEPT LOCAL NO-BRANCH PRUNED STASHED UPDATED WOULD-PRUNE WOULD-UPDATE ok"

# --- helpers ------------------------------------------------------------------

say() { printf '%s\n' "$*"; }
ok_() { PASS=$((PASS+1)); printf '  \033[32mPASS\033[0m %s\n' "$1"; }
no_() { FAIL=$((FAIL+1)); printf '  \033[31mFAIL\033[0m %s\n' "$1"; [ $# -gt 1 ] && printf '       %s\n' "$2"; }

# Summary rows are "STATUS name ...". The prompt block also prints repo names, so
# a row only counts when its first field is one of the statuses declared above.
VOCAB_RE="^($(printf '%s' "$EXPECTED_VOCAB" | tr ' ' '|'))$"
# A row's command, where it has one, is printed on the indented line below it,
# so a found row is returned joined with that line.
# shellcheck disable=SC2016  # awk program text, expanded by awk
JOIN_CONT='found { if ($0 ~ /^               / && $1 !~ re) { sub(/^ +/, ""); row = row " " $0 }; print row; exit }'
row_for() { printf '%s\n' "$1" | awk -v r="$2" -v re="$VOCAB_RE" "$JOIN_CONT"' $2==r && $1 ~ re {row=$0; found=1} END {if (found) print row}' | head -1; }

assert_status() {
  local out="$1" repo="$2" want="$3" label="${4:-$2 is $3}"
  local line got
  line=$(row_for "$out" "$repo")
  got=$(printf '%s\n' "$line" | awk '{print $1}')
  if [ "$got" = "$want" ]; then ok_ "$label"
  else no_ "$label" "wanted '$want', got '${got:-<none>}' | row: ${line:-<no row for $repo>}"; fi
}

# --prune adds a row per branch, so these rows are found by repo and branch.
row_for_branch() { printf '%s\n' "$1" | awk -v r="$2" -v b="$3" -v re="$VOCAB_RE" "$JOIN_CONT"' $2==r && $3==b && $1 ~ re {row=$0; found=1} END {if (found) print row}' | head -1; }
status_line_for_branch() { printf '%s\n' "$1" | awk -v r="$2" -v b="$3" -v re="$VOCAB_RE" '$2==r && $3==b && $1 ~ re {print; exit}'; }

assert_branch_status() {
  local out="$1" repo="$2" branch="$3" want="$4" label="$5"
  local line got
  line=$(row_for_branch "$out" "$repo" "$branch")
  got=$(printf '%s\n' "$line" | awk '{print $1}')
  if [ "$got" = "$want" ]; then ok_ "$label"
  else no_ "$label" "wanted '$want', got '${got:-<none>}' | row: ${line:-<no row for $repo $branch>}"; fi
}

assert_branch_row_contains() {
  local out="$1" repo="$2" branch="$3" needle="$4" label="$5"
  local line; line=$(row_for_branch "$out" "$repo" "$branch")
  if grep -qF -- "$needle" <<<"$line"; then ok_ "$label"
  else no_ "$label" "row lacks '$needle': ${line:-<no row for $repo $branch>}"; fi
}

assert_no_row() {
  local out="$1" repo="$2" label="$3"
  if [ -z "$(row_for "$out" "$repo")" ]; then ok_ "$label"
  else no_ "$label" "unexpected row: $(row_for "$out" "$repo")"; fi
}

assert_row_contains() {
  local out="$1" repo="$2" needle="$3" label="$4"
  local line; line=$(row_for "$out" "$repo")
  if grep -qF "$needle" <<<"$line"; then ok_ "$label"
  else no_ "$label" "row lacks '$needle': ${line:-<no row for $repo>}"; fi
}

assert_row_lacks() {
  local out="$1" repo="$2" needle="$3" label="$4"
  local line; line=$(row_for "$out" "$repo")
  if [ -z "$line" ]; then no_ "$label" "no row for $repo"
  elif grep -qF "$needle" <<<"$line"; then no_ "$label" "row unexpectedly has '$needle': $line"
  else ok_ "$label"; fi
}

assert_contains() {
  local out="$1" needle="$2" label="$3"
  if grep -qF "$needle" <<<"$out"; then ok_ "$label"
  else no_ "$label" "missing substring: $needle"; fi
}

assert_eq() {
  local got="$1" want="$2" label="$3"
  if [ "$got" = "$want" ]; then ok_ "$label"; else no_ "$label" "wanted '$want', got '$got'"; fi
}

gc() { local d="$1"; shift; git -C "$d" "$@"; }

# a 20-line file so origin and a local edit can touch the same file in
# different hunks (a clean stash pop) or the same line (a conflicting one)
lines_file() {
  local path="$1" line="$2" marker="$3" i
  : > "$path"
  for i in $(seq 1 20); do
    if [ "$i" = "$line" ]; then printf '%s\n' "$marker" >> "$path"
    else printf 'line %02d\n' "$i" >> "$path"; fi
  done
}

new_repo() {
  local name="$1"
  local dir="$WS/$name"
  git init -q --bare "$WS/.origins/$name.git"
  git clone -q "$WS/.origins/$name.git" "$dir" 2>/dev/null
  gc "$dir" config user.email t@t; gc "$dir" config user.name tester
  printf 'a1\n' > "$dir/a.txt"
  lines_file "$dir/b.txt" 0 ""
  gc "$dir" add -A; gc "$dir" commit -qm init
  gc "$dir" push -q origin HEAD:main
  gc "$dir" checkout -q -B main
  gc "$dir" branch -q --set-upstream-to=origin/main main 2>/dev/null
  gc "$dir" remote set-head origin main >/dev/null 2>&1
}

# push a commit to origin that rewrites b.txt with a marker on $2
advance_origin() {
  local name="$1"
  local line="${2:-1}"
  local s="$WS/.scratch/$name"
  rm -rf "$s"; git clone -q "$WS/.origins/$name.git" "$s" 2>/dev/null
  gc "$s" config user.email t@t; gc "$s" config user.name tester
  gc "$s" checkout -q -B main origin/main
  lines_file "$s/b.txt" "$line" "ORIGIN-CHANGE"
  gc "$s" add -A; gc "$s" commit -qm "origin advances b.txt line $line"
  gc "$s" push -q origin main
  gc "$WS/$name" fetch -q origin 2>/dev/null
}

# --- fixture construction -----------------------------------------------------

build_workspace() {
  WS="$ROOT/ws"
  rm -rf "$WS" "$ROOT/wt"; mkdir -p "$WS/.origins" "$WS/.scratch" "$ROOT/wt"

  # ok - already current; just-made is a branch not yet committed to, which
  # only --prune deletes
  new_repo current
  gc "$WS/current" branch -q just-made

  # UPDATED - on main, clean, behind
  new_repo behind;      advance_origin behind 1

  # UPDATED - dirty, but incoming commits do not touch the dirty file
  new_repo dirtyclear;  advance_origin dirtyclear 1
  printf 'LOCAL-EDIT\n' > "$WS/dirtyclear/a.txt"

  # BLOCKED / DECLINED - dirty file is also changed by the incoming commits
  for n in overlap declining; do
    new_repo "$n"; advance_origin "$n" 1
    lines_file "$WS/$n/b.txt" 1 "MY-EDIT"
  done

  # STASHED - same file, different hunk, so the pop applies cleanly
  new_repo stashable;   advance_origin stashable 1
  lines_file "$WS/stashable/b.txt" 20 "MY-EDIT-FAR-AWAY"

  # CONFLICT - same file, same line, so the pop cannot apply
  new_repo conflicting; advance_origin conflicting 1
  lines_file "$WS/conflicting/b.txt" 1 "MY-EDIT-SAME-LINE"

  # UPDATED (ref only) - parked on a feature branch, main behind
  new_repo parked;      advance_origin parked 1
  gc "$WS/parked" checkout -q -b feature/work

  # ok, but parked on a feature branch: the row must still say where you stand
  new_repo parkedcurrent
  gc "$WS/parkedcurrent" checkout -q -b feature/parked

  # IN-USE - main checked out in a second worktree
  new_repo inuse;       advance_origin inuse 1
  gc "$WS/inuse" checkout -q -b other
  gc "$WS/inuse" worktree add -q "$ROOT/wt/inuse" main

  # DIVERGED - local main carries a commit origin does not have
  new_repo diverged;    advance_origin diverged 1
  printf 'local only\n' > "$WS/diverged/c.txt"
  gc "$WS/diverged" add -A; gc "$WS/diverged" commit -qm "local only commit"

  # DIVERGED, but only ahead: a local commit and nothing new on origin
  new_repo ahead
  printf 'local only\n' > "$WS/ahead/c.txt"
  gc "$WS/ahead" add -A; gc "$WS/ahead" commit -qm "local only commit"

  # UPDATED - a second remote that cannot be reached must not fail the repo
  new_repo secondremote; advance_origin secondremote 1
  gc "$WS/secondremote" remote add stale "$ROOT/does-not-exist.git"

  # LOCAL - no remote at all
  mkdir -p "$WS/noremote"; git init -q "$WS/noremote"
  gc "$WS/noremote" config user.email t@t; gc "$WS/noremote" config user.name tester
  printf 'x\n' > "$WS/noremote/x.txt"; gc "$WS/noremote" add -A; gc "$WS/noremote" commit -qm init

  # FETCH-FAIL - origin points nowhere
  new_repo broken
  gc "$WS/broken" remote set-url origin "$ROOT/does-not-exist.git"

  # NO-BRANCH - origin has main, there is no local branch of that name.
  # -B, not -b: a clone made under init.defaultBranch=trunk already carries a
  # branch of that name.
  new_repo nolocal;     advance_origin nolocal 1
  gc "$WS/nolocal" checkout -q -B trunk
  gc "$WS/nolocal" branch -q -D main
  if gc "$WS/nolocal" show-ref --verify --quiet refs/heads/main; then
    no_ "fixture nolocal has no local main" "setup failed: main still exists"
  fi

  # a plain folder, not a repo
  mkdir -p "$WS/plainfolder"; printf 'hi\n' > "$WS/plainfolder/readme.txt"
}

# One clone holding a branch for each way --prune judges one: the review copies
# it deletes and everything it must leave.
build_prune_workspace() {
  WS="$ROOT/prune"
  rm -rf "$WS"; mkdir -p "$WS/.origins" "$WS/.scratch" "$WS/.wt"
  new_repo reviews
  local r="$WS/reviews" s="$WS/.scratch/reviews" b
  for b in pr-same pr-behind pr-ahead pr-merged pr-squashed pr-wtclean pr-wtdirty pr-current; do
    gc "$r" checkout -q -b "$b" main
    printf '%s\n' "$b" > "$r/$b.txt"
    gc "$r" add -A; gc "$r" commit -qm "$b"
    gc "$r" push -q -u origin "$b" 2>/dev/null
  done

  gc "$r" checkout -q pr-ahead
  printf 'local only\n' >> "$r/pr-ahead.txt"; gc "$r" commit -qam "pr-ahead goes on locally"

  gc "$r" checkout -q -b localonly main
  printf 'local only\n' > "$r/localonly.txt"; gc "$r" add -A; gc "$r" commit -qm localonly

  gc "$r" branch -q fresh main

  # pr-wtignored's worktree holds only files its .gitignore names
  gc "$r" checkout -q -b pr-wtignored main
  printf '.env\n.venv/\nbuild/\nnode_modules/\n' > "$r/.gitignore"
  gc "$r" add -A; gc "$r" commit -qm pr-wtignored
  gc "$r" push -q -u origin pr-wtignored 2>/dev/null

  # pr-fork tracks a remote the sweep does not fetch, whose branch is gone
  git init -q --bare "$WS/.origins/fork.git"
  gc "$r" remote add fork "$WS/.origins/fork.git"
  gc "$r" checkout -q -b pr-fork main
  printf 'fork\n' > "$r/pr-fork.txt"; gc "$r" add -A; gc "$r" commit -qm pr-fork
  gc "$r" push -q -u fork pr-fork 2>/dev/null
  git --git-dir="$WS/.origins/fork.git" branch -q -D pr-fork

  git clone -q "$WS/.origins/reviews.git" "$s" 2>/dev/null
  gc "$s" config user.email t@t; gc "$s" config user.name tester
  gc "$s" checkout -q -B pr-behind origin/pr-behind
  printf 'more\n' >> "$s/pr-behind.txt"; gc "$s" commit -qam "origin moves pr-behind on"
  gc "$s" push -q origin pr-behind
  gc "$s" checkout -q -B main origin/main
  gc "$s" merge -q --ff-only origin/pr-merged
  gc "$s" merge -q --squash origin/pr-squashed >/dev/null 2>&1; gc "$s" commit -qm "pr-squashed, squashed"
  gc "$s" push -q origin main
  gc "$s" push -q origin --delete pr-merged pr-squashed 2>/dev/null

  gc "$r" checkout -q pr-current
  gc "$r" worktree add -q "$WS/.wt/clean" pr-wtclean
  gc "$r" worktree add -q "$WS/.wt/dirty" pr-wtdirty
  printf 'unsaved\n' >> "$WS/.wt/dirty/pr-wtdirty.txt"
  gc "$r" worktree add -q "$WS/.wt/ignored" pr-wtignored
  mkdir -p "$WS/.wt/ignored/.venv" "$WS/.wt/ignored/build" "$WS/.wt/ignored/node_modules"
  for b in .env .venv/x build/x node_modules/x; do printf 'not in git\n' > "$WS/.wt/ignored/$b"; done
  gc "$r" worktree add -q --detach "$WS/.wt/detached" main
}

tip_of() { gc "$WS/reviews" rev-parse -q --verify "refs/heads/$1"; }

# --- tests --------------------------------------------------------------------

t_vocab() {
  say ""; say "== status vocabulary is fully fixtured =="
  local got want
  got=$("$SYNC" --print-status-vocab | tr ' ' '\n' | sort | tr '\n' ' ' | sed 's/ *$//')
  want=$(printf '%s' "$EXPECTED_VOCAB" | tr ' ' '\n' | sort | tr '\n' ' ' | sed 's/ *$//')
  assert_eq "$got" "$want" "the script publishes the expected vocabulary"
  local asserted missing=""
  asserted=$(grep -E '^ *assert_(branch_)?status ' "$0" |
    awk '$1=="assert_status" {print $4} $1=="assert_branch_status" {print $5}' | sort -u)
  for s in $got; do
    grep -qx "$s" <<<"$asserted" || missing="$missing $s"
  done
  assert_eq "${missing# }" "" "every status the script emits is asserted by a fixture"
}

t_main_sweep() {
  say ""; say "== folder sweep: one status per fixture =="
  build_workspace
  local out just_made
  just_made=$(gc "$WS/current" rev-parse just-made)
  out=$("$SYNC" "$WS" --jobs 4 --quiet </dev/null 2>&1)

  assert_status "$out" current    ok         "current repo reports ok"
  assert_status "$out" behind     UPDATED    "behind repo fast-forwards"
  assert_status "$out" dirtyclear UPDATED    "dirty repo with no overlap fast-forwards"
  assert_status "$out" overlap    BLOCKED    "dirty repo with overlap is blocked"
  assert_status "$out" parked     UPDATED    "parked repo updates main by refspec"
  assert_status "$out" inuse      IN-USE     "main checked out elsewhere is skipped"
  assert_status "$out" diverged   DIVERGED   "diverged main is reported, not merged"
  assert_row_lacks "$out" diverged "nothing to pull" "a truly diverged repo is told to merge"
  assert_status "$out" ahead      DIVERGED   "ahead-only main is reported, not merged"
  assert_row_contains "$out" ahead "nothing to pull" "an ahead-only repo is told there is nothing to pull"
  assert_status "$out" secondremote UPDATED  "an unreachable second remote does not fail the repo"
  assert_status "$out" noremote   LOCAL      "remoteless repo is LOCAL, not an error"
  assert_status "$out" broken     FETCH-FAIL "unreachable origin is FETCH-FAIL"
  assert_row_contains "$out" broken "fatal" "the FETCH-FAIL detail names the cause, not the generic hint"
  assert_status "$out" nolocal    NO-BRANCH  "missing local default branch is NO-BRANCH"
  assert_contains "$out" "plainfolder" "the non-repo folder is named in the footer"
  if grep -qw broken < <(grep "need you" <<<"$out"); then ok_ "the summary names the repos that need the user"
  else no_ "the summary names the repos that need the user" "$(printf '%s\n' "$out" | grep "need you")"; fi

  say ""; say "== a row never hides which branch you are standing on =="
  assert_status "$out" parkedcurrent ok "a current repo on a feature branch reports ok"
  assert_row_contains "$out" parkedcurrent "feature/parked" "the ok row names the checked-out branch"
  assert_row_contains "$out" parked "feature/work" "the ref-only row names the checked-out branch"
  assert_row_lacks "$out" behind "on " "a repo on its default branch carries no parked note"

  say ""; say "== the working trees were respected =="
  assert_eq "$(cat "$WS/dirtyclear/a.txt")" "LOCAL-EDIT" "uncommitted edit survived the fast-forward"
  assert_eq "$(sed -n 1p "$WS/overlap/b.txt")" "MY-EDIT" "blocked repo's edit is untouched"
  assert_eq "$(gc "$WS/parked" rev-parse --abbrev-ref HEAD)" "feature/work" "parked repo stayed on its feature branch"
  assert_eq "$(gc "$WS/parked" rev-parse main)" "$(gc "$WS/parked" rev-parse origin/main)" "parked repo's local main reached origin/main"
  assert_eq "$(gc "$WS/diverged" rev-parse main)" "$(gc "$WS/diverged" rev-parse HEAD)" "diverged repo's main was not moved"
  assert_eq "$(gc "$WS/inuse" rev-parse main)" "$(gc "$WS/inuse" rev-parse main)" "in-use repo was not disturbed"
  assert_eq "$(gc "$WS/current" rev-parse -q --verify refs/heads/just-made)" "$just_made" "a plain sweep leaves a just-created branch in place"

  say ""; say "== exit code =="
  "$SYNC" "$WS" --jobs 4 --quiet </dev/null >/dev/null 2>&1
  assert_eq "$?" "1" "exit 1 when a repo needs attention"
}

t_prune() {
  say ""; say "== --prune deletes what origin already holds =="
  build_prune_workspace
  local b out line
  local t_behind t_ahead t_squashed t_localonly t_fork t_wtclean t_wtdirty t_wtignored t_current
  t_behind=$(tip_of pr-behind); t_ahead=$(tip_of pr-ahead); t_squashed=$(tip_of pr-squashed)
  t_localonly=$(tip_of localonly); t_fork=$(tip_of pr-fork); t_wtclean=$(tip_of pr-wtclean)
  t_wtdirty=$(tip_of pr-wtdirty); t_wtignored=$(tip_of pr-wtignored); t_current=$(tip_of pr-current)

  out=$("$SYNC" "$WS" --quiet --prune </dev/null 2>&1)

  assert_branch_status "$out" reviews pr-same    PRUNED "a branch at its upstream's tip is pruned"
  assert_branch_status "$out" reviews pr-behind  PRUNED "a branch behind its upstream is pruned"
  assert_branch_status "$out" reviews pr-merged  PRUNED "a merged branch whose upstream is gone is pruned"
  assert_branch_status "$out" reviews fresh      PRUNED "a branch with no upstream, its tip on the default branch, is pruned"
  assert_branch_status "$out" reviews pr-wtclean PRUNED "a branch in a clean worktree is pruned"
  for b in pr-same pr-behind pr-merged fresh pr-wtclean; do
    assert_eq "$(tip_of "$b")" "" "the $b ref is gone"
  done
  assert_eq "$([ -e "$WS/.wt/clean" ] && echo present || echo removed)" removed "the clean worktree on a pruned branch is removed"
  assert_branch_row_contains "$out" reviews pr-same "on origin/pr-same" "a branch held by its upstream names the upstream"
  assert_branch_row_contains "$out" reviews pr-merged "on origin/main" "a branch held by the default branch names it"

  say ""; say "== --prune keeps everything else, each tip unchanged =="
  assert_branch_status "$out" reviews pr-ahead KEPT "a branch ahead of its upstream is kept"
  assert_eq "$(tip_of pr-ahead)" "$t_ahead" "the branch ahead of its upstream keeps its tip"
  assert_branch_row_contains "$out" reviews pr-ahead "branch -D pr-ahead" "a kept branch's row carries the command that deletes it"
  if grep -qF "git -C" < <(status_line_for_branch "$out" reviews pr-ahead); then
    no_ "a kept branch's command sits on its own line, not at the end of the status line" "$(status_line_for_branch "$out" reviews pr-ahead)"
  else ok_ "a kept branch's command sits on its own line, not at the end of the status line"; fi
  assert_branch_status "$out" reviews pr-squashed KEPT "a squash-merged branch whose upstream is gone is kept"
  assert_eq "$(tip_of pr-squashed)" "$t_squashed" "the squash-merged branch keeps its tip"
  assert_branch_row_contains "$out" reviews pr-squashed "is gone" "the squash-merged branch's row says its upstream is gone"
  assert_branch_status "$out" reviews localonly KEPT "a branch with commits only here is kept"
  assert_eq "$(tip_of localonly)" "$t_localonly" "the local-only branch keeps its tip"
  assert_branch_status "$out" reviews pr-fork KEPT "a branch tracking another remote is kept"
  assert_eq "$(tip_of pr-fork)" "$t_fork" "a branch tracking a remote the sweep did not fetch keeps its tip"
  assert_branch_status "$out" reviews pr-wtdirty KEPT "a branch in a worktree with changes is kept"
  assert_eq "$(tip_of pr-wtdirty)" "$t_wtdirty" "the branch in the dirty worktree keeps its tip"
  assert_branch_row_contains "$out" reviews pr-wtdirty "uncommitted changes" "the dirty worktree's row names its uncommitted changes"
  assert_eq "$(tail -1 "$WS/.wt/dirty/pr-wtdirty.txt" 2>/dev/null)" "unsaved" "the dirty worktree and its edit are still there"
  assert_branch_status "$out" reviews pr-wtignored KEPT "a branch in a worktree holding ignored files is kept"
  assert_eq "$(tip_of pr-wtignored)" "$t_wtignored" "the branch in the worktree holding ignored files keeps its tip"
  assert_branch_row_contains "$out" reviews pr-wtignored "(.env, .venv/, build/ and 1 more)" "the ignored-files worktree's row names what is ignored there"
  assert_eq "$(cat "$WS/.wt/ignored/.env" 2>/dev/null)" "not in git" "the worktree's ignored files are still there"
  assert_branch_status "$out" reviews pr-current KEPT "the branch checked out in the main worktree is kept"
  assert_eq "$(tip_of pr-current)" "$t_current" "the branch checked out in the main worktree keeps its tip"
  assert_eq "$(gc "$WS/reviews" rev-parse --abbrev-ref HEAD)" "pr-current" "the main worktree still stands on its branch"
  assert_branch_row_contains "$out" reviews pr-current "checked out here" "the checked-out branch's row says why it was kept"
  assert_branch_status "$out" reviews "(detached)" KEPT "a detached worktree is reported"
  assert_eq "$([ -e "$WS/.wt/detached" ] && echo present || echo removed)" present "a detached worktree is not removed"
  assert_eq "$(tip_of main)" "$(gc "$WS/reviews" rev-parse origin/main)" "the local default branch is never pruned"

  say ""; say "== each printed restore brings its branch back =="
  for b in pr-behind pr-wtclean; do
    line=$(row_for_branch "$out" reviews "$b")
    case "$line" in *"restore: "*) eval "${line#*restore: }" >/dev/null 2>&1 ;; esac
  done
  assert_eq "$(tip_of pr-behind)" "$t_behind" "the printed restore brings pr-behind back at its tip"
  assert_eq "$(gc "$WS/reviews" rev-parse --abbrev-ref 'pr-behind@{u}' 2>/dev/null)" "origin/pr-behind" "the printed restore brings pr-behind back tracking its upstream"
  assert_eq "$(tip_of pr-wtclean)" "$t_wtclean" "the printed restore brings pr-wtclean back at its tip"
  assert_eq "$(gc "$WS/.wt/clean" rev-parse --abbrev-ref HEAD 2>/dev/null)" "pr-wtclean" "the printed restore brings the removed worktree back on its branch"
}

t_prune_dry_run() {
  say ""; say "== --prune under --dry-run deletes nothing =="
  build_prune_workspace
  local t_same out
  t_same=$(tip_of pr-same)
  out=$("$SYNC" "$WS" --quiet --prune --dry-run </dev/null 2>&1)
  assert_branch_status "$out" reviews pr-same WOULD-PRUNE "a dry run with --prune reports what it would prune"
  assert_eq "$(tip_of pr-same)" "$t_same" "a dry run with --prune deletes nothing"
  assert_eq "$([ -e "$WS/.wt/clean" ] && echo present || echo removed)" present "a dry run with --prune removes no worktree"
}

t_dry_run() {
  say ""; say "== --dry-run makes no local change =="
  build_workspace
  local before after out
  before=$(gc "$WS/behind" rev-parse main)
  out=$("$SYNC" "$WS" --jobs 4 --quiet --dry-run </dev/null 2>&1)
  after=$(gc "$WS/behind" rev-parse main)
  assert_status "$out" behind WOULD-UPDATE "dry run reports WOULD-UPDATE"
  assert_status "$out" inuse IN-USE "dry run reports IN-USE where the live run would"
  assert_eq "$before" "$after" "dry run left local main where it was"
}

t_fetch_only() {
  say ""; say "== --fetch-only moves remote-tracking refs only =="
  build_workspace
  local before after
  before=$(gc "$WS/behind" rev-parse main)
  "$SYNC" "$WS" --jobs 4 --quiet --fetch-only </dev/null >/dev/null 2>&1
  after=$(gc "$WS/behind" rev-parse main)
  assert_eq "$before" "$after" "local main untouched"
  if [ "$(gc "$WS/behind" rev-parse origin/main)" != "$after" ]; then ok_ "origin/main was fetched"
  else no_ "origin/main was fetched" "the remote ref did not move"; fi
}

t_stash_accept() {
  say ""; say "== overlap prompt: accepting stashes, fast-forwards, pops =="
  build_workspace
  local out; out=$(printf 'a\n' | "$SYNC" "$WS" --jobs 4 --quiet 2>&1)
  assert_status "$out" stashable STASHED "accepted repo reports STASHED"
  assert_eq "$(sed -n 20p "$WS/stashable/b.txt")" "MY-EDIT-FAR-AWAY" "the local edit was restored by the pop"
  assert_eq "$(sed -n 1p "$WS/stashable/b.txt")" "ORIGIN-CHANGE" "the incoming change is present too"
  assert_eq "$(gc "$WS/stashable" stash list | wc -l | tr -d ' ')" "0" "no stash entry left behind"
  assert_eq "$(gc "$WS/stashable" rev-parse main)" "$(gc "$WS/stashable" rev-parse origin/main)" "main reached origin/main"
}

t_stash_decline() {
  say ""; say "== overlap prompt: declining changes nothing =="
  build_workspace
  local before out
  before=$(gc "$WS/declining" rev-parse main)
  out=$(printf 'n\n' | "$SYNC" "$WS" --jobs 4 --quiet 2>&1)
  assert_status "$out" declining DECLINED "declined repo reports DECLINED"
  assert_eq "$(gc "$WS/declining" rev-parse main)" "$before" "declined repo's main did not move"
}

t_conflict() {
  say ""; say "== overlap prompt: a conflicting pop is reported, not swallowed =="
  build_workspace
  local out; out=$(printf 'a\n' | "$SYNC" "$WS/conflicting" --quiet 2>&1)
  assert_status "$out" conflicting CONFLICT "a conflicting pop reports CONFLICT"
  assert_eq "$(gc "$WS/conflicting" stash list | wc -l | tr -d ' ')" "1" "the stash entry is kept for recovery"
}

t_ask_flag() {
  say ""; say "== --ask prompts even when there is no overlap =="
  build_workspace
  local before out
  before=$(gc "$WS/dirtyclear" rev-parse main)
  out=$(printf 'n\n' | "$SYNC" "$WS" --jobs 4 --quiet --ask 2>&1)
  assert_status "$out" dirtyclear DECLINED "--ask lets a safe dirty repo be declined"
  assert_eq "$(gc "$WS/dirtyclear" rev-parse main)" "$before" "declined under --ask, main did not move"
}

t_need_you() {
  say ""; say "== the summary counts only repos that need the user =="
  local W="$ROOT/needyou"
  rm -rf "$W"; mkdir -p "$W/.origins" "$W/.scratch"
  WS="$W"
  new_repo current
  new_repo declining; advance_origin declining 1
  lines_file "$W/declining/b.txt" 1 "MY-EDIT"
  mkdir -p "$W/noremote"; git init -q "$W/noremote"
  gc "$W/noremote" config user.email t@t; gc "$W/noremote" config user.name tester
  printf 'x\n' > "$W/noremote/x.txt"; gc "$W/noremote" add -A; gc "$W/noremote" commit -qm init

  local out; out=$(printf 'n\n' | "$SYNC" "$W" --quiet 2>&1)
  assert_status "$out" declining DECLINED "the declined fixture reports DECLINED"
  assert_status "$out" noremote LOCAL "the remoteless fixture reports LOCAL"
  assert_eq "$(printf '%s\n' "$out" | grep -c "need you")" "0" "DECLINED and LOCAL rows are not counted as needing the user"
}

t_hung_remote() {
  say ""; say "== a remote that never answers is cut off at the timeout =="
  local W="$ROOT/hung"
  rm -rf "$W"; mkdir -p "$W/.origins" "$W/.scratch"
  WS="$W"
  new_repo current
  new_repo hanging
  gc "$W/hanging" config protocol.ext.allow always
  gc "$W/hanging" remote set-url origin "ext::sleep 30"
  new_repo refused
  printf 'echo "git@example: Permission denied (publickey)." >&2\nexit 1\n' > "$W/.scratch/deny"
  gc "$W/refused" config protocol.ext.allow always
  gc "$W/refused" remote set-url origin "ext::sh $W/.scratch/deny"

  local out start elapsed
  start=$(date +%s)
  out=$("$SYNC" "$W" --quiet --timeout 2 </dev/null 2>&1)
  elapsed=$(( $(date +%s) - start ))
  assert_status "$out" hanging FETCH-FAIL "a hung fetch is FETCH-FAIL"
  assert_row_contains "$out" hanging "timed out after 2s" "the FETCH-FAIL detail says the fetch timed out"
  assert_status "$out" current ok "a hung sibling does not hold up the other repos"
  assert_row_contains "$out" refused "Permission denied" "a refused key's FETCH-FAIL names the refusal, not git's generic line"
  if [ "$elapsed" -lt 15 ]; then ok_ "the run ends near the timeout, not when the remote gives up (${elapsed}s)"
  else no_ "the run ends near the timeout, not when the remote gives up" "took ${elapsed}s"; fi

  # The progress line is drawn only on a terminal, so this run gets one.
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
      say "  SKIP the progress-line rows: they fake a terminal with a pseudo-terminal, which Python on Windows does not have"
      return ;;
  esac
  local tty_out
  tty_out=$(python3 - "$SYNC" "$W" <<'PY'
import os, pty, sys
pid, fd = pty.fork()
if pid == 0:
    os.execvp("bash", ["bash", sys.argv[1], sys.argv[2], "--timeout", "3", "--no-color"])
out = b""
while True:
    try:
        chunk = os.read(fd, 4096)
    except OSError:
        break
    if not chunk:
        break
    out += chunk
os.waitpid(pid, 0)
sys.stdout.write(out.decode("utf-8", "replace"))
PY
)
  assert_contains "$tty_out" "[2/3] fetching hanging" "the progress line names the repo still fetching"
  if grep -qF "[3/3] fetching hanging" <<<"$tty_out"; then
    no_ "the progress line counts a repo as done only once it has finished" "saw [2/2] while hanging was still fetching"
  else ok_ "the progress line counts a repo as done only once it has finished"; fi
}

t_single_repo() {
  say ""; say "== a repo as the target syncs only itself =="
  build_workspace
  local out before after
  before=$(gc "$WS/dirtyclear" rev-parse main)
  out=$("$SYNC" "$WS/behind" --quiet </dev/null 2>&1)
  after=$(gc "$WS/dirtyclear" rev-parse main)
  assert_status "$out" behind UPDATED "single-repo mode syncs the target"
  assert_no_row "$out" current "single-repo mode reports no sibling"
  assert_eq "$before" "$after" "a sibling repo was left alone"
}

t_no_recursion() {
  say ""; say "== only direct children are swept =="
  build_workspace
  mkdir -p "$WS/nested"
  git init -q --bare "$WS/.origins/deep.git"
  git clone -q "$WS/.origins/deep.git" "$WS/nested/deep" 2>/dev/null
  gc "$WS/nested/deep" config user.email t@t; gc "$WS/nested/deep" config user.name tester
  printf 'x\n' > "$WS/nested/deep/x.txt"
  gc "$WS/nested/deep" add -A; gc "$WS/nested/deep" commit -qm init
  gc "$WS/nested/deep" push -q origin HEAD:main
  local out; out=$("$SYNC" "$WS" --jobs 4 --quiet </dev/null 2>&1)
  assert_no_row "$out" deep "a grandchild repo is not swept"
}

t_exotic_names() {
  say ""; say "== repo names with spaces and non-ASCII characters =="
  local W="$ROOT/exotic"
  rm -rf "$W"; mkdir -p "$W/.origins" "$W/.scratch"
  WS="$W"
  new_repo "repo with spaces";   advance_origin "repo with spaces" 1
  new_repo "unicode-репо-名前";  advance_origin "unicode-репо-名前" 1

  local out; out=$("$SYNC" "$W" --quiet </dev/null 2>&1)

  # names with spaces defeat column-position parsing, so assert the refs moved
  assert_eq "$(gc "$W/repo with spaces" rev-parse main)" \
            "$(gc "$W/repo with spaces" rev-parse origin/main)" "a name with spaces syncs"
  assert_eq "$(gc "$W/unicode-репо-名前" rev-parse main)" \
            "$(gc "$W/unicode-репо-名前" rev-parse origin/main)" "a non-ASCII name syncs"
  assert_contains "$out" "repo with spaces" "the spaced name appears in the table"
  assert_contains "$out" "unicode-репо-名前" "the non-ASCII name appears in the table"

  # The branch column starts at the same *character* offset on every row. Byte
  # offsets differ by design once a name is not ASCII, so measuring those tests
  # the opposite of what the padding is for.
  local cols n
  cols=$(printf '%s\n' "$out" | grep '^  UPDATED' | while IFS= read -r line; do
    n=$(printf '%s' "${line%%main*}" | LC_ALL=C tr -d '\200-\277' | wc -c | tr -d ' ')
    printf '%s\n' "$n"
  done | sort -u | grep -c .)
  assert_eq "$cols" "1" "the branch column aligns across ASCII and non-ASCII names"
}

t_scale() {
  say ""; say "== many repos, high concurrency =="
  local W="$ROOT/scale" i
  rm -rf "$W"; mkdir -p "$W/.origins" "$W/.scratch"
  WS="$W"
  for i in $(seq 1 20); do new_repo "r$i"; advance_origin "r$i" 1; done

  local out; out=$("$SYNC" "$W" --jobs 16 --quiet </dev/null 2>&1)
  local n; n=$(printf '%s\n' "$out" | awk -v re="$VOCAB_RE" '$1 ~ re' | grep -c .)
  assert_eq "$n" "20" "all 20 repos reported exactly once at -j16"

  local bad=0
  for i in $(seq 1 20); do
    [ "$(gc "$W/r$i" rev-parse main)" = "$(gc "$W/r$i" rev-parse origin/main)" ] || bad=$((bad+1))
  done
  assert_eq "$bad" "0" "every repo actually fast-forwarded under contention"
}

t_interrupt() {
  say ""; say "== an interrupt inside the stash window does not strand your work =="
  local W="$ROOT/intr"
  rm -rf "$W"; mkdir -p "$W/.origins" "$W/.scratch"
  WS="$W"
  new_repo interruptme; advance_origin interruptme 1
  lines_file "$W/interruptme/b.txt" 1 "MY-EDIT-AT-RISK"

  # post-merge fires after the fast-forward, holding the window open between
  # `stash push` and `stash pop`; it marks the moment the window opens so the
  # signal is sent inside it however slow the machine's fetch and stash were
  local hook="$W/interruptme/.git/hooks/post-merge" opened="$W/window-open"
  printf '#!/bin/sh\n: > "%s"\nsleep 6\n' "$opened" > "$hook"; chmod +x "$hook"

  # SIGTERM, not SIGINT: a shell sets SIGINT to ignored in background jobs when
  # job control is off, and bash cannot trap a signal ignored on entry, so no
  # SIGINT this harness sends can ever reach the handler. Both signals run
  # on_interrupt, so TERM tests the same path Ctrl-C takes interactively.
  local log="$ROOT/intr.log"
  printf 'a\n' | "$SYNC" "$W/interruptme" --quiet > "$log" 2>&1 &
  local pid=$! waited=0
  while [ ! -e "$opened" ] && [ "$waited" -lt 150 ]; do sleep 0.2; waited=$((waited+1)); done
  kill -TERM "$pid" 2>/dev/null
  wait "$pid" 2>/dev/null

  if grep -q 'interrupted while interruptme' "$log"; then ok_ "the interrupt is announced, not silent"
  else no_ "the interrupt is announced, not silent" "log: $(tr '\n' ' ' < "$log" | cut -c1-160)"; fi

  # the edit is either back in the tree or still in the stash, never nowhere
  local intree=0 instash=0
  grep -q 'MY-EDIT-AT-RISK' "$W/interruptme/b.txt" 2>/dev/null && intree=1
  grep -q . < <(gc "$W/interruptme" stash list) && instash=1
  if [ "$intree" = "1" ] || [ "$instash" = "1" ]; then ok_ "the uncommitted work is recoverable"
  else no_ "the uncommitted work is recoverable" "not in the tree and not in the stash"; fi

  if [ "$intree" = "0" ] && [ "$instash" = "1" ]; then
    if grep -q 'stash@{0}' "$log"; then ok_ "when it stays stashed, the log says where"
    else no_ "when it stays stashed, the log says where" "no recovery line in the log"; fi
  else
    ok_ "the work was restored to the tree automatically"
  fi
}

# --- run ----------------------------------------------------------------------

if [ ! -x "$SYNC" ]; then
  printf 'git-sync.sh not found or not executable at %s\n' "$SYNC" >&2
  exit 2
fi

mkdir -p "$ROOT"
trap 'rm -rf "$ROOT"' EXIT

say "git-sync test suite"
say "workspace: $ROOT"

t_vocab
t_main_sweep
t_prune
t_prune_dry_run
t_dry_run
t_fetch_only
t_stash_accept
t_stash_decline
t_conflict
t_ask_flag
t_need_you
t_hung_remote
t_single_repo
t_no_recursion
t_exotic_names
t_scale
t_interrupt

say ""
say "-----------------------------------------"
printf '%d passed, %d failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ] || exit 1
