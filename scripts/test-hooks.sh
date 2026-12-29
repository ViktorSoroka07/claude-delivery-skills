#!/bin/sh
# Self-tests for the hooks (hooks/*.py). Each test feeds a
# hook the JSON payload the harness sends it and asserts on the verdict; the
# commit-time tests build a throwaway repo with real staged content. Run from
# anywhere inside the repo; exits non-zero on any FAIL or UNMEASURED row (the
# landing sweep's budget rows, below). Every hook fails open,
# so an import or syntax error is invisible in a session - the smoke tests
# here are the only place such a break surfaces.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d) || { echo "test-hooks: mktemp -d failed" >&2; exit 1; }
trap 'rm -rf "$WORK"' EXIT
# Payload paths travel inside JSON on stdin, which Git Bash never rewrites: a
# native Windows Python reads mktemp's /tmp/... as a missing directory on the
# current drive, and every hook falls silent. pwd -W gives the drive form.
WORK=$(cd "$WORK" && { pwd -W 2>/dev/null || pwd; }) || exit 1
fwd() { # $1 = text a hook printed; a path in it spelled with backslashes (C:\\Users\\x, or doubled inside JSON) read with slashes, the form the expectation is written in
  printf '%s' "$1" | sed 's#\\\{1,\}#/#g'
}
real() { # $1 = a folder; its resolved path as a hook prints it: the drive form (C:/...) on Windows, the symlink-free one elsewhere
  (cd "$1" && { pwd -W 2>/dev/null || pwd -P; })
}
# A hook that keeps a record falls back to the home or temp folder where the
# variable a row points at the throwaway tree goes unread, and a mutation sweep
# removes such reads one at a time. Set here, outside the hooks, the folders a
# fallback reaches are the tree's too, so no mutant's run writes a test figure
# into the real record.
mkdir -p "$WORK/home" "$WORK/tmp" "$WORK/plugin-data"
HOME="$WORK/home"
USERPROFILE="$WORK/home"
TMPDIR="$WORK/tmp"
CLAUDE_PLUGIN_DATA="$WORK/plugin-data"
XDG_STATE_HOME="$WORK/home/.local/state"
XDG_DATA_HOME="$WORK/home/.local/share"
XDG_CONFIG_HOME="$WORK/home/.config"
XDG_CACHE_HOME="$WORK/home/.cache"
export HOME USERPROFILE TMPDIR CLAUDE_PLUGIN_DATA XDG_STATE_HOME XDG_DATA_HOME XDG_CONFIG_HOME XDG_CACHE_HOME
# The same holds for every variable a hook reads to decide: one exported by
# whoever runs the suite - a headless session's entry point, a budget set to 0 -
# turns a row's verdict for a reason the row does not name. Each row sets only
# what it tests. Git's global and system config are shut out for the same reason.
unset CLAUDE_CODE_ENTRYPOINT CLAUDE_CONFIG_DIR CLAUDE_PROJECT_DIR CLAUDE_PLUGIN_ROOT \
  CLAUDE_CODE_REMOTE_MEMORY_DIR CLAUDE_COWORK_MEMORY_PATH_OVERRIDE DELIVERY_SKILLS_REVIEW_DIR \
  DELIVERY_SKILLS_CONTEXT_WINDOW CLAUDE_CODE_AUTO_COMPACT_WINDOW CLAUDE_CODE_DISABLE_1M_CONTEXT DELIVERY_SKILLS_STARTUP_BUDGET DELIVERY_SKILLS_COLD_RETURN_TOKENS \
  DELIVERY_SKILLS_SWEEP_BUDGET DELIVERY_SKILLS_TREE_BUDGET DELIVERY_SKILLS_LONG_WAIT DELIVERY_SKILLS_PILOT_ACTS DELIVERY_SKILLS_WAIT_PATTERN \
  DELIVERY_SKILLS_SESSION_LAUNCHERS
GIT_CONFIG_GLOBAL=/dev/null
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM
PY=$(command -v python3 || command -v python)
# Native Windows Python has neither the uid nor the modes a private folder is
# checked by, and its temp directory is the user's own.
HAS_UID=$("$PY" -c 'import os; print(int(hasattr(os, "getuid")))')
fails=0
owed=0
unmeasured=

WRITE_HOOK="$ROOT/hooks/comment-discipline.py"
COMMIT_HOOK="$ROOT/hooks/comment-discipline-commit.py"
LAND_HOOK="$ROOT/hooks/landed-branch.py"
BODY_HOOK="$ROOT/hooks/hard-wrapped-body.py"
HASH_HOOK="$ROOT/hooks/commit-body-reference.py"
GATE_PATH_HOOK="$ROOT/hooks/hooks-path-missing.py"
MODEL_HOOK="$ROOT/hooks/start-without-model.py"
FIXUP_HOOK="$ROOT/hooks/fixup-unfolded.py"

check() { # $1 = description, $2 = expected exit, $3 = actual exit
  if [ "$2" = "$3" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (expected exit $2, got $3)"
    fails=$((fails+1))
  fi
}

read_out() { # $1 = what a failed check read; a CI leg's log is all there is of it
  if [ -n "$1" ]; then printf '%s\n' "$1" | head -n 20 | sed 's/^/    | /'; fi
}

contains() { # $1 = description, $2 = haystack, $3 = needle
  case "$2" in
    *"$3"*) echo "PASS: $1" ;;
    *) echo "FAIL: $1 (output lacks '$3')"; read_out "$2"; fails=$((fails+1)) ;;
  esac
}

lacks() { # $1 = description, $2 = haystack, $3 = needle
  case "$2" in
    *"$3"*) echo "FAIL: $1 (output contains '$3')"; read_out "$2"; fails=$((fails+1)) ;;
    *) echo "PASS: $1" ;;
  esac
}

# A stop's line to the person watching, which no model reads.
NEEDED=", and nothing is needed from you."
stop_line() { # $1 = hook, $2 = its output, $3 = how the planned-stop sentence ends
  line=$(printf '%s' "$2" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["systemMessage"])' 2>/dev/null)
  contains "$1 tells the person its stop is planned" "$line" "This is a planned stop: nothing failed$3"
  lacks "$1 keeps the harness's label out of that line" "$line" "hook error"
}

empty() { # $1 = description, $2 = haystack
  if [ -z "$2" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (expected no output, got '$2')"
    fails=$((fails+1))
  fi
}

mkrepo() {
  R="$WORK/$1"
  mkdir -p "$R"
  cd "$R" || exit 9
  git init -q .
  git config user.name Test
  git config user.email test@example.com
}

write_payload() { # $1 = file_path, $2 = new_string (no quotes/backslashes)
  printf '{"tool_name":"Edit","tool_input":{"file_path":"%s","new_string":"%s"}}' "$1" "$2"
}

commit_payload() { # $1 = command (no quotes/backslashes)
  printf '{"tool_name":"Bash","tool_input":{"command":"%s"}}' "$1"
}

land_payload() { # $1 = command (no quotes/backslashes); the run is said to have taken five seconds
  printf '{"tool_name":"Bash","tool_input":{"command":"%s"},"duration_ms":5000}' "$1"
}

land_fresh() { # $1 = repository, $2 = the branch the merge records (default feature/x): a new commit of it lands on the repository's main (master where no main exists) now, through the reflog entry a fast-forward merge writes, the work tree untouched
  d=main
  git -C "$1" rev-parse -q --verify refs/heads/main >/dev/null || d=master
  c=$(git -C "$1" commit-tree -p "refs/heads/$d" -m next "refs/heads/$d^{tree}") || exit 9
  git -C "$1" update-ref "refs/heads/${2:-feature/x}" "$c"
  git -C "$1" update-ref -m "merge ${2:-feature/x}: Fast-forward" "refs/heads/$d" "$c"
}

# 1. Both hooks survive garbage stdin - the fail-open path. A broken import
#    exits 1 here, and this is the only harness that ever sees it.
printf '' | "$PY" "$WRITE_HOOK"
check "write hook fails open on empty stdin" 0 $?
printf '' | "$PY" "$COMMIT_HOOK"
check "commit hook fails open on empty stdin" 0 $?
printf '' | "$PY" "$LAND_HOOK"
check "landing hook fails open on empty stdin" 0 $?
printf '' | "$PY" "$BODY_HOOK"
check "body hook fails open on empty stdin" 0 $?
printf '' | "$PY" "$HASH_HOOK"
check "commit-body hook fails open on empty stdin" 0 $?
printf '' | "$PY" "$GATE_PATH_HOOK"
check "hooks-path hook fails open on empty stdin" 0 $?

# 2. Write hook: a narrative tell in an edit warns (exit 2, stderr names it).
out=$(write_payload /x/f.py '# previously a loop\nx = 1\n' | "$PY" "$WRITE_HOOK" 2>&1)
check "write hook flags a narrative tell" 2 $?
contains "write hook stderr names the backstop" "$out" "backstop"

write_payload /x/f.py '# otherwise the loop runs twice\nx = 1\n' | "$PY" "$WRITE_HOOK" 2>/dev/null
check "write hook flags the skill's own draft-grep tell (otherwise)" 2 $?

# 3. Write hook: an earned present-tense comment passes, including one using
#    phrasing near the tell list ("without a ...") - the false-positive guard.
write_payload /x/f.py '# index is sorted by key\nx = 1\n' | "$PY" "$WRITE_HOOK" 2>/dev/null
check "write hook passes a clean invariant comment" 0 $?
write_payload /x/f.py '# deadlocks without a timeout on the outer lock\nx = 1\n' | "$PY" "$WRITE_HOOK" 2>/dev/null
check "write hook passes a present-tense invariant near the tell list" 0 $?

# 4. Write hook: prose files are exempt.
write_payload /x/notes.md '# previously a loop\n' | "$PY" "$WRITE_HOOK" 2>/dev/null
check "write hook skips markdown" 0 $?

# 5. Commit hook: a staged tell is reported when a commit command runs.
mkrepo t5
printf '# previously a loop\nx = 1\n' > f.py
git add f.py
out=$(commit_payload 'git commit -m x' | "$PY" "$COMMIT_HOOK")
check "commit hook exits 0 (warn-only)" 0 $?
contains "commit hook reports the staged tell" "$out" "narrative tells"
lacks "commit hook reports the line without the diff prefix" "$out" "tells: +"

# 6. Commit hook: a non-commit command stays silent with tells staged.
out=$(commit_payload 'git status' | "$PY" "$COMMIT_HOOK")
lacks "commit hook ignores non-commit commands" "$out" "narrative tells"

# 7. Commit hook: the staged diff is read repo-wide, not relative to the
#    session CWD - a session parked in a subdirectory must still see a tell
#    staged elsewhere in the tree.
mkrepo t7
mkdir -p sub
printf '# previously a loop\nx = 1\n' > f.py
printf 'clean = 1\n' > sub/g.py
git add f.py sub/g.py
cd sub || exit 9
out=$(commit_payload 'git commit -m x' | "$PY" "$COMMIT_HOOK")
contains "commit hook sees staged tells outside the CWD subtree" "$out" "narrative tells"

# 8. Commit hook: commit -a also sweeps unstaged edits to tracked files.
mkrepo t8
printf 'x = 1\n' > f.py
git add f.py
git commit -qm init
printf '# previously a loop\ny = 2\n' >> f.py
out=$(commit_payload 'git commit -am x' | "$PY" "$COMMIT_HOOK")
contains "commit hook sweeps unstaged tracked edits under -a" "$out" "narrative tells"

# 9. Commit hook: staged markdown is exempt, an earned invariant passes.
mkrepo t9
printf 'previously this said otherwise\n' > notes.md
printf '# deadlocks without a timeout on the outer lock\nx = 1\n' > f.py
git add notes.md f.py
out=$(commit_payload 'git commit -m x' | "$PY" "$COMMIT_HOOK")
lacks "commit hook skips markdown and earned invariants" "$out" "narrative tells"

# 9b. Commit hook: git gives a file's bytes as they are, so one line in
#     another encoding must not cost the tells beside it.
mkrepo t9b
printf 'name = "\310\354\377"\n# previously a loop\nx = 1\n' > f.py
git add f.py
out=$(commit_payload 'git commit -m x' | "$PY" "$COMMIT_HOOK" 2>&1)
contains "commit hook reports a tell beside a line that is not UTF-8" "$out" "narrative tells"
lacks "commit hook reads a line that is not UTF-8 without an error" "$out" "Traceback"
strict_readers() { # $@ = Python files; each asking a command for text without errors="replace"
  "$PY" - "$@" <<'EOF'
import ast, sys
for path in sys.argv[1:]:
    with open(path, encoding="utf-8") as f:
        calls = [n for n in ast.walk(ast.parse(f.read(), path)) if isinstance(n, ast.Call)]
    for call in calls:
        kw = {k.arg: getattr(k.value, "value", None) for k in call.keywords}
        if (ast.unparse(call.func).startswith("subprocess.") and kw.keys() & {"text", "universal_newlines", "encoding"}
                and kw.get("errors") != "replace"):
            print(path)
EOF
}
printf 'subprocess.run(argv, text=True)\n' > "$WORK/strict.py"
contains "a hook that decodes a command's output strictly is found" "$(strict_readers "$WORK/strict.py")" "strict.py"
printf 'subprocess.run(argv,\n               encoding="utf-8")\n' > "$WORK/named.py"
contains "a strict decode under a named encoding is found" "$(strict_readers "$WORK/named.py")" "named.py"
printf 'subprocess.run(argv, encoding="utf-8", errors="replace")\n' > "$WORK/lenient.py"
empty "a decode that replaces what it cannot read passes" "$(strict_readers "$WORK/lenient.py" 2>&1)"
empty "no hook decodes a command's output strictly" "$(strict_readers "$ROOT"/hooks/*.py 2>&1)"

# 10. Commit hook: 'git -C <dir> commit' and 'cd <dir> && git commit' target
#     the named repo - the session repo's staged lines are not that commit's,
#     and the target repo's staged lines are.
mkrepo t10b
TARGET=$(pwd -W 2>/dev/null || pwd)
printf 'x = 1\n' > f.py
git add f.py
mkrepo t10a
printf '# previously a loop\nx = 1\n' > f.py
git add f.py
out=$(commit_payload "git -C $TARGET commit -m x" | "$PY" "$COMMIT_HOOK")
lacks "commit hook -C: session-repo tells not pinned on a clean target" "$out" "narrative tells"
( cd "$TARGET" && printf '# previously a loop\ny = 2\n' > g.py && git add g.py )
out=$(commit_payload "cd $TARGET && git commit -m x" | "$PY" "$COMMIT_HOOK")
contains "commit hook cd prefix: target-repo tells are seen" "$out" "narrative tells"

# 10b. Quoted directory arguments resolve too - quoting the path is the
#      default in generated shell, so the backstop must follow it.
out=$(printf '%s' "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"cd \\\"$TARGET\\\" && git commit -m x\"}}" | "$PY" "$COMMIT_HOOK")
contains "commit hook follows a double-quoted cd path" "$out" "narrative tells"
out=$(printf '%s' "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"git -C \\\"$TARGET\\\" commit -m x\"}}" | "$PY" "$COMMIT_HOOK")
contains "commit hook follows a double-quoted -C path" "$out" "narrative tells"

# 10c. A cd on its own line of a multi-line command is a separator too. Run
#      from a clean session repo, so a hit can only come from the target.
mkrepo t10c
printf 'clean = 1\n' > f.py
git add f.py
out=$(printf '%s' "{\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"ls\\ncd $TARGET\\ngit commit -m x\"}}" | "$PY" "$COMMIT_HOOK")
contains "commit hook follows a newline-separated cd" "$out" "narrative tells"

# 11. Commit hook: a directory the command names but the parse cannot resolve
#     means silence, not a scan of the session repo.
out=$(commit_payload "cd $WORK/no-such-dir && git commit -m x" | "$PY" "$COMMIT_HOOK")
lacks "commit hook stays silent on an unresolvable target dir" "$out" "narrative tells"

# 12. Commit hook: flag-lookalikes inside the quoted message are message text.
mkrepo t12
printf 'x = 1\n' > f.py
git add f.py
git commit -qm init
printf '# previously a loop\ny = 2\n' >> f.py
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"git commit -m \"support --all flag\""}}' | "$PY" "$COMMIT_HOOK")
lacks "commit hook does not read the -m message as a -a flag" "$out" "narrative tells"

# 13. Commit hook: a staged patch file's quoted diff content is not commentary.
mkrepo t13
printf -- '--- a/f.py\n+++ b/f.py\n@@ -1 +1,2 @@\n x = 1\n+# previously a loop\n' > fix.patch
git add fix.patch
out=$(commit_payload 'git commit -m x' | "$PY" "$COMMIT_HOOK")
lacks "commit hook skips staged patch-file content" "$out" "narrative tells"

# 14. Landing hook: each forge CLI's merge fires the reminder (exit 2, stderr
#     names the backstop). Run from a plain directory, so a match here can only
#     come from the command text - no repo state is consulted on this path.
cd "$WORK" || exit 9
out=$(land_payload 'gh pr merge 42 --squash --delete-branch' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook fires on a forge merge" 2 $?
contains "landing hook stderr names the backstop" "$out" "landing-merged-work"
land_payload 'glab mr merge 7' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on the second forge CLI" 2 $?
land_payload 'az repos pr update --id 5 --status completed' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on the third forge CLI" 2 $?

# 15. Landing hook: a local merge fires where it moved the default branch and
#     stays quiet from a feature branch - the same command there syncs the
#     target in. Each firing row first lands the branch the way the command
#     would have (land_fresh); the hook reads only what the repository recorded.
mkrepo t15
printf 'x = 1\n' > f.py
git add f.py
git commit -qm init
land_fresh "$WORK/t15"
land_payload 'git merge feature/x' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a local merge from the default branch" 2 $?
git checkout -q feature/x
land_payload 'git merge origin/main' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet syncing the target into a feature branch" 0 $?

# 16. Landing hook: the plumbing commands the skill itself runs are not merges.
git checkout -q -
land_payload 'git merge-base --is-ancestor abc123 def456' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook ignores git merge-base" 0 $?
land_payload 'gh pr merge --help' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook ignores a help invocation" 0 $?
land_payload 'git merge --abort' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook ignores an aborted merge" 0 $?
land_payload 'test -d .git/rebase-merge && echo rebasing' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook does not read a path through .git as a merge" 0 $?
land_fresh "$WORK/t15"
land_payload 'git --no-pager -C . merge feature/x' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a merge behind git's own options" 2 $?
land_fresh "$WORK/t15"
land_payload 'git -c commit.gpgsign=false merge feature/x' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a merge behind a config key that starts with another verb" 2 $?

# 17. Landing hook: a merge named inside a quoted message is message text, and
#     a failed tool call is not a landing.
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"git commit -m \"land it with gh pr merge\""}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook does not read a quoted message as a merge" 0 $?
out=$(land_payload 'git commit -q -F - <<EOF\nRecount the cards\n\nThe fifth skill closes the work out after the merge lands.\nEOF' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook does not read a heredoc commit body as a merge" 0 $?
out=$(land_payload 'gh pr comment 42 --body-file - <<EOF\nReady once gh pr merge runs\nEOF' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook does not read a heredoc body naming a forge merge as one" 0 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 42"},"tool_response":{"is_error":true}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook stays quiet when the command failed" 0 $?
"$PY" -c 'import json, sys; h = json.load(open(sys.argv[1]))["hooks"]; sys.exit(0 if any("landed-branch.py" in c["command"] for g in h.get("PostToolUseFailure", []) if g["matcher"] == "Bash" for c in g["hooks"]) else 1)' "$ROOT/hooks/hooks.json"
check "landing hook is registered on the failure event a command ending in a failing step raises" 0 $?
out=$(printf '%s' '{"tool_name":"Bash","hook_event_name":"PostToolUseFailure","tool_input":{"command":"gh pr merge 42"},"error":"Exit code 1"}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook stays quiet on a forge merge reported through the failure event" 0 $?
land_fresh "$WORK/t15"
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"git merge feature/x && ls .githooks/pre-push"},"tool_response":{"is_error":true},"duration_ms":5000}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook fires on a local landing whose command failed at a later step" 2 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --auto --squash"},"tool_response":{"stdout":"","stderr":"Pull request #12 will be automatically merged via squash when all requirements are met"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook stays quiet on a forge merge that only armed auto-merge" 0 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --auto --squash"},"tool_response":{"stdout":"","stderr":"Merged pull request #12 (Land it)"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook fires on an auto-merge the forge carried out at once" 2 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --auto --squash"},"tool_response":{"stdout":"","stderr":"Squashed and merged pull request #12 (Land it)"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook fires on an auto-merge the forge squashed at once" 2 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --auto --squash 2>&1"},"tool_response":{"stdout":"Merged pull request #12 (Land it)","stderr":""}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook reads the forge's report of a merge from its standard output too" 2 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --squash && grep -h landed notes.txt"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook reads a forge merge's flags from its own command, not the next one's" 2 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --squash"},"tool_response":{"stdout":"","stderr":"Pull request #12 will be added to the merge queue for main when ready"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook stays quiet on a forge merge that only joined a merge queue" 0 $?
out=$(printf '%s' '{"tool_name":"Bash","tool_input":{"command":"gh pr merge 12 --disable-auto && glab mr merge 7 --when-pipeline-succeeds"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook stays quiet disarming or arming an auto-merge" 0 $?
out=$(printf '%s' '{"tool_name":"Edit","tool_input":{"command":"gh pr merge 42"}}' | "$PY" "$LAND_HOOK" 2>&1)
check "landing hook ignores non-Bash tools" 0 $?

# 17a. Landing hook: a local merge is read in the repository it ran in, not in
#      the session's. The hook runs after the command, in the directory the
#      command left the shell in, so the directory it started in comes from
#      the call's record in the transcript (a subagent's own file for a
#      subagent's call); where neither tells, a path the command names relative
#      to a directory it changed is silence.
land_at() { # $1 = command, $2 = the directory its record says it started in ('' = no transcript), $3 = a subagent's id, $4 = where earlier calls of the same message left the shell, oldest first and |-separated, their results written after this call's record
  "$PY" - "$1" "$2" "${3:-}" "$WORK/t17a-session" "${4:-}" <<'EOF'
import json, os, sys
command, start, agent, base, earlier = sys.argv[1:]
payload = {"tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": "toolu_land", "duration_ms": 5000}
if start:
    call = {"type": "assistant", "cwd": start, "message": {"content": [
        {"type": "tool_use", "id": "toolu_land", "name": "Bash", "input": {"command": command}}]}}
    other = {"type": "user", "cwd": os.path.dirname(base), "message": {"content": "go"}}
    result = {"type": "user", "cwd": os.path.dirname(base), "message": {"content": [
        {"type": "tool_result", "tool_use_id": "toolu_land", "content": "done"}]}}
    if agent:
        os.makedirs(os.path.join(base, "subagents"), exist_ok=True)
        with open(os.path.join(base, "subagents", "agent-%s.jsonl" % agent), "w") as f:
            f.write(json.dumps(call) + "\n" + json.dumps(result) + "\n")
        payload["agent_id"], call = agent, other
    records = [other, call]
    for i, cwd in enumerate(filter(None, earlier.split("|"))):
        records.append({"type": "user", "cwd": cwd, "message": {"content": [
            {"type": "tool_result", "tool_use_id": "toolu_earlier%d" % i, "content": "moved"}]}})
    with open(base + ".jsonl", "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in records + [result]))
    payload["transcript_path"] = base + ".jsonl"
print(json.dumps(payload))
EOF
}
mkrepo t17a-default
git commit -q --allow-empty -m init
git branch feature/x
mkrepo t17a-feature
git commit -q --allow-empty -m init
git checkout -q -b feature/y
cd "$WORK/t17a-default" || exit 9
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-feature && git merge -q --no-edit main" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a merge cd'd into a repository on a feature branch" 0 $?
land_fresh "$WORK/t17a-default"
land_payload "git -C $WORK/t17a-feature merge main" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a merge -C'd into a repository on a feature branch" 0 $?
land_fresh "$WORK/t17a-default"
(cd "$WORK/t17a-default" && land_payload "git -C $WORK/t17a-feature merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null)
check "landing hook reads a merge -C'd elsewhere there alone, not where the command started" 0 $?
land_fresh "$WORK/t17a-default"
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
land_payload 'cd $TMPDIR/scratch && git merge main' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet where the merge's directory cannot be told" 0 $?
land_fresh "$WORK/t17a-default"
land_at '(cd ../t17a-feature && git merge main)' "$WORK/t17a-default" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a merge behind a directory change it cannot follow" 0 $?
land_fresh "$WORK/t17a-default"
land_at 'pushd ../t17a-feature && git merge main' "$WORK/t17a-default" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a merge after a pushd" 0 $?
land_fresh "$WORK/t17a-default"
# shellcheck disable=SC2016  # as above
land_at 'cd $TMPDIR/scratch && git merge main' "$WORK/t17a-default" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a directory it cannot tell, even knowing where the command started" 0 $?
cd "$WORK/t17a-feature" || exit 9
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-default && git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a merge cd'd into a repository on its default branch" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "git -C $WORK/t17a-default merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a merge -C'd into a repository on its default branch" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "git merge origin/main; git -C $WORK/t17a-default merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires when a later merge in the command lands" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-default; git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a cd's directory without the semicolon that ends it" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-default&&git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a cd's directory up to the operator that ends it" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "git -C $WORK -C t17a-default merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook applies every -C of the merge in order" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-feature || cd $WORK/t17a-default; git merge main" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet behind a cd that may not have run" 0 $?
land_fresh "$WORK/t17a-default"
land_payload "true | cd $WORK/t17a-default; git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook does not follow a cd run inside a pipeline" 0 $?
ln -s "$WORK/t17a-feature/.git" "$WORK/t17a-default/lnk" 2>/dev/null
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK/t17a-default/lnk && cd .. && git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads cd .. through a symlink the way cd does, by the path" 2 $?
land_fresh "$WORK/t17a-default"
land_at 'cd t17a-feature && cd ../t17a-default && git merge feature/x' "$WORK" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook follows a relative cd from the cd before it" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "W=$WORK; M=\$W/t17a-default; git -C \$M merge --ff-only feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a directory through variables the command assigned before the merge" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "M=$WORK/t17a-default && git -C \${M} merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a braced variable the command assigned" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "M=$WORK/t17a-default; M=$WORK/t17a-feature; git -C \$M merge main" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a variable's last assignment before the merge" 0 $?
land_fresh "$WORK/t17a-default"
land_payload "D=$WORK/t17a-default; D=$WORK/t17a-feature true; cd \$D && git merge feature/x" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook does not read an assignment that only prefixes a command as the shell's" 2 $?
land_fresh "$WORK/t17a-default"
land_payload "git -C \$M merge main; M=$WORK/t17a-default" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook does not read a variable assigned after the merge" 0 $?
land_fresh "$WORK/t17a-default"
land_payload "cd $WORK; M= t17a-default; git -C \$M merge main" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads an empty assignment as empty, not as the word after it" 0 $?
land_fresh "$WORK/t17a-default"
land_at 'cd ../t17a-default && git merge --ff-only feature/x' "$WORK/t17a-feature" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a relative cd from the directory the call's record started in" 2 $?
land_fresh "$WORK/t17a-default"
land_at 'cd ../t17a-default && git merge --ff-only feature/x' '' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a relative cd with no record of where it started" 0 $?
land_fresh "$WORK/t17a-default"
land_at 'git merge feature/x; cd ../t17a-feature' "$WORK/t17a-default" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a merge in the directory it started in when a cd follows it" 2 $?
land_fresh "$WORK/t17a-default"
land_at 'git merge feature/x; cd ../t17a-feature' "$WORK/t17a-default" agent1 | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook finds a subagent's call in the subagent's own transcript" 2 $?
cd "$WORK/t17a-default" || exit 9
land_fresh "$WORK/t17a-default"
land_at 'cd t17a-default && git merge feature/x' "$WORK" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a relative cd once, not again from where it left the shell" 2 $?
land_fresh "$WORK/t17a-default"
land_at 'git merge feature/x' "$WORK/t17a-feature" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a command that changes no directory where it ran, whatever its record says" 2 $?
land_fresh "$WORK/t17a-default"
land_at 'cd t17a-default && git merge feature/x' "$WORK/t17a-feature" '' "$WORK/t17a-feature|$WORK" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook starts a call where an earlier call of its message left the shell" 2 $?
land_fresh "$WORK/t17a-default"
land_at "cd $WORK/t17a-default && git merge feature/x" "$WORK/t17a-gone" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook still reads an absolute cd when the directory the call started in is gone" 2 $?

# 17c. Landing hook: a merge lands only where the repository recorded one while
#      the command ran - not a merge that stopped on a conflict or a refused
#      fast-forward while the pipe exited zero, not a merge of the default
#      branch's own upstream, not another session's landing in the same
#      seconds - and does land where a checkout took HEAD off the branch
#      afterwards, or where a commit finished a stopped merge. Each merge here
#      is run for real before the hook reads it.
lrun() { # $1 = command (no quotes/backslashes): runs it here, then hands the hook its payload
  sh -c "$1" >/dev/null 2>&1
  land_payload "$1" | "$PY" "$LAND_HOOK" 2>/dev/null
}
git init -q --bare "$WORK/t17c-origin.git"
mkrepo t17c
git symbolic-ref HEAD refs/heads/main
printf 'a\n' > f.txt
git add f.txt
git commit -qm init
git remote add origin "$WORK/t17c-origin.git"
git push -q -u origin main 2>/dev/null
git clone -q "$WORK/t17c-origin.git" "$WORK/t17c-other" 2>/dev/null
git -C "$WORK/t17c-other" config user.name Test
git -C "$WORK/t17c-other" config user.email test@example.com
upstream_moves() { # the remote's main gains a commit another clone pushed
  git -C "$WORK/t17c-other" checkout -q main
  git -C "$WORK/t17c-other" pull -q --ff-only 2>/dev/null
  git -C "$WORK/t17c-other" commit -q --allow-empty -m upstream
  git -C "$WORK/t17c-other" push -q origin main 2>/dev/null
}
git checkout -q -b feature/c
printf 'b\n' > f.txt
git commit -qam c
git checkout -q main
printf 'c\n' > f.txt
git commit -qam m
lrun 'git merge --no-edit feature/c 2>&1 | tail -1'
check "landing hook stays quiet on a merge that stopped on a conflict though its pipe exited zero" 0 $?
printf 'd\n' > f.txt
git add f.txt
lrun 'git commit -q --no-edit'
check "landing hook fires on the commit that finishes a stopped merge" 2 $?
lrun 'git commit -q --allow-empty -m more'
check "landing hook stays quiet on an ordinary commit on the default branch" 0 $?
lrun 'git merge feature/c 2>&1 | tail -1'
check "landing hook stays quiet on a merge with nothing left to land" 0 $?
git checkout -q -b feature/d HEAD~1
git commit -q --allow-empty -m d
git checkout -q main
lrun 'git merge --ff-only feature/d 2>&1 | tail -1'
check "landing hook stays quiet on a refused fast-forward though its pipe exited zero" 0 $?
git push -q origin main 2>/dev/null
upstream_moves
git fetch -q origin
lrun 'git merge --ff-only origin/main'
check "landing hook stays quiet on a merge of the default branch's own upstream" 0 $?
upstream_moves
lrun 'git fetch -q origin main && git merge --ff-only FETCH_HEAD'
check "landing hook stays quiet on a merge of the upstream a fetch left in FETCH_HEAD" 0 $?
upstream_moves
lrun 'git fetch -q && git merge --ff-only @{u}'
check "landing hook stays quiet on a merge of the branch's @{u}" 0 $?
git -C "$WORK/t17c-other" checkout -q -b feature/f
git -C "$WORK/t17c-other" commit -q --allow-empty -m f
git -C "$WORK/t17c-other" push -q origin feature/f 2>/dev/null
lrun 'git fetch -q origin feature/f && git merge -q --no-edit FETCH_HEAD'
check "landing hook fires on a merge of another branch a fetch left in FETCH_HEAD" 2 $?
git checkout -q -b feature/g
git commit -q --allow-empty -m g
git checkout -q main
lrun 'git merge -q --no-edit feature/g && git checkout -q feature/g'
check "landing hook fires on a landing followed by a checkout off the default branch" 2 $?
git checkout -q main
land_fresh "$WORK/t17c" feature/z
lrun 'git merge --ff-only feature/d 2>&1 | tail -1'
check "landing hook stays quiet on a failed merge when another session lands in the same seconds" 0 $?
git checkout -q -b feature/h
git commit -q --allow-empty -m h
git checkout -q main
B=feature/h
export B
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
lrun 'git merge -q --no-edit $B'
check "landing hook fires on a merge of a branch the command names through a variable it never assigned" 2 $?
git checkout -q -b feature/i
printf 'i\n' > f.txt
git commit -qam i
git checkout -q main
printf 'j\n' > f.txt
git commit -qam j
git merge -q --no-edit feature/i >/dev/null 2>&1
printf 'k\n' > f.txt
git add f.txt
lrun 'GIT_EDITOR=true git merge --continue'
check "landing hook fires on the merge --continue that finishes a stopped merge" 2 $?
(GIT_COMMITTER_DATE="$(($(date +%s) - 3600)) +0000" && export GIT_COMMITTER_DATE && land_fresh "$WORK/t17c" feature/old)
land_payload 'git merge feature/old' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet on a landing recorded before the command began" 0 $?
land_record() { # $1 = command, $2 = seconds before now the call's record was stamped ('' = no transcript): a payload with no run duration
  "$PY" - "$1" "$2" "$WORK/t17c-session.jsonl" <<'EOF'
import datetime, json, sys
command, ago, path = sys.argv[1:]
payload = {"tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": "toolu_rec"}
if ago:
    stamp = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=int(ago))
    with open(path, "w") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": stamp.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "message": {"content": [
            {"type": "tool_use", "id": "toolu_rec", "name": "Bash", "input": {"command": command}}]}}) + "\n")
    payload["transcript_path"] = path
print(json.dumps(payload))
EOF
}
land_fresh "$WORK/t17c" feature/r
land_record 'git merge feature/r' 3 | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook times a run with no duration from its call's record" 2 $?
land_record 'git merge feature/r' 60 | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a call's record stamped a minute before the landing" 2 $?
land_record 'git merge feature/r' '' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook stays quiet where nothing says when the command began" 0 $?
# A landing is not hidden by a flag of another command in the same line, by
# git's own spelling of `-`, by a subshell the reader cannot follow into, or by
# a run duration of zero; a squash fires once, at the step that stages it; a
# sync spelled as a commit, or finished with a message of the author's own, is
# still a sync, and a push after a landing does not make it one; a commit or a
# merge of an unread name in another worktree is not another session's move.
land_fresh "$WORK/t17c" feature/x3
land_payload 'git merge -q --no-edit feature/x3 || git merge --abort' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a landing whose command also names a merge --abort" 2 $?
land_fresh "$WORK/t17c" feature/x4
land_payload 'git merge --ff-only feature/x4 && grep -h x f.txt' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a landing beside another command's -h" 2 $?
c=$(git commit-tree -p main -m next 'main^{tree}')
git update-ref -m 'merge @{-1}: Fast-forward' refs/heads/main "$c"
land_payload 'git merge --ff-only -' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook fires on a merge of the previous branch typed as -" 2 $?
land_fresh "$WORK/t17c" feature/x6
land_payload "(cd $WORK/t17c && git merge -q feature/x6)" | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a merge in a subshell from the repository the command started in" 2 $?
(GIT_COMMITTER_DATE="$(($(date +%s) - 10)) +0000" && export GIT_COMMITTER_DATE && land_fresh "$WORK/t17c" feature/x8)
land_record 'git merge feature/x8' 20 | "$PY" -c 'import json, sys; p = json.load(sys.stdin); p["duration_ms"] = 0; print(json.dumps(p))' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook reads a run duration of zero as unknown and times the run from its record" 2 $?
git checkout -q -b feature/s
printf 's\n' > s.txt
git add s.txt
git commit -qm s
git checkout -q -b feature/s2
printf 't\n' > t.txt
git add t.txt
git commit -qm t
git checkout -q main
lrun 'git merge --squash -q feature/s && git commit -qm squashed'
check "landing hook fires on a squash and the commit that finishes it in one command" 2 $?
lrun 'git merge --squash feature/s2'
check "landing hook fires on a squash that staged a landing on the default branch" 2 $?
lrun 'git commit -qm squashed-too'
check "landing hook stays quiet on the commit after a squash it already fired on" 0 $?
lrun 'git merge --squash feature/s2'
check "landing hook stays quiet on a squash with nothing left to stage" 0 $?
git commit -q --allow-empty -m earlier
land_fresh "$WORK/t17c" feature/y1
land_fresh "$WORK/t17c" feature/y2
lrun 'git merge --squash feature/s2 && git commit -qm nothing-staged'
check "landing hook stays quiet on a commit after a squash when only an older commit sits in the window" 0 $?
rm .git/SQUASH_MSG
git push -q origin main 2>/dev/null
git -C "$WORK/t17c-other" checkout -q main
git -C "$WORK/t17c-other" pull -q --ff-only 2>/dev/null
printf 'u\n' > "$WORK/t17c-other/f.txt"
git -C "$WORK/t17c-other" commit -qam theirs
git -C "$WORK/t17c-other" push -q origin main 2>/dev/null
printf 'l\n' > f.txt
git commit -qam ours
git fetch -q origin
git merge --no-edit origin/main >/dev/null 2>&1
printf 'r\n' > f.txt
git add f.txt
lrun 'git commit -qm resolved'
check "landing hook stays quiet on a commit with its own message finishing a sync of the upstream" 0 $?
upstream_moves
git fetch -q origin
# shellcheck disable=SC2016  # the command under test spells the upstream as a commit for the hook to read
lrun 'git merge -q --no-edit $(git rev-parse --short origin/main)'
check "landing hook stays quiet on a sync of the upstream spelled as a short commit" 0 $?
git checkout -q -b feature/p
git commit -q --allow-empty -m p
git checkout -q main
lrun 'git merge -q --no-edit feature/p && git push -q origin main'
check "landing hook fires on a landing pushed in the same command" 2 $?
git checkout -q -b feature/p2
git commit -q --allow-empty -m p2
git checkout -q main
lrun 'git merge -q --no-edit feature/p2 && git push -q origin main && git fetch -q origin'
check "landing hook fires on a landing pushed and fetched back in the same command" 2 $?
upstream_moves
GIT_COMMITTER_DATE="$(($(date +%s) - 60)) +0000" git fetch -q origin
lrun 'git merge -q --no-edit origin/main'
check "landing hook stays quiet on a sync of an upstream fetched before the command began" 0 $?
git worktree add -q -b feature/w "$WORK/t17c-w" main 2>/dev/null
git checkout -q -b feature/k
printf 'k1\n' > f.txt
git commit -qam k
git checkout -q main
printf 'k2\n' > f.txt
git commit -qam k2
git merge --no-edit feature/k >/dev/null 2>&1
printf 'k3\n' > f.txt
git add f.txt
git commit -q --no-edit
(cd "$WORK/t17c-w" && lrun 'git commit -q --allow-empty -m wip')
check "landing hook stays quiet on a commit in another worktree while a merge is finished on main" 0 $?
land_fresh "$WORK/t17c" feature/x7
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read
(cd "$WORK/t17c-w" && land_payload 'git merge -q $V' | "$PY" "$LAND_HOOK" 2>/dev/null)
check "landing hook stays quiet on a merge of an unread name in another worktree while main moves" 0 $?
mkrepo t17c-renamed
git symbolic-ref HEAD refs/heads/main
git commit -q --allow-empty -m init
git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master
land_fresh "$WORK/t17c-renamed"
land_payload 'git merge feature/x' | "$PY" "$LAND_HOOK" 2>/dev/null
check "landing hook falls back from an origin HEAD naming a branch that no longer exists" 2 $?
mkrepo t17c-signed
git symbolic-ref HEAD refs/heads/main
ssh-keygen -q -t ed25519 -f "$WORK/sigkey" -N "" -C test >/dev/null 2>&1
printf 'test@example.com %s\n' "$(cat "$WORK/sigkey.pub")" > "$WORK/allowed-signers"
git config gpg.format ssh
git config user.signingkey "$WORK/sigkey"
git config commit.gpgsign true
git config gpg.ssh.allowedSignersFile "$WORK/allowed-signers"
git config log.showSignature true
printf 'a\n' > f.txt
git add f.txt
git commit -qm init
git checkout -q -b feature/q
printf 'q\n' > f.txt
git commit -qam q
git checkout -q main
printf 'm\n' > f.txt
git commit -qam m
git merge --no-edit feature/q >/dev/null 2>&1
printf 'r\n' > f.txt
git add f.txt
lrun 'git commit -q --no-edit'
check "landing hook reads a signed history where the configuration shows signatures in the log" 2 $?

echo
# 17b. Body hook: a pull request or issue body, a comment on either, a review
#      body or a closing comment, sent with a line break mid-sentence warns,
#      from every place a command takes the body; a body whose short lines are
#      list items, table rows, fenced code or HTML stays quiet, as do a merge
#      commit's body, a work item's HTML field and a command that only names
#      the send inside a message.
cd "$WORK" || exit 9
body_payload() { # $1 = file holding the command, $2 = the session cwd, $WORK unless given
  "$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":open(sys.argv[1]).read()},"cwd":sys.argv[2]}))' "$1" "${2:-$WORK}"
}
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
{
  printf 'The export failed on every gateway timeout\nand the operator reran it by hand.\n\n- a list item wrapped\n  onto a second line\n' > wrapped.md
  printf 'One paragraph on one line, however long it runs, never breaks until it ends.\n\n- a list item\n- another item\n\n| Before | After |\n|---|---|\n| short | cells |\n\n```\nshort code\nlines here\n```\n\n<td valign="top">\nhtml cell\n</td>\n' > clean.md
  printf 'gh pr create --title "x" --body-file %s/wrapped.md\n' "$WORK" > cmd-file
  printf 'gh pr edit 42 --body-file wrapped.md\n' > cmd-relative
  printf 'gh pr create --title "x" --body "$(cat %s/wrapped.md)"\n' "$WORK" > cmd-cat
  printf 'az repos pr update --id 5 --description "$(cat wrapped.md)"\n' > cmd-az
  printf 'gh pr create --title "x" --body "$(cat <<'"'"'EOF'"'"'\nThe export failed on every timeout\nand was rerun by hand.\nEOF\n)"\n' > cmd-heredoc
  printf 'gh pr create --title "x" --body "The export failed\nand was rerun."\n' > cmd-literal
  printf 'gh pr create --title "x" --body-file %s/clean.md\n' "$WORK" > cmd-clean
  printf 'The export log, verbatim:\n\n```\nshort code\nlines here\n```\n' > code.md
  printf 'gh issue create --title "x" --body-file %s/wrapped.md\n' "$WORK" > cmd-issue-create
  printf 'gh issue edit 7 -F wrapped.md\n' > cmd-issue-edit
  printf 'gh issue comment 7 --body "$(cat wrapped.md)"\n' > cmd-issue-comment
  printf 'gh pr comment 42 --edit-last -b "The export failed\nand was rerun."\n' > cmd-pr-comment
  printf 'gh issue comment 7 --body-file %s/code.md\n' "$WORK" > cmd-code
  printf 'gh pr merge 42 --squash --body-file %s/wrapped.md\n' "$WORK" > cmd-merge
  printf 'az boards work-item create --type Bug --title x --description "$(cat wrapped.md)"\n' > cmd-work-item
  printf 'gh pr create --title "x" --body-file %s/no-such.md\n' "$WORK" > cmd-missing
  printf 'cd sub && gh pr create --title "x" --body-file wrapped.md\n' > cmd-cd
  printf 'git commit -m "gh pr create --body-file wrapped.md"\n' > cmd-message
  printf 'gh pr review 42 --request-changes --body-file wrapped.md\n' > cmd-review-file
  printf 'gh pr review 42 -c -b "The export failed\nand was rerun."\n' > cmd-review-vote
  printf 'gh pr review 42 --approve\n' > cmd-review-bare
  printf 'gh issue close 7 --comment "The export failed\nand was rerun."\n' > cmd-issue-close
  printf 'gh pr close 12 -c "The export failed\nand was rerun." --delete-branch\n' > cmd-pr-close
  printf 'gh pr close 12 --delete-branch\n' > cmd-close-bare
  printf 'gh pr close 12 --comment "Closing: superseded by the rewrite, which carries the same change in one piece."\n' > cmd-close-long
}
out=$(body_payload cmd-file | "$PY" "$BODY_HOOK")
check "body hook exits 0 (warn-only)" 0 $?
contains "body hook warns on a wrapped body file" "$out" "hard-wrapped"
contains "body hook names the first wrapped line" "$out" "first at line 2"
contains "body hook keeps the pull-request skill's prefix on a wrapping warning" "$out" '"systemMessage": "writing-pr-descriptions backstop: the body carries 2 hard-wrapped'
contains "body hook counts a wrapped list item's second line" "$out" "carries 2 hard-wrapped"
out=$(body_payload cmd-relative | "$PY" "$BODY_HOOK")
contains "body hook resolves a relative body file against the session cwd" "$out" "hard-wrapped"
out=$(body_payload cmd-cat | "$PY" "$BODY_HOOK")
contains "body hook reads a cat substitution" "$out" "hard-wrapped"
out=$(body_payload cmd-az | "$PY" "$BODY_HOOK")
contains "body hook reads the second forge CLI's description" "$out" "hard-wrapped"
out=$(body_payload cmd-heredoc | "$PY" "$BODY_HOOK")
contains "body hook reads a heredoc body" "$out" "hard-wrapped"
out=$(body_payload cmd-literal | "$PY" "$BODY_HOOK")
contains "body hook reads a quoted literal body" "$out" "hard-wrapped"
out=$(body_payload cmd-issue-create | "$PY" "$BODY_HOOK")
contains "body hook reads an issue body" "$out" "hard-wrapped"
out=$(body_payload cmd-issue-edit | "$PY" "$BODY_HOOK")
contains "body hook reads an issue edit's short body-file flag" "$out" "hard-wrapped"
out=$(body_payload cmd-issue-comment | "$PY" "$BODY_HOOK")
contains "body hook reads an issue comment" "$out" "hard-wrapped"
out=$(body_payload cmd-pr-comment | "$PY" "$BODY_HOOK")
contains "body hook reads a pull request comment's short body flag" "$out" "hard-wrapped"
out=$(body_payload cmd-review-file | "$PY" "$BODY_HOOK")
contains "body hook reads a review's body file" "$out" "hard-wrapped"
out=$(body_payload cmd-review-vote | "$PY" "$BODY_HOOK")
contains "body hook reads a review body after the boolean -c vote" "$out" "hard-wrapped"
out=$(body_payload cmd-review-bare | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a review with no body" "$out"
out=$(body_payload cmd-issue-close | "$PY" "$BODY_HOOK")
contains "body hook reads an issue's closing comment" "$out" "hard-wrapped"
out=$(body_payload cmd-pr-close | "$PY" "$BODY_HOOK")
contains "body hook reads a pull request's closing comment" "$out" "hard-wrapped"
out=$(body_payload cmd-close-bare | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a close with no comment" "$out"
out=$(body_payload cmd-close-long | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a closing comment that is one long line" "$out"
out=$(body_payload cmd-clean | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on lists, tables, code and HTML" "$out"
out=$(body_payload cmd-code | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a comment whose short lines are fenced code" "$out"
out=$(body_payload cmd-merge | "$PY" "$BODY_HOOK")
empty "body hook ignores a merge commit's body, which git stores wrapped" "$out"
out=$(body_payload cmd-work-item | "$PY" "$BODY_HOOK")
empty "body hook ignores a work item's description, an HTML field that reflows" "$out"
out=$(body_payload cmd-missing | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a body file it cannot read" "$out"
out=$(body_payload cmd-cd | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on a relative path behind a cd it cannot follow" "$out"
out=$(body_payload cmd-message | "$PY" "$BODY_HOOK")
empty "body hook reads a send named inside a message as message text" "$out"
# A body that carries a tag-shaped token the forge's sanitizer deletes warns
# too, whatever its line breaks: in prose for gh, anywhere for az, work items
# included, whose fields reflow and so stay silent on wrapping.
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
{
  printf 'The handler returns Task<Result> when the <Id> is unset, and logs the <Id>.\n' > token-prose.md
  printf 'Pass `<Id>` or ``<Name>`` through unchanged.\n' > token-span.md
  printf 'Example:\n\n```\nTask<Result> run(<Id> x)\n```\n' > token-fence.md
  printf 'Example:\n\n```\nshort code\n```\n\nThen the <Id> is lost.\n' > token-after-fence.md
  printf '<details>\n<summary>More</summary>\n\nA line with <KBD>Ctrl</KBD> and <sub>low</sub> text<br>\n\n<!-- a note on the <Id> -->\n\n</details>\n\n<table><tr><td valign="top">cell</td></tr></table>\n\n<img src="x.png" alt="y" width="100%%">\n\nSee <https://example.com/a> or <ops@example.com>.\n' > kept-html.md
  printf 'The export failed on every gateway timeout\nand the <Id> was lost.\n' > both.md
  printf 'gh issue comment 7 --body-file %s/token-prose.md\n' "$WORK" > cmd-token-prose
  printf 'gh issue comment 7 --body-file %s/token-span.md\n' "$WORK" > cmd-token-span
  printf 'gh issue comment 7 --body-file %s/token-fence.md\n' "$WORK" > cmd-token-fence
  printf 'gh issue comment 7 --body-file %s/token-after-fence.md\n' "$WORK" > cmd-token-after-fence
  printf 'gh pr create --title "x" --body-file %s/kept-html.md\n' "$WORK" > cmd-kept-html
  printf 'gh pr create --title "x" --body-file %s/both.md\n' "$WORK" > cmd-both
  printf 'az repos pr create --title x --description "$(cat token-span.md)"\n' > cmd-az-token-span
  printf 'az boards work-item update --id 5 --discussion "$(cat token-prose.md)"\n' > cmd-item-token-discussion
  printf 'az boards work-item create --type Bug --title x --description "$(cat token-span.md)"\n' > cmd-item-token-span
  printf 'az boards work-item create --type Bug --title x -d "$(cat token-prose.md)"\n' > cmd-item-token-short
  printf 'az boards work-item update --id 5 --discussion "$(cat wrapped.md)"\n' > cmd-item-wrapped
  printf 'az boards work-item update --id 5 --description "$(cat both.md)"\n' > cmd-item-both
  printf 'az boards work-item update --id 5 --state active --title "Task<Result> fails"\n' > cmd-item-title
}
out=$(body_payload cmd-token-prose | "$PY" "$BODY_HOOK")
contains "body hook warns on a tag-shaped token in a gh comment's prose" "$out" "<Id>"
contains "body hook names every distinct token" "$out" "<Result>"
lacks "body hook names a repeated token once" "$out" "\`<Id>\`, \`<Id>\`"
contains "body hook says the sender still reports success" "$out" "reports success"
contains "body hook offers the entity form" "$out" "&lt;Name&gt;"
contains "body hook asks for the stored body to be read back" "$out" "read the stored body back"
lacks "body hook does not call a token-only body hard-wrapped" "$out" "hard-wrapped"
lacks "body hook names no pull-request skill on a token-only warning" "$out" "writing-pr-descriptions"
contains "body hook opens a token-only warning with what speaks" "$out" '"systemMessage": "body-token: the body carries'
out=$(body_payload cmd-token-span | "$PY" "$BODY_HOOK")
empty "body hook leaves a token inside a code span alone for gh" "$out"
out=$(body_payload cmd-token-fence | "$PY" "$BODY_HOOK")
empty "body hook leaves a token inside a fenced block alone for gh" "$out"
out=$(body_payload cmd-token-after-fence | "$PY" "$BODY_HOOK")
contains "body hook reads the prose after a closed fence for gh" "$out" "<Id>"
out=$(body_payload cmd-kept-html | "$PY" "$BODY_HOOK")
empty "body hook stays quiet on kept HTML, comments and autolinks" "$out"
out=$(body_payload cmd-both | "$PY" "$BODY_HOOK")
contains "body hook gives the wrapping warning beside the token's" "$out" "hard-wrapped"
contains "body hook gives the token warning beside the wrapping's" "$out" "<Id>"
contains "body hook keeps the pull-request skill's prefix when a token rides with the wrapping" "$out" '"systemMessage": "writing-pr-descriptions backstop: the body carries'
out=$(body_payload cmd-az-token-span | "$PY" "$BODY_HOOK")
contains "body hook warns on a token inside a code span of an az pull request" "$out" "<Id>"
out=$(body_payload cmd-item-token-discussion | "$PY" "$BODY_HOOK")
contains "body hook reads a work item's discussion for a token" "$out" "<Id>"
lacks "body hook names no pull-request skill on a work item's token warning" "$out" "writing-pr-descriptions"
out=$(body_payload cmd-item-token-span | "$PY" "$BODY_HOOK")
contains "body hook reads a work item's description for a token, code span or not" "$out" "<Id>"
out=$(body_payload cmd-item-token-short | "$PY" "$BODY_HOOK")
contains "body hook reads a work item's description under its short flag" "$out" "<Id>"
out=$(body_payload cmd-item-wrapped | "$PY" "$BODY_HOOK")
empty "body hook keeps a wrapped work-item discussion silent, its field reflows" "$out"
out=$(body_payload cmd-item-both | "$PY" "$BODY_HOOK")
contains "body hook still warns on a work item's token when the text is wrapped too" "$out" "<Id>"
lacks "body hook does not read wrapping in a work item's field" "$out" "hard-wrapped"
out=$(body_payload cmd-item-title | "$PY" "$BODY_HOOK")
empty "body hook reads a work item's title as no body" "$out"
"$PY" -c 'import json,sys
cfg = json.load(open(sys.argv[1]))
for matcher in cfg["hooks"]["PreToolUse"]:
    if any("hard-wrapped-body.py" in hook["command"] for hook in matcher["hooks"]) and "Bash" in matcher["matcher"]:
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "body hook is registered on PreToolUse Bash" 0 $?

# 17c. Commit-body hook: in a repository commitlint lints, a `#` before a
#      word in the message body warns, wherever the command takes the
#      message from; the closing trailers, a `#` before no word, the subject,
#      a message it cannot read and a repository without commitlint stay quiet.
mkrepo t17c
mkdir -p sub
printf 'module.exports = {}\n' > commitlint.config.js
printf 'fix: move the token\n\nThe token moved and\nis now #1a2b3c here.\n\nMore text.\n' > msg.txt
mkrepo t17c-pkg
printf '{"commitlint": {}}\n' > package.json
mkrepo t17c-plain
cd "$WORK" || exit 9
LINTED="$WORK/t17c"
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
{
  printf 'git commit -m "fix: x" -m "The export failed and relates to #12 too."\n' > hash-two-m
  printf 'git commit -m "$(cat <<'"'"'EOF'"'"'\nfix: x\n\nThe token moved and\nis now #1a2b3c here.\n\nCloses #12\nEOF\n)"\n' > hash-heredoc
  printf 'git commit -F - <<'"'"'EOF'"'"'\nfix: x\n\nThe export failed and\nrelates to #12 too.\n\nMore text.\nEOF\n' > hash-stdin
  printf 'cat > notes <<'"'"'A'"'"'\nx\nA\n' > hash-stdin-after
  cat hash-stdin >> hash-stdin-after
  printf 'git commit -F msg.txt\n' > hash-file
  printf 'cd %s && git commit -F msg.txt\n' "$LINTED" > hash-cd
  printf 'git commit -am "fix: x" -m "The export failed and relates to #12 too." -m "More text."\n' > hash-cluster
  printf 'git commit -m "fix: x" -m "Body text." -m "Closes #12\nCo-authored-by: A <a@b.c>"\n' > hash-trailers
  printf 'git commit -m "fix: x" -m "Written in C# now.\n# a heading"\n' > hash-no-word
  printf 'git commit -m "fix: the token #12"\n' > hash-subject
  printf 'git commit -m "$MSG"\n' > hash-variable
  printf 'echo "git commit -m x -m #12"\n' > hash-named
}
out=$(body_payload hash-two-m "$LINTED" | "$PY" "$HASH_HOOK")
check "commit-body hook exits 0 (warn-only)" 0 $?
contains "commit-body hook warns on a reference in a second -m paragraph" "$out" "#12 at line 3"
out=$(body_payload hash-heredoc "$LINTED" | "$PY" "$HASH_HOOK")
contains "commit-body hook reads a heredoc inside -m" "$out" "#1a2b3c at line 4"
contains "commit-body hook leaves a reference in the closing trailers alone" "$out" "body carries #1a2b3c (first"
out=$(body_payload hash-stdin "$LINTED" | "$PY" "$HASH_HOOK")
contains "commit-body hook reads a heredoc on stdin behind -F -" "$out" "#12 at line 4"
out=$(body_payload hash-stdin-after "$LINTED" | "$PY" "$HASH_HOOK")
contains "commit-body hook reads the heredoc behind -F - past an earlier one" "$out" "#12 at line 4"
out=$(body_payload hash-file "$LINTED" | "$PY" "$HASH_HOOK")
contains "commit-body hook reads a -F file against the session cwd" "$out" "#1a2b3c at line 4"
out=$(body_payload hash-cd "$WORK/t17c-plain" | "$PY" "$HASH_HOOK")
contains "commit-body hook follows a cd into the linted repository" "$out" "#1a2b3c"
out=$(body_payload hash-cluster "$LINTED/sub" | "$PY" "$HASH_HOOK")
contains "commit-body hook reads -m inside a flag cluster, from a subdirectory" "$out" "#12 at line 3"
out=$(body_payload hash-two-m "$WORK/t17c-pkg" | "$PY" "$HASH_HOOK")
contains "commit-body hook takes a package.json commitlint key as a configuration" "$out" "#12"
out=$(body_payload hash-two-m "$WORK/t17c-plain" | "$PY" "$HASH_HOOK")
empty "commit-body hook stays quiet where commitlint has no configuration" "$out"
out=$(body_payload hash-trailers "$LINTED" | "$PY" "$HASH_HOOK")
empty "commit-body hook stays quiet on references in the trailers" "$out"
out=$(body_payload hash-no-word "$LINTED" | "$PY" "$HASH_HOOK")
empty "commit-body hook stays quiet on a # before no word" "$out"
out=$(body_payload hash-subject "$LINTED" | "$PY" "$HASH_HOOK")
empty "commit-body hook leaves the subject to the subject rules" "$out"
out=$(body_payload hash-variable "$LINTED" | "$PY" "$HASH_HOOK")
empty "commit-body hook stays quiet on a message it cannot read" "$out"
out=$(body_payload hash-named "$LINTED" | "$PY" "$HASH_HOOK")
empty "commit-body hook reads a commit named inside a message as message text" "$out"
"$PY" -c 'import json,sys
cfg = json.load(open(sys.argv[1]))
for matcher in cfg["hooks"]["PreToolUse"]:
    if any("commit-body-reference.py" in hook["command"] for hook in matcher["hooks"]) and "Bash" in matcher["matcher"]:
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "commit-body hook is registered on PreToolUse Bash" 0 $?

# 17d. Hooks-path hook: a commit or push about to run where core.hooksPath
#      names a path missing from the worktree, or a directory missing a hook
#      file the index tracks for that act, warns, in the directory a cd or -C
#      gives the act; a hook file the repository never had, a path that is not
#      a directory, an unconfigured repository and an act named inside a
#      message stay quiet. Global and system config are shut out so the
#      machine's own settings cannot reach the rows.
gate_path() { # $1 = command, $2 = session cwd
  commit_payload "$1" | "$PY" -c 'import json,sys;d=json.load(sys.stdin);d["cwd"]=sys.argv[1];print(json.dumps(d))' "$2" \
    | GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 "$PY" "$GATE_PATH_HOOK"
}
mkrepo t17d-generated
git config core.hooksPath .husky/_
mkdir -p .husky/_ && printf '#!/bin/sh\n' > .husky/_/pre-commit && chmod +x .husky/_/pre-commit
git commit -q --allow-empty -m init
git worktree add -q "$WORK/t17d-fresh" 2>/dev/null
mkrepo t17d-swept
mkdir -p .githooks && printf '#!/bin/sh\n' > .githooks/pre-commit && printf '#!/bin/sh\n' > .githooks/pre-push
git add .githooks && git commit -q -m hooks
git config core.hooksPath .githooks
rm .githooks/pre-push
mkrepo t17d-gone
mkdir -p .githooks && printf '#!/bin/sh\n' > .githooks/pre-commit
git add .githooks && git commit -q -m hooks
git config core.hooksPath .githooks
rm .githooks/pre-commit && rmdir .githooks
mkrepo t17d-commit-only
mkdir -p .githooks && printf '#!/bin/sh\n' > .githooks/pre-commit
git add .githooks && git commit -q -m hooks
git config core.hooksPath .githooks
mkdir sub
mkrepo t17d-off
git config core.hooksPath /dev/null
mkrepo t17d-plain
cd "$WORK" || exit 9
out=$(gate_path "git commit -m x" "$WORK/t17d-fresh")
check "hooks-path hook exits 0 (warn-only)" 0 $?
contains "hooks-path hook warns in a fresh worktree lacking the generated directory" "$out" ".husky/_, which does not exist in this worktree"
contains "hooks-path hook sends an untracked directory to the install" "$out" "dependency install"
out=$(gate_path "git commit -m x" "$WORK/t17d-generated")
empty "hooks-path hook stays quiet in the checkout that holds the generated directory" "$out"
out=$(gate_path "git push" "$WORK/t17d-swept")
contains "hooks-path hook warns on a push whose tracked pre-push is gone" "$out" "pre-push under core.hooksPath .githooks is tracked but gone"
contains "hooks-path hook restores a tracked hook by checkout" "$out" "git checkout -- .githooks"
out=$(gate_path "git commit -m x" "$WORK/t17d-swept")
empty "hooks-path hook stays quiet on a commit whose own hooks are present" "$out"
out=$(gate_path "git commit -m x" "$WORK/t17d-gone")
contains "hooks-path hook restores a swept tracked directory by checkout" "$out" "git checkout -- .githooks"
out=$(gate_path "git -C $WORK/t17d-fresh commit -m x" "$WORK")
contains "hooks-path hook follows -C" "$out" "does not exist"
out=$(gate_path "cd $WORK/t17d-swept && git push origin HEAD" "$WORK")
contains "hooks-path hook follows a cd" "$out" "pre-push"
out=$(gate_path "git add -A && git commit -m x && git push" "$WORK/t17d-swept")
contains "hooks-path hook reads a push after a commit in one command" "$out" "this push runs without it"
out=$(gate_path "git push" "$WORK/t17d-commit-only")
empty "hooks-path hook stays quiet on a hook the repository never had" "$out"
out=$(gate_path "git commit -m x" "$WORK/t17d-commit-only/sub")
empty "hooks-path hook reads a relative path against the worktree root, not the subdirectory" "$out"
out=$(gate_path "git commit -m x" "$WORK/t17d-off")
empty "hooks-path hook stays quiet where the path is not a directory" "$out"
out=$(gate_path "git commit -m x" "$WORK/t17d-plain")
empty "hooks-path hook stays quiet where no hooks path is configured" "$out"
out=$(gate_path "git status && git log -1" "$WORK/t17d-fresh")
empty "hooks-path hook stays quiet on an act that runs no hook" "$out"
out=$(gate_path "printf %s 'git commit -m x'" "$WORK/t17d-fresh")
empty "hooks-path hook reads an act named inside quotes as message text" "$out"
"$PY" -c 'import json,sys
cfg = json.load(open(sys.argv[1]))
for matcher in cfg["hooks"]["PreToolUse"]:
    if any("hooks-path-missing.py" in hook["command"] for hook in matcher["hooks"]) and "Bash" in matcher["matcher"]:
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "hooks-path hook is registered on PreToolUse Bash" 0 $?

# 17e. Start-model hook: a call that starts another Claude Code session with no
#      model named is refused, through a terminal multiplexer's send or the
#      desktop app's start tool. A false refusal blocks real work in every
#      session, so the passing rows come first: a named model in either flag
#      spelling, text that only mentions the word, help, headless and
#      subcommand runs, a value the hook cannot read, the start-tool shapes
#      whose schema takes no model, and malformed input.
start_bash() { # $1 = command
  "$PY" -c 'import json,sys;print(json.dumps({"session_id":"m","tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' "$1" \
    | "$PY" "$MODEL_HOOK"
}
start_tool() { # $1 = tool_input JSON, $2 = tool name
  printf '{"session_id":"m","tool_name":"%s","tool_input":%s}' "${2:-mcp__ccd_session__start_session}" "$1" \
    | "$PY" "$MODEL_HOOK"
}
printf '' | "$PY" "$MODEL_HOOK"
check "start-model hook fails open on empty stdin" 0 $?
out=$(printf 'not json' | "$PY" "$MODEL_HOOK")
empty "start-model hook passes input that is not JSON" "$out"
out=$(printf '{"session_id":"m","tool_name":"Bash","tool_input":"cmux send claude"}' | "$PY" "$MODEL_HOOK")
empty "start-model hook passes a tool input that is not an object" "$out"
out=$(printf '{"session_id":"m","tool_name":"Bash","tool_input":{"command":7}}' | "$PY" "$MODEL_HOOK")
empty "start-model hook passes a command that is not text" "$out"
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
out=$(start_bash 'cmux send --workspace $W "claude --model claude-opus-5-5 --effort high -n item-c" && cmux send-key --workspace $W enter')
check "start-model hook exits 0" 0 $?
empty "start-model hook passes a start naming its model with --model <m>" "$out"
out=$(start_bash "cmux send --workspace w 'claude --model=sonnet -n child'")
empty "start-model hook passes a start naming its model with --model=<m>" "$out"
out=$(start_bash 'cmux send --workspace w "ANTHROPIC_MODEL=haiku claude -n child"')
empty "start-model hook passes a start naming its model in the environment" "$out"
out=$(start_bash 'cmux send --workspace w "ask claude to review the diff"')
empty "start-model hook passes sent text that only mentions the word" "$out"
out=$(start_bash 'cmux send --paste --workspace w "Read the brief first. claude is started by the coordinator, not by you."')
empty "start-model hook passes a sent brief whose text begins with another word" "$out"
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
out=$(start_bash 'cmux send --paste --workspace w "$(cat docs/plans/brief.md)"')
empty "start-model hook passes a send whose text is a substitution" "$out"
out=$(start_bash 'cmux send --workspace w "claude --help"')
empty "start-model hook passes claude --help" "$out"
out=$(start_bash 'cmux send --help')
empty "start-model hook passes the multiplexer's own help" "$out"
out=$(start_bash 'cmux send --workspace w "claude -p \"say hi\""')
empty "start-model hook passes a headless run" "$out"
out=$(start_bash 'cmux send --workspace w "claude mcp list"')
empty "start-model hook passes a subcommand" "$out"
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
out=$(start_bash 'cmux send --workspace w "claude $LAUNCH_FLAGS -n child"')
empty "start-model hook passes a start whose flags a variable holds" "$out"
out=$(start_bash 'cmux send --workspace w "npm test\n" && cmux send-key --workspace w enter')
empty "start-model hook passes a send of another command" "$out"
out=$(start_bash 'mailer send "claude -n child"')
empty "start-model hook passes another program's send" "$out"
out=$(start_bash "printf '%s\n' 'cmux send --workspace w claude' && git commit -m 'cmux send claude'")
empty "start-model hook reads a send named inside quotes as message text" "$out"
out=$(start_bash 'cmux send --workspace w "claude -n child')
empty "start-model hook passes a command its shell parse cannot split" "$out"
out=$(start_bash 'mylauncher opus high none -n child')
empty "start-model hook passes a launcher of the user's own" "$out"
out=$(start_tool '{"initiation":"user_asked","context":"fresh","model":"claude-sonnet-5-5","title":"t","prompt":"p","background":"b"}')
empty "start-model hook passes a start tool call naming its model" "$out"
out=$(start_tool '{"proposal_id":"task_ab12","wake_when_done":true}')
empty "start-model hook passes a start of a proposal, which carries its id alone" "$out"
out=$(start_tool '{"proposal_id":"task_ab12","prompt":"p"}')
empty "start-model hook passes a proposal's start that carries its brief" "$out"
out=$(start_tool '{"initiation":"offer","title":"t"}')
empty "start-model hook passes an offer card, which carries a title alone" "$out"
out=$(start_tool '{"initiation":"user_asked","context":"fork","prompt":"p"}')
empty "start-model hook passes a fork, which takes no model" "$out"
out=$(start_tool '{"initiation":"user_asked","target":"cloud","prompt":"p","background":"b"}')
empty "start-model hook passes a cloud start, which takes no model" "$out"
out=$(start_tool '{"session":"research-1"}' 'mcp__cmux-cua__start_session')
empty "start-model hook passes another server's start_session" "$out"
out=$(start_tool '{"subagent_type":"Explore","prompt":"p"}' 'Agent')
empty "start-model hook leaves a subagent dispatch to its agent definition" "$out"

out=$(start_bash 'cmux send --workspace w "claude --effort high -n child" && cmux send-key --workspace w enter')
contains "start-model hook refuses a sent start with no model" "$out" '"permissionDecision": "deny"'
contains "start-model hook's refusal names the default" "$out" "one tier below yours"
contains "start-model hook's refusal asks for the model in the start line" "$out" "line that announces the start"
contains "start-model hook tells the person watching what it stopped" "$out" '"systemMessage": "delivery-skills refused a session start'
stop_line "start-model hook" "$out" "$NEEDED"
lacks "start-model hook's refusal names no model id" "$out" "claude-"
out=$(start_bash "cmux send --workspace w 'claude'")
contains "start-model hook refuses a bare claude" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux send --workspace w "claude\n"')
contains "start-model hook reads a start ended by an escaped newline" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux send --workspace w "cd /tmp/wt && claude -n child"')
contains "start-model hook refuses a start behind a cd" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux send --workspace w "~/.local/bin/claude --resume"')
contains "start-model hook refuses a start by path" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux send --workspace w "claude --model= -n child"')
contains "start-model hook refuses an empty model" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux send-panel --panel p "claude -n child"')
contains "start-model hook refuses a start sent to a panel" "$out" '"permissionDecision": "deny"'
out=$(start_bash 'cmux new-workspace --cwd /tmp/wt --command "claude -n child"')
contains "start-model hook refuses a start a new pane runs" "$out" '"permissionDecision": "deny"'
out=$(start_tool '{"initiation":"user_asked","context":"fresh","title":"t","prompt":"p","background":"b"}')
contains "start-model hook refuses a start tool call with no model" "$out" '"permissionDecision": "deny"'
contains "start-model hook names the start tool's field" "$out" "\`model\` field"
out=$(start_tool '{"initiation":"own_initiative","title":"t","prompt":"p","background":"b","model":""}')
contains "start-model hook refuses a proposal with an empty model" "$out" '"permissionDecision": "deny"'
out=$(start_tool '{"proposal_id":7,"initiation":"user_asked","context":"fresh","title":"t","prompt":"p","background":"b"}')
contains "start-model hook refuses a proposal id that is not text" "$out" '"permissionDecision": "deny"'
# The multiplexer's own agent commands, and its MCP tool, whose whole input is
# one script. Passing rows first, as above.
start_script() { # $1 = script, $2 = tool name
  "$PY" -c 'import json,sys;print(json.dumps({"session_id":"m","tool_name":sys.argv[2],"tool_input":{"script":sys.argv[1]}}))' "$1" "${2:-mcp__cmux__cmux_exec}" \
    | "$PY" "$MODEL_HOOK"
}
passes() { empty "start-model hook passes $1" "$(start_script "$2" "${3:-}")"; }
refuses() { contains "start-model hook refuses $1" "$(start_script "$2" "${3:-}")" '"permissionDecision": "deny"'; }
passes "a script's chat that names its model" 'await cmux.agents_chat_new({harness: "claude", model: "opus", name: "w", prompt: "p"});'
passes "a script's chat whose model a variable holds" 'const m = pick(); await cmux.agents_chat_new({harness: "claude", model: m, prompt: "p"});'
passes "a script's chat whose model is a shorthand" 'const model = pick(); await cmux.agents_chat_new({model, prompt: "p"});'
passes "a script's chat whose arguments are spread in" 'await cmux.agents_chat_new({...base, prompt: "p"});'
passes "a script's chat whose arguments are a variable" 'const o = {prompt: "p"}; o.model = "opus"; await cmux.agents_chat_new(o);'
passes "a script's chat on another harness" 'await cmux.agents_chat_new({harness: "codex", prompt: "p"});'
passes "a script's chat whose harness a variable holds" 'await cmux.agents_chat_new({harness: h, prompt: "p"});'
passes "a script's typed start naming its model" 'await cmux.terminal_input_write({terminal: t, text: "cd /w && claude --model sonnet '\''go'\''\n"});'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
passes "a script's typed start whose model a variable holds" 'await cmux.terminal_input_write({terminal: t, text: `claude --model ${m} -n child\n`});'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
passes "a script's typed start whose words a call builds" 'await cmux.terminal_input_write({terminal: t, text: `claude ${JSON.stringify(prompt)}\n`});'
passes "a script's start through a launcher of the user's own" 'await cmux.terminal_input_write({terminal: t, text: "launch-claude sonnet high -- \"go\"\n"});'
passes "a script that types a server's command" 'const w = await cmux.workspace_create({name: "server", shell: "sh /w/launch-server.sh"});'
passes "a script that only reads screens" 'return (await cmux.terminal_screen_read({terminal: "term_1"})).text;'
passes "a start named inside a script's string" 'await cmux.agents_chat_send({target: "c", text: "run cmux.agents_chat_new({prompt: 1}) yourself"});'
passes "a start named in a script's comment" '// await cmux.agents_chat_new({prompt: "p"});
return 1;'
passes "prose sent to a session with a start on a line of its own" 'await cmux.terminal_input_write({terminal: t, text: "Read the brief, then start your child like this:\nclaude -n child\n"});'
passes "a script it cannot read" 'await cmux.agents_chat_new({prompt: "p'
passes "a script's regular expression that holds a quote" 'const q = p.replace(/'\''/g, "x"); await cmux.agents_chat_new({model: "opus", prompt: q});'
passes "another tool of the multiplexer's server" 'await cmux.agents_chat_new({prompt: "p"});' mcp__cmux__cmux_docs
passes "prose opening with a small letter, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "read the brief, then start your child like this:\nclaude -n child\n"});'
passes "prose opening with a sender in brackets, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "[coordinator] Read the brief and go on\nclaude -n child\n"});'
passes "prose opening with a list's number, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "1. Read the brief\nclaude -n child\n"});'
passes "prose opening with a heading, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "## The task at hand\nclaude -n child\n"});'
passes "prose opening with bold words, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "**Task.** Read the brief\nclaude -n child\n"});'
passes "prose opening with two verbs and a slash, with a start on a later line" 'await cmux.terminal_input_write({terminal: t, text: "Read/skim the brief, then go on\nclaude -n child\n"});'
passes "a typed start whose prompt runs over lines and names the program" 'await cmux.terminal_input_write({terminal: t, text: "claude --model opus \"Do a.\nclaude --resume is not to be used\nDo c.\"\n"});'
passes "a typed start behind an exported model" 'await cmux.terminal_input_write({terminal: t, text: "export ANTHROPIC_MODEL=opus\n"}); await cmux.terminal_input_write({terminal: t, text: "claude -n child\n"});'
passes "a typed start whose agent's definition may name the model" 'await cmux.terminal_input_write({terminal: t, text: "claude --agent reviewer -n child\n"});'
passes "a typed start whose settings may name the model" 'await cmux.terminal_input_write({terminal: t, text: "claude --settings=/w/child.json -n child\n"});'
passes "a start typed into a file by a heredoc" 'await cmux.terminal_input_write({terminal: t, text: "cat > run.sh <<'\''E'\''\nclaude -n child\nE\n"});'
passes "a typed start whose model stands past a redirect" 'await cmux.terminal_input_write({terminal: t, text: "claude -n child 2>&1 --model opus\n"});'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
passes "a parameter that shares a constant's name" 'const cmd = "claude"; const run = (t, cmd) => cmux.terminal_input_write({terminal: t, text: cmd + "\n"}); await run(a, `${cmd} --model opus`);'
passes "a bare parameter that shares a constant's name" 'const cmd = "claude"; tasks.forEach(cmd => cmux.terminal_input_write({terminal: t, text: cmd}));'
passes "a function's parameter that shares a constant's name" 'const model = ""; async function go(model) { await cmux.agents_chat_new({model, prompt: "p"}); }'
passes "a loop's variable that shares a constant's name" 'const cmd = "claude"; for (const cmd in all) await cmux.terminal_input_write({terminal: t, text: cmd});'
passes "a model a destructuring sets" 'let model = ""; ({model} = settings); await cmux.agents_chat_new({model, prompt: "p"});'
passes "arguments added to after they are written out" 'const argv = ["claude", "-n", "x"]; if (m) argv.push("--model", m); await cmux.workspace_create({name: "w", argv});'
refuses "a chat whose arguments a constant holds unchanged" 'const args = {harness: "claude", prompt: "p"}; await cmux.agents_chat_new(args);'
refuses "a chat whose model is undefined" 'await cmux.agents_chat_new({model: undefined, prompt: "p"});'
refuses "a new workspace whose arguments a constant holds unchanged" 'const argv = ["claude", "-n", "x"]; await cmux.workspace_create({name: "w", argv});'
refuses "a typed start whose prompt holds a semicolon" 'await cmux.terminal_input_write({terminal: t, text: "claude -n child \"Read the brief; then report\"\n"});'
refuses "a typed start whose prompt runs over lines" 'await cmux.terminal_input_write({terminal: t, text: "claude -n child \"Read the brief.\nThen report.\"\n"});'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
refuses "a typed start whose quoted prompt a variable holds" 'await cmux.terminal_input_write({terminal: t, text: `claude -n child "${prompt}"\n`});'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
refuses "a typed start whose name a variable holds" 'await cmux.terminal_input_write({terminal: t, text: `claude -n ${name} "go on"\n`});'
refuses "a typed start run through env" 'await cmux.terminal_input_write({terminal: t, text: "env -u CLAUDECODE claude -n child\n"});'
passes "a model a loop sets with no declaration of its own" 'let model = null; for (model of ["opus", "sonnet"]) await cmux.agents_chat_new({model, prompt: "p"});'
passes "a method's parameter that shares a constant's name" 'const model = null; const o = {start(model) { return cmux.agents_chat_new({model, prompt: "p"}); }}; await o.start("opus");'
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
passes "arguments a template's code changes" 'const args = {prompt: "p"}; console.log(`${JSON.stringify(Object.assign(args, {model: "opus"}))}`); await cmux.agents_chat_new(args);'
refuses "a typed start below a comment line" 'await cmux.terminal_input_write({terminal: t, text: "# worker a, the first\nclaude -n a \"Read b.md\"\n"});'
refuses "a typed start below a command with a comment" 'await cmux.terminal_input_write({terminal: t, text: "cd /w # the tree, then start\nclaude -n a\n"});'
refuses "a typed start below an echo that ends like a sentence" 'await cmux.terminal_input_write({terminal: t, text: "echo Starting worker a:\nclaude -n a\n"});'
refuses "a typed start whose constant is a key elsewhere" 'const cmd = "claude -n a"; const sent = {}; sent[cmd] = true; await cmux.terminal_input_write({terminal: t, text: cmd});'
refuses "a new workspace whose arguments' length is compared" 'const argv = ["claude", "-n", "x"]; if (argv.length == 3) await cmux.workspace_create({name: "w", argv});'
refuses "a script's chat that names no model" 'const r = await cmux.agents_chat_new({harness: "claude", name: "w", prompt: "p"}); return r;'
refuses "a script's chat that names an empty model" 'await cmux.agents_chat_new({model: "", prompt: "p"});'
refuses "a script's chat behind a regular expression that holds a quote" 'const q = p.replace(/'\''/g, "x"); await cmux.agents_chat_new({prompt: q});'
refuses "a script's chat under another server's name" 'await cmux.agents_chat_new({prompt: "p"});' mcp__my-mux__cmux_exec
refuses "a script's typed start" 'await cmux.terminal_input_write({terminal: t, text: "cd /w && claude -n child\n"});'
refuses "a script's typed start held in a constant" 'const cmd = "claude " + "-n child\n"; await cmux.terminal_input_write({terminal: t, text: cmd});'
refuses "a new workspace whose shell is a start" 'await cmux.workspace_create({name: "w", shell: "claude -n child"});'
refuses "a new workspace whose arguments are a start" 'await cmux.workspace_create({name: "w", argv: ["claude", "-n", "child"]});'
contains "start-model hook names the script call's field" "$(start_script 'await cmux.agents_chat_new({prompt: "p"});')" "\`model\` field"
contains "start-model hook names the typed start's flag" "$(start_script 'await cmux.terminal_input_write({text: "claude"});')" "--model <id>"
out=$(printf '{"session_id":"m","tool_name":"mcp__cmux__cmux_exec","tool_input":{"script":7}}' | "$PY" "$MODEL_HOOK")
empty "start-model hook passes a script that is not text" "$out"
# shellcheck disable=SC2016  # the command under test names a variable for the hook to read, never for this shell to expand
for cmd in \
  'cmux agents chat new --model opus --name w -- "p"' \
  'cmux agents chat new --harness codex --name w -- "p"' \
  'cmux agents chat new $FLAGS --name w -- "p"' \
  'cmux agents chat new --help' \
  'cmux agents chat send 0a1b2c3d -- "start one with cmux agents chat new --name w"' \
  'cmux agent new w -m claude/opus --cwd /w -- "p"' \
  'cmux agent new w -m codex -- "p"' \
  'cmux agent new w --preset reviewer -- "p"' \
  'cmux agent new w -p reviewer -- "p"' \
  'cmux agent new --name w --harness-from 0a1b2c3d -- "p"' \
  'cmux agent new --ephemeral -q "p"' \
  'cmux agent new --help 2>&1 | head' \
  'cmux agent start w --cmd launch-claude' \
  'cmux agent start w --cmd claude -- --model opus' \
  'cmux agent ls --json' \
  '# start the worker with cmux agents chat new --name w
cat brief.md' \
  'ls # then cmux agent new w' \
  'echo cmux agent new w' \
  'cmux agents chat send claude "how is it going?"' \
  'cmux send --workspace w "read the brief, then start your child like this:
claude -n child
and report."' \
  'cmux send --workspace w "claude --model opus '\''Do a.
claude --resume is not to be used'\''"' \
  'cmux send --workspace w "export ANTHROPIC_MODEL=opus && claude -n child"' \
  'cmux send --workspace w "claude -n child $ARGS"' \
  'cmux agents chat new --name w 2>&1 --model opus -- "p"' \
  'start() { cmux agent new "$1" "${@:2}"; }; start w --model opus -- p' \
  'cmux agent new w "${MODEL:+--model=$MODEL}" -- p' \
  'cmux agent new w "$MODEL_FLAG" -- p' \
  'cmux agent new w "$(model_flag)" -- p'; do
  empty "start-model hook passes: $cmd" "$(start_bash "$cmd")"
done
# shellcheck disable=SC2016  # the commands under test carry literal substitutions for the hook to read, never for this shell to expand
for cmd in \
  'cmux agents chat new --name w -- "p"' \
  'cmux agents chat new --harness claude --name w -- "use --model opus for children"' \
  'P=$(cat brief.md); cmux agents chat new --name w -- "$P"' \
  'ID=$(cmux agents chat new --name w -- p)' \
  'timeout 90 cmux agent new w --cwd /w -- "p"' \
  'cmux agent new w -m claude -- "p"' \
  'cmux agent new w --model= -- "p"' \
  'cmux agent start w --cmd claude -- -n w' \
  'cmux agent new w \
  --cwd /w \
  -- "p"' \
  'cmux send --workspace w \
  "claude -n child"' \
  'echo $(cmux agent new w -- p)' \
  'cmux agent new "$NAME" -- "p"' \
  'cmux send --workspace w "claude -n child '\''$PROMPT'\''"' \
  'cmux agent new w "$(cat name.txt)" -- p' \
  'unset ANTHROPIC_MODEL; cmux send --workspace w "claude -n child"' \
  'cmux agent new w -- "Fix how ANTHROPIC_MODEL is read"' \
  'cmux send --workspace w "$(cat <<'\''EOF'\''
claude -n child
EOF
)"'; do
  contains "start-model hook refuses: $cmd" "$(start_bash "$cmd")" '"permissionDecision": "deny"'
done
cat > "$WORK/start_reader.py" <<'PY'
import importlib
import json
import sys
import time
sys.path.insert(0, sys.argv[1])
import script_text
import session_starts

H = script_text.HOLE
watch = importlib.import_module("delegate-unwatched")
W, C, D = "ws_" + "a1" * 16, "0a1b2c3d-0000-7000-8000-00000000000c", "0a1b2c4e-0000-7000-8000-00000000000d"


def text(js, field="t", nth=0):
    """What the script's nth call says in a field, or None where it is not read."""
    script = script_text.read(js)
    return script and script.texts(list(script.calls("cmux"))[nth], field)


def fields(js):
    script = script_text.read(js)
    call = next(script.calls("cmux"))
    return sorted(call.fields), call.open


def rests_on(js):
    script = script_text.read(js)
    call = next(script.calls("cmux"))
    texts, sites = script.traced(*call.fields["t"])
    return sorted(texts), len(sites)


def shell(command, *launchers):
    return [(start.name, start.unnamed) for start in session_starts.in_command(command, launchers)]


def typed(words, *launchers):
    return [(start.name, start.unnamed) for start in session_starts.text_starts(words, launchers)]


def script(js, *launchers):
    return [(one.start.name, one.start.unnamed, one.turn) for one in session_starts.in_script(script_text.read(js), launchers)]


def ran(log, answer=None, failed=False):
    """Whether a script's one chat ran, and which of how many it was."""
    chat = script_text.read("cmux.agents_chat_new({name: 'w'});")
    calls = [{"name": "agents_chat_new", "ok": ok} for ok in log or ()]
    done = watch.Ran(chat, json.dumps({"call_log": calls}) if answer is None else answer, failed)
    call = next(chat.calls("cmux"))
    return done.ok(call), done.rank(call, 0)


def within(seconds, piece, times=2000):
    """Whether a script of numbered pieces is read, starts and all, in that much processor time."""
    began = time.process_time()
    script("".join(piece.replace("%d", str(i)) for i in range(times)))
    return time.process_time() - began < seconds


def nested(seconds, depth):
    began = time.process_time()
    script_text.read("x = " + "a[" * depth + "1" + "]" * depth)
    return time.process_time() - began < seconds


def left(command, answer="created w (0b1c2d3e)", failed=False, background=False, then=()):
    """The children the stop check would name after a shell start of one."""
    tracker = watch.Tracker()
    call = {"type": "tool_use", "id": "toolu_001", "name": "Bash", "input": {"command": command, "run_in_background": background}}
    result = {"type": "tool_result", "tool_use_id": "toolu_001", "content": answer, "is_error": failed}
    for kind, block in (("assistant", call), ("user", result)):
        tracker.feed(json.dumps({"type": kind, "message": {"content": [block]}}))
    for record in then:
        tracker.feed(json.dumps(record))
    return tracker.unwatched()


def ended(status):
    return {"type": "user", "content": "<task-notification>\n<task-id>bg1</task-id>\n<status>%s</status>\n</task-notification>" % status}


STAYS = "cmux agent new w --parent lead p"
BEHIND = "Command running in background with ID: bg1. Output is being written"
LIMIT = "Command did not complete within its 60s timeout and was moved to the background (ID: bg1). Output is being written to: /tmp/bg1.output. You will be notified when it completes."
STOP = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_002", "name": "TaskStop", "input": {"task_id": "bg1"}}]}}
F = "cmux.f({t: %s});"
ROWS = [
    ("reads each escape of a string", text(r"""cmux.f({t: "A\u{42}\u0043\x44\n\q\"'"});"""), ["ABCD\nq\"'"]),
    ("reads a string in single quotes holding an escaped one", text(r"cmux.f({t: 'a\'b'});"), ["a'b"]),
    ("takes undefined for nothing", text(F % "undefined"), [""]),
    ("takes null for nothing", text(F % "null"), [""]),
    ("does not read a string its line does not close", text("const a = 'x\n'; cmux.f({t: a});"), None),
    ("does not read a string nothing closes", text("cmux.f({t: 'x"), None),
    ("does not read a string that ends on a backslash", text("cmux.f({t: 'x\\"), None),
    ("does not read a template nothing closes", text("cmux.f({t: `x"), None),
    ("does not read a template whose code nothing closes", text("cmux.f({t: `${a"), None),
    ("does not read a regular expression its line does not close", text("x = /a\n/; cmux.f({t: 'x'});"), None),
    ("does not read a regular expression nothing closes", text("cmux.f({t: 'x'}); x = /a"), None),
    ("does not read a comment nothing closes", text("cmux.f({t: 'x'}); /* a"), None),
    ("does not read a bracket nothing closes", text("cmux.f({t: 'x'}); ("), None),
    ("does not read a bracket nothing opens", text("cmux.f({t: 'x'}); )"), None),
    ("does not read brackets that cross", text("cmux.f({t: 'x'}); ([)]"), None),
    ("reads past a comment on the last line", text("cmux.f({t: 'x'}); // it's"), ["x"]),
    ("reads past a comment between lines", text("// it's\ncmux.f({t: 'x'});"), ["x"]),
    ("reads past a comment that opens the script", text("/* it's */ cmux.f({t: 'x'});"), ["x"]),
    ("reads past a comment that opens and closes at once", text("/**/ cmux.f({t: 'x'}); /* it's */"), ["x"]),
    ("reads past a slash that divides", text("n = a / b; cmux.f({t: 'x'}); m = c / d;"), ["x"]),
    ("reads past a slash that divides a group", text("n = (a) / 2; cmux.f({t: \"x\"}); m = 'a/b';"), ["x"]),
    ("reads past a slash inside a regular expression's class", text("x = /[/']/; cmux.f({t: 'x'});"), ["x"]),
    ("reads past an escaped slash of a regular expression", text(r"x = /\/'/; cmux.f({t: 'x'});"), ["x"]),
    ("reads past a class's end that is escaped", text(r"x = /[\]/']/; cmux.f({t: 'x'});"), ["x"]),
    ("reads a regular expression's end after its class", text("x = /[a]/; cmux.f({t: '/'});"), ["/"]),
    ("reads an escaped backtick", text(r"cmux.f({t: `a\`b`});"), ["a`b"]),
    ("reads a template's code past an object in it", text("cmux.f({t: `a${g({b: {}})}c`});"), ["a%sc" % H]),
    ("reads a template in a template's code", text("const n = 'x'; cmux.f({t: `a${`b${n}`}c`, u: 'd'});", "u"), ["d"]),
    ("reads a name in a template's code", text("const n = 'x'; cmux.f({t: `a${ n }c`});"), ["axc"]),
    ("leaves a hole for a member in a template's code", text("const n = 'x'; cmux.f({t: `a${n.b}c`});"), ["a%sc" % H]),
    ("adds the terms of a sum", text("const n = 'x'; cmux.f({t: 'a' + (n) + 'b' + g()});"), ["axb" + H]),
    ("leaves a hole for a call that opens with a string", text("cmux.f({t: 'a'.concat(b)});"), [H]),
    ("leaves a hole for a call behind a group", text("cmux.f({t: ('a')(b)});"), [H]),
    ("leaves a hole for a field with nothing in it", text("cmux.f({t: /**/ , u: 'a'});"), [None]),
    ("reads through ten groups", text(F % ("(" * 10 + "'a'" + ")" * 10)), ["a"]),
    ("gives up past twenty groups", text(F % ("(" * 25 + "'a'" + ")" * 25)), [H]),
    ("leaves a hole for a member of a constant", text("const n = 'x'; cmux.f({t: n.b});"), [H]),
    ("leaves a hole for a text that outgrows the limit", text("const n = '%s'; cmux.f({t: n + n});" % ("x" * 15000)), [H]),
    ("reads a constant its line's end closes", text("const a = 'x'\nconst b = 'y'\ncmux.f({t: a + b});"), ["xy"]),
    ("reads a constant a trailing operator carries on", text("const a = 'x' +\n  'y'\ncmux.f({t: a});"), ["xy"]),
    ("reads a constant a leading operator carries on", text("const a = 'x'\n  + 'y'\ncmux.f({t: a});"), ["xy"]),
    ("reads a constant its block's end closes", text("{ const a = 'x' } cmux.f({t: a});"), ["x"]),
    ("reads a constant that ends the script", text("cmux.f({t: a}); const a = 'x'"), ["x"]),
    ("reads the second name of a declaration", text("const o = {a: [1, 2]}, a = 'x'; cmux.f({t: a});"), ["x"]),
    ("leaves a hole for a name declared twice", text("{ const a = 'x'; } { const a = 'x'; } cmux.f({t: a});"), [H]),
    ("leaves a hole for a name assigned again", text("let a = 'x'; a = 'y'; cmux.f({t: a});"), [H]),
    ("leaves a hole for a name added to", text("let a = 'x'; a += 'y'; cmux.f({t: a});"), [H]),
    ("reads a name that is compared", text("const a = 'x'; if (a === 'x') cmux.f({t: a});"), ["x"]),
    ("reads a name a condition's block follows", text("const a = 'x'; if (a) { cmux.f({t: a}); }"), ["x"]),
    ("leaves a hole for a name a parameter of a call's block shares", text("const a = 'x'; const o = {g(a) { cmux.f({t: a}); }};"), [H]),
    ("leaves a hole for a name an arrow in a group shares", text("const a = 'x'; g((a) => cmux.f({t: a}));"), [H]),
    ("leaves a hole for a name a list binds", text("let a = 'x'; [a] = g(); cmux.f({t: a});"), [H]),
    ("reads each turn of a loop", text("for (const a of ['x', 'y']) { cmux.f({t: a}); }"), ["x", "y"]),
    ("reads a loop over a constant", text("const l = ['x', 'y']; for (const a of l) cmux.f({t: a});"), ["x", "y"]),
    ("reads a loop's call once where its list is not written out", text("for (const a of l) cmux.f({t: a});"), [H]),
    ("reads a loop's call once where its list is a call's", text("for (const a of ['x', 'y'].reverse()) cmux.f({t: a});"), [H]),
    ("reads a loop's call once where its list is added to", text("const l = ['x']; l.push('y'); for (const a of l) cmux.f({t: a});"), [H]),
    ("ends a loop with no block at its statement", text("for (const a of ['x', 'y']) g(a); cmux.f({t: 'z'});"), ["z"]),
    ("ends a loop at its block", text("for (const a of ['x', 'y']) { g(a); } cmux.f({t: 'z'});"), ["z"]),
    ("reads a call before a loop once", text("cmux.f({t: 'z'}); for (const a of ['x', 'y']) { g(a); }"), ["z"]),
    ("reads a loop in a loop", text("for (const a of ['x', 'y']) for (const b of ['1', '2']) cmux.f({t: a + b});"), ["x1", "x2", "y1", "y2"]),
    ("reads no more turns than the limit", len(text("for (const a of [%s]) cmux.f({t: a});" % ("'x'," * 40))), script_text.MOST),
    ("reads arguments a constant holds", fields("const o = {t: 'x'}; cmux.f(o);"), (["t"], False)),
    ("takes a constant used elsewhere for open", fields("const o = {t: 'x'}; g(o); cmux.f(o);"), (["t"], True)),
    ("takes an unknown name for open", fields("cmux.f(o);"), ([], True)),
    ("takes no argument for closed", fields("cmux.f();"), ([], False)),
    ("takes a string for open", fields("cmux.f('x');"), ([], True)),
    ("takes two objects for open", fields("cmux.f({t: 'x'}, {u: 'y'});"), ([], True)),
    ("takes a spread for open", fields("cmux.f({...o, t: 'x'});"), (["t"], True)),
    ("takes a method for open", fields("cmux.f({t: 'x', g() { return 1; }});"), (["t"], True)),
    ("takes a computed key for open", fields("cmux.f({[k]: 'x'});"), ([], True)),
    ("reads a quoted key", text("cmux.f({'t': 'x'});"), ["x"]),
    ("takes a key a template computes for open", fields("cmux.f({[`a${b}`]: 'x'});"), ([], True)),
    ("reads a shorthand field", text("const t = 'x'; cmux.f({t});"), ["x"]),
    ("leaves a hole for a choice", text("cmux.f({t: a ? 'x' : 'y'});"), [H]),
    ("reads a call through optional chaining", text("cmux?.f?.({t: 'x'});"), ["x"]),
    ("takes another object's member for no call", script("a.cmux.agents_chat_new({prompt: 'p'});"), []),
    ("follows a name to its texts and calls", rests_on("const a = 'x'; const b = g.h(a); cmux.f({t: b});"), (["x"], 1)),
    ("follows names that hold each other once", rests_on("const a = g(b, 'x'), b = g(a, 'y'); cmux.f({t: a});"), (["x", "y"], 0)),
    ("follows one member of an object", rests_on("const o = {a: 'x', b: 'y'}; cmux.f({t: o.a});"), (["x"], 0)),
    ("follows the whole object for a member it does not hold", rests_on("const o = {a: 'x', b: 'y'}; cmux.f({t: o.c});"), (["x", "y"], 0)),
    ("follows the whole object for a method", rests_on("const o = ['x', 'y']; cmux.f({t: o.at(0)});"), (["x", "y"], 1)),
    ("follows nothing outside the expression", rests_on("const a = 'x'; g.h('z'); cmux.f({t: a, u: 'w'}); g.h('z');"), (["x"], 0)),
    ("reads a start typed by path", typed("/usr/local/bin/claude"), [(None, True)]),
    ("reads a start behind variables and exec", typed("A=1 exec claude --name=w"), [("w", True)]),
    ("reads a start behind command", typed("command claude -n w"), [("w", True)]),
    ("reads two starts of one text", typed("claude -n a; claude -n b"), [("a", True), ("b", True)]),
    ("reads a start behind each joint", typed("x && claude -n a || claude -n b\rclaude -n c\\nclaude -n d"), [("a", True), ("b", True), ("c", True), ("d", True)]),
    ("takes a headless run for no start", typed("claude -p x"), []),
    ("takes a printing run for no start", typed("claude --print x"), []),
    ("takes help for no start", typed("claude --help") + typed("claude -h"), []),
    ("takes a version for no start", typed("claude --version") + typed("claude -v"), []),
    ("takes a subcommand for no start", typed("claude mcp list"), []),
    ("takes variables alone for no start", typed("A=1"), []),
    ("takes a name alone at the end for none", typed("claude -n"), [(None, True)]),
    ("takes a model alone at the end for none", typed("claude --model"), [(None, True)]),
    ("takes an empty model for none", typed("claude --model '' -n w") + typed("claude --model= -n w"), [("w", True)] * 2),
    ("reads a model with an equals sign", typed("claude --model=opus"), [(None, False)]),
    ("reads a launcher's name", typed("/w/go -n w", "go"), [("w", False)]),
    ("passes words a backtick may hold", typed("claude `cat flags`"), [(None, False)]),
    ("passes a quoted word whose variable names an option", typed('claude "$OPTS"'), [(None, False)]),
    ("refuses a quoted word a file holds", typed('claude "$(cat brief.md)"') + typed('claude "$(<brief.md)"'), [(None, True)] * 2),
    ("refuses a quoted word in braces", typed('claude "${PROMPT}, now"'), [(None, True)]),
    ("reads no start in a quote nothing closes", typed('claude "x'), []),
    ("reads no typed start too long to split", typed("claude %s" % ("x" * session_starts.LONGEST)), []),
    ("reads a long typed prompt", typed("claude '%s'" % ("x " * 9000)), [(None, True)]),
    ("reads a send behind its flags", shell("cmux send --window 1 --quiet -- 'claude -n w'"), [("w", True)]),
    ("reads a send to a panel", shell("cmux send-panel --panel 1 'claude -n w'"), [("w", True)]),
    ("reads a send to a surface", shell("cmux send --surface 1 'claude -n w'"), [("w", True)]),
    ("reads a send behind the flags of cmux", shell("cmux --json send 'claude -n w'"), [("w", True)]),
    ("reads a send with no text for no start", shell("cmux send --workspace"), []),
    ("reads a command flag's text", shell("cmux new-workspace --command 'claude -n w'") + shell("cmux new-workspace --command='claude -n v'"), [("w", True), ("v", True)]),
    ("reads a command flag with no text for no start", shell("cmux new-workspace --command"), []),
    ("reads cmux by path", shell("/opt/bin/cmux send 'claude -n w'"), [("w", True)]),
    ("reads cmux in backticks", shell("A=`cmux agent new w`"), [("w`", True)]),
    ("reads cmux behind a pipe and a background sign", shell("a | cmux agent new w & cmux agent new v"), [("w", True), ("v", True)]),
    ("takes cmux words printf writes for no start", shell("printf cmux agent new w"), []),
    ("reads an agent verb behind the flags of cmux", shell("cmux --json agent new w"), [("w", True)]),
    ("takes an agent command with no verb for no start", shell("cmux agent") + shell("cmux agents chat") + shell("cmux --json"), []),
    ("takes an agent that is asked once for no start", shell("cmux agent new --quiet w") + shell("cmux agent new --wait w") + shell("cmux agent new -h"), []),
    ("reads an agent's name from its flag", shell("cmux agent new -n w") + shell("cmux agent new --name=v"), [("w", True), ("v", True)]),
    ("gives a chat no name from its words", shell("cmux agents chat new w"), [(None, True)]),
    ("reads an agent whose flag has no value", shell("cmux agent new w --model"), [("w", True)]),
    ("passes an agent whose words a variable holds", shell("cmux agent new w $FLAGS") + shell("cmux agent new w `flags`"), [("w", False), ("w", False)]),
    ("reads a variable past the prompt's mark as the prompt", shell("cmux agent new w -- $PROMPT"), [("w", True)]),
    ("passes an agent of another harness", shell("cmux agent new w --harness codex"), [("w", False)]),
    ("reads an agent of the harness by name", shell("cmux agent new w --harness claude"), [("w", True)]),
    ("reads a harness with no model behind its slash", shell("cmux agent new w -m claude/"), [("w", True)]),
    ("passes an agent whose preset stands apart", shell("cmux agent new w --preset=p") + shell("cmux agent new w --harness-from=x"), [("w", False)] * 2),
    ("reads an agent start of a launcher", shell("cmux agent start w --cmd go", "go"), [("w", False)]),
    ("reads an agent start with no command", shell("cmux agent start w"), [("w", False)]),
    ("reads up to the quote nothing closes", shell("cmux agent new w -- it's"), [("w", False)]),
    ("reads a call too long to split up to its quote", shell("cmux agent new w -- '%s'" % ("x" * session_starts.LONGEST)), [("w", False)]),
    ("reads a send too long to split for no start", shell("cmux send 'claude %s'" % ("x" * session_starts.LONGEST)), []),
    ("reads a chat's name each turn of a loop", script("for (const n of ['a', 'b']) cmux.agents_chat_new({name: n, model: n === 'a' ? 'x' : ''});"), [("a", False, 0), ("b", False, 1)]),
    ("reads a chat's model each turn of a loop", script("for (const m of ['x', '']) cmux.agents_chat_new({name: 'w', model: m});"), [("w", False, 0), ("w", True, 1)]),
    ("names a workspace's start by the workspace", script("cmux.workspace_create({name: 'w', shell: 'claude'});"), [("w", True, 0)]),
    ("names a workspace's start by the session", script("cmux.tab_create_terminal({name: 'w', shell: 'claude -n v'});"), [("v", True, 0)]),
    ("takes a workspace with no command for no start", script("cmux.workspace_create({name: 'w'});"), []),
    ("takes a workspace whose arguments run a server for no start", script("cmux.workspace_create({name: 'w', argv: ['sh', 'claude']});"), []),
    ("reads a typed launcher", script("cmux.terminal_input_write({text: 'go'});", "go"), [(None, False, 0)]),
    ("reads a write with no text for no start", script("cmux.terminal_input_write({key: 'enter'});"), []),
    ("takes three words for no prose", session_starts.prose("Claude Code runs"), False),
    ("takes four words that open a sentence for prose", session_starts.prose("Claude Code runs here"), True),
    ("takes a program with a capital path for no prose", session_starts.prose("Applications/x a b c"), False),
    ("takes a capital assignment for no prose", session_starts.prose("A=1 x b c"), False),
    ("takes a shell test for no prose", session_starts.prose("[ -f x ] && y") or session_starts.prose("[[ -f x ]] && y"), False),
    ("takes a sentence's comma in quotes for no prose", session_starts.prose("git commit -m 'a, b' now"), False),
    ("takes a remark alone for no prose", session_starts.prose("# one two three four"), False),
    ("takes an array of names for open", fields("cmux.f([t]);"), ([], True)),
    ("reads a loop's call once where its list is a group", text("for (const a of ('x')) cmux.f({t: a});"), [H]),
    ("takes a chat on a model named like the harness for named", shell("cmux agents chat new --model claude"), [(None, False)]),
    ("reads an agent asked quietly for no start", shell("cmux agent new -q w") + shell("cmux agent new --ephemeral w"), []),
    ("reads an agent with no name", shell("cmux agent new -- p") + shell("cmux agent start --cmd claude"), [(None, True)] * 2),
    ("passes an agent start whose words a variable holds", shell("cmux agent start w $F --cmd claude"), [("w", False)]),
    ("reads an agent's name past a flag it does not know", shell("cmux agent new --json w"), [("w", True)]),
    ("reads a send with nothing after it for no start", shell("cmux send"), []),
    ("reads a send's text past its mark", shell("cmux send -- '-x; claude -n w'"), [("w", True)]),
    ("reads no start off a send cut at a quote", shell("cmux send claude it's"), []),
    ("reads no typed start too long to split behind a quote", typed("claude '%s'" % ("X " * session_starts.LONGEST)), []),
    ("reads a named start's variable as its name", typed('claude --name $N "go on"'), [("$N", True)]),
    ("reads no start in a script it cannot read", script("cmux.agents_chat_new({"), []),
    ("reads no start in another call's fields", script("cmux.f({name: 'w', shell: 'claude'});"), []),
    ("takes a start with a sentence behind it for no prose", session_starts.prose("claude -n w Read it, then go"), False),
    ("takes a joint with commands behind it for no prose", session_starts.prose("; a b c d"), False),
    ("takes a short sentence with a mark for a message", session_starts.message("Fix #1: see b.md"), True),
    ("takes an id for the id it begins", watch.same("0a1b2c3d", C), True),
    ("takes a kind alone for no id", watch.same("ws_", W), False),
    ("takes a name an id begins for another", watch.same("0a1b2c3d", "0a1b2c3d worker"), False),
    ("finds the pane of a start with no name", watch.handle_of(None, "cmux send --workspace workspace:11 'claude'", "OK", "OK"), {"11"}),
    ("finds the answer's pane where the command holds no name", watch.handle_of("w", "cmux send --workspace workspace:11 go", "OK workspace:12", ""), {"12"}),
    ("finds the answer's pane for a launcher with no name", watch.handle_of(None, "cmux send --workspace workspace:11 go", "OK workspace:12", ""), {"12"}),
    ("finds the command's pane where the answer names none", watch.handle_of(None, "cmux new-pane workspace:7 go", "OK", ""), {"7"}),
    ("reads a workspace closed by its name", watch.closed_by("cmux close-workspace 'my-name'"), {"my-name"}),
    ("places what a result holds as text", watch.placed(json.dumps({"id": W, "name": "w"})), [({W}, {"w", ""})]),
    ("places nothing for a text", watch.placed("done"), []),
    ("places two chats of one object apart", watch.placed({"a": C, "b": D, "c": "x"}), [({C}, {"a"}), ({D}, {"b"})]),
    ("places what a text beside an id holds", watch.placed({"id": W, "out": json.dumps({"chat": C})})[1:], [({C}, {"out"})]),
    ("takes an answer with no log for a call that ran", ran(None, "done"), (True, (None, 0))),
    ("takes a failed answer with no log for one that did not", ran(None, "failed 1", True), (False, (None, 0))),
    ("takes a log it cannot read for none", ran(None, '{"call_log": 5}'), (True, (None, 0))),
    ("reads a call that ran", ran([True]), (True, (0, 1))),
    ("reads a call that failed", ran([False]), (False, (None, 0))),
    ("reads a call tried again", ran([False, True]), (True, (None, 0))),
    ("gives a call the log holds more often than the script no place", ran([True, True]), (True, (None, 0))),
    ("reads a call the log does not hold", ran([]), (False, (None, 0))),
    ("leaves an agent told whom to report to", left("cmux agent new w --report-to lead -d p"), []),
    ("leaves an agent told so with an equals sign", left("cmux agent new w --report-to=lead -d p"), []),
    ("leaves a parent's agent whose reply the call prints", left("cmux agent new w --parent lead p"), []),
    ("names a parent's agent the call only starts", left("cmux agent new w --parent lead -d p") + left("cmux agent new w --detach --parent=lead p"), ["w"] * 2),
    ("names an agent that reports to no one named", left("cmux agent new w --report-to= -d p") + left("cmux agent new w --no-parent p"), ["w"] * 2),
    ("names an agent whose prompt speaks of a report", left("cmux agent new w -d -- --report-to lead"), ["w"]),
    ("names a parent's agent whose wait was killed", left(STAYS, "Exit code 124", True) + left("timeout 20 " + STAYS, "Exit code 124\ncreated w (0b1c2d3e)", True), ["w"] * 2),
    ("names a parent's agent whose killed wait another command hides", left("timeout 20 " + STAYS + " | tail -3") + left("timeout 20 %s; echo done" % STAYS) + left("cmux agent new w --timeout=20 --parent lead p | tail -3"), ["w"] * 3),
    ("leaves a parent's agent whose bounded wait ended well", left("timeout 20 " + STAYS), []),
    ("names a parent's agent nothing stays for", left(STAYS + " > /dev/null 2>&1 &") + left(STAYS + " &") + left("(%s) & sleep 1" % STAYS) + left("{ %s; } &" % STAYS) + left("nohup " + STAYS), ["w"] * 5),
    ("leaves a parent's agent beside signs that send nothing behind", left("cd /w && %s 2>&1" % STAYS) + left(STAYS + " &> 'a & b'"), []),
    ("names a parent's agent whose wait the shell tool moved behind", left(STAYS, "Command was moved to the background (ID: bg1) after running for 120s. Output is being written to: /tmp/bg1.output."), ["w"]),
    ("names a parent's agent whose wait outlasted the shell tool's limit", left(STAYS, LIMIT), ["w"]),
    ("names a parent's agent whose wait was cut after it printed", left(STAYS, "created w (0b1c2d3e)\n" + LIMIT + "\nSession cwd remains /w; directory changes made by the backgrounded command do not apply to subsequent commands."), ["w"]),
    ("names a parent's agent whose wait the user sent behind", left(STAYS, "Command was manually backgrounded by user with ID: bg1. Output is being written to: /tmp/bg1.output."), ["w"]),
    ("leaves a parent's agent whose reply quotes a wait moved behind", left(STAYS, "created w (0b1c2d3e)\nThe tool said: " + LIMIT) + left(STAYS, "created w (0b1c2d3e)\nIt said: Command was moved to the background (ID: bg1) after running for 120s."), []),
    ("leaves a parent's agent whose reply opens a line with the words alone", left(STAYS, "created w (0b1c2d3e)\nCommand was moved to the background, so I waited."), []),
    ("names a parent's agent once its background wait was stopped", left(STAYS, BEHIND, background=True, then=[ended("killed")]) + left(STAYS, BEHIND, background=True, then=[STOP]), ["w"] * 2),
    ("leaves a parent's agent whose background wait ended well", left(STAYS, BEHIND, background=True, then=[ended("completed")]), []),
    ("names a parent's agent detached among other letters", left("cmux agent new -dn w --parent lead p"), ["w"]),
    ("names a parent's agent whose words a variable may hold", left("cmux agent new w $FLAGS --parent lead p"), ["w"]),
    ("names an agent whose report's target is a flag", left("cmux agent new w --parent -d p") + left("cmux agent new w --report-to -d p"), ["w"] * 2),
    ("leaves an agent told whom to report to from behind", left("nohup cmux agent new w --report-to lead p &"), []),
    ("names an agent start beside a flag it does not take", left("cmux agent start w --report-to lead"), ["w"]),
    ("reads an agent that reports as a start with no model", shell("cmux agent new w --report-to lead p") + shell("cmux agent new w --parent lead p"), [("w", True)] * 2),
    ("reads a long script of chats held in constants in time", within(5, "const c%d = {name: 'w%d', prompt: 'p'};\ncmux.agents_chat_new(c%d);\n"), True),
    ("reads a long script of typed texts held in constants in time", within(5, "const t%d = 'x %d';\ncmux.terminal_input_write({text: t%d});\n", 3000), True),
    ("reads a long script of loops over constants in time", within(5, "const a%d = ['x'];\nfor (const v%d of a%d) cmux.f({t: v%d});\n"), True),
    ("reads a long run of indexes inside indexes in time", nested(1, 60000), True),
    ("reads a list whose item a call's index sets for changed", text("const a = ['x']; a[f(1)] = 'y'; for (const v of a) cmux.f({t: v});"), [H]),
    ("reads a constant another's assignment holds for assigned", text("let a = 'x'; let b = 'y'; b = a = 'z'; cmux.f({t: a});"), [H]),
    ("reads a constant counted up or down for assigned", text("let a = 1; a++; cmux.f({t: a});") + text("let a = 1; a--; cmux.f({t: a});") + text("let a = 'x'; a += 'y'; cmux.f({t: a});"), [H] * 3),
    ("reads a list a call inside an index changes for changed", text("const a = ['x']; const b = {}; b[a.push('y')] = 1; for (const v of a) cmux.f({t: v});"), [H]),
    ("reads a list whose item is set for changed", text("const a = ['x']; a[0] = 'y'; for (const v of a) cmux.f({t: v});"), [H]),
    ("reads a list changed in a template's code for changed", text("const a = ['x']; g(`${a.push('y')}`); for (const v of a) cmux.f({t: v});"), [H]),
    ("reads a list another list's change stands beside", text("const a = ['x'], b = []; b.push('y'); o.a.push(1); for (const v of a) cmux.f({t: v});"), ["x"]),
    ("takes a flag's value for no send", shell("cmux notify --title send --body claude"), []),
    ("takes a word of a command in a folder named cmux for no send", shell("git -C ~/src/cmux log --grep send -- claude"), []),
    ("takes cmux words an echo in a branch writes for no start", shell("if true; then echo run: cmux send --surface 1 claude; fi") + shell("if x; then y; else echo cmux agent new w; fi") + shell("for a in b; do printf cmux agent new w; done") + shell("{ echo cmux agent new w; }"), []),
    ("reads a start in a branch and a loop", shell("if x; then cmux send --surface 1 claude; else cmux agent new w; fi") + shell("for a in b; do cmux send --surface 1 claude; done"), [(None, True), ("w", True), (None, True)]),
    ("takes a prompt to a session named claude for no start", shell('cmux send claude "how far are you?"') + shell('cmux send claude -q "is it safe?"') + shell('cmux send --no-wait claude "go on"') + shell("cmux send claude -"), []),
    ("reads a typed start whose words stand unquoted", shell("cmux send --surface 1 claude 'fix it'") + shell("cmux --workspace 1 send claude 'fix it'") + shell("cmux send claude -n w"), [(None, True)] * 3),
    ("reads a send whose target stands past its text", shell("cmux send 'claude -n w' --surface 1"), [("w", True)]),
    ("reads a send to a named session of cmux", shell("cmux --session s send 'claude -n w'") + shell("cmux --socket=/s send 'claude -n w'"), [("w", True)] * 2),
    ("reads a terminal's send", shell("cmux terminal t1 send --text 'claude -n w'") + shell("cmux term current send --wait none --text='claude -n w'") + shell("cmux --session s terminal send --text 'claude -n w'"), [("w", True)] * 3),
    ("reads a send behind an option it does not know", shell("cmux --id-format refs send --surface s1 claude") + shell("cmux --password x send --surface s1 claude") + shell("cmux --id-format refs --json send --surface s1 claude") + shell("cmux --odd x terminal t1 send --text claude") + shell("cmux --odd x send-panel --panel 1 claude") + shell("cmux --odd send --surface s1 claude"), [(None, True)] * 6),
    ("reads a terminal's send behind options of its own", shell("cmux terminal t1 --json send --text claude") + shell("cmux terminal --workspace w1 t1 send --text claude"), [(None, True)] * 2),
    ("takes a command named behind an option for no send", shell("cmux --json notify send claude") + shell("cmux --json agent send claude") + shell("cmux --quiet notify --title send --body claude"), []),
    ("takes a word past a terminal's text for no send", shell("cmux terminal t1 note --text claude send"), []),
    ("takes a message to a terminal named claude for no start", shell("cmux terminal claude send --text 'npm test'") + shell("cmux terminal claude send --wait none"), []),
    ("reads a send whose flag's word a variable holds", shell("cmux $GLOBAL send 'claude -n w'"), [("w", True)]),
]
for name, got, wanted in ROWS:
    print("PASS: start reader " + name if got == wanted else "FAIL: start reader %s (%r, wanted %r)" % (name, got, wanted))
PY
"$PY" "$WORK/start_reader.py" "$ROOT/hooks" > "$WORK/start_reader.out" 2>&1 || echo "FAIL: start reader's rows stopped before their end" >> "$WORK/start_reader.out"
cat "$WORK/start_reader.out"
fails=$((fails + $(grep -c '^FAIL' "$WORK/start_reader.out")))
for cmd in 'cmux agent new w -m claude -d "p"' 'cmux agent new w --harness claude -d "p"' 'cmux agent new w -d "p"'; do
  out=$(start_bash "$cmd")
  contains "start-model hook names an agent's own model word: $cmd" "$out" "\`-m claude/<model>\` on the \`cmux agent new\` command"
  lacks "start-model hook asks for no bare model id: $cmd" "$out" "--model <id>"
done
contains "start-model hook names an agent start's launcher words" "$(start_bash 'cmux agent start w --cmd claude --model opus')" "\`--model <id>\` behind the \`--\` of the \`cmux agent start\` command"
TYPED="\`--model <id>\` after \`claude\`, inside the text the call types or runs"
for cmd in "cmux send --workspace w 'claude -n w'" "cmux terminal t1 send --text claude --wait none --model sonnet" "cmux new-workspace --command claude"; do
  contains "start-model hook puts a typed start's flag in its text: $cmd" "$(start_bash "$cmd")" "$TYPED"
done
contains "start-model hook puts a scripted start's flag in its text" "$(start_script 'await cmux.terminal_input_write({text: "claude"});')" "$TYPED"
empty "start-model hook passes a typed start that follows its words" "$(start_bash 'cmux terminal t1 send --text "claude --model sonnet" --wait none')"
contains "start-model hook names a chat's flag from the shell" "$(start_bash 'cmux agents chat new --name w -- "p"')" "\`--model <id>\` on the command line"
for tool in Bash mcp__ccd_session__start_session mcp__cmux__cmux_exec mcp__my-mux__cmux_exec BashOutput mcp__cmux__cmux_docs mcp__cmux__cmux_exec_log; do
  "$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    exact = re.fullmatch(r"[\w\-, |]+", matcher["matcher"])
    hit = sys.argv[2] in re.split(r"[|,]", matcher["matcher"]) if exact else re.search(matcher["matcher"], sys.argv[2])
    if hit and any("start-without-model.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$tool"
  got=$?
  case $tool in
    BashOutput|mcp__cmux__cmux_docs|mcp__cmux__cmux_exec_log) check "registration keeps $tool from the start-model hook" 1 $got ;;
    *) check "registration routes $tool to the start-model hook" 0 $got ;;
  esac
done

# 17f. Fix-up hook: a push, `gh pr create` or `gh pr ready` about to publish a
#      commit whose subject starts fixup!, squash! or amend! warns, naming the
#      commits and the fold; the same act over a branch whose commits are all
#      folded or already on a remote-tracking ref stays quiet, as do a tag-only
#      or delete push, a directory that is not a repository, and an act named
#      inside a message. Global and system config are shut out so the
#      machine's own settings cannot reach the rows.
fixup_act() { # $1 = command, $2 = session cwd
  commit_payload "$1" | "$PY" -c 'import json,sys;d=json.load(sys.stdin);d["cwd"]=sys.argv[1];print(json.dumps(d))' "$2" \
    | GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 "$PY" "$FIXUP_HOOK"
}
fixup_repo() { # $1 = name, then the subjects to commit on a feature branch, oldest first
  name=$1; shift
  git init -q --bare "$WORK/$name-origin.git"
  mkrepo "$name"
  git symbolic-ref HEAD refs/heads/main
  git commit -q --allow-empty -m base
  git remote add origin "$WORK/$name-origin.git"
  git push -q origin main
  git remote set-head origin main
  git checkout -q -b feat
  for subject in "$@"; do git commit -q --allow-empty -m "$subject"; done
}
printf '' | "$PY" "$FIXUP_HOOK"
check "fix-up hook fails open on empty stdin" 0 $?
fixup_repo t17f-fix "Add the cache" "fixup! Add the cache"
fixup_repo t17f-folded "Add the cache"
fixup_repo t17f-published "Add the cache" "fixup! Add the cache"
git push -q origin feat
fixup_repo t17f-kinds "Add the cache" "squash! Add the cache" "amend! Add the cache" "Explain the fixup of the cache"
fixup_repo t17f-word "Add the cache" "Explain the fixup of the cache" "Rename fixup! helper"
mkrepo t17f-local
git commit -q --allow-empty -m "Add the cache"
git commit -q --allow-empty -m "fixup! Add the cache"
mkdir "$WORK/t17f-plain"
cd "$WORK" || exit 9
out=$(fixup_act "git push" "$WORK/t17f-fix")
check "fix-up hook exits 0 (warn-only)" 0 $?
contains "fix-up hook warns on a push of an unfolded fix-up" "$out" "1 fix-up commit"
contains "fix-up hook quotes the subject" "$out" "fixup! Add the cache"
contains "fix-up hook says they land as written" "$out" "land on the target as written"
contains "fix-up hook says to fold unless asked otherwise" "$out" "unless the requester asked"
contains "fix-up hook names the fold without an editor" "$out" "GIT_SEQUENCE_EDITOR=true GIT_EDITOR=true git rebase -i --autosquash"
contains "fix-up hook folds from the parent of the oldest unpublished commit" "$out" "autosquash $(git -C "$WORK/t17f-fix" rev-parse --short main)"
out=$(fixup_act "git push -u origin feat" "$WORK/t17f-fix")
contains "fix-up hook reads a first push with an upstream flag" "$out" "fixup! Add the cache"
out=$(fixup_act "gh pr create --title x --body y" "$WORK/t17f-fix")
contains "fix-up hook warns on gh pr create" "$out" "fixup! Add the cache"
out=$(fixup_act "gh pr ready" "$WORK/t17f-fix")
contains "fix-up hook warns on gh pr ready against the default branch" "$out" "fixup! Add the cache"
out=$(fixup_act "gh pr ready 12" "$WORK/t17f-published")
contains "fix-up hook warns on gh pr ready over a branch already pushed" "$out" "fixup! Add the cache"
out=$(fixup_act "git push" "$WORK/t17f-published")
empty "fix-up hook stays quiet where the fix-up is already on a remote-tracking ref" "$out"
out=$(fixup_act "gh pr create --title x --body y" "$WORK/t17f-published")
empty "fix-up hook stays quiet on gh pr create over a pushed branch" "$out"
out=$(fixup_act "git push" "$WORK/t17f-folded")
empty "fix-up hook stays quiet where the commit is folded" "$out"
out=$(fixup_act "gh pr ready" "$WORK/t17f-folded")
empty "fix-up hook stays quiet on gh pr ready over a folded branch" "$out"
out=$(fixup_act "git -C $WORK/t17f-fix push" "$WORK/t17f-plain")
contains "fix-up hook follows -C" "$out" "fixup! Add the cache"
out=$(fixup_act "cd $WORK/t17f-fix && git push" "$WORK")
contains "fix-up hook follows a cd" "$out" "fixup! Add the cache"
out=$(fixup_act "git -C $WORK/t17f-folded push" "$WORK/t17f-fix")
empty "fix-up hook reads the -C directory, not the session's" "$out"
out=$(fixup_act "git push" "$WORK/t17f-kinds")
contains "fix-up hook counts a squash! and an amend! with the fixup" "$out" "2 fix-up commits"
contains "fix-up hook quotes a squash! subject" "$out" "squash! Add the cache"
contains "fix-up hook quotes an amend! subject" "$out" "amend! Add the cache"
lacks "fix-up hook leaves a subject that only mentions the word alone" "$out" "Explain the fixup"
out=$(fixup_act "git push" "$WORK/t17f-word")
empty "fix-up hook stays quiet on a subject that merely contains the word" "$out"
out=$(fixup_act "git push" "$WORK/t17f-local")
contains "fix-up hook reads a repository with no remote as all unpublished" "$out" "fixup! Add the cache"
contains "fix-up hook folds a branch with no base from the root" "$out" "autosquash --root"
out=$(fixup_act "gh pr ready" "$WORK/t17f-local")
empty "fix-up hook stays quiet on gh pr ready where no default branch resolves" "$out"
out=$(fixup_act "git push --tags" "$WORK/t17f-fix")
empty "fix-up hook stays quiet on a push of tags only" "$out"
out=$(fixup_act "git push origin --delete feat" "$WORK/t17f-fix")
empty "fix-up hook stays quiet on a branch delete" "$out"
out=$(fixup_act "git push origin :feat" "$WORK/t17f-fix")
empty "fix-up hook stays quiet on a delete refspec" "$out"
out=$(fixup_act "git push" "$WORK/t17f-plain")
check "fix-up hook exits 0 outside a repository" 0 $?
empty "fix-up hook stays quiet outside a repository" "$out"
out=$(fixup_act "git status && git log -1" "$WORK/t17f-fix")
empty "fix-up hook stays quiet on an act that publishes nothing" "$out"
out=$(fixup_act "printf %s 'git push'" "$WORK/t17f-fix")
empty "fix-up hook reads an act named inside quotes as message text" "$out"
out=$(fixup_act "git commit -m 'run gh pr ready later'" "$WORK/t17f-fix")
empty "fix-up hook reads gh pr ready named in a commit message as message text" "$out"
"$PY" -c 'import json,sys
cfg = json.load(open(sys.argv[1]))
for matcher in cfg["hooks"]["PreToolUse"]:
    if any("fixup-unfolded.py" in hook["command"] for hook in matcher["hooks"]) and "Bash" in matcher["matcher"]:
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "fix-up hook is registered on PreToolUse Bash" 0 $?

BRIEF_HOOK="$ROOT/hooks/session-brief.py"

# 18. Session brief: emits the SessionStart context as JSON naming every
#     owning skill, ignores its stdin, and fails open when its text is missing.
out=$(printf '{"hook_event_name":"SessionStart","source":"startup"}' | "$PY" "$BRIEF_HOOK" 2>/dev/null)
check "session brief exits 0" 0 $?
ctx=$(printf '%s' "$out" | "$PY" -c 'import json,sys; d=json.load(sys.stdin)["hookSpecificOutput"]; assert d["hookEventName"]=="SessionStart"; print(d["additionalContext"])' 2>/dev/null)
check "session brief output is the SessionStart JSON shape" 0 $?
# Every skill the brief names, fixed here rather than read from the brief, so a
# bullet dropped from the brief fails its check instead of taking it along.
for s in writing-for-audiences review-pr maintaining-project-memory writing-code-comments tracking-open-asks; do
  contains "session brief names $s" "$ctx" "delivery-skills:$s"
done
printf '' | "$PY" "$BRIEF_HOOK" >/dev/null 2>&1
check "session brief survives empty stdin" 0 $?
cp "$BRIEF_HOOK" "$WORK/orphan-brief.py"
out=$(printf '' | "$PY" "$WORK/orphan-brief.py" 2>/dev/null)
check "session brief fails open without its text file" 0 $?
empty "session brief emits nothing without its text file" "$out"

echo
METER_HOOK="$ROOT/hooks/context-meter.py"

meter_payload() { # $1 = transcript path
  printf '{"hook_event_name":"UserPromptSubmit","transcript_path":"%s","prompt":"go"}' "$1"
}

# Every percentage below is a percentage of a window, and the hook takes that
# window from the environment: run with the operator's own value set, these
# cases assert one number and measure another. Each run pins its own.
# The start-up line keeps a record of when it last spoke, and reads its budget
# from the environment too: each run pins both, so no case writes the
# operator's record or reads the operator's budget.
meter() {
  env -u DELIVERY_SKILLS_STARTUP_BUDGET DELIVERY_SKILLS_CONTEXT_WINDOW="${1:-200000}" \
    CLAUDE_PLUGIN_DATA="$WORK/meter-data" "$PY" "$METER_HOOK"
}

# The hook's own window variable left unset, and what stands in its place -
# the runner's variables, a settings folder - named on the call:
# `meter_bare NAME=value ...`.
meter_bare() {
  env -u DELIVERY_SKILLS_STARTUP_BUDGET -u DELIVERY_SKILLS_CONTEXT_WINDOW "$@" \
    CLAUDE_PLUGIN_DATA="$WORK/meter-data" "$PY" "$METER_HOOK"
}

usage_line() { # $1 = input tokens, $2 = cache-read tokens
  printf '{"type":"assistant","message":{"usage":{"input_tokens":%s,"cache_read_input_tokens":%s}}}\n' "$1" "$2"
}

call_line() { # $1 = the model the record names, $2 = input tokens, $3 = cache-read tokens
  printf '{"type":"assistant","message":{"model":"%s","usage":{"input_tokens":%s,"cache_read_input_tokens":%s}}}\n' "$1" "$2" "$3"
}

# 19. Context meter: reports the size the transcript's own usage numbers give,
#     past the threshold only. It fails open like the others, and a session
#     that never sees the line is the failure it exists to prevent, so the
#     silent paths are asserted as tightly as the loud one.
printf '' | meter >/dev/null 2>&1
check "context meter fails open on empty stdin" 0 $?

usage_line 1000 40000 > "$WORK/quiet.jsonl"
out=$(meter_payload "$WORK/quiet.jsonl" | meter 2>/dev/null)
empty "context meter stays silent below the threshold" "$out"

usage_line 2000 150000 > "$WORK/loud.jsonl"
out=$(meter_payload "$WORK/loud.jsonl" | meter 2>/dev/null)
ctx=$(printf '%s' "$out" | "$PY" -c 'import json,sys; d=json.load(sys.stdin)["hookSpecificOutput"]; assert d["hookEventName"]=="UserPromptSubmit"; print(d["additionalContext"])' 2>/dev/null)
check "context meter output is the UserPromptSubmit JSON shape" 0 $?
contains "context meter names how far into the window the session is" "$ctx" "76% of its context window"
contains "context meter names the skill that owns the hand-over" "$ctx" "maintaining-project-memory"

# A subagent's turns land in the same transcript; reading one reports a fresh
# agent's few thousand tokens as the session's own.
cp "$WORK/loud.jsonl" "$WORK/side.jsonl"
printf '{"type":"assistant","isSidechain":true,"message":{"usage":{"input_tokens":3000}}}\n' >> "$WORK/side.jsonl"
out=$(meter_payload "$WORK/side.jsonl" | meter 2>/dev/null)
contains "context meter reads past a subagent's own window" "$out" "76%"

# A window the session has already passed is not the window: the call carrying
# those tokens would have been refused. The percentage is then meaningless, and
# the hook says so instead of telling a session with room left to wind down.
usage_line 9000 250000 > "$WORK/over.jsonl"
out=$(meter_payload "$WORK/over.jsonl" | meter 2>/dev/null)
ctx=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"])' 2>/dev/null)
contains "context meter reports a window it has passed as miscalibrated" "$ctx" "bigger than the meter assumes"
contains "context meter names the override that fixes it" "$ctx" "DELIVERY_SKILLS_CONTEXT_WINDOW"
contains "context meter names a due compaction as the other reading of a window it has passed" "$ctx" "a compaction is due and has not come"
lacks "context meter does not tell an over-window session to wind down" "$ctx" "Reach the next seam"

# The same transcript against a window that really is that big stays silent.
out=$(meter_payload "$WORK/over.jsonl" | meter 1000000 2>/dev/null)
empty "context meter stays silent where the window is actually larger" "$out"

# The tail read, on a transcript past the 1 MB the hook seeks back over: the
# seek lands mid-line, and a dropped line must not be the usage line.
"$PY" -c 'import sys
with open(sys.argv[1], "w") as fh:
    fh.write("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}\n")
    fh.write("{\"type\":\"assistant\",\"message\":{\"usage\":{\"input_tokens\":2000,\"cache_read_input_tokens\":150000}}}\n")' "$WORK/big.jsonl"
out=$(meter_payload "$WORK/big.jsonl" | meter 2>/dev/null)
contains "context meter reads the tail of a large transcript" "$out" "76%"

out=$(meter_payload "$WORK/no-such.jsonl" | meter 2>/dev/null)
empty "context meter stays silent without a transcript" "$out"

printf '{"type":"user"}\n' > "$WORK/nousage.jsonl"
out=$(meter_payload "$WORK/nousage.jsonl" | meter 2>/dev/null)
empty "context meter stays silent on a transcript with no usage" "$out"

out=$(meter_payload "$WORK/quiet.jsonl" | DELIVERY_SKILLS_CONTEXT_WINDOW=50000 "$PY" "$METER_HOOK" 2>/dev/null)
contains "context meter follows the window override" "$out" "82%"
# The override is read as the compact variable is: a plain count, or with k or M.
out=$(meter_payload "$WORK/loud.jsonl" | meter 200k 2>/dev/null)
contains "context meter reads its own variable written in thousands" "$out" "76% of its context window (152k of 200k tokens)"
out=$(meter_payload "$WORK/quiet.jsonl" | meter ' 50000 ' 2>/dev/null)
contains "context meter reads its own variable padded with spaces" "$out" "82%"

# Where the hook's own variable is unset, the window is the one the CLI
# compacts at, which a runner sets for sessions that load no user settings.
usage_line 3000 175000 > "$WORK/compact-178.jsonl"
out=$(meter_payload "$WORK/compact-178.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000 2>/dev/null)
empty "context meter reads the compact window when its own variable is unset" "$out"
usage_line 2000 298000 > "$WORK/compact-300.jsonl"
out=$(meter_payload "$WORK/compact-300.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000 2>/dev/null)
contains "context meter names the compact window's share" "$out" "75% of its context window"
contains "context meter names the compact window as the size" "$out" "of 400k tokens"
out=$(meter_payload "$WORK/quiet.jsonl" | meter_bare DELIVERY_SKILLS_CONTEXT_WINDOW=50000 CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000 2>/dev/null)
contains "context meter takes its own variable over the compact window" "$out" "82%"
out=$(meter_payload "$WORK/loud.jsonl" | meter_bare 2>/dev/null)
empty "context meter names no window for a record that names no model, with neither variable set" "$out"
call_line claude-fable-5-2 2000 298000 > "$WORK/fable-300.jsonl"
for bad in 0 -5 abc 1m 200K 1.5M; do
  out=$(meter_payload "$WORK/fable-300.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=$bad 2>/dev/null)
  contains "context meter falls to the model's window on a compact window of $bad" "$out" "(300k of 400k tokens)"
done
for bad in -5 abc 1m 200K 1.5M; do
  out=$(meter_payload "$WORK/fable-300.jsonl" | meter_bare DELIVERY_SKILLS_CONTEXT_WINDOW=$bad 2>/dev/null)
  contains "context meter falls to the model's window on its own variable of $bad" "$out" "(300k of 400k tokens)"
done
usage_line 2000 373000 > "$WORK/compact-375.jsonl"
out=$(meter_payload "$WORK/compact-375.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=500k 2>/dev/null)
contains "context meter reads a compact window written in thousands" "$out" "75% of its context window (375k of 500k tokens)"
out=$(meter_payload "$WORK/compact-375.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=' 500000 ' 2>/dev/null)
contains "context meter reads a compact window padded with spaces" "$out" "(375k of 500k tokens)"
usage_line 2000 748000 > "$WORK/compact-750.jsonl"
out=$(meter_payload "$WORK/compact-750.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=1M 2>/dev/null)
contains "context meter reads a compact window written in millions" "$out" "75% of its context window (750k of 1000k tokens)"
out=$(meter_payload "$WORK/compact-750.jsonl" | meter 1M 2>/dev/null)
contains "context meter reads its own variable written in millions" "$out" "75% of its context window (750k of 1000k tokens)"
usage_line 2000 73000 > "$WORK/compact-75.jsonl"
out=$(meter_payload "$WORK/compact-75.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=200 2>/dev/null)
contains "context meter reads a compact window under 100k as the CLI does, at 100k" "$out" "75% of its context window (75k of 100k tokens)"

summary_line() {
  printf '{"type":"user","isCompactSummary":true,"isVisibleInTranscriptOnly":true,"message":{"role":"user","content":"This session is being continued from a previous conversation."}}\n'
}
prompt_line() { printf '{"type":"user","message":{"role":"user","content":"%s"}}\n' "$1"; }
said_line() { printf '{"type":"assistant","message":{"content":[{"type":"text","text":"%s"}]}}\n' "$1"; }
ran_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"%s"}}]}}\n' "$1"; }
result_line() { printf '{"type":"user","message":{"content":[{"type":"tool_result","content":"%s"}]}}\n' "$1"; }
told_line() {
  printf '{"type":"attachment","attachment":{"type":"hook_additional_context","hookEvent":"UserPromptSubmit","content":["%s"]}}\n' "$1"
}
context_of() { printf '%s' "$1" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"])' 2>/dev/null; }

# 20. Context meter after a compaction: the transcript keeps every line from
#     before it, so the last usage above the next prompt is the context that
#     was just summarised away until the first turn after it writes its own.
{ usage_line 2000 188000; summary_line; } > "$WORK/compacted.jsonl"
out=$(meter_payload "$WORK/compacted.jsonl" | meter 2>/dev/null)
empty "context meter stays silent between a compaction and the next turn's usage" "$out"

{ usage_line 2000 188000; summary_line; prompt_line "go on"; usage_line 2000 150000; } > "$WORK/compacted-on.jsonl"
out=$(meter_payload "$WORK/compacted-on.jsonl" | meter 2>/dev/null)
contains "context meter reads the usage below the last compaction" "$out" "76%"

"$PY" -c 'import sys
with open(sys.argv[1], "w") as fh:
    fh.write("{\"type\":\"assistant\",\"message\":{\"usage\":{\"input_tokens\":2000,\"cache_read_input_tokens\":188000}}}\n")
    fh.write("{\"type\":\"user\",\"isCompactSummary\":true,\"message\":{\"content\":\"continued\"}}\n")
    fh.write("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}\n")' "$WORK/compacted-big.jsonl"
out=$(meter_payload "$WORK/compacted-big.jsonl" | meter 2>/dev/null)
empty "context meter stops at a compaction above the tail it reads first" "$out"

# 20b. Context meter in a turn that consulted an advisor: one record carries
#      every call of the turn, its top-level counters sum the main model's calls
#      and its `iterations` list holds them one by one, the advisor's among them
#      typed apart. The window is the last main-model call's input, so the
#      session is told how full it is, not up to double.
msg_item() { # $1 = input, $2 = cache-read, $3 = cache-creation tokens
  printf '{"type":"message","input_tokens":%s,"cache_read_input_tokens":%s,"cache_creation_input_tokens":%s}' "$1" "$2" "$3"
}
advisor_item() { # $1 = input tokens, the advisor's own and counted by nobody's window
  printf '{"type":"advisor_message","model":"advisor-model","input_tokens":%s,"cache_read_input_tokens":0,"cache_creation_input_tokens":0}' "$1"
}
turn_line() { # $1 = input, $2 = cache-read, $3 = cache-creation tokens, $4 = the iterations value
  printf '{"type":"assistant","message":{"usage":{"input_tokens":%s,"cache_read_input_tokens":%s,"cache_creation_input_tokens":%s,"iterations":%s}}}\n' "$1" "$2" "$3" "$4"
}
consult="[$(msg_item 4 187012 1588),$(advisor_item 191839),$(msg_item 2 188600 1705)]"

turn_line 6 375612 3293 "$consult" > "$WORK/consult.jsonl"
out=$(meter_payload "$WORK/consult.jsonl" | meter 400000 2>/dev/null)
empty "context meter stays silent on an advisor turn whose two main calls sum past 70% of a window each fills half of" "$out"
ctx=$(context_of "$(meter_payload "$WORK/consult.jsonl" | meter 2>/dev/null)")
contains "context meter reads an advisor turn's last main call, not the first or the sum" "$ctx" "at 95% of its context window (190k of 200k tokens)"
lacks "context meter does not call an advisor turn's summed totals a window it has passed" "$ctx" "bigger than the meter assumes"

turn_line 2000 148000 0 "[$(msg_item 2000 148000 0),$(advisor_item 190000)]" > "$WORK/advisor-last.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/advisor-last.jsonl" | meter 2>/dev/null)")
contains "context meter reads the last main call where the advisor's iteration comes after it" "$ctx" "at 75% of its context window (150k of 200k tokens)"

turn_line 2000 148000 0 "[$(advisor_item 190000)]" > "$WORK/advisor-only.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/advisor-only.jsonl" | meter 2>/dev/null)")
contains "context meter takes the record's own counters where no iteration is a main call" "$ctx" "at 75% of its context window (150k of 200k tokens)"

turn_line 2000 148000 0 "[$(msg_item 2000 148000 0)]" > "$WORK/one-call.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/one-call.jsonl" | meter 2>/dev/null)")
contains "context meter reads a turn of one main call as before" "$ctx" "at 75% of its context window (150k of 200k tokens)"

printf '{"type":"assistant","message":{"usage":{"input_tokens":2000,"cache_read_input_tokens":100000,"cache_creation_input_tokens":48000}}}\n' > "$WORK/no-iterations.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/no-iterations.jsonl" | meter 2>/dev/null)")
contains "context meter reads a record with no iterations list from its own counters" "$ctx" "at 75% of its context window (150k of 200k tokens)"

for odd in 'null' '5' '"message"' '{"type":"message","input_tokens":1}' '[]'; do
  turn_line 2000 148000 0 "$odd" > "$WORK/odd-iterations.jsonl"
  ctx=$(context_of "$(meter_payload "$WORK/odd-iterations.jsonl" | meter 2>/dev/null)")
  contains "context meter reads the record's own counters where iterations is $odd" "$ctx" "at 75% of its context window (150k of 200k tokens)"
done

turn_line 2000 148000 0 "[$(msg_item 2000 148000 0),\"stray\",null,7]" > "$WORK/stray-items.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/stray-items.jsonl" | meter 2>/dev/null)")
contains "context meter steps over iterations that are not records" "$ctx" "at 75% of its context window (150k of 200k tokens)"

for odd in '{"type":"message"}' \
           '{"type":"message","input_tokens":"150000","cache_read_input_tokens":1}' \
           '{"type":"message","input_tokens":-5000,"cache_read_input_tokens":160000}' \
           '{"type":"message","input_tokens":true,"cache_read_input_tokens":190000}'; do
  turn_line 2000 148000 0 "[$odd]" > "$WORK/odd-counters.jsonl"
  ctx=$(context_of "$(meter_payload "$WORK/odd-counters.jsonl" | meter 2>/dev/null)")
  contains "context meter takes the record's own counters where the last main call's are $odd" "$ctx" "at 75% of its context window (150k of 200k tokens)"
done

# 20c. Context meter after an API error: the harness writes a placeholder
#      assistant record (synthetic model, every counter zero, no iterations),
#      and the window is the newest record that holds counters, not that one.
placeholder_line() {
  printf '{"type":"assistant","isApiErrorMessage":true,"error":"server_error","message":{"model":"<synthetic>","content":[{"type":"text","text":"API Error: Can'"'"'t reach the API server"}],"usage":{"input_tokens":0,"cache_read_input_tokens":0,"cache_creation_input_tokens":0,"iterations":null}}}\n'
}
seventy_five="this session is at 75% of its context window (150k of 200k tokens)"

{ usage_line 2000 148000; placeholder_line; } > "$WORK/placeholder-last.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-last.jsonl" | meter 2>/dev/null)")
contains "context meter reads the record before a placeholder that follows it" "$ctx" "$seventy_five"

{ usage_line 2000 148000; placeholder_line; placeholder_line; } > "$WORK/placeholder-twice.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-twice.jsonl" | meter 2>/dev/null)")
contains "context meter reads past two placeholders in a row" "$ctx" "$seventy_five"

placeholder_line > "$WORK/placeholder-only.jsonl"
out=$(meter_payload "$WORK/placeholder-only.jsonl" | meter 2>/dev/null)
empty "context meter stays silent where the only record is a placeholder" "$out"

{ placeholder_line; usage_line 2000 148000; } > "$WORK/placeholder-first.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-first.jsonl" | meter 2>/dev/null)")
contains "context meter reads a real record a placeholder precedes" "$ctx" "$seventy_five"

{ usage_line 2000 188000; usage_line 2000 148000; placeholder_line; } > "$WORK/placeholder-newest-real.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-newest-real.jsonl" | meter 2>/dev/null)")
contains "context meter reads the newest record with counters past a placeholder, not the largest or the oldest" "$ctx" "$seventy_five"

{ usage_line 2000 148000; placeholder_line; usage_line 2000 188000; } > "$WORK/placeholder-between.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-between.jsonl" | meter 2>/dev/null)")
contains "context meter does not let an earlier placeholder alter a later real record's figure" "$ctx" "at 95% of its context window (190k of 200k tokens)"

{ turn_line 6 375612 3293 "$consult"; placeholder_line; } > "$WORK/placeholder-after-consult.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/placeholder-after-consult.jsonl" | meter 2>/dev/null)")
contains "context meter reads an advisor turn's last main call past a placeholder, not its totals" "$ctx" "at 95% of its context window (190k of 200k tokens)"

{ usage_line 2000 148000; placeholder_line; summary_line; placeholder_line; } > "$WORK/placeholder-compacted.jsonl"
out=$(meter_payload "$WORK/placeholder-compacted.jsonl" | meter 2>/dev/null)
empty "context meter does not read past a compaction to find a record behind a placeholder" "$out"

{ usage_line 2000 188000; usage_line -5000 0; placeholder_line; } > "$WORK/placeholder-negative.jsonl"
out=$(meter_payload "$WORK/placeholder-negative.jsonl" | meter 2>/dev/null)
empty "context meter reads a record with a negative counter as it did and does not skip it" "$out"

{ usage_line 2000 188000; printf '{"type":"assistant","message":{"usage":{"input_tokens":"150000","cache_read_input_tokens":1}}}\n'; placeholder_line; } > "$WORK/placeholder-string.jsonl"
out=$(meter_payload "$WORK/placeholder-string.jsonl" | meter 2>/dev/null)
empty "context meter stays silent on a record whose counters are not numbers, as it did" "$out"

# 21. Context meter's cost line: below the wind-down band and past a fixed
#     size, once per phase, on the prompt after a turn that pushed, handed a
#     push over or opened a request - the point where the work is durable.
cost_mark="each turn from here costs the whole transcript"

{ prompt_line "ship it"; usage_line 2000 400000; said_line 'Committed. When ready: ! git push -u origin feature/x'; } > "$WORK/seam.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/seam.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter tells a session past the cost line at a seam what each turn costs" "$ctx" "$cost_mark"
contains "context meter's cost line names the session's size" "$ctx" "402k"
contains "context meter's cost line names the skill that owns the brief" "$ctx" "maintaining-project-memory"

{ prompt_line "open it"; usage_line 2000 400000; ran_line 'gh pr create --fill'; result_line 'https://example.test/pull/7'; said_line 'Opened.'; } > "$WORK/opened.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/opened.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter counts a request the last turn opened as a seam" "$ctx" "$cost_mark"

{ prompt_line "next"; usage_line 2000 400000; said_line 'Fixed the parser.'; } > "$WORK/no-seam.jsonl"
out=$(meter_payload "$WORK/no-seam.jsonl" | meter 1000000 2>/dev/null)
empty "context meter stays silent past the cost line with no seam" "$out"

{ prompt_line "next"; usage_line 2000 400000; said_line 'Never run git push or gh pr create from a brief.'; } > "$WORK/named.jsonl"
out=$(meter_payload "$WORK/named.jsonl" | meter 1000000 2>/dev/null)
empty "context meter does not count a sentence naming the push as a seam" "$out"

{ prompt_line "note it"; usage_line 2000 400000; ran_line "python3 - <<'EOF'\\nnote = 'cd main\\n&& git push'\\nEOF"; said_line 'Noted.'; } > "$WORK/heredoc.jsonl"
out=$(meter_payload "$WORK/heredoc.jsonl" | meter 1000000 2>/dev/null)
empty "context meter does not count a push written inside a heredoc as a seam" "$out"

{ prompt_line "open it"; usage_line 2000 400000; ran_line "cat <<'EOF' | gh pr create --body-file -\\nSummary\\nEOF"; said_line 'Opened.'; } > "$WORK/heredoc-pr.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/heredoc-pr.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter counts a request opened from a heredoc's first line" "$ctx" "$cost_mark"

{ prompt_line "ship"; said_line 'When ready: ! git push'; prompt_line "next"; usage_line 2000 400000; said_line 'Fixed the parser.'; } > "$WORK/old-seam.jsonl"
out=$(meter_payload "$WORK/old-seam.jsonl" | meter 1000000 2>/dev/null)
empty "context meter reads the seam from the last turn only" "$out"

{ prompt_line "ship it"; usage_line 2000 250000; said_line 'When ready: ! git push'; } > "$WORK/small-seam.jsonl"
out=$(meter_payload "$WORK/small-seam.jsonl" | meter 1000000 2>/dev/null)
empty "context meter stays silent at a seam below the cost line" "$out"

{ prompt_line "ship"; said_line 'When ready: ! git push'; prompt_line "more"; told_line "meter: $cost_mark"; usage_line 2000 400000; said_line 'Still to run: ! git push'; } > "$WORK/told.jsonl"
out=$(meter_payload "$WORK/told.jsonl" | meter 1000000 2>/dev/null)
empty "context meter gives the cost line once per phase" "$out"

{ told_line "meter: $cost_mark"; summary_line; prompt_line "ship"; usage_line 2000 400000; said_line 'When ready: ! git push'; } > "$WORK/told-before.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/told-before.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter gives the cost line again after a compaction" "$ctx" "$cost_mark"

{ prompt_line "ship"; ran_line 'git push origin HEAD'; result_line "the hook source says: $cost_mark"; usage_line 2000 400000; said_line 'Pushed.'; } > "$WORK/quoted.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/quoted.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter counts only its own injected line as told, and a push across a tool result" "$ctx" "$cost_mark"

"$PY" -c 'import sys
with open(sys.argv[1], "w") as fh:
    fh.write("{\"type\":\"attachment\",\"attachment\":{\"type\":\"hook_additional_context\",\"content\":[\"meter: " + sys.argv[2] + "\"]}}\n")
    fh.write("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}\n")
    fh.write("{\"type\":\"user\",\"message\":{\"content\":\"ship\"}}\n")
    fh.write("{\"type\":\"assistant\",\"message\":{\"usage\":{\"input_tokens\":2000,\"cache_read_input_tokens\":400000},\"content\":[{\"type\":\"text\",\"text\":\"When ready: ! git push\"}]}}\n")' "$WORK/told-big.jsonl" "$cost_mark"
out=$(meter_payload "$WORK/told-big.jsonl" | meter 1000000 2>/dev/null)
empty "context meter finds its cost line above the tail it reads first" "$out"

{ prompt_line "ship"; usage_line 2000 750000; said_line 'When ready: ! git push'; } > "$WORK/band-seam.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/band-seam.jsonl" | meter 1000000 2>/dev/null)")
contains "context meter's wind-down line takes the band past 70%" "$ctx" "75%"
lacks "context meter gives no cost line inside the wind-down band" "$ctx" "$cost_mark"

ctx=$(context_of "$(meter_payload "$WORK/seam.jsonl" | meter 2>/dev/null)")
lacks "context meter gives no cost line past a window it assumed too small" "$ctx" "$cost_mark"

# 21b. Context meter's window where neither variable names it: the user
#      settings the CLI reads for the session's model, else the size the CLI
#      compacts that model at by default. A model it does not know gets no
#      window line of either kind: a window guessed too big is never seen.
for model in claude-fable-5-2 claude-fable-5-1 claude-sonnet-5 claude-sonnet-5-5 claude-opus-4-7 claude-opus-5 claude-opus-5-5 claude-haiku-5-5 claude-opus-4-7-20260115; do
  call_line "$model" 2000 298000 > "$WORK/family.jsonl"
  out=$(meter_payload "$WORK/family.jsonl" | meter_bare 2>/dev/null)
  contains "context meter takes 400k for $model" "$out" "75% of its context window (300k of 400k tokens)"
done
for model in claude-opus-4-6 claude-sonnet-4-6; do
  call_line "$model" 2000 148000 > "$WORK/family.jsonl"
  out=$(meter_payload "$WORK/family.jsonl" | meter_bare 2>/dev/null)
  contains "context meter takes 200k for $model" "$out" "75% of its context window (150k of 200k tokens)"
done
for model in claude-opus-4-20250514 claude-opus-4-1-20250805 claude-opus-4-5 claude-sonnet-4-5-20250929 claude-haiku-4-5-20251001 claude-haiku-6 claude-3-5-sonnet-20241022 'claude-opus-4-6[1m]' us.anthropic.claude-opus-5-5 my-gateway-opus '<synthetic>'; do
  for tokens in 148000 298000 898000; do
    call_line "$model" 2000 "$tokens" > "$WORK/unknown.jsonl"
    out=$(meter_payload "$WORK/unknown.jsonl" | meter_bare 2>/dev/null)
    empty "context meter names no window for $model at $((tokens + 2000)) tokens" "$out"
  done
done
printf '{"type":"assistant","message":{"model":7,"usage":{"input_tokens":2000,"cache_read_input_tokens":298000}}}\n' > "$WORK/unknown.jsonl"
out=$(meter_payload "$WORK/unknown.jsonl" | meter_bare 2>/dev/null)
empty "context meter names no window where the model is not text" "$out"
{ prompt_line "ship it"; call_line my-gateway-opus 2000 400000; said_line 'Committed. When ready: ! git push -u origin feature/x'; } > "$WORK/unknown-seam.jsonl"
ctx=$(context_of "$(meter_payload "$WORK/unknown-seam.jsonl" | meter_bare 2>/dev/null)")
contains "context meter gives the cost line for a model it does not know" "$ctx" "$cost_mark"
lacks "context meter names no window beside the cost line for a model it does not know" "$ctx" "context window"
ctx=$(context_of "$(meter_payload "$WORK/seam.jsonl" | meter_bare 2>/dev/null)")
contains "context meter gives the cost line for a record that names no model" "$ctx" "$cost_mark"

{ call_line claude-opus-4-6 2000 148000; call_line claude-fable-5-2 2000 298000; } > "$WORK/switched.jsonl"
out=$(meter_payload "$WORK/switched.jsonl" | meter_bare 2>/dev/null)
contains "context meter takes the model from the record it counted, not an earlier one" "$out" "(300k of 400k tokens)"
{ call_line claude-fable-5-2 2000 298000; call_line my-gateway-opus 2000 298000; } > "$WORK/switched-away.jsonl"
out=$(meter_payload "$WORK/switched-away.jsonl" | meter_bare 2>/dev/null)
empty "context meter names no window where the record it counted names a model it does not know" "$out"
{ call_line claude-fable-5-2 2000 298000; placeholder_line; } > "$WORK/model-placeholder.jsonl"
out=$(meter_payload "$WORK/model-placeholder.jsonl" | meter_bare 2>/dev/null)
contains "context meter takes the model from the record before a placeholder, not the placeholder's" "$out" "(300k of 400k tokens)"

meter_settings() { # $1 = folder, $2 = settings.json text
  mkdir -p "$1"
  printf '%s' "$2" > "$1/settings.json"
}
meter_home() { # $1 = home folder; the rest as meter_bare's
  h=$1
  shift
  meter_bare HOME="$h" USERPROFILE="$h" "$@"
}
call_line claude-opus-5-5 2000 448000 > "$WORK/opus-450.jsonl"
call_line claude-opus-5-5 2000 298000 > "$WORK/opus-300.jsonl"
meter_settings "$WORK/mh-both/.claude" '{"modelSettings":{"claude-opus-5-5":{"effortLevel":"high","autoCompactWindow":600000}},"autoCompactWindow":500000}'
out=$(meter_payload "$WORK/opus-450.jsonl" | meter_home "$WORK/mh-both" 2>/dev/null)
contains "context meter takes the model's own window from the user settings before the one for every model" "$out" "75% of its context window (450k of 600k tokens)"
meter_settings "$WORK/mh-top/.claude" '{"modelSettings":{"claude-sonnet-5-5":{"autoCompactWindow":600000}},"autoCompactWindow":500000}'
out=$(meter_payload "$WORK/opus-450.jsonl" | meter_home "$WORK/mh-top" 2>/dev/null)
contains "context meter takes the user settings' window for every model where its model has none" "$out" "90% of its context window (450k of 500k tokens)"
meter_settings "$WORK/mh-auto/.claude" '{"modelSettings":{"claude-opus-5-5":{"autoCompactWindow":"auto"}},"autoCompactWindow":600000}'
call_line claude-fable-5-2 2000 448000 > "$WORK/fable-450.jsonl"
out=$(meter_payload "$WORK/fable-450.jsonl" | meter_home "$WORK/mh-auto" 2>/dev/null)
contains "context meter takes the window for every model where the settings name only another model" "$out" "75% of its context window (450k of 600k tokens)"
out=$(meter_payload "$WORK/opus-300.jsonl" | meter_home "$WORK/mh-auto" 2>/dev/null)
contains "context meter takes the model's default where its own setting is auto, over the window for every model" "$out" "75% of its context window (300k of 400k tokens)"
n=0
for text in '{"autoCompactWindow":"auto"}' '{"modelSettings":{"claude-opus-5-5":{"autoCompactWindow":0}}}' '{"autoCompactWindow":-1}' \
            '{"modelSettings":{"claude-opus-5-5":{"autoCompactWindow":true}},"autoCompactWindow":"600000"}' \
            '{"modelSettings":["claude-opus-5-5"],"autoCompactWindow":null}' '{"modelSettings":{"claude-opus-5-5":600000}}' \
            '{not json' '[600000]' ''; do
  n=$((n+1))
  meter_settings "$WORK/mh-odd-$n/.claude" "$text"
  out=$(meter_payload "$WORK/opus-300.jsonl" | meter_home "$WORK/mh-odd-$n" 2>/dev/null)
  contains "context meter falls to the model's default on settings of $text" "$out" "(300k of 400k tokens)"
done
meter_settings "$WORK/mh-cfg/.claude" '{"autoCompactWindow":600000}'
meter_settings "$WORK/meter-config" '{"autoCompactWindow":500000}'
out=$(meter_payload "$WORK/opus-450.jsonl" | meter_home "$WORK/mh-cfg" CLAUDE_CONFIG_DIR="$WORK/meter-config" 2>/dev/null)
contains "context meter reads the settings in CLAUDE_CONFIG_DIR where it is set, not the home's" "$out" "(450k of 500k tokens)"
out=$(meter_payload "$WORK/opus-300.jsonl" | meter_home "$WORK/mh-cfg" CLAUDE_CONFIG_DIR="$WORK/no-such-config" 2>/dev/null)
contains "context meter falls to the model's default where CLAUDE_CONFIG_DIR holds no settings" "$out" "(300k of 400k tokens)"
out=$(meter_payload "$WORK/opus-450.jsonl" | meter_home "$WORK/mh-cfg" CLAUDE_CODE_AUTO_COMPACT_WINDOW=500000 2>/dev/null)
contains "context meter takes the compact window over the user settings" "$out" "(450k of 500k tokens)"
printf '{"type":"assistant","message":{"model":["claude-opus-5-5"],"usage":{"input_tokens":2000,"cache_read_input_tokens":448000}}}\n' > "$WORK/list-model.jsonl"
out=$(meter_payload "$WORK/list-model.jsonl" | meter_home "$WORK/mh-top" 2>/dev/null)
contains "context meter takes the settings' window for every model where the model is not text" "$out" "(450k of 500k tokens)"

call_line claude-fable-5-2 2000 148000 > "$WORK/fable-150.jsonl"
for on in 1 true; do
  out=$(meter_payload "$WORK/fable-150.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=$on 2>/dev/null)
  contains "context meter holds the model at 200k with the 1M context off ($on)" "$out" "75% of its context window (150k of 200k tokens)"
done
out=$(meter_payload "$WORK/fable-150.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=0 2>/dev/null)
empty "context meter keeps the model's own default with the 1M context switch at 0" "$out"
out=$(meter_payload "$WORK/fable-150.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=1 CLAUDE_CODE_AUTO_COMPACT_WINDOW=500000 2>/dev/null)
contains "context meter caps a compact window at 200k with the 1M context off" "$out" "(150k of 200k tokens)"
out=$(meter_payload "$WORK/fable-150.jsonl" | meter_home "$WORK/mh-cfg" CLAUDE_CODE_DISABLE_1M_CONTEXT=1 2>/dev/null)
contains "context meter caps a settings window at 200k with the 1M context off" "$out" "(150k of 200k tokens)"
out=$(meter_payload "$WORK/fable-150.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=1 DELIVERY_SKILLS_CONTEXT_WINDOW=1000000 2>/dev/null)
empty "context meter's own variable is not capped by the 1M context switch" "$out"
call_line my-gateway-opus 2000 148000 > "$WORK/unknown-150.jsonl"
out=$(meter_payload "$WORK/unknown-150.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=1 2>/dev/null)
empty "context meter names no window for a model it does not know with the 1M context off" "$out"
ctx=$(context_of "$(meter_payload "$WORK/unknown-seam.jsonl" | meter_bare CLAUDE_CODE_DISABLE_1M_CONTEXT=1 2>/dev/null)")
contains "context meter gives the cost line for a model it does not know with the 1M context off" "$ctx" "$cost_mark"

# 21e0. Context meter's off switch: the hook's own variable at 0 silences the
#      window lines and the cost line, for a runner whose sessions have no
#      person to receive a hand-over. Only that variable does it: a zero
#      compact window falls through to the settings and the model, above. The start-up line has its
#      own switch and is not this one's.
usage_line 2000 148000 > "$WORK/off-150.jsonl"
out=$(meter_payload "$WORK/off-150.jsonl" | meter 0 2>/dev/null)
empty "context meter is silent at 150k with its own variable at 0" "$out"
out=$(meter_payload "$WORK/loud.jsonl" | meter 200000 2>/dev/null)
contains "context meter still speaks at 150k with its own variable at 200000" "$out" "76%"
usage_line 2000 248000 > "$WORK/off-250.jsonl"
out=$(meter_payload "$WORK/off-250.jsonl" | meter 0 2>/dev/null)
empty "context meter is silent at 250k with its own variable at 0, past the size the miscalibrated line speaks at" "$out"
out=$(meter_payload "$WORK/seam.jsonl" | meter 0 2>/dev/null)
empty "context meter gives no cost line with its own variable at 0" "$out"
out=$(meter_payload "$WORK/compact-300.jsonl" | meter_bare DELIVERY_SKILLS_CONTEXT_WINDOW=0 CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000 2>/dev/null)
empty "context meter's own variable at 0 beats the compact window" "$out"

# 21e. Context meter's start-up line: at the prompt after the first turn that
#      made a call - nothing of the start-up load is in the transcript before
#      it - when what the setup loads on top of Claude Code's own is over a
#      budget, naming the three largest parts. It comes back only on a tenth's
#      growth or after a week, from a record kept outside the repository, and
#      stays silent wherever the first call's shape or usage is missing.
cat > "$WORK/startup.py" <<'EOF'
import json, os, sys
out, opts = sys.argv[1], json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}")
cwd, home = opts.get("cwd", "/work/app"), os.path.expanduser("~")
files = opts.get("files", {"/work/app/CLAUDE.md": 9000, home + "/.claude/CLAUDE.md": 6000})
system = [{"type": "text", "text": "s" * 3000}]
mcp_name = opts.get("mcp_name", "shop")
tools = [{"name": "Bash", "description": "b" * 4000},
         {"name": "mcp__%s__search" % mcp_name.replace(".", "_"), "description": "m" * opts.get("mcp", 1000)}]
def att(kind, shown, **rest):
    return {"type": "attachment", "isSidechain": False, "cwd": cwd,
            "attachment": dict(type=kind, **rest), "rendered": [{"content": shown}]}
said = "go " * 700
content = said
if opts.get("image"):
    content = [{"type": "text", "text": said}, {"type": "image", "source": {"type": "base64", "data": "A" * 600000}}]
prompt = {"type": "user", "promptId": "p1", "cwd": cwd, "message": {"role": "user", "content": content}}
records = [att("hook_additional_context", "x" * 1500, hookEvent="SessionStart", content=["You have superpowers " + "h" * 1479])]
if opts.get("plain_hook"):
    records.append(att("hook_success", "y" * 9000, hookEvent="SessionStart", stdout=opts.get("plain_text", "Plain hook says hello ") + "y" * 9478))
    records.append(att("hook_success", "", hookEvent="SessionStart", stdout=json.dumps({"hookSpecificOutput": {"additionalContext": "z" * 30000}})))
if opts.get("first_local"):
    records.append({"type": "user", "promptId": "p0", "message": {"role": "user", "content": "<command-name>/model</command-name>"}})
records.append(prompt)
if opts.get("pad"):
    records.insert(0, {"type": "user", "isMeta": True, "pad": "p" * opts["pad"]})
if opts.get("sidechain"):
    records.append({"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": 900}}})
entries = [{"path": p, "type": "AutoMem" if p.endswith("MEMORY.md") else "Project", "content": "c" * n} for p, n in files.items()]
records.append(att("instructions", "i" * sum(files.values()), files=entries))
records.append(att("skill_listing", "k" * 5000, skillCount=12))
records.append(att("mcp_instructions_delta", "d" * 2000, addedNames=[mcp_name], addedBlocks=["d" * 2000]))
if opts.get("deferred"):
    records.append(att("deferred_tools_delta", "n" * 7000, addedNames=["Read", "mcp__%s__fetch" % mcp_name], addedLines=["n" * 1000, "n" * 6000]))
records.append(att("agent_listing_delta", "a" * 900, addedTypes=["Explore", "mine"], builtInTypes=["Explore"], addedLines=["a" * 600, "a" * 300]))
records.append(att("output_style_instructions", "o" * 450, style={"name": "Terse", "prompt": "o" * 400}))
records.append(att("environment", "e" * 700))
if opts.get("error_first"):
    records.append({"type": "api-request-shape", "shape": {"system": [], "tools": []}})
if not opts.get("no_shape"):
    records.append({"type": "api-request-shape", "shape": {"system": system, "tools": tools}})
sent = len(json.dumps(system)) + sum(len(json.dumps(t)) for t in tools) + sum(len(r["rendered"][0]["content"]) for r in records if "rendered" in r)
if opts.get("error_first"):
    records.append({"type": "assistant", "isApiErrorMessage": True, "message": {"model": "<synthetic>", "usage": {"input_tokens": 0, "cache_read_input_tokens": 0}, "content": [{"type": "text", "text": "Login expired"}]}})
if not opts.get("no_usage"):
    spoken = len(said) + sum(len(r["message"]["content"]) for r in records if r.get("promptId") == "p0")
    cached = (sent + spoken) // 2 if opts.get("cached") else 0
    records.append({"type": "assistant", "uuid": "a1", "message": {"usage": {"input_tokens": sent + spoken - 2 * cached, "cache_read_input_tokens": cached, "cache_creation_input_tokens": cached}}})
    records.append({"type": "user", "promptId": "p1", "message": {"content": [{"type": "tool_result", "content": "ok"}]}})
for later in range(opts.get("later", 0)):
    records.append({"type": "user", "promptId": "p%d" % (later + 2), "message": {"role": "user", "content": "more"}})
    if opts.get("later_calls"):
        records.append({"type": "assistant", "message": {"usage": {"input_tokens": 50000, "cache_read_input_tokens": 0}}})
if opts.get("usage_after"):
    records.append({"type": "assistant", "message": {"usage": {"input_tokens": opts["usage_after"], "cache_read_input_tokens": 0}}})
with open(out, "w") as fh:
    for r in records:
        fh.write(json.dumps(r) + "\n")
EOF
startup() { "$PY" "$WORK/startup.py" "$@"; }
fresh_record() { rm -f "$WORK/meter-data/startup-load.json"; }
start_mark="before its first message"

startup "$WORK/start.jsonl"
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)")
contains "context meter's start-up line speaks at the prompt after the first turn" "$ctx" "$start_mark"
contains "context meter's start-up line names the load before the first message, the message left out" "$ctx" "loaded 33.7k tokens"
contains "context meter's start-up line names what the setup adds, the output style among it" "$ctx" "25.2k of them are what this setup adds"
contains "context meter's start-up line names the budget" "$ctx" "the 20.0k the meter budgets"
contains "context meter's start-up line names the largest part first, relative to the session's folder" "$ctx" "The largest parts: ./CLAUDE.md 9.0k, ~/.claude/CLAUDE.md 6.0k, the skill list (12 skills) 5.0k."
contains "context meter's start-up line names the off switch" "$ctx" "0 turns this line off"
lacks "context meter's start-up line reports no growth on its first report" "$ctx" "up from"
kept=0; test -f "$WORK/meter-data/startup-load.json" || kept=1
check "context meter's start-up line keeps its record in the plugin's data folder" 0 "$kept"

out=$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)
empty "context meter gives the start-up line once" "$out"

fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start.jsonl" | meter 0 2>/dev/null)")
contains "context meter's own variable at 0 leaves the start-up line, which has its own switch" "$ctx" "$start_mark"

printf '{"tokens": 24000, "at": %s}' "$(date +%s)" > "$WORK/meter-data/startup-load.json"
out=$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)
empty "context meter stays silent on a start-up load grown less than a tenth" "$out"

printf '{"tokens": 20000, "at": %s}' "$(date +%s)" > "$WORK/meter-data/startup-load.json"
ctx=$(context_of "$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)")
contains "context meter gives the start-up line again on a tenth's growth, naming the last figure" "$ctx" "up from 20.0k when it was last reported"

printf '{"tokens": 26000, "at": %s}' "$(( $(date +%s) - 8 * 24 * 3600 ))" > "$WORK/meter-data/startup-load.json"
ctx=$(context_of "$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)")
contains "context meter gives the start-up line again after a week" "$ctx" "$start_mark"
lacks "context meter's weekly start-up line claims no growth" "$ctx" "up from"

printf '{"tokens": 26000, "at": %s}' "$(( $(date +%s) - 6 * 24 * 3600 ))" > "$WORK/meter-data/startup-load.json"
out=$(meter_payload "$WORK/start.jsonl" | meter 2>/dev/null)
empty "context meter stays silent within the week" "$out"

startup "$WORK/start-mcp.jsonl" '{"mcp": 20000}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-mcp.jsonl" | meter 2>/dev/null)")
contains "context meter counts an MCP server's tools and instructions as one part" "$ctx" "The largest parts: MCP server shop 22.0k"

startup "$WORK/start-memory.jsonl" '{"files": {"/work/app/CLAUDE.md": 9000, "/keep/memory/MEMORY.md": 12000}}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-memory.jsonl" | meter 2>/dev/null)")
contains "context meter names the memory index as such" "$ctx" "The largest parts: the memory index (MEMORY.md) 12.0k, ./CLAUDE.md 9.0k"

startup "$WORK/start-side.jsonl" '{"sidechain": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-side.jsonl" | meter 2>/dev/null)")
contains "context meter takes the first call from the session's own thread, not a subagent's" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-cached.jsonl" '{"cached": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-cached.jsonl" | meter 2>/dev/null)")
contains "context meter counts what the first call read from and wrote to the cache" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-heavy.jsonl" '{"pad": 5000000}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-heavy.jsonl" | meter 2>/dev/null)")
contains "context meter reaches a first call that megabytes of records precede" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-padded.jsonl" '{"pad": 16800000}'
fresh_record
out=$(meter_payload "$WORK/start-padded.jsonl" | meter 2>/dev/null)
empty "context meter reads no further than the head for the first call" "$out"

startup "$WORK/start-small.jsonl" '{"files": {"/work/app/CLAUDE.md": 500}}'
fresh_record
out=$(meter_payload "$WORK/start-small.jsonl" | meter 2>/dev/null)
empty "context meter stays silent on a start-up load under the budget" "$out"
kept=0; test -f "$WORK/meter-data/startup-load.json" || kept=1
check "context meter keeps no record where it said nothing" 1 "$kept"

out=$(meter_payload "$WORK/start.jsonl" | env DELIVERY_SKILLS_STARTUP_BUDGET=0 CLAUDE_PLUGIN_DATA="$WORK/meter-data" "$PY" "$METER_HOOK" 2>/dev/null)
empty "context meter's start-up line is off at a budget of 0" "$out"
out=$(meter_payload "$WORK/start.jsonl" | env DELIVERY_SKILLS_STARTUP_BUDGET=-1 CLAUDE_PLUGIN_DATA="$WORK/meter-data" "$PY" "$METER_HOOK" 2>/dev/null)
empty "context meter's start-up line is off at a negative budget" "$out"

ctx=$(context_of "$(meter_payload "$WORK/start.jsonl" | env DELIVERY_SKILLS_STARTUP_BUDGET=5000 CLAUDE_PLUGIN_DATA="$WORK/meter-data" "$PY" "$METER_HOOK" 2>/dev/null)")
contains "context meter's start-up line follows the budget override" "$ctx" "the 5.0k the meter budgets"

startup "$WORK/start-later.jsonl" '{"later": 1, "later_calls": true}'
fresh_record
out=$(meter_payload "$WORK/start-later.jsonl" | meter 2>/dev/null)
empty "context meter gives no start-up line once a later turn has made a call" "$out"

startup "$WORK/start-local.jsonl" '{"later": 1}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-local.jsonl" | meter 2>/dev/null)")
contains "context meter gives the start-up line past a later prompt that made no call" "$ctx" "$start_mark"

startup "$WORK/start-first-local.jsonl" '{"first_local": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-first-local.jsonl" | meter 2>/dev/null)")
contains "context meter measures the first call where the first prompt made none" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-error.jsonl" '{"error_first": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-error.jsonl" | meter 2>/dev/null)")
contains "context meter skips the placeholder an API error leaves, and takes the shape of the call that ran" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-image.jsonl" '{"image": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-image.jsonl" | meter 2>/dev/null)")
contains "context meter does not count an image's encoded bytes in the first message" "$ctx" "loaded 33.7k tokens"

startup "$WORK/start-mcp-name.jsonl" '{"mcp_name": "shop.example", "mcp": 20000, "deferred": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-mcp-name.jsonl" | meter 2>/dev/null)")
contains "context meter takes an MCP server's tools, instructions and deferred names as one part" "$ctx" "The largest parts: MCP server shop_example 28.1k"

startup "$WORK/start-plain-hook.jsonl" '{"plain_hook": true}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-plain-hook.jsonl" | meter 2>/dev/null)")
contains "context meter counts a SessionStart hook's plain output, not its JSON" "$ctx" "The largest parts: SessionStart hook text \"Plain hook says hello...\" 9.5k, ./CLAUDE.md 9.0k, ~/.claude/CLAUDE.md 6.0k"

startup "$WORK/start-unbroken.jsonl" '{"plain_hook": true, "plain_text": ""}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-unbroken.jsonl" | meter 2>/dev/null)")
contains "context meter cuts short the opening of a hook text that runs on unbroken" "$ctx" "The largest parts: SessionStart hook text \"yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy...\" 9.5k, ./CLAUDE.md 9.0k"

startup "$WORK/start-root.jsonl" '{"cwd": "/", "files": {"/srv/app/CLAUDE.md": 22000}}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-root.jsonl" | meter 2>/dev/null)")
contains "context meter names a file by its whole path when the session's folder is the root" "$ctx" "The largest parts: /srv/app/CLAUDE.md 22.0k"

startup "$WORK/start-nousage.jsonl" '{"no_usage": true}'
out=$(meter_payload "$WORK/start-nousage.jsonl" | meter 2>/dev/null)
empty "context meter gives no start-up line before the first call writes usage" "$out"

startup "$WORK/start-noshape.jsonl" '{"no_shape": true}'
out=$(meter_payload "$WORK/start-noshape.jsonl" | meter 2>/dev/null)
empty "context meter gives no start-up line where the first call's shape was not kept" "$out"

: > "$WORK/meter-data-file"
out=$(meter_payload "$WORK/start.jsonl" | env -u DELIVERY_SKILLS_STARTUP_BUDGET CLAUDE_PLUGIN_DATA="$WORK/meter-data-file" "$PY" "$METER_HOOK" 2>/dev/null)
empty "context meter gives no start-up line whose record it cannot keep" "$out"

mkdir -p "$WORK/meter-home"
out=$(meter_payload "$WORK/start.jsonl" | env -u DELIVERY_SKILLS_STARTUP_BUDGET -u CLAUDE_PLUGIN_DATA HOME="$WORK/meter-home" USERPROFILE="$WORK/meter-home" "$PY" "$METER_HOOK" 2>/dev/null)
kept=0; test -f "$WORK/meter-home/.local/state/delivery-skills/startup-load.json" || kept=1
check "context meter keeps the record under the home's state folder outside a plugin" 0 "$kept"

startup "$WORK/start-band.jsonl" '{"usage_after": 150000}'
fresh_record
ctx=$(context_of "$(meter_payload "$WORK/start-band.jsonl" | meter 2>/dev/null)")
contains "context meter gives the start-up line beside the wind-down line" "$ctx" "$start_mark"
contains "context meter keeps the wind-down line beside the start-up line" "$ctx" "75% of its context window"

# 21f. Context meter's lines to the person, and its line to the session after a
#      Bash call: each once per phase, held by marker files in the temp folder.
window_line_rows() {
usage_line 2000 142000 > "$WORK/wl-72.jsonl"
usage_line 2000 170000 > "$WORK/wl-86.jsonl"
usage_line 2000 137000 > "$WORK/wl-69.jsonl"
filling='This chat is about 72% full. When it fills, its earlier part is replaced by a short summary and details can be lost. After the current step, ask Claude to "write a summary for a new chat" and continue there.'
almost='This chat is about 86% full and will soon be shortened automatically. Ask Claude now to "write a summary for a new chat" and continue there.'
replaced='The earlier part of this chat was just replaced automatically by a short summary; details may be gone. If Claude forgets something, say it again, or ask for "a summary for a new chat".'
unread=' If nobody reads your output (a worker, a scripted run), say nothing of it.'
marks_name=$("$PY" -c 'import os, runpy, sys
print(os.path.basename(runpy.run_path(sys.argv[1])["marker_folder"]()))' "$METER_HOOK")
marks="$TMPDIR/$marks_name"
event() { # $1 = event, $2 = session, $3 = transcript, $4 = further payload fields as JSON text with a leading comma
  printf '{"hook_event_name":"%s","session_id":"%s","transcript_path":"%s"%s}' "$1" "$2" "$3" "${4:-}"
}
bash_call() { event PostToolUse "$1" "$2" ',"tool_name":"Bash","tool_input":{"command":"ls"}'; } # $1 = session, $2 = transcript
prompted() { event UserPromptSubmit "$1" "$2" ',"prompt":"go"'; }
compacting() { event PreCompact "$1" "$WORK/wl-86.jsonl" ",\"trigger\":\"$2\""; } # $1 = session, $2 = manual or auto
compacted() { event SessionStart "$1" "${2:-$WORK/wl-86.jsonl}" ',"source":"compact"'; } # $1 = session, $2 = transcript
seen() { printf '%s' "$1" | "$PY" -c 'import json,sys; print(json.load(sys.stdin).get("systemMessage", ""))' 2>/dev/null; }
relayed_from() { context_of "$1" | sed -n '$p'; } # $1 = the hook's output; the last paragraph it hands the session
relay_of() { printf '%s' "If a person reads this chat, begin your reply with one plain sentence in their language saying this: \"$1\".$unread"; } # $1 = the person's line
unasked() { lacks "$1" "$2" "If a person reads this chat"; } # $1 = description, $2 = the hook's output
delivered() { # $1 = transcript, $2 = the hook's output; its records as the harness keeps them once the prompt or call went through
  printf '%s' "$2" | "$PY" -c 'import json, sys
out = json.load(sys.stdin)
text = out.get("hookSpecificOutput", {}).get("additionalContext")
records = [("hook_system_message", out.get("systemMessage")), ("hook_additional_context", [text] if text else None)]
with open(sys.argv[1], "a") as fh:
    for kind, content in records:
        if content:
            fh.write(json.dumps({"type": "attachment", "attachment": {"type": kind, "content": content}}) + "\n")' "$1"
}
same() { # $1 = description, $2 = expected text, $3 = actual text
  if [ "$2" = "$3" ]; then echo "PASS: $1"; else echo "FAIL: $1"; read_out "$3"; fails=$((fails+1)); fi
}

filling75=$(printf '%s' "$filling" | sed 's/72%/75%/')
t="$WORK/wl1.jsonl"
usage_line 2000 142000 > "$t"
out=$(bash_call wl1 "$t" | meter 2>/dev/null)
same "window line tells the person after a Bash call past 70%, with the measured figure" "$filling" "$(seen "$out")"
contains "window line answers a Bash call as its own event" "$out" '"hookEventName": "PostToolUse"'
unasked "window line asks the session for nothing in the middle of a turn" "$out"
line=$(context_of "$out")
delivered "$t" "$out"
usage_line 2000 148000 >> "$t"
out=$(prompted wl1 "$t" | meter 2>/dev/null)
same "window line said after a Bash call is asked for at the next prompt, with the figure measured there" "$(relay_of "$filling75")" "$(relayed_from "$out")"
lacks "window line said after a Bash call is not said to the person again at a prompt" "$out" "systemMessage"
out=$(prompted wl1 "$t" | meter 2>/dev/null)
same "window line is asked for again where another hook stopped the prompt that asked" "$(relay_of "$filling75")" "$(relayed_from "$out")"
delivered "$t" "$out"
usage_line 2000 142000 >> "$t"
out=$(prompted wl1 "$t" | meter 2>/dev/null)
same "window line hands the session after a Bash call the line a prompt does, unchanged" "$line" "$(context_of "$out")"
contains "window line leaves the session's line at every prompt" "$out" "72% of its context window"
unasked "window line is asked for once in the 70% band" "$out"
out=$(bash_call wl1 "$t" | meter 2>/dev/null)
empty "window line speaks once in the 70% band" "$out"
usage_line 2000 170000 >> "$t"
out=$(bash_call wl1 "$t" | meter 2>/dev/null)
same "window line speaks again past 85%" "$almost" "$(seen "$out")"
unasked "window line asks the session for nothing in the middle of a turn past 85%" "$out"
contains "window line hands the session its line again past 85%" "$(context_of "$out")" "86% of its context window"
delivered "$t" "$out"
out=$(bash_call wl1 "$t" | meter 2>/dev/null)
empty "window line speaks once in the 85% band" "$out"
usage_line 2000 174000 >> "$t"
out=$(prompted wl1 "$t" | meter 2>/dev/null)
same "window line is asked for again at the first prompt past 85%, with the figure measured there" "$(relay_of "$(printf '%s' "$almost" | sed 's/86%/88%/')")" "$(relayed_from "$out")"
lacks "window line said after a Bash call past 85% is not said to the person again at a prompt" "$out" "systemMessage"
delivered "$t" "$out"
out=$(prompted wl1 "$t" | meter 2>/dev/null)
unasked "window line is asked for once in the 85% band" "$out"

t="$WORK/wl2.jsonl"
usage_line 2000 142000 > "$t"
out=$(prompted wl2 "$t" | meter 2>/dev/null)
same "window line tells the person at a prompt past 70%" "$filling" "$(seen "$out")"
same "window line asks the session at a prompt to open its reply with the person's line" "$(relay_of "$filling")" "$(relayed_from "$out")"
out=$(prompted wl2 "$t" | meter 2>/dev/null)
same "window line tells the person again where another hook stopped the prompt that told them" "$filling" "$(seen "$out")"
delivered "$t" "$out"
out=$(prompted wl2 "$t" | meter 2>/dev/null)
lacks "window line said at a prompt that went through is not said again at the next" "$out" "systemMessage"
unasked "window line asked for at a prompt that went through is not asked for at the next" "$out"
out=$(bash_call wl2 "$t" | meter 2>/dev/null)
empty "window line said at a prompt is not said again after a Bash call" "$out"
out=$(compacted wl2 "$t" | meter 2>/dev/null)
summary_line >> "$t"
delivered "$t" "$out"
usage_line 2000 148000 >> "$t"
out=$(prompted wl2 "$t" | meter 2>/dev/null)
same "window line tells the person at a prompt in the phase after a compaction" "$filling75" "$(seen "$out")"
same "window line is asked for at a prompt in the phase after a compaction" "$(relay_of "$filling75")" "$(relayed_from "$out")"

t="$WORK/wl3.jsonl"
usage_line 2000 170000 > "$t"
out=$(prompted wl3 "$t" | meter 2>/dev/null)
same "window line tells the person at a prompt past 85%" "$almost" "$(seen "$out")"
same "window line asks the session at a prompt to say the 85% line" "$(relay_of "$almost")" "$(relayed_from "$out")"
delivered "$t" "$out"
usage_line 2000 142000 >> "$t"
out=$(bash_call wl3 "$t" | meter 2>/dev/null)
empty "window line never follows the 85% line with the 70% one" "$out"
out=$(prompted wl3 "$t" | meter 2>/dev/null)
unasked "window line never follows the request for the 85% line with one for the 70% line" "$out"
lacks "window line never follows the 85% line at a prompt with the 70% one" "$out" "systemMessage"
usage_line 2000 168000 > "$WORK/wl-85.jsonl"
usage_line 2000 138000 > "$WORK/wl-70.jsonl"
out=$(bash_call wl15 "$WORK/wl-70.jsonl" | meter 2>/dev/null)
contains "window line's first band starts at 70% itself" "$(seen "$out")" "This chat is about 70% full. When it fills"
out=$(bash_call wl15 "$WORK/wl-85.jsonl" | meter 2>/dev/null)
contains "window line's second band starts at 85% itself" "$(seen "$out")" "This chat is about 85% full and will soon"
out=$(bash_call wl4 "$WORK/wl-69.jsonl" | meter 2>/dev/null)
empty "window line is silent after a Bash call under 70%" "$out"

mkdir -p "$WORK/wl-many"
for n in 1 2 3 4 5 6 7 8 9 10; do
  { bash_call wl5 "$WORK/wl-72.jsonl" | meter > "$WORK/wl-many/$n" 2>/dev/null; } &
done
wait
same "window line speaks once under ten parallel Bash calls" 1 "$(cat "$WORK/wl-many"/* | grep -o systemMessage | wc -l | tr -d ' ')"

out=$(event PostToolUse wl6 "$WORK/wl-72.jsonl" ',"tool_name":"Bash","agent_id":"a1"' | meter 2>/dev/null)
empty "window line is silent for a subagent's Bash call" "$out"
out=$(bash_call wl6 "$WORK/wl-72.jsonl" | meter 0 2>/dev/null)
empty "window line is silent after a Bash call with the window off" "$out"
out=$(bash_call wl6 "$WORK/wl-72.jsonl" | meter_bare 2>/dev/null)
empty "window line is silent after a Bash call with the window unknown" "$out"
out=$(bash_call wl6 "$WORK/wl-72.jsonl" | meter 100000 2>/dev/null)
empty "window line is silent after a Bash call with the window passed" "$out"
out=$(prompted wl6 "$WORK/wl-72.jsonl" | meter 100000 2>/dev/null)
lacks "window line gives the person no figure at a prompt with the window passed" "$out" "systemMessage"
out=$(bash_call wl6 "$WORK/wl-72.jsonl" | meter 2>/dev/null)
same "window line's silent calls leave the phase's line unspent" "$filling" "$(seen "$out")"
out=$(event PostToolUse "" "$WORK/wl-72.jsonl" ',"tool_name":"Bash"' | meter 2>/dev/null)
empty "window line is silent for a payload that names no session" "$out"

"$PY" -c 'import sys
with open(sys.argv[1], "w") as fh:
    fh.write("{\"type\":\"assistant\",\"message\":{\"usage\":{\"input_tokens\":2000,\"cache_read_input_tokens\":142000}}}\n")
    fh.write("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}\n")' "$WORK/wl-far.jsonl"
out=$(bash_call wl7 "$WORK/wl-far.jsonl" | meter 2>/dev/null)
empty "window line reads no further than the transcript's tail after a Bash call" "$out"
out=$(prompted wl7 "$WORK/wl-far.jsonl" | meter 2>/dev/null)
same "window line reads past the tail at a prompt" "$filling" "$(seen "$out")"

mkdir -p "$WORK/wl-shut"
: > "$WORK/wl-shut/$marks_name"
out=$(bash_call wl8 "$WORK/wl-72.jsonl" | TMPDIR="$WORK/wl-shut" meter 2>/dev/null)
empty "window line is silent after a Bash call where its marker cannot be kept" "$out"
out=$(prompted wl8 "$WORK/wl-72.jsonl" | TMPDIR="$WORK/wl-shut" meter 2>/dev/null)
lacks "window line is not said to the person at a prompt where its marker cannot be kept" "$out" "systemMessage"
unasked "window line is not asked for where its marker cannot be kept" "$out"
contains "window line's missing marker leaves the session's line at a prompt" "$out" "72% of its context window"
out=$(bash_call "$(printf '%0300d' 8)" "$WORK/wl-72.jsonl" | meter 2>/dev/null)
empty "window line is silent after a Bash call where the system refuses the marker's name" "$out"
compacting wl8 manual | TMPDIR="$WORK/wl-shut" meter >/dev/null 2>&1
check "window line lets a compaction start where its marker cannot be kept" 0 $?
out=$(compacted wl8 | TMPDIR="$WORK/wl-shut" meter 2>/dev/null)
empty "window line is silent after a compaction where the trigger could not be kept" "$out"

bash_call wl9 "$WORK/wl-72.jsonl" | meter >/dev/null 2>&1
bash_call wl9 "$WORK/wl-86.jsonl" | meter >/dev/null 2>&1
out=$(compacting wl9 manual | meter 2>/dev/null)
empty "window line prints nothing before a compaction the person asked for" "$out"
out=$(compacting wl9 auto | meter 2>/dev/null)
empty "window line prints nothing before an automatic compaction" "$out"
out=$(compacted wl9 | meter 2>/dev/null)
same "window line tells the person of an automatic compaction" "$replaced" "$(seen "$out")"
contains "window line answers a compaction as a session start" "$out" '"hookEventName": "SessionStart"'
same "window line asks the session after an automatic compaction to say so and continue" "If a person reads this chat, begin your reply with one plain sentence in their language saying this: \"$replaced\", then continue.$unread" "$(context_of "$out")"
out=$(bash_call wl9 "$WORK/wl-86.jsonl" | meter 2>/dev/null)
empty "window line does not report the size from before the compaction after a Bash call" "$out"
out=$(prompted wl9 "$WORK/wl-86.jsonl" | meter 2>/dev/null)
empty "context meter does not report the size from before the compaction at a prompt" "$out"
out=$(prompted wl9 "$WORK/wl-86.jsonl" | meter 100000 2>/dev/null)
empty "context meter calls no window passed on the size from before the compaction" "$out"
out=$(bash_call wl9 "$WORK/wl-72.jsonl" | meter 2>/dev/null)
same "window line speaks again past 70% in a new phase" "$filling" "$(seen "$out")"
usage_line 2000 171000 > "$WORK/wl-86b.jsonl"
out=$(bash_call wl9 "$WORK/wl-86b.jsonl" | meter 2>/dev/null)
same "window line speaks again past 85% in a new phase" "$almost" "$(seen "$out")"

compacting wl10 manual | meter >/dev/null 2>&1
bash_call wl10 "$WORK/wl-72.jsonl" | meter >/dev/null 2>&1
out=$(compacted wl10 | meter 2>/dev/null)
empty "window line is silent after the person's own compaction" "$out"
out=$(prompted wl10 "$WORK/wl-86.jsonl" | meter 2>/dev/null)
empty "context meter does not report the size from before the person's own compaction" "$out"
out=$(bash_call wl10 "$WORK/wl-72.jsonl" | meter 2>/dev/null)
same "window line speaks again in the phase after the person's own compaction" "$filling" "$(seen "$out")"
out=$(compacted wl10 | meter 2>/dev/null)
same "window line reads a manual trigger once, not for the compaction after it" "$replaced" "$(seen "$out")"
compacting wl10 manual | meter >/dev/null 2>&1
compacting wl10 auto | meter >/dev/null 2>&1
out=$(compacted wl10 | meter 2>/dev/null)
same "window line takes the latest trigger over a cancelled compaction's" "$replaced" "$(seen "$out")"
compacting wl10 manual | meter >/dev/null 2>&1
"$PY" -c 'import json,sys
record = json.load(open(sys.argv[1]))
record["at"] -= 700
json.dump(record, open(sys.argv[1], "w"))' "$marks/wl10.compact"
out=$(compacted wl10 | meter 2>/dev/null)
same "window line does not take a cancelled compaction's old marker for this one's" "$replaced" "$(seen "$out")"
printf 'torn' > "$marks/wl10.compact"
out=$(compacted wl10 | meter 2>/dev/null)
same "window line reads a torn marker as no trigger" "$replaced" "$(seen "$out")"
for at in '' ',"at":null' ',"at":"soon"'; do
  printf '{"trigger":"manual"%s}' "$at" > "$marks/wl10.compact"
  out=$(compacted wl10 | meter 2>/dev/null)
  same "window line reads a manual marker with no usable time as no trigger ($at)" "$replaced" "$(seen "$out")"
done

out=$(compacted wl11 "$WORK/wl-69.jsonl" | meter 2>/dev/null)
same "window line tells the person of an automatic compaction that came under 70%" "$replaced" "$(seen "$out")"
out=$(event SessionStart wl11 "$WORK/wl-86.jsonl" ',"source":"startup"' | meter 2>/dev/null)
empty "window line is silent at a session's start" "$out"
out=$(event SessionStart wl11 "$WORK/wl-86.jsonl" ',"source":"compact","agent_id":"a1"' | meter 2>/dev/null)
empty "window line is silent after a subagent's compaction" "$out"
out=$(compacted wl11 | meter 0 2>/dev/null)
empty "window line is silent after a compaction with the window off" "$out"
out=$(compacted wl11 | meter_bare 2>/dev/null)
same "window line tells the person of a compaction with the window unknown" "$replaced" "$(seen "$out")"
out=$(compacted wl12 | meter 100000 2>/dev/null)
same "window line tells the person of a compaction that came past the window" "$replaced" "$(seen "$out")"
event PreCompact wl13 "$WORK/wl-86.jsonl" ',"trigger":"manual","agent_id":"a1"' | meter >/dev/null 2>&1
compacting wl13 manual | meter 0 >/dev/null 2>&1
out=$(compacted wl13 | meter 2>/dev/null)
same "window line keeps no trigger from a subagent's compaction, nor with the window off" "$replaced" "$(seen "$out")"
out=$(bash_call '../../wl14' "$WORK/wl-72.jsonl" | meter 2>/dev/null)
same "window line speaks for a session id that holds a path" "$filling" "$(seen "$out")"
kept=0; [ -e "$marks/wl14.70" ] || kept=1
check "window line keeps its marker in its own folder whatever the session id holds" 0 $kept

mkdir -p "$WORK/wl-proj/.claude" "$WORK/wl-local/.claude" "$WORK/wl-plain/.claude"
printf '{"autoCompactWindow": 300000}' > "$WORK/wl-proj/.claude/settings.json"
printf '{"modelSettings": {"claude-fable-5-2": {"autoCompactWindow": 300000}}}' > "$WORK/wl-local/.claude/settings.local.json"
printf '{"model": "opus"}' > "$WORK/wl-plain/.claude/settings.json"
for project in proj local; do
  out=$(bash_call wl16 "$WORK/fable-300.jsonl" | meter_bare CLAUDE_PROJECT_DIR="$WORK/wl-$project" 2>/dev/null)
  empty "window line is silent after a Bash call where the project's settings give a window ($project)" "$out"
  out=$(prompted wl16 "$WORK/fable-300.jsonl" | meter_bare CLAUDE_PROJECT_DIR="$WORK/wl-$project" 2>/dev/null)
  lacks "window line gives the person no figure at a prompt where the project's settings give a window ($project)" "$out" "systemMessage"
  unasked "window line is not asked for where the project's settings give a window ($project)" "$out"
done
out=$(bash_call wl16 "$WORK/fable-300.jsonl" | meter_bare CLAUDE_PROJECT_DIR="$WORK/wl-plain" 2>/dev/null)
contains "window line speaks where the project's settings give no window" "$(seen "$out")" "This chat is about 75% full"
out=$(bash_call wl17 "$WORK/fable-300.jsonl" | meter_bare CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000 CLAUDE_PROJECT_DIR="$WORK/wl-proj" 2>/dev/null)
contains "window line speaks where a variable sets the window over the project's" "$(seen "$out")" "This chat is about 75% full"
out=$(bash_call wl18 "$WORK/fable-300.jsonl" | meter_bare CLAUDE_CONFIG_DIR="$WORK/wl-proj/.claude" CLAUDE_PROJECT_DIR="$WORK/wl-proj" 2>/dev/null)
contains "window line speaks where the project's settings are the user's own" "$(seen "$out")" "This chat is about 100% full"
printf 'untouched' > "$WORK/wl-target"
if ln -s "$WORK/wl-target" "$marks/wl19.compact" 2>/dev/null && [ -L "$marks/wl19.compact" ]; then
  compacting wl19 auto | meter >/dev/null 2>&1
  same "window line writes nothing through a marker that is a link" "untouched" "$(cat "$WORK/wl-target")"
else
  echo "SKIP: window line writes nothing through a marker that is a link (no links here)"
fi
if ln -s "$WORK/wl-nowhere" "$marks/wl20.70" 2>/dev/null && [ -L "$marks/wl20.70" ]; then
  out=$(bash_call wl20 "$WORK/wl-72.jsonl" | meter 2>/dev/null)
  empty "window line is silent where its marker's name is a link to nothing" "$out"
  made=0; [ ! -e "$WORK/wl-nowhere" ] || made=1
  check "window line makes no file at the end of a link to nothing" 0 $made
else
  echo "SKIP: window line is silent where its marker's name is a link to nothing (no links here)"
fi
printf '{"size": 144000}' > "$WORK/wl-second"
ln "$WORK/wl-second" "$marks/wl21.compact"
out=$(prompted wl21 "$WORK/wl-72.jsonl" | meter 2>/dev/null)
contains "context meter takes no size from a marker with a second name" "$out" "72% of its context window"
compacting wl21 auto | meter >/dev/null 2>&1
same "window line writes nothing through a marker with a second name" '{"size": 144000}' "$(cat "$WORK/wl-second")"
ln "$WORK/wl-second" "$marks/wl25.compact"
bash_call wl25 "$WORK/wl-86.jsonl" | meter >/dev/null 2>&1
compacted wl25 | meter >/dev/null 2>&1
out=$(bash_call wl25 "$WORK/wl-86.jsonl" | meter 2>/dev/null)
empty "window line stays silent after a Bash call where a compaction's size could not be kept" "$out"
out=$(prompted wl25 "$WORK/wl-86.jsonl" | meter 2>/dev/null)
lacks "window line gives the person no figure at a prompt where a compaction's size could not be kept" "$out" "systemMessage"
unasked "window line is not asked for where a compaction's size could not be kept" "$out"
within() { # $1 = seconds; the meter on standard input, ended at that time
  "$PY" -c 'import os, subprocess, sys
env = dict(os.environ, DELIVERY_SKILLS_CONTEXT_WINDOW="200000")
try:
    done = subprocess.run([sys.executable, sys.argv[2]], stdin=sys.stdin, capture_output=True, text=True, timeout=int(sys.argv[1]), env=env)
    print(done.stdout or "silent")
except subprocess.TimeoutExpired:
    print("hung")' "$1" "$METER_HOOK"
}
if [ "$HAS_UID" = 1 ]; then
  mkfifo "$marks/wl22.compact"
  contains "context meter does not wait on a marker that is a pipe" "$(prompted wl22 "$WORK/wl-72.jsonl" | within 20)" "72% of its context window"
  exec 9<>"$marks/wl22.compact"
  printf '{"size": 144000}' >&9
  contains "context meter takes no size from a pipe that holds one" "$(prompted wl22 "$WORK/wl-72.jsonl" | within 20)" "72% of its context window"
  exec 9>&-
  same "window line does not wait on a pipe as a compaction starts" silent "$(compacting wl22 auto | within 20)"
  same "window line does not wait on a pipe as a compaction ends" silent "$(compacted wl22 | within 20)"
else
  echo "SKIP: window line does not wait on a marker that is a pipe (no pipes here)"
fi

mkdir -p "$WORK/wl-linked" "$WORK/wl-elsewhere" "$WORK/wl-other" "$WORK/wl-nouid"
if ln -s "$WORK/wl-elsewhere" "$WORK/wl-linked/$marks_name" 2>/dev/null && [ -L "$WORK/wl-linked/$marks_name" ]; then
  out=$(bash_call wl23 "$WORK/wl-72.jsonl" | TMPDIR="$WORK/wl-linked" meter 2>/dev/null)
  empty "window line is silent where its folder is a link" "$out"
  empty "window line keeps nothing in the folder a link leads to" "$(ls -A "$WORK/wl-elsewhere")"
else
  echo "SKIP: window line is silent where its folder is a link (no links here)"
fi
as_user() { # $1 = a Python statement on os before the hook runs, $2 = its temp folder
  env -u DELIVERY_SKILLS_STARTUP_BUDGET DELIVERY_SKILLS_CONTEXT_WINDOW=200000 TMPDIR="$2" "$PY" -c 'import os, runpy, sys
exec(sys.argv[1])
runpy.run_path(sys.argv[2], run_name="__main__")' "$1" "$METER_HOOK"
}
if [ "$HAS_UID" = 1 ]; then
  out=$(bash_call wl24 "$WORK/wl-72.jsonl" | as_user 'mine = os.getuid(); os.getuid = lambda: mine + 1' "$WORK/wl-other" 2>/dev/null)
  empty "window line is silent where its folder is another user's" "$out"
  lacks "window line names its folder for its user" " $(ls -A "$WORK/wl-other") " " $marks_name "
  out=$(bash_call wl24 "$WORK/wl-72.jsonl" | as_user 'del os.getuid' "$WORK/wl-nouid" 2>/dev/null)
  same "window line speaks where the platform has no user id" "$filling" "$(seen "$out")"
else
  echo "SKIP: window line is silent where its folder is another user's (no user ids here)"
fi

"$PY" -c 'import json, re, sys
hooks = json.load(open(sys.argv[1]))["hooks"]
def runs(event, value):
    return sum(any("context-meter.py" in h["command"] for h in g["hooks"])
               for g in hooks.get(event, []) if re.fullmatch(g.get("matcher", ".*"), value))
seen = [runs("PostToolUse", "Bash"), runs("PostToolUse", "Edit"), runs("PreCompact", "auto"), runs("PreCompact", "manual"),
        runs("SessionStart", "compact"), runs("SessionStart", "startup"), runs("UserPromptSubmit", "")]
sys.exit(0 if seen == [1, 0, 1, 1, 1, 0, 1] else 1)' "$ROOT/hooks/hooks.json"
check "registration runs the meter once at a prompt, a Bash call and both ends of a compaction" 0 $?
}
window_line_rows

echo
COLD_HOOK="$ROOT/hooks/cold-return.py"
CSTATE="$WORK/cold-state"
mkdir -p "$CSTATE"

# Records stamped relative to now, last line newest: req:AGO[:1h] a request,
# ans:AGO:TOKENS[:5m] a main-thread answer, side:AGO:TOKENS a subagent's,
# user:AGO a typed prompt, err:AGO an API error, limit:AGO a usage-limit
# notice, bare:AGO:TOKENS an answer that wrote nothing, summary a compaction,
# entry:NAME the entrypoint every later record carries.
cold_transcript() { # $1 = file, then records oldest first
  "$PY" -c 'import datetime, json, sys
now = datetime.datetime.now(datetime.timezone.utc)
entry = "cli"
with open(sys.argv[1], "w") as fh:
    for spec in sys.argv[2:]:
        kind, *rest = spec.split(":")
        if kind == "entry":
            entry = rest[0]
            continue
        if kind == "summary":
            fh.write(json.dumps({"type": "user", "isCompactSummary": True, "entrypoint": entry,
                                 "message": {"role": "user", "content": "This session is being continued."}}) + "\n")
            continue
        stamp = (now - datetime.timedelta(seconds=int(rest[0]))).isoformat().replace("+00:00", "Z")
        if kind == "err":
            fh.write(json.dumps({"type": "system", "subtype": "api_error", "timestamp": stamp}) + "\n")
        elif kind == "limit":
            fh.write(json.dumps({"type": "assistant", "timestamp": stamp, "isApiErrorMessage": True,
                                 "error": "rate_limit", "message": {"usage": {"input_tokens": 0}}}) + "\n")
        elif kind == "bare":
            fh.write(json.dumps({"type": "assistant", "timestamp": stamp, "entrypoint": entry,
                                 "message": {"usage": {"input_tokens": int(rest[1])}}}) + "\n")
        elif kind == "user":
            fh.write(json.dumps({"type": "user", "timestamp": stamp, "entrypoint": entry,
                                 "message": {"role": "user", "content": "go on"}}) + "\n")
        elif kind == "req":
            ttl = {"ttl": "1h"} if rest[1:] == ["1h"] else {}
            fh.write(json.dumps({"type": "api-request", "timestamp": stamp, "cacheControl": [
                {"path": ["system", 1], "value": dict(type="ephemeral", **ttl)},
                {"path": ["messages", 3], "value": dict(type="ephemeral", **ttl)}]}) + "\n")
        else:
            part = "ephemeral_5m_input_tokens" if rest[2:] == ["5m"] else "ephemeral_1h_input_tokens"
            fh.write(json.dumps({"type": "assistant", "timestamp": stamp, "entrypoint": entry,
                                 "isSidechain": kind == "side", "message": {"usage": {
                "input_tokens": 2, "cache_read_input_tokens": int(rest[1]) - 1002,
                "cache_creation_input_tokens": 1000, "cache_creation": {part: 1000}}}}) + "\n")' "$@"
}

cold() { # $1 = session, $2 = transcript, $3 = prompt; extra environment through the caller; a prompt such as /clear is kept as typed
  MSYS_NO_PATHCONV=1 "$PY" -c 'import json, sys
print(json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": sys.argv[1],
                  "transcript_path": sys.argv[2], "prompt": sys.argv[3]}))' "$1" "$2" "$3" \
    | env -u DELIVERY_SKILLS_COLD_RETURN_TOKENS -u CLAUDE_CODE_ENTRYPOINT TMPDIR="$CSTATE" "$PY" "$COLD_HOOK" 2>/dev/null
}

reason_of() { printf '%s' "$1" | "$PY" -c 'import json, sys; d = json.load(sys.stdin); assert d["decision"] == "block"; print(d["reason"])' 2>/dev/null; }

# 21g. Cold-return hook: the person's prompt to a session of 150k tokens or
#      more whose prompt cache has expired is stopped once with the price;
#      anything sent after the stop passes, so going on costs one more send.
#      Every silent path is a prompt the person sent at full price unwarned,
#      or one nobody can send again, so each is asserted as tightly as the stop.
printf '' | "$PY" "$COLD_HOOK" >/dev/null 2>&1
check "cold-return hook fails open on empty stdin" 0 $?

cold_transcript "$WORK/cold-hour.jsonl" req:10230:1h ans:10220:200000
out=$(cold c1 "$WORK/cold-hour.jsonl" "Proceed")
why=$(reason_of "$out")
check "cold-return hook stops a typed prompt to a large session past its cache" 0 $?
contains "cold-return hook names the context it would write back" "$why" "200k tokens"
contains "cold-return hook names how long the session has been idle" "$why" "idle for 2h 50m"
contains "cold-return hook names the cache's lifetime" "$why" "past the hour its prompt cache lasts"
contains "cold-return hook prices the write against a warm turn" "$why" "about 20 times"
contains "cold-return hook offers the fresh session from the hand-over" "$why" "hand-over on disk"
contains "cold-return hook says the prompt sent again goes through" "$why" "send the prompt again"
contains "cold-return hook names its off switch" "$why" "DELIVERY_SKILLS_COLD_RETURN_TOKENS"
out=$(cold c1 "$WORK/cold-hour.jsonl" "Proceed")
empty "cold-return hook lets the same prompt through when sent again" "$out"
out=$(cold c1 "$WORK/cold-hour.jsonl" "Something else")
empty "cold-return hook stops a pause once, whatever is sent after" "$out"
out=$(cold c2 "$WORK/cold-hour.jsonl" "Proceed")
contains "cold-return hook keeps each session's pause apart" "$out" '"block"'

cold_transcript "$WORK/cold-warm.jsonl" req:1800:1h ans:1790:200000
out=$(cold c3 "$WORK/cold-warm.jsonl" "Proceed")
empty "cold-return hook is silent while the hour-long cache is warm" "$out"

cold_transcript "$WORK/cold-five.jsonl" req:610 ans:600:200000:5m
why=$(reason_of "$(cold c4 "$WORK/cold-five.jsonl" "Proceed")")
contains "cold-return hook reads a request with no lifetime as five minutes" "$why" "past the five minutes"
contains "cold-return hook prices the five-minute write" "$why" "about 12 times"
contains "cold-return hook names an idle span under the hour in minutes" "$why" "idle for 10m"
cold_transcript "$WORK/cold-days.jsonl" req:180010:1h ans:180000:200000
why=$(reason_of "$(cold c22 "$WORK/cold-days.jsonl" "Proceed")")
contains "cold-return hook names an idle span past a day in days" "$why" "idle for 2d 2h"

# A request that left no answer still read the cache, and an answer read on
# its own carries the lifetime it was written with.
cold_transcript "$WORK/cold-refreshed.jsonl" ans:7300:200000 req:900:1h
out=$(cold c5 "$WORK/cold-refreshed.jsonl" "Proceed")
empty "cold-return hook counts a request with no answer as a touch of the cache" "$out"
cold_transcript "$WORK/cold-answers.jsonl" ans:7300:200000
why=$(reason_of "$(cold c6 "$WORK/cold-answers.jsonl" "Proceed")")
contains "cold-return hook reads the lifetime off the answer where no request was kept" "$why" "past the hour"

cold_transcript "$WORK/cold-five-answers.jsonl" ans:600:200000:5m
why=$(reason_of "$(cold c18 "$WORK/cold-five-answers.jsonl" "Proceed")")
contains "cold-return hook reads a five-minute write off the answer" "$why" "past the five minutes"
# Overage drops a session to the five-minute cache mid-way: the newest
# request's lifetime holds, not the one an older answer was written with.
cold_transcript "$WORK/cold-dropped.jsonl" req:7300:1h ans:7290:200000 req:600
why=$(reason_of "$(cold c19 "$WORK/cold-dropped.jsonl" "Proceed")")
contains "cold-return hook reads the newest request's lifetime over an older answer's" "$why" "past the five minutes"

# A prompt whose request left no answer sits between the last answer and the
# newest touch, and its record names the entrypoint before any usage is read.
cold_transcript "$WORK/cold-unanswered.jsonl" ans:7300:200000 user:7295 req:7290:1h
out=$(cold c21 "$WORK/cold-unanswered.jsonl" "Proceed")
contains "cold-return hook reads the context past a prompt whose request left no answer" "$out" "200k tokens"

# A request the API refused, with an error or a usage-limit notice, read nothing.
cold_transcript "$WORK/cold-refused.jsonl" req:7300:1h ans:7290:200000 req:600:1h err:590
out=$(cold c27 "$WORK/cold-refused.jsonl" "Proceed")
contains "cold-return hook does not count a request refused with an error" "$out" '"block"'
cold_transcript "$WORK/cold-limited.jsonl" req:7300:1h ans:7290:200000 req:600:1h limit:590
out=$(cold c28 "$WORK/cold-limited.jsonl" "Proceed")
contains "cold-return hook does not count a request refused at the usage limit" "$out" '"block"'
cold_transcript "$WORK/cold-retried.jsonl" req:7300:1h ans:7290:200000 req:1000:1h req:600:1h err:590
out=$(cold c30 "$WORK/cold-retried.jsonl" "Proceed")
empty "cold-return hook still counts the request before a refused one" "$out"
cold_transcript "$WORK/cold-bare.jsonl" bare:600:200000
why=$(reason_of "$(cold c29 "$WORK/cold-bare.jsonl" "Proceed")")
contains "cold-return hook takes five minutes where no record names a lifetime" "$why" "past the five minutes"

cold_transcript "$WORK/cold-edge.jsonl" req:7300:1h ans:7290:150000
out=$(cold c20 "$WORK/cold-edge.jsonl" "Proceed")
contains "cold-return hook stops at exactly its size" "$out" '"block"'
cold_transcript "$WORK/cold-small.jsonl" req:7300:1h ans:7290:100000
out=$(cold c7 "$WORK/cold-small.jsonl" "Proceed")
empty "cold-return hook is silent below its size" "$out"
out=$(printf '{"session_id":"c8","transcript_path":"%s","prompt":"Proceed"}' "$WORK/cold-small.jsonl" \
  | TMPDIR="$CSTATE" DELIVERY_SKILLS_COLD_RETURN_TOKENS=90000 "$PY" "$COLD_HOOK" 2>/dev/null)
contains "cold-return hook follows its size from the environment" "$out" '"block"'
out=$(printf '{"session_id":"c9","transcript_path":"%s","prompt":"Proceed"}' "$WORK/cold-hour.jsonl" \
  | TMPDIR="$CSTATE" DELIVERY_SKILLS_COLD_RETURN_TOKENS=0 "$PY" "$COLD_HOOK" 2>/dev/null)
empty "cold-return hook is off at size 0" "$out"

for notice in '<task-notification> <task-id>b1</task-id>' '[SYSTEM NOTIFICATION - NOT USER INPUT] done' \
    'Another Claude session sent a message: go' '<side-sessions-event>None of the sessions' \
    '<ci-monitor-event>checks failed' 'I hit my usage limit while you were working' '/clear' \
    '/model haiku' '[Cross-session delivery notice] delivered' '<run> task: x' '[tool] A pull request was created' \
    '' '<system-reminder> only a reminder </system-reminder>' \
    '<system-reminder> noted </system-reminder> <task-notification> done'; do
  out=$(cold c10 "$WORK/cold-hour.jsonl" "$notice")
  empty "cold-return hook lets through a prompt nobody typed: ${notice%% *}" "$out"
done
out=$(cold c23 "$WORK/cold-hour.jsonl" '/Users/me/notes.md what is in here?')
contains "cold-return hook stops a typed prompt that opens on a path" "$out" '"block"'
out=$(cold c11 "$WORK/cold-hour.jsonl" '<system-reminder> A session you started finished. </system-reminder> Yes, open both')
contains "cold-return hook reads past the reminders the app puts ahead of a typed prompt" "$out" '"block"'

cold_transcript "$WORK/cold-headless.jsonl" entry:sdk-cli req:7300:1h ans:7290:200000
out=$(cold c12 "$WORK/cold-headless.jsonl" "Proceed")
empty "cold-return hook lets a headless run through" "$out"
cold_transcript "$WORK/cold-sdk.jsonl" entry:sdk-ts req:7300:1h ans:7290:200000
out=$(cold c24 "$WORK/cold-sdk.jsonl" "Proceed")
empty "cold-return hook lets any SDK run through" "$out"
out=$(printf '{"session_id":"c25","transcript_path":"%s","prompt":"Proceed"}' "$WORK/cold-hour.jsonl" \
  | TMPDIR="$CSTATE" CLAUDE_CODE_ENTRYPOINT=sdk-cli "$PY" "$COLD_HOOK" 2>/dev/null)
empty "cold-return hook lets a headless resume of an interactive session through" "$out"
out=$(printf '{"session_id":"c13","agent_id":"a1","transcript_path":"%s","prompt":"Proceed"}' "$WORK/cold-hour.jsonl" \
  | TMPDIR="$CSTATE" "$PY" "$COLD_HOOK" 2>/dev/null)
empty "cold-return hook leaves a subagent's prompt alone" "$out"

# A compaction leaves the context its summary replaced above it, and a
# subagent's turns land in the same file without touching this session's cache.
cold_transcript "$WORK/cold-compacted.jsonl" req:7300:1h ans:7290:200000 summary
out=$(cold c14 "$WORK/cold-compacted.jsonl" "Proceed")
empty "cold-return hook reads no context from before a compaction" "$out"
cold_transcript "$WORK/cold-after.jsonl" req:7300:1h ans:7290:200000 summary ans:7000:160000
out=$(cold c26 "$WORK/cold-after.jsonl" "Proceed")
contains "cold-return hook reads the context written after a compaction" "$out" "160k tokens"
cold_transcript "$WORK/cold-side.jsonl" req:7300:1h ans:7290:200000 side:60:30000
out=$(cold c15 "$WORK/cold-side.jsonl" "Proceed")
contains "cold-return hook reads past a subagent's turns" "$out" "200k tokens"

out=$(cold c16 "$WORK/no-such.jsonl" "Proceed")
empty "cold-return hook is silent without a transcript" "$out"
mkdir -p "$WORK/cold-blocked"
printf 'x' > "$WORK/cold-blocked/delivery-skills-cold"
out=$(printf '{"session_id":"c17","transcript_path":"%s","prompt":"Proceed"}' "$WORK/cold-hour.jsonl" \
  | TMPDIR="$WORK/cold-blocked" "$PY" "$COLD_HOOK" 2>/dev/null)
check "cold-return hook exits 0 where its stop cannot be recorded" 0 $?
empty "cold-return hook does not stop a prompt whose stop it cannot record" "$out"

"$PY" -c 'import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]["UserPromptSubmit"][0]["hooks"]
sys.exit(0 if "cold-return.py" in hooks[0]["command"] else 1)' "$ROOT/hooks/hooks.json"
check "registration runs the cold-return hook first at each prompt" 0 $?

echo
POLL_HOOK="$ROOT/hooks/poll-watch.py"
poll_mark="each check costs a whole-context turn"

poll_call() { # $1 = call id, $2 = command, $3 = answer, $4 = 'error' for a failed call
  "$PY" -c 'import json, sys
uid, command, answer, failed = sys.argv[1:5]
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "id": uid, "name": "Bash", "input": {"command": command}}]}}))
print(json.dumps({"type": "user", "message": {"content": [
    {"type": "tool_result", "tool_use_id": uid, "content": answer, "is_error": failed == "error"}]}}))' \
    "$1" "$2" "$3" "${4:-}"
}

poll() { # $1 = transcript, $2 = command, $3 = answer; the hook on the call with id "now"
  "$PY" -c 'import json, sys
print(json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "now",
                  "transcript_path": sys.argv[1], "tool_input": {"command": sys.argv[2]},
                  "tool_response": {"stdout": sys.argv[3], "stderr": "", "interrupted": False}}))' \
    "$1" "$2" "$3" | "$PY" "$POLL_HOOK" 2>/dev/null
}

# 21a. Poll watch: the third answer in a row from one forge query that still
#      names a pending state draws one line per phase. A poll is re-typed
#      between checks, so the query is its leading words up to the first flag;
#      and only a forge CLI's answer is read, since other commands print code
#      and documents that say "pending" with nothing waiting. The call the hook
#      runs on is already in its transcript, and counting it twice fires early.
printf '' | "$PY" "$POLL_HOOK" >/dev/null 2>&1
check "poll watch fails open on empty stdin" 0 $?

checks='gh pr checks 42'
waiting=$(printf 'build\tpending\t0\thttps://ci.example/1')
passed=$(printf 'build\tpass\t3m')
{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; poll_call now "$checks" "$waiting"; } > "$WORK/poll3.jsonl"
ctx=$(context_of "$(poll "$WORK/poll3.jsonl" "$checks" "$waiting")")
contains "poll watch speaks at the third pending answer of one query" "$ctx" "$poll_mark"
contains "poll watch names the query it saw" "$ctx" "gh pr checks 42"
contains "poll watch names the pending state it saw" "$ctx" "answered pending"
contains "poll watch names the bundled watcher as the wait for a github.com request" "$ctx" "watch-pr.py"

{ poll_call a "$checks" "$waiting"; poll_call now "$checks" "$waiting"; } > "$WORK/poll2.jsonl"
out=$(poll "$WORK/poll2.jsonl" "$checks" "$waiting")
empty "poll watch stays silent at the second, its own call counted once" "$out"

running='{"status":"in_progress"}'
{ poll_call a 'sleep 30; gh run view 7001 --json status --jq .' "$running"
  poll_call b 'cd /repo && gh run view 7001 --json status,jobs 2>&1 | head -5' "$running"
  poll_call now 'gh run view 7001 --json status' "$running"; } > "$WORK/retyped.jsonl"
ctx=$(context_of "$(poll "$WORK/retyped.jsonl" 'gh run view 7001 --json status' "$running")")
contains "poll watch reads a re-typed poll as the same query" "$ctx" "gh run view 7001"

{ poll_call a "$checks 2>&1 | cut -f1,2" "$waiting"; poll_call b "$checks" "$waiting"; poll_call now "$checks 2>/dev/null" "$waiting"; } > "$WORK/redirected.jsonl"
ctx=$(context_of "$(poll "$WORK/redirected.jsonl" "$checks 2>/dev/null" "$waiting")")
contains "poll watch reads a redirection as no part of the query" "$ctx" "$poll_mark"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$passed"; poll_call c "$checks" "$waiting"; poll_call now "$checks" "$waiting"; } > "$WORK/moved.jsonl"
out=$(poll "$WORK/moved.jsonl" "$checks" "$waiting")
empty "poll watch starts over after an answer that is not pending" "$out"

{ poll_call a 'gh run view 7001' "$running"; poll_call b 'gh run view 7002' "$running"; poll_call now 'gh run view 7003' "$running"; } > "$WORK/runs.jsonl"
out=$(poll "$WORK/runs.jsonl" 'gh run view 7003' "$running")
empty "poll watch reads another run number as another query" "$out"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; poll_call now "$checks" "$passed"; } > "$WORK/done.jsonl"
out=$(poll "$WORK/done.jsonl" "$checks" "$passed")
empty "poll watch stays silent when the answer says finished" "$out"

found='src/queue.ts:3:  status: pending'
{ poll_call a 'grep -rn pending src' "$found"; poll_call b 'grep -rn pending src' "$found"; poll_call now 'grep -rn pending src' "$found"; } > "$WORK/grep.jsonl"
out=$(poll "$WORK/grep.jsonl" 'grep -rn pending src' "$found")
empty "poll watch reads only a forge CLI's answer" "$out"

wait_loop='until gh run view 7001 --json status | grep -q completed; do sleep 10; done'
{ poll_call a "$wait_loop" "$running"; poll_call b "$wait_loop" "$running"; poll_call now "$wait_loop" "$running"; } > "$WORK/loop.jsonl"
out=$(poll "$WORK/loop.jsonl" "$wait_loop" "$running")
empty "poll watch counts no loop, which is already the one blocking call" "$out"

# The tool's own wait is the call the line recommends. Run without a terminal it
# prints every refresh, so its answer still holds the pending rows it waited
# through; it is read from the command, and it ends a run of checks.
watched=$(printf 'build\tpending\t0\thttps://ci.example/1\nbuild\tpass\t3m\thttps://ci.example/1')
{ poll_call a "$checks --watch" "$watched"; poll_call b "$checks --watch" "$watched"; poll_call now "$checks --watch" "$watched"; } > "$WORK/watched.jsonl"
out=$(poll "$WORK/watched.jsonl" "$checks --watch" "$watched")
empty "poll watch never counts the tool's own wait as a check" "$out"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; poll_call now "$checks -w" "$watched"; } > "$WORK/then-watched.jsonl"
out=$(poll "$WORK/then-watched.jsonl" "$checks -w" "$watched")
empty "poll watch stays silent on the wait a session turns to after two checks" "$out"

{ poll_call a 'gh run watch 7001' "$running"; poll_call b 'gh run watch 7001' "$running"; poll_call now 'gh run watch 7001' "$running"; } > "$WORK/run-watch.jsonl"
out=$(poll "$WORK/run-watch.jsonl" 'gh run watch 7001' "$running")
empty "poll watch reads gh run watch as a wait" "$out"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; poll_call c "$checks --watch" "$watched"
  poll_call now "$checks" "$waiting"; } > "$WORK/after-wait.jsonl"
out=$(poll "$WORK/after-wait.jsonl" "$checks" "$waiting")
empty "poll watch starts over after the tool's own wait" "$out"

listed='7001  CI  in_progress'
{ poll_call a 'gh run list -w ci.yml' "$listed"; poll_call b 'gh run list -w ci.yml' "$listed"; poll_call now 'gh run list -w ci.yml' "$listed"; } > "$WORK/workflow.jsonl"
ctx=$(context_of "$(poll "$WORK/workflow.jsonl" 'gh run list -w ci.yml' "$listed")")
contains "poll watch reads -w as a wait on gh pr checks only, on gh run list a workflow" "$ctx" "$poll_mark"

prose='Keep the draft pending until the editor signs off.'
{ poll_call a 'gh pr view 9' "$prose"; poll_call b 'gh pr view 9' "$prose"; poll_call now 'gh pr view 9' "$prose"; } > "$WORK/prose.jsonl"
out=$(poll "$WORK/prose.jsonl" 'gh pr view 9' "$prose")
empty "poll watch reads a pending state, not the word heading a phrase" "$out"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; poll_call c "$checks" "$waiting"
  told_line "poll watch: $poll_mark"; poll_call d "$checks" "$waiting"; poll_call e "$checks" "$waiting"
  poll_call now "$checks" "$waiting"; } > "$WORK/poll-told.jsonl"
out=$(poll "$WORK/poll-told.jsonl" "$checks" "$waiting")
empty "poll watch speaks once per phase" "$out"

{ told_line "poll watch: $poll_mark"; summary_line; poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"
  poll_call now "$checks" "$waiting"; } > "$WORK/poll-again.jsonl"
ctx=$(context_of "$(poll "$WORK/poll-again.jsonl" "$checks" "$waiting")")
contains "poll watch speaks again after a compaction" "$ctx" "$poll_mark"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; summary_line; poll_call now "$checks" "$waiting"; } > "$WORK/poll-phase.jsonl"
out=$(poll "$WORK/poll-phase.jsonl" "$checks" "$waiting")
empty "poll watch counts the checks of one compaction phase only" "$out"

{ poll_call a "$checks" "$waiting"; poll_call x "$checks" 'HTTP 502: Bad Gateway' error; poll_call b "$checks" "$waiting"
  poll_call now "$checks" "$waiting"; } > "$WORK/poll-failed.jsonl"
ctx=$(context_of "$(poll "$WORK/poll-failed.jsonl" "$checks" "$waiting")")
contains "poll watch neither counts nor breaks a run on a failed call" "$ctx" "$poll_mark"

# The copy is written between the call and its result.
{ poll_call a "$checks" "$waiting" | head -n 1
  printf '{"type":"api-request-blob","message":{"role":"assistant","content":[{"type":"tool_use","id":"a","name":"Bash","input":{"command":"%s"}}]}}\n' "$checks"
  poll_call a "$checks" "$waiting" | tail -n 1
  poll_call now "$checks" "$waiting"; } > "$WORK/poll-copy.jsonl"
out=$(poll "$WORK/poll-copy.jsonl" "$checks" "$waiting")
empty "poll watch does not count a transcript's copy of an API request as a check" "$out"

{ poll_call a "$checks" "$waiting"; poll_call q 'cat hooks/poll-watch.py' "MARK = \"$poll_mark\""
  poll_call b "$checks" "$waiting"; poll_call now "$checks" "$waiting"; } > "$WORK/poll-quoted.jsonl"
ctx=$(context_of "$(poll "$WORK/poll-quoted.jsonl" "$checks" "$waiting")")
contains "poll watch counts only its own injected line as told" "$ctx" "$poll_mark"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"
  "$PY" -c 'print("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}")'
  poll_call now "$checks" "$waiting"; } > "$WORK/poll-big.jsonl"
ctx=$(context_of "$(poll "$WORK/poll-big.jsonl" "$checks" "$waiting")")
contains "poll watch counts checks above the tail it reads first" "$ctx" "$poll_mark"

# 21f. Poll watch reads its own line of the conversation: a transcript holds
#      every branch of its session - here two resumes of one seed - and the
#      other branch's checks and line are not this one's. The line is anchored
#      on the records under the payload's prompt id, and keeps the results a
#      batch of parallel calls leaves off it.
cat > "$WORK/branches.py" <<'EOF'
import json, sys
out, case, checks, waiting = sys.argv[1:5]
records = []
def rec(uuid, parent, **rest):
    records.append(dict(uuid=uuid, parentUuid=parent, isSidechain=False, **rest))
def call(uuid, parent, tool_id, command):
    rec(uuid, parent, type="assistant", message={"content": [
        {"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": command}}]})
def result(uuid, parent, tool_id, answer, prompt):
    rec(uuid, parent, type="user", promptId=prompt, message={"content": [
        {"type": "tool_result", "tool_use_id": tool_id, "content": answer}]})
def told(uuid, parent):
    rec(uuid, parent, type="attachment", attachment={"type": "hook_additional_context",
        "hookEvent": "PostToolUse", "content": ["poll watch: each check costs a whole-context turn"]})
def prompt(uuid, parent, prompt_id):
    rec(uuid, parent, type="user", promptId=prompt_id, message={"role": "user", "content": "watch it"})
prompt("s0", None, "seed")
if case in ("other-checks", "other-told"):
    prompt("b0", "s0", "mine")
    tail = "b0"
    if case == "other-told":
        call("b1", "b0", "tb1", checks); result("b2", "b1", "tb1", waiting, "mine")
        call("b3", "b2", "tb3", checks); result("b4", "b3", "tb3", waiting, "mine")
    prompt("a0", "s0", "theirs")
    call("a1", "a0", "ta1", checks); result("a2", "a1", "ta1", waiting, "theirs")
    call("a3", "a2", "ta3", checks); result("a4", "a3", "ta3", waiting, "theirs")
    if case == "other-told":
        call("a5", "a4", "ta5", checks); result("a6", "a5", "ta5", waiting, "theirs"); told("a7", "a6")
elif case in ("parallel", "parallel-told"):
    prompt("b0", "s0", "mine")
    call("x1", "b0", "tx1", checks); call("x2", "x1", "tx2", "ls")
    result("rx1", "x1", "tx1", waiting, "mine")
    if case == "parallel-told":
        told("tx", "rx1")
    result("rx2", "x2", "tx2", "README.md", "mine")
    call("y1", "rx2", "ty1", checks); result("ry1", "y1", "ty1", waiting, "mine")
elif case in ("fast", "fast-told"):
    prompt("b0", "s0", "mine")
    above = "b0"
    if case == "fast-told":
        call("z1", "b0", "tz1", checks); result("rz1", "z1", "tz1", waiting, "mine")
        above = "rz1"
    call("x1", above, "tx1", "sleep 6"); call("x2", "x1", "tx2", checks)
    result("rx2", "x2", "tx2", waiting, "mine")
    if case == "fast-told":
        told("tx", "rx2")
    result("rx1", "x1", "tx1", "", "mine")
    call("y1", "rx1", "ty1", checks); result("ry1", "y1", "ty1", waiting, "mine")
with open(out, "w") as fh:
    for r in records:
        fh.write(json.dumps(r) + "\n")
EOF
branches() { "$PY" "$WORK/branches.py" "$1" "$2" "$checks" "$waiting"; }
poll_in() { # $1 = transcript, $2 = the payload's prompt id ('' for none)
  "$PY" -c 'import json, sys
payload = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "now",
           "transcript_path": sys.argv[1], "tool_input": {"command": sys.argv[3]},
           "tool_response": {"stdout": sys.argv[4], "stderr": "", "interrupted": False}}
if sys.argv[2]:
    payload["prompt_id"] = sys.argv[2]
print(json.dumps(payload))' "$1" "$2" "$checks" "$waiting" | "$PY" "$POLL_HOOK" 2>/dev/null
}

branches "$WORK/poll-other.jsonl" other-checks
out=$(poll_in "$WORK/poll-other.jsonl" mine)
empty "poll watch does not count another branch's checks" "$out"
ctx=$(context_of "$(poll_in "$WORK/poll-other.jsonl" '')")
contains "poll watch reads in file order where the call names no prompt" "$ctx" "$poll_mark"
ctx=$(context_of "$(poll_in "$WORK/poll-other.jsonl" unknown)")
contains "poll watch reads in file order where no record carries the call's prompt id" "$ctx" "$poll_mark"

{ poll_call a "$checks" "$waiting"; poll_call b "$checks" "$waiting"; } > "$WORK/poll-plain.jsonl"
ctx=$(context_of "$(poll_in "$WORK/poll-plain.jsonl" unknown)")
contains "poll watch keeps records with no uuid where no record carries the call's prompt id" "$ctx" "$poll_mark"

branches "$WORK/poll-other-told.jsonl" other-told
ctx=$(context_of "$(poll_in "$WORK/poll-other-told.jsonl" mine)")
contains "poll watch is not silenced by its line on another branch" "$ctx" "$poll_mark"

branches "$WORK/poll-parallel.jsonl" parallel
ctx=$(context_of "$(poll_in "$WORK/poll-parallel.jsonl" mine)")
contains "poll watch counts a check whose result a parallel batch left off the line" "$ctx" "$poll_mark"

branches "$WORK/poll-parallel-told.jsonl" parallel-told
out=$(poll_in "$WORK/poll-parallel-told.jsonl" mine)
empty "poll watch counts its line written under a result off the line as told" "$out"

branches "$WORK/poll-fast.jsonl" fast
ctx=$(context_of "$(poll_in "$WORK/poll-fast.jsonl" mine)")
contains "poll watch counts a check whose parallel call finished first, off the line" "$ctx" "$poll_mark"

branches "$WORK/poll-fast-told.jsonl" fast-told
out=$(poll_in "$WORK/poll-fast-told.jsonl" mine)
empty "poll watch counts its line under a parallel call that finished first as told" "$out"

# 21g. Poll watch names the bundled watcher as the wait for a gh pr poll of a
#      github.com request, since gh pr checks --watch sleeps through a comment
#      that lands while checks run. The server is read where gh reads it - a
#      GH_HOST the command sets, else the hook's own, then a request URL and a
#      --repo naming a host - and a request elsewhere, like any other query,
#      keeps the tool's own wait, which the watcher refuses to replace.
poll_line() { # $1 = command; the line at its third pending answer, GH_HOST unset unless the caller exported one
  { poll_call a "$1" "$waiting"; poll_call b "$1" "$waiting"; poll_call now "$1" "$waiting"; } > "$WORK/poll-host.jsonl"
  context_of "$(poll "$WORK/poll-host.jsonl" "$1" "$waiting")"
}
tool_wait="\`gh pr checks <n> --watch\`"

ctx=$(unset GH_HOST; poll_line 'gh pr checks 42')
contains "poll watch hands the watcher the request number" "$ctx" " 42 --timeout 1800"
contains "poll watch says what the tool's own wait would miss" "$ctx" "gh pr checks 42 --watch\` ends only when the checks do"
"$PY" -c 'import os, re, shlex, sys
m = re.search(r"`python3 (.+?) 42 --timeout", sys.argv[1])
sys.exit(0 if m and os.path.isfile(shlex.split(m.group(1))[0]) else 1)' "$ctx"
check "poll watch names a watcher path that exists, the plugin's own" 0 $?

ctx=$(unset GH_HOST; poll_line 'gh pr view 42 --json statusCheckRollup --jq .statusCheckRollup')
contains "poll watch names the watcher for any gh pr query, not only checks" "$ctx" " 42 --timeout 1800"

ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 -R octo/app')
contains "poll watch carries the query's repository to the watcher" "$ctx" " 42 --repo octo/app --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 --repo=octo/app')
contains "poll watch reads a repository joined to its flag" "$ctx" " 42 --repo octo/app --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 -R github.com/octo/app')
contains "poll watch hands the watcher a github.com repository as OWNER/NAME" "$ctx" " 42 --repo octo/app --timeout 1800"

ctx=$(unset GH_HOST; poll_line 'gh pr checks https://github.com/octo/app/pull/42')
contains "poll watch hands the watcher a github.com request URL" "$ctx" " https://github.com/octo/app/pull/42 --timeout 1800"

ctx=$(unset GH_HOST; poll_line 'gh pr view --json state')
contains "poll watch leaves the request a placeholder where the query names none" "$ctx" " <number or URL> --timeout 1800"

# The watcher takes a number or a pull request URL and refuses anything else with
# BAD-REQUEST, so a request the query names by branch or by variable stays a
# placeholder in its command, while the `--watch` named beside it keeps the word as
# typed, since gh takes a branch there.
ctx=$(unset GH_HOST; poll_line 'gh pr checks feature/login-form')
contains "poll watch keeps a branch out of the watcher's command" "$ctx" " <number or URL> --timeout 1800"
lacks "poll watch does not hand the watcher a branch as its request" "$ctx" " feature/login-form --timeout"
contains "poll watch keeps the branch as typed beside the tool's own wait" "$ctx" "gh pr checks feature/login-form --watch\` ends only when the checks do"
# shellcheck disable=SC2016
ctx=$(unset GH_HOST; poll_line 'gh pr checks $PR')
contains "poll watch keeps a variable out of the watcher's command" "$ctx" " <number or URL> --timeout 1800"
# shellcheck disable=SC2016
contains "poll watch keeps a variable as typed beside the tool's own wait" "$ctx" 'gh pr checks $PR --watch` ends only when the checks do'
ctx=$(unset GH_HOST; poll_line 'gh pr checks https://github.com/octo/app/pull/42abc')
contains "poll watch keeps a request URL the watcher refuses out of its command" "$ctx" " <number or URL> --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks https://github.com/octo/app/pull/42/files')
contains "poll watch hands the watcher a request URL with a path after the number" "$ctx" " https://github.com/octo/app/pull/42/files --timeout 1800"

ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 --repo https://github.com/octo/app')
contains "poll watch hands the watcher a repository given as its github.com URL as OWNER/NAME" "$ctx" " 42 --repo octo/app --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 -R https://github.com/octo/app.git')
contains "poll watch drops a .git from a repository URL" "$ctx" " 42 --repo octo/app --timeout 1800"
# shellcheck disable=SC2016
for other in 'gh pr checks 42 --repo https://ghe.example.com/octo/app' 'gh pr checks 42 --repo $REPO' 'gh pr checks 42 --repo app'; do
  ctx=$(unset GH_HOST; poll_line "$other")
  lacks "poll watch names no watcher where the repository is not OWNER/NAME on github.com: $other" "$ctx" "watch-pr.py"
  contains "poll watch names the tool's own wait where the repository is not OWNER/NAME on github.com: $other" "$ctx" "$tool_wait"
done

ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 --repo=')
contains "poll watch reads an empty --repo as none, as gh does" "$ctx" " 42 --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks 42 -R=octo/app')
contains "poll watch reads the repository of a short flag joined by =" "$ctx" " 42 --repo octo/app --timeout 1800"
for other in 'gh pr checks HTTPS://ghe.example.com/octo/app/pull/42' 'gh pr checks 42 --repo git@ghe.example.com:octo/app' 'gh pr checks 42 --repo git@github.com:octo/app.git'; do
  ctx=$(unset GH_HOST; poll_line "$other")
  lacks "poll watch names no watcher for a server it cannot tell from github.com: $other" "$ctx" "watch-pr.py"
done
ctx=$(unset GH_HOST; poll_line 'gh pr checks "https://github.com/octo/app/pull/42?notification=1"')
contains "poll watch quotes a request URL the shell would otherwise glob" "$ctx" " 'https://github.com/octo/app/pull/42?notification=1' --timeout 1800"
ctx=$(unset GH_HOST; poll_line 'gh pr checks "#42"')
contains "poll watch quotes a typed word the shell would read as a comment, in the tool's own wait too" "$ctx" "gh pr checks '#42' --watch\` ends only when the checks do"
ctx=$(unset GH_HOST; poll_line "$(printf 'gh pr checks "42\n"')")
lacks "poll watch does not hand the watcher a number with a newline after it" "$ctx" " 42
 --timeout"

for other in 'GH_HOST=ghe.example.com gh pr checks 42' 'export GH_HOST="ghe.example.com"; gh pr checks 42' \
    'gh pr checks https://ghe.example.com/octo/app/pull/42' 'gh pr checks 42 -R ghe.example.com/octo/app'; do
  ctx=$(unset GH_HOST; poll_line "$other")
  lacks "poll watch keeps the tool's own wait for another server: $other" "$ctx" "watch-pr.py"
  contains "poll watch names the tool's own wait for another server: $other" "$ctx" "$tool_wait"
done

# shellcheck disable=SC2030,SC2031
ctx=$(export GH_HOST=ghe.example.com; poll_line 'gh pr checks 42')
lacks "poll watch reads the GH_HOST the session inherits" "$ctx" "watch-pr.py"
contains "poll watch names the tool's own wait under an inherited GH_HOST" "$ctx" "$tool_wait"
# shellcheck disable=SC2030,SC2031
ctx=$(export GH_HOST=ghe.example.com; poll_line 'GH_HOST=github.com gh pr checks 42')
contains "poll watch reads a GH_HOST the command sets over the inherited one" "$ctx" "watch-pr.py"
ctx=$(unset GH_HOST; poll_line 'GH_HOST= gh pr checks 42')
contains "poll watch reads an emptied GH_HOST as github.com" "$ctx" "watch-pr.py"

for other in 'gh run view 7001' 'az pipelines runs show --id 9' 'glab ci status'; do
  ctx=$(unset GH_HOST; poll_line "$other")
  lacks "poll watch names no watcher for a query that is not gh pr: $other" "$ctx" "watch-pr.py"
  contains "poll watch names the tool's own wait for a query that is not gh pr: $other" "$ctx" "$tool_wait"
done

"$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PostToolUse"]:
    if any("poll-watch.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], "Bash") else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs poll watch after a Bash call" 0 $?

echo
THREAD_HOOK="$ROOT/hooks/thread-unread.py"
thread_mark="delivery-skills thread watch"

thread_call() { # $1 = call id, $2 = command, $3 = 'error' for a failed call, 'pending' for one with no result yet, $4 = its result
  "$PY" -c 'import json, sys
uid, command, state, text = sys.argv[1:5]
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "id": uid, "name": "Bash", "input": {"command": command}}]}}))
if state != "pending":
    print(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": uid, "content": text, "is_error": state == "error"}]}}))' \
    "$1" "$2" "${3:-}" "${4:-x}"
}

thread_payload() { # $1 = transcript, $2 = command, $3 = stdout, $4 = agent id ('' for none), $5 = tool name, $6 = 'interrupted'
  "$PY" -c 'import json, sys
path, command, out, agent, tool, state = sys.argv[1:7]
payload = {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_use_id": "now",
           "transcript_path": path, "tool_input": {"command": command},
           "tool_response": {"stdout": out, "stderr": "", "interrupted": state == "interrupted"}}
if agent:
    payload["agent_id"] = agent
print(json.dumps(payload))' "$1" "$2" "${3:-}" "${4:-}" "${5:-Bash}" "${6:-}"
}

thread() { # the arguments of thread_payload; prints the line the hook injects, nothing where it stays silent
  context_of "$(thread_payload "$@" | "$PY" "$THREAD_HOOK" 2>/dev/null)"
}

# 24b. Thread watch: a read that returns a tracker item's description without
#      the comments under it draws one line naming the command that reads
#      them. Each speaking row names that command, so a read taken for another
#      client's or another item's fails; each silent row is a call that cannot
#      miss anything, or one the conversation has already answered for.
printf '' | "$PY" "$THREAD_HOOK" >/dev/null 2>&1
check "thread watch fails open on empty stdin" 0 $?
printf 'not json' | "$PY" "$THREAD_HOOK" >/dev/null 2>&1
check "thread watch fails open on garbage stdin" 0 $?
"$PY" -c 'import json, subprocess, sys
payload = {"tool_name": "Bash", "tool_use_id": "now", "tool_input": {"command": "env A=1 " * 40 + "ls"},
           "tool_response": {"stdout": ""}}
subprocess.run([sys.executable, sys.argv[1]], input=json.dumps(payload), text=True, capture_output=True, timeout=5)' "$THREAD_HOOK" 2>/dev/null
check "thread watch reads a long run of env words without stalling" 0 $?

: > "$WORK/th-empty.jsonl"
speaks() { # $1 = description, $2 = command, $3 = needle, $4 = stdout
  contains "thread watch speaks $1" "$(thread "$WORK/th-empty.jsonl" "$2" "${4:-}")" "$3"
}
quiet() { # $1 = description, $2 = command, $3 = stdout
  empty "thread watch is silent $1" "$(thread "$WORK/th-empty.jsonl" "$2" "${3:-}")"
}

# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
read5='`gh issue view 5 --comments`'
speaks "at gh issue view" 'gh issue view 5' "$read5"
speaks "behind if" 'if gh issue view 5; then :; fi' "$read5"
speaks "behind then" 'if true; then gh issue view 5; fi' "$read5"
speaks "behind do" 'for x in 1; do gh issue view 5; done' "$read5"
speaks "where another command's output is the one discarded" 'ls >/dev/null; gh issue view 5' "$read5"
speaks "where the read itself is searched" 'gh issue view 5 | grep -i export' "$read5"
quiet "at the whole JSON of body and comments" 'gh issue view 5 --json body,comments -q .'
speaks "where a column cut looks like a byte limit" 'gh issue view 5; gh issue view 5 --comments | cut -c 4000' "$read5"
speaks "behind while" 'while gh issue view 5; do break; done' "$read5"
speaks "behind until" 'until gh issue view 5; do break; done' "$read5"
speaks "behind elif" 'if false; then :; elif gh issue view 5; then :; fi' "$read5"
speaks "inside a brace group" '{ gh issue view 5; }' "$read5"
speaks "behind a negation" '! gh issue view 5' "$read5"
speaks "behind env" 'env -u GITHUB_TOKEN GH_PAGER=cat gh issue view 5' "$read5"
speaks "behind gtimeout" 'gtimeout 60 gh issue view 5' "$read5"
speaks "past a comment holding an apostrophe" "# let's read it
gh issue view 5 --json 'title,body'" "$read5"
speaks "where only a comment names the thread read" '# the body; gh issue view 5 --comments later
gh issue view 5' "$read5"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "past a parameter length" 'echo ${#x} $#; gh issue view 5' "$read5"
quiet "at a read named inside a comment" 'ls # reminder; gh issue view 5'
speaks "where the errors alone are discarded" 'gh issue view 5 2>/dev/null' "$read5"
quiet "at a read whose output is discarded" 'gh issue view 5 >/dev/null 2>&1 && echo there'
quiet "at a read with both streams discarded" 'gh issue view 5 &>/dev/null'
six=$(printf 'a\nb\nc\nd\ne\nf')
speaks "where the output fills the head the thread went through" 'gh issue view 5; gh issue view 5 --comments | head -5' "$read5" "$six"
speaks "where the output fills a head given as -n" 'gh issue view 5; gh issue view 5 --comments | head -n 6' "$read5" "$six"
speaks "where the output fills a head given by name" 'gh issue view 5; gh issue view 5 --comments | head --lines=6' "$read5" "$six"
speaks "where the output fills a byte limit" 'gh issue view 5; gh issue view 5 --comments | head -c 12' "$read5" "$six"
speaks "where the output fills a tail with no number" 'gh issue view 5; gh issue view 5 --comments | tail' "$read5" "$(printf '1\n2\n3\n4\n5\n6\n7\n8\n9\n10')"
speaks "where the tail starts at a line" 'gh issue view 5; gh issue view 5 --comments | tail -n +3' "$read5"
quiet "where the output stays short of the head" 'gh issue view 5; gh issue view 5 --comments | head -50' "$six"
four=$(printf 'a\nb\nc\nd')
quiet "where the thread is one line short of the head" 'gh issue view 5; gh issue view 5 --comments | head -5' "$four"
quiet "where the output stays short of a head given as -n" 'gh issue view 5; gh issue view 5 --comments | head -n 50' "$six"
quiet "where the output stays short of a head given by name" 'gh issue view 5; gh issue view 5 --comments | head --lines=50' "$six"
quiet "where the output stays short of the byte limit" 'gh issue view 5; gh issue view 5 --comments | head -c 4000' "$six"
quiet "where the output stays short of a tail with no number" 'gh issue view 5; gh issue view 5 --comments | tail' "$six"
speaks "where the same command searches the thread" 'gh issue view 5; gh issue view 5 --comments 2>&1 | grep -c export' "$read5"
speaks "where the thread is cut further down the pipe" 'gh issue view 5; gh issue view 5 --json comments | jq -r .comments[].body | tail -3' "$read5" "$(printf 'a\nb\nc')"
quiet "where the thread is piped whole" 'gh issue view 5; gh issue view 5 --comments | cat'
quiet "where the thread has an alternative command after it" 'gh issue view 5; gh issue view 5 --comments || grep -c export notes'
quiet "where the next command is the one that cuts" 'gh issue view 5; gh issue view 5 --comments; ls | head -1'
speaks "where the comments are counted under their own name" "gh issue view 5 --json title,body,comments --jq '{title, body, comments: (.comments|length)}'" "$read5"
speaks "where a label alone says comments" "gh issue view 5 --json body,comments --jq '.body, \"comments: \\(.comments | length)\"'" "$read5"
quiet "at a filter keeping body and comments" "gh issue view 5 --json body,comments --jq '{body, comments}'"
speaks "where the template drops the comments" "gh issue view 5 --json body,comments --template '{{.body}}'" "$read5"
quiet "at a template ranging over comments" "gh issue view 5 --json body,comments -t '{{range .comments}}{{.body}}{{end}}'"
quiet "at a template without the body" "gh issue view 5 --json title,body -t '{{.title}}'"
speaks "where the thread flag is switched off" 'gh issue view 5 --comments=false' "$read5"
contains "thread watch names the item it saw" "$(thread "$WORK/th-empty.jsonl" 'gh issue view 5' '')" '[gh #5]'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "naming the repository the flag names" 'gh issue view 5 -R Own/Repo' '`gh issue view 5 --comments -R own/repo`'
speaks "naming the repository an attached short flag names" 'gh issue view 5 -Rown/repo' 'comments -R own/repo`'
speaks "naming the repository a global flag names" 'gh -R own/repo issue view 5' 'comments -R own/repo`'
speaks "naming the repository an item's address names" 'gh issue view https://github.com/own/repo/issues/5' 'comments -R own/repo`'
speaks "keeping a host that is not the public one" 'gh issue view 5 --repo=github.example.com/own/repo' 'comments -R github.example.com/own/repo`'
speaks "keeping the host an item's address names" 'gh issue view https://github.example.com/own/repo/issues/5' 'comments -R github.example.com/own/repo`'
speaks "dropping the public host" 'gh issue view 5 -R github.com/own/repo' 'comments -R own/repo`'
speaks "keeping the host a REST read names" 'gh api --hostname github.example.com repos/own/repo/issues/5' 'comments --paginate --hostname github.example.com`'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "leaving the repository to be filled where its variable is unknown" 'gh issue view 5 -R "$REPO"' 'comments -R <owner/repo>`'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "leaving the glab project to be filled where its variable is unknown" 'glab issue view 5 -R "$REPO"' '-R <group/project>`'
speaks "keeping a glab host that is not the public one" 'glab issue view 5 -R https://gitlab.example.com/group/project' '-R https://gitlab.example.com/group/project`'
speaks "at the address of one comment" 'gh issue view https://github.com/own/repo/issues/5#issuecomment-9' 'comments -R own/repo`'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "at a REST address spelled whole" 'gh api https://api.github.com/repos/own/repo/issues/5' '`gh api repos/own/repo/issues/5/comments --paginate`'
speaks "at an item written with a hash sign" 'gh issue view "#5"' "$read5"
speaks "at a read of the title and body" 'gh issue view 5 --json title,body' "$read5"
speaks "at a body filtered out of the JSON" 'gh issue view 5 --json title,body --jq .body' "$read5"
speaks "at the JSON kept whole by a bare filter" 'gh issue view 5 --json body -q .' "$read5"
speaks "where comments are fetched and the filter drops them" 'gh issue view 5 --json body,comments --jq .body' "$read5"
speaks "where comments are only counted" "gh issue view 5 --json body,comments --jq '.body, (.comments|length)'" "$read5"
speaks "behind an environment assignment" 'GH_PAGER= gh issue view 5' "$read5"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "behind an assignment whose value is a substitution with spaces" 'GH_TOKEN=$(gh auth token --user someone) gh issue view 5' "$read5"
speaks "behind a timeout" 'timeout 60 gh issue view 5' "$read5"
speaks "after a directory change" 'cd /repo && gh issue view 5 2>&1 | head -40' "$read5"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "inside a command substitution" 'body=$(gh issue view 5 --json body -q .body)' "$read5"
speaks "across a continued line" 'gh issue view \
  5' "$read5"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "at an item number the command assigned" 'N=5; gh issue view $N' "$read5"
speaks "at the read of a command that also reads another item's thread" 'gh issue view 4 --comments; gh issue view 5' "$read5"
speaks "past a redirection to a file" 'gh issue view > body.md 5' "$read5"
speaks "past a trailing shell comment" 'gh issue view 5 # --comments next' "$read5"
speaks "once for one item read twice in a command" 'gh issue view 5; gh issue view 5 --json body' "item: $read5."
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "naming each of two items" 'gh issue view 4; gh issue view 5' '`gh issue view 4 --comments`, `gh issue view 5 --comments`'

quiet "at a thread read" 'gh issue view 5 --comments'
quiet "at the short thread flag" 'gh issue view 5 -c'
quiet "at the JSON comments field" 'gh issue view 5 --json body,comments'
quiet "at the comments alone, filtered" "gh issue view 5 --json comments --jq '.comments[].body'"
quiet "where the same command also asks for the thread" 'gh issue view 5; gh issue view 5 --comments'
quiet "where the same command asks for it by the item's address" 'gh issue view 5; gh issue view https://github.com/own/repo/issues/5 -c'
quiet "at a browser open" 'gh issue view 5 --web'
quiet "at the short browser flag" 'gh issue view 5 -w'
quiet "at the command's help" 'gh issue view 5 --help'
quiet "at a read of other fields" 'gh issue view 5 --json title,state'
quiet "at a filter that drops the body" 'gh issue view 5 --json title,body --jq .title'
quiet "at a count of comments alone" "gh issue view 5 --json comments --jq '.comments | length'"
quiet "at a list of items" 'gh issue list --json number,body'
quiet "at a pull request" 'gh pr view 5'
quiet "at a pull request's address" 'gh issue view https://github.com/own/repo/pull/5'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
quiet "at an item named by a variable never assigned" 'for n in 1 2; do gh issue view $n; done'
quiet "at a read named inside a message" "echo 'then gh issue view 5'"
quiet "at a read named inside a heredoc" 'cat <<EOF > note.md
gh issue view 5
EOF'
quiet "at a read named as another program's argument" 'echo gh issue view 5'

count0=$(printf 'title:\tExport\ncomments:\t0\nassignees:\t\nnumber:\t5\n--\nbody\n')
count3=$(printf 'title:\tExport\ncomments:\t3\nassignees:\t\nnumber:\t5\n--\nbody\n')
unnumbered0=$(printf 'title:\tExport\ncomments:\t0\n--\nbody\n')
unnumbered_body=$(printf 'title:\tExport\ncomments:\t3\n--\ncomments:\t0\n')
quiet "where the header counts no comments" 'gh issue view 5' "$count0"
quiet "where an unnumbered header counts no comments" 'gh issue view 5' "$unnumbered0"
speaks "where the header counts some" 'gh issue view 5' "$read5" "$count3"
speaks "where only the body says there are none" 'gh issue view 5' "$read5" "$unnumbered_body"
speaks "where a JSON read's body quotes a count line" 'gh issue view 5 --json body -q .body' "$read5" "$unnumbered0"
two=$(printf 'title:\tOne\ncomments:\t0\nnumber:\t4\n--\na\ntitle:\tTwo\ncomments:\t2\nnumber:\t5\n--\nb\n')
out=$(thread "$WORK/th-empty.jsonl" 'gh issue view 4; gh issue view 5' "$two")
contains "thread watch judges each of two views by its own count" "$out" "$read5"
lacks "thread watch leaves out the view that counts none" "$out" 'view 4'
cut=$(printf 'title:\tOne\ncomments:\t0\ntitle:\tTwo\ncomments:\t2\nnumber:\t5\n--\nb\n')
speaks "where a cut header would lend its count to the next item" 'gh issue view 4 | head -2; gh issue view 5' 'view 5' "$cut"
speaks "where two items of one number disagree" 'gh issue view 5 -R own/a; gh issue view 5 -R own/b' 'own/a' "$(printf 'comments:\t0\nnumber:\t5\n--\ncomments:\t2\nnumber:\t5\n--\n')"
# shellcheck disable=SC2016  # the command under test names a loop variable for the hook to read, never for this shell to expand
speaks "where the first header in the output is another item's" 'for n in 4; do gh issue view $n; done; gh issue view 5' 'view 5' "$two"

# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
api5='`gh api repos/own/repo/issues/5/comments --paginate`'
speaks "at a REST read of one item" 'gh api repos/own/repo/issues/5' "$api5"
speaks "at a quoted address with a body filter" 'gh api "repos/own/repo/issues/5" --jq .body' "$api5"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
speaks "keeping a placeholder repository" 'gh api repos/{owner}/{repo}/issues/5' '`gh api repos/{owner}/{repo}/issues/5/comments --paginate`'
speaks "at a GET carrying a field" 'gh api -X GET repos/own/repo/issues/5 -f x=1' "$api5"
speaks "at a GET spelled in one word" 'gh api --method=GET repos/own/repo/issues/5' "$api5"
speaks "where the REST count is above none" 'gh api repos/own/repo/issues/5' "$api5" '{"body":"b","comments":2}'
quiet "where the REST read counts no comments" 'gh api repos/own/repo/issues/5' '{"body":"b","comments":0}'
speaks "where the count is not a number" 'gh api repos/own/repo/issues/5' "$api5" '{"comments":false}'
speaks "where the output is no object" 'gh api repos/own/repo/issues/5' "$api5" '[]'
quiet "at the REST thread" 'gh api repos/own/repo/issues/5/comments'
quiet "at the REST timeline" 'gh api repos/own/repo/issues/5; gh api repos/own/repo/issues/5/timeline'
quiet "at a REST write by verb" 'gh api -X PATCH repos/own/repo/issues/5 --input p.json'
quiet "at a REST write by verb in one word" 'gh api repos/own/repo/issues/5 --method=PATCH'
quiet "at a REST write by field" 'gh api repos/own/repo/issues/5 -f title=x'
quiet "at a REST write by input file" 'gh api repos/own/repo/issues/5 --input p.json'
quiet "at a REST filter that drops the body" 'gh api repos/own/repo/issues/5 --jq .state'
quiet "at a REST list" 'gh api repos/own/repo/issues'
speaks "where the REST thread is only counted" 'gh api repos/own/repo/issues/5; gh api repos/own/repo/issues/5/comments --jq length' "$api5"
quiet "at a silenced REST read" 'gh api repos/own/repo/issues/5 --silent'

# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
glab5='`glab issue view 5 --comments -P 100`'
speaks "at glab issue view" 'glab issue view 5' "$glab5"
speaks "at glab's other spelling, naming the repository" 'glab issue show 5 -R group/sub/project' '-R group/sub/project`'
speaks "at a glab address" 'glab issue view https://gitlab.com/group/project/-/issues/5' '-R group/project`'
speaks "at glab's JSON" 'glab issue view 5 -F json' "$glab5" '{"description":"d","user_notes_count":2}'
quiet "where glab's JSON counts no notes" 'glab issue view 5 -F json' '{"description":"d","user_notes_count":0}'
quiet "where glab's header counts no comments" 'glab issue view 5' "$unnumbered0"
speaks "where a header of two glab views cannot name its item" 'glab issue view 4; glab issue view 5' 'view 4' "$unnumbered0"
quiet "at glab's thread" 'glab issue view 5 --comments'
quiet "at glab's short thread flag" 'glab issue view -c 5'
quiet "at glab's browser open" 'glab issue view 5 --web'
quiet "at a glab filter that drops the description" 'glab issue view 5 -F json --jq .title'
quiet "at a glab list" 'glab issue list'
quiet "at a merge request" 'glab mr view 5'

org='--org https://tracker.example.com/org'
az5='`az devops invoke --area wit --resource comments --route-parameters project=<project> workItemId=5 --api-version 7.1-preview'
speaks "at az work-item show, keeping the organisation" "az boards work-item show --id 5 $org" "$az5 $org\`"
speaks "at az work-item show without an organisation" 'az boards work-item show --id=5' "$az5\`"
speaks "at a query that keeps the fields" 'az boards work-item show --id 5 --query fields' "$az5"
speaks "at a query naming the description" "az boards work-item show --id 5 --query 'fields.\"System.Description\"'" "$az5"
speaks "at a field list naming the description" 'az boards work-item show --id 5 -f System.Title,System.Description' "$az5"
speaks "where az's output carries no count" 'az boards work-item show --id 5' "$az5" '{"fields":{"System.Title":"t"}}'
speaks "where az's output has no fields" 'az boards work-item show --id 5' "$az5" '{"id":5}'
speaks "where another client's view of that number counts none" 'gh issue view 5; az boards work-item show --id 5' "$az5" "$count0"
quiet "where az counts no comments" 'az boards work-item show --id 5' '{"fields":{"System.CommentCount":0}}'
quiet "at az table output" 'az boards work-item show --id 5 -o table'
quiet "at az with no output" 'az boards work-item show --id 5 -o none'
speaks "at a field list in lower case" 'az boards work-item show --id 5 --fields system.description' "$az5"
speaks "at an az invoke area in capitals" 'az devops invoke --area WIT --resource workitems --route-parameters id=5' "$az5"
quiet "at a query that drops the description" "az boards work-item show --id 5 --query 'fields.\"System.State\"'"
quiet "at a field list without the description" 'az boards work-item show --id 5 --fields System.Title'
quiet "at az help" 'az boards work-item show --id 5 -h'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
quiet "at az with no item number" 'az boards work-item show --id $ID'
quiet "at az work-item update" 'az boards work-item update --id 5 --state Closed'
invoke='az devops invoke --area wit --route-parameters project=p'
speaks "at az invoke of one work item" "$invoke id=5 --resource workItems" "$az5"
quiet "at az invoke of the thread" "$invoke workItemId=5 --resource comments"
quiet "at az invoke of the thread with the read" "$invoke id=5 --resource workitems; $invoke workItemId=5 --resource comments"
quiet "at az invoke of a write" "$invoke id=5 --resource workitems --http-method PATCH --in-file p.json"
quiet "at az invoke of a delete" "$invoke id=5 --resource workitems --http-method DELETE"
quiet "at az invoke with a body file" "$invoke id=5 --resource workitems --in-file p.json"
quiet "at az invoke with a narrowing query" "$invoke id=5 --resource workitems --query id"
quiet "at az invoke of another resource" "$invoke id=5 --resource updates"
quiet "at az invoke of another area" 'az devops invoke --area git --resource workitems --route-parameters id=5'

wit='https://tracker.example.com/org/project/_apis/wit/workitems/5'
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
rest5='`.../<project>/_apis/wit/workItems/5/comments?api-version=7.1-preview`'
speaks "at a curl read of a work item" "curl -s -u :\$PAT \"$wit?api-version=7.1\"" "$rest5"
speaks "at a curl read expanding every field" "curl -s \"$wit?\\\$expand=all&api-version=7.1\"" "$rest5"
speaks "at a curl GET carrying query data" "curl -G -d api-version=7.1 $wit" "$rest5"
speaks "at a field query naming the description" "curl \"$wit?fields=System.Description\"" "$rest5"
speaks "at az rest" "az rest --method get --url \"$wit?api-version=7.1\"" "$rest5"
quiet "at a curl read of the thread" "curl -s \"$wit/comments?api-version=7.1-preview\""
quiet "at a curl read of one comment" "curl -s $wit; curl -s $wit/comments/9"
quiet "at a curl read of the revisions" "curl -s $wit/updates"
quiet "at a curl write by verb" "curl -sX PATCH $wit"
quiet "at a curl write by data" "curl -s --data @p.json $wit"
quiet "at a curl write by clustered data flag" "curl -sd @p.json $wit"
quiet "at a field query without the description" "curl \"$wit?fields=System.State\""
quiet "at an az rest write" "az rest --method patch --url $wit"
quiet "at an az rest with a body" "az rest --url $wit --body @p.json"
quiet "at an az rest narrowed to the state" "az rest --url $wit --query 'fields.\"System.State\"'"
quiet "at a curl of another address" 'curl -s https://example.com/issues/5'
quiet "at a curl for the headers alone" "curl -sI $wit"
quiet "at a curl for the headers by name" "curl --head $wit"
quiet "at a curl that throws the body away" "curl -s -o /dev/null -w '%{http_code}' $wit"
quiet "at a curl that throws the body away, flags clustered" "curl -so /dev/null $wit"
quiet "at a curl that throws the body away by name" "curl --output=/dev/null $wit"
speaks "at a field query naming the description in lower case" "curl \"$wit?fields=system.description\"" "$rest5"
speaks "where a posted comment is the only touch of the thread" "curl -s $wit; curl -s -X POST -d @c.json $wit/comments" "$rest5"
speaks "where a comment sent as data is the only touch of the thread" "curl -s $wit; curl -s -d @c.json $wit/comments" "$rest5"
speaks "where a comment posted by az invoke is the only touch" "$invoke id=5 --resource workitems; $invoke workItemId=5 --resource comments --http-method POST --in-file c.json" "$az5"
speaks "where a comment sent from a file is the only touch" "$invoke id=5 --resource workitems; $invoke workItemId=5 --resource comments --in-file c.json" "$az5"

thread_case() { # $1 = transcript name; prints the line at `gh issue view 5` against it
  thread "$WORK/th-$1.jsonl" 'gh issue view 5' ''
}
thread_call a 'gh issue view 5 --comments' > "$WORK/th-read.jsonl"
empty "thread watch is silent where the conversation read the thread earlier" "$(thread_case read)"
thread_call a 'gh issue view 5' > "$WORK/th-description.jsonl"
contains "thread watch does not take an earlier read of the description for the thread" "$(thread_case description)" "$read5"
thread_call a 'gh issue view 5 --comments' pending > "$WORK/th-pending.jsonl"
empty "thread watch counts a thread read still in flight" "$(thread_case pending)"
thread_call a 'gh issue view 5 --comments' error > "$WORK/th-failed.jsonl"
contains "thread watch does not count a thread read that failed" "$(thread_case failed)" "$read5"
thread_call a 'gh issue view 5 --comments | head -3' '' "$(printf 'a\nb\nc')" > "$WORK/th-headed.jsonl"
contains "thread watch does not count an earlier thread read that was cut" "$(thread_case headed)" "$read5"
thread_call a 'gh issue view 5 --comments | head -50' '' "$(printf 'a\nb\nc')" > "$WORK/th-whole.jsonl"
empty "thread watch counts an earlier thread read its head did not cut" "$(thread_case whole)"
thread_call a 'gh issue view 5 --comments | head -3' pending > "$WORK/th-head-pending.jsonl"
empty "thread watch counts a headed thread read still in flight" "$(thread_case head-pending)"
thread_call a 'gh issue view 5 --comments >/dev/null' > "$WORK/th-nulled.jsonl"
contains "thread watch does not count an earlier thread read that was discarded" "$(thread_case nulled)" "$read5"
thread_call a 'gh issue view 5 --comments' '' 'Command running in background with ID: b1. Output is being written to a file.' > "$WORK/th-background.jsonl"
contains "thread watch does not count a thread read sent to the background" "$(thread_case background)" "$read5"
for moved in 'Command was moved to the background (ID: b1) after running for 120s.' \
  'Command did not complete within its 120s timeout and was moved to the background (ID: b1).' \
  'Command was manually backgrounded by user with ID: b1.'; do
  thread_call a 'gh issue view 5 --comments' '' "$moved Output is being written to a file." > "$WORK/th-moved.jsonl"
  contains "thread watch does not count a thread read moved behind before it printed: $moved" "$(thread_case moved)" "$read5"
done
thread_call a 'gh issue view 5 --comments; make' '' "$(printf 'the thread\nCommand did not complete within its 120s timeout and was moved to the background (ID: b1).')" > "$WORK/th-shown.jsonl"
empty "thread watch counts a thread read shown before its call was moved behind" "$(thread_case shown)"
thread_call a 'gh issue view 5 --comments' '' '<persisted-output> Output too large (40KB).' > "$WORK/th-oversize.jsonl"
contains "thread watch does not count a thread read too large to show" "$(thread_case oversize)" "$read5"
{ thread_call a 'gh issue view 5 --comments' pending
  printf '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"a","content":[{"type":"text","text":"<persisted-output> Output too large"}]}]}}\n'
} > "$WORK/th-blocks.jsonl"
contains "thread watch reads a result held as blocks" "$(thread_case blocks)" "$read5"
thread_call a "$invoke workItemId=5 --resource comments --org https://tracker.example.com/other" > "$WORK/th-org.jsonl"
az_after() { # $1 = the --org of the read, '' for none
  thread "$WORK/th-org.jsonl" "az boards work-item show --id 5 ${1:+--org $1}" ''
}
contains "thread watch speaks where another organisation's thread was read" "$(az_after https://tracker.example.com/org)" 'workItemId=5'
empty "thread watch takes one organisation spelled two ways as one" "$(az_after https://Tracker.example.com/Other/)"
empty "thread watch takes a read naming no organisation as the one read" "$(az_after '')"
# shellcheck disable=SC2016  # literal text for the hook to read or print, never for this shell to expand
empty "thread watch takes an organisation in an unknown variable as none" "$(az_after '"$ORG"')"
thread_call now 'gh issue view 5; gh issue view 6 --comments' pending > "$WORK/th-own.jsonl"
contains "thread watch does not read its own call as an earlier one" "$(thread "$WORK/th-own.jsonl" 'gh issue view 6' '')" 'view 6'
thread_call a 'gh issue view 6 --comments' > "$WORK/th-other.jsonl"
contains "thread watch speaks where another item's thread was read" "$(thread_case other)" "$read5"
thread_call a 'glab issue view 5 --comments' > "$WORK/th-client.jsonl"
contains "thread watch speaks where the same number's thread was read on another client" "$(thread_case client)" "$read5"
thread_call a 'gh issue view 5 -R own/a --comments' > "$WORK/th-repo.jsonl"
empty "thread watch takes a read naming no repository as the one read" "$(thread_case repo)"
empty "thread watch takes a named repository's thread as read for a read naming none" "$(thread "$WORK/th-read.jsonl" 'gh issue view 5 -R own/a' '')"
empty "thread watch takes a placeholder for no repository named" "$(thread "$WORK/th-repo.jsonl" 'gh api repos/{owner}/{repo}/issues/5' '')"
contains "thread watch speaks where another repository's thread was read" "$(thread "$WORK/th-repo.jsonl" 'gh issue view 5 -R own/b' '')" 'own/b'
{ told_line "$thread_mark [gh #5]: read it"; } > "$WORK/th-told.jsonl"
empty "thread watch speaks once per item" "$(thread_case told)"
contains "thread watch speaks for the item it has not named" "$(thread "$WORK/th-told.jsonl" 'gh issue view 5; gh issue view 6' '')" 'view 6'
lacks "thread watch leaves out the item it has named" "$(thread "$WORK/th-told.jsonl" 'gh issue view 5; gh issue view 6' '')" 'view 5'
{ told_line "$thread_mark [gh own/a#5] [gh #7]: read it"; } > "$WORK/th-told-repo.jsonl"
empty "thread watch reads each item an earlier line named" "$(thread "$WORK/th-told-repo.jsonl" 'gh issue view 7; gh issue view 5 -R own/a' '')"
{ told_line "$thread_mark [gh #5]: read it"; summary_line; } > "$WORK/th-compacted.jsonl"
empty "thread watch speaks once per session, a compaction between" "$(thread_case compacted)"
{ told_line "another hook [gh #5]"; } > "$WORK/th-foreign.jsonl"
contains "thread watch is told only by its own line" "$(thread_case foreign)" "$read5"
{ printf '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"q","content":"%s [gh #5]"}]}}\n' "$thread_mark"; } > "$WORK/th-quoted.jsonl"
contains "thread watch is not told by a tool result quoting its line" "$(thread_case quoted)" "$read5"
{ thread_call a 'gh issue view 5 --comments' | sed 's/"type": "assistant"/"type": "api-request-blob"/'; } > "$WORK/th-copy.jsonl"
contains "thread watch does not read a transcript's copy of a request as a call" "$(thread_case copy)" "$read5"
{ thread_call a 'gh issue view 5 --comments'; "$PY" -c 'print("{\"type\":\"user\",\"pad\":\"" + "x" * 1200000 + "\"}")'; } > "$WORK/th-big.jsonl"
empty "thread watch reads a thread read above the tail it reads first" "$(thread_case big)"

contains "thread watch stays advice: the line is context, never a decision" \
  "$(thread_payload "$WORK/th-empty.jsonl" 'gh issue view 5' '' | "$PY" "$THREAD_HOOK")" '"hookEventName": "PostToolUse"'
empty "thread watch is silent with no transcript to ask" "$(thread "$WORK/th-none.jsonl" 'gh issue view 5' '')"
empty "thread watch is silent for another tool" "$(thread "$WORK/th-empty.jsonl" 'gh issue view 5' '' '' Read)"
empty "thread watch is silent for an interrupted call" "$(thread "$WORK/th-empty.jsonl" 'gh issue view 5' '' '' Bash interrupted)"

mkdir -p "$WORK/th-session/subagents"
: > "$WORK/th-session/subagents/agent-fresh.jsonl"
thread_call a 'gh issue view 5 --comments' > "$WORK/th-session/subagents/agent-seen.jsonl"
thread_call a 'gh issue view 5 --comments' > "$WORK/th-session.jsonl"
contains "thread watch asks a subagent's own transcript, not its session's" "$(thread "$WORK/th-session.jsonl" 'gh issue view 5' '' fresh)" "$read5"
empty "thread watch is silent where the subagent read the thread itself" "$(thread "$WORK/th-session.jsonl" 'gh issue view 5' '' seen)"
empty "thread watch is silent for a subagent with no transcript" "$(thread "$WORK/th-session.jsonl" 'gh issue view 5' '' absent)"

# 24c. Thread watch reads its own line of the conversation, as the poll watch
#      does: a thread read on another branch of the transcript is not in this
#      one's context.
"$PY" -c 'import json
records = [
    {"uuid": "s", "parentUuid": None, "type": "user", "promptId": "seed", "message": {"content": "go"}},
    {"uuid": "b", "parentUuid": "s", "type": "user", "promptId": "mine", "message": {"content": "go"}},
    {"uuid": "a", "parentUuid": "s", "type": "user", "promptId": "theirs", "message": {"content": "go"}},
    {"uuid": "a1", "parentUuid": "a", "type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "gh issue view 5 --comments"}}]}},
]
print("\n".join(json.dumps(dict(r, isSidechain=False)) for r in records))' > "$WORK/th-branch.jsonl"
thread_in() { # $1 = the payload's prompt id
  context_of "$(thread_payload "$WORK/th-branch.jsonl" 'gh issue view 5' '' | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["prompt_id"] = sys.argv[1]; print(json.dumps(p))' "$1" | "$PY" "$THREAD_HOOK" 2>/dev/null)"
}
contains "thread watch does not count a thread read on another branch" "$(thread_in mine)" "$read5"
empty "thread watch counts a thread read on its own branch" "$(thread_in theirs)"

"$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PostToolUse"]:
    if any("thread-unread.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], "Bash") else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs thread watch after a Bash call" 0 $?

echo
LONGWAIT_HOOK="$ROOT/hooks/long-wait.py"
lw_mark="outlasted its prompt cache"
lw_none='{}'

lw_agent() { # $1 = name, $2 = seconds the call has run, $3 = context tokens, $4 = '1h' for hour writes, $5 = 'told', 'quoted' or ''
  "$PY" -c 'import datetime, json, os, sys
name, age, ctx, hour, told = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
base = os.path.join(sys.argv[6], name)
os.makedirs(os.path.join(base, "subagents"))
open(base + ".jsonl", "w").close()
when = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=age)).isoformat()
usage = {"input_tokens": 3, "cache_read_input_tokens": ctx - 903, "cache_creation_input_tokens": 900,
         "cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 900}}
if hour == "1h":
    usage["cache_creation"] = {"ephemeral_1h_input_tokens": 900, "ephemeral_5m_input_tokens": 0}
if hour == "unwritten":
    usage["cache_creation_input_tokens"], usage["cache_creation"] = 0, {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 0}
rows = [{"type": "assistant", "isSidechain": True, "timestamp": when,
         "message": {"usage": usage, "content": [{"type": "tool_use", "id": "now", "name": "Bash",
                                                  "input": {"command": "make check"}}]}}]
line = "delivery-skills long wait: that call " + sys.argv[7]
if told == "told":
    rows.insert(0, {"type": "attachment", "isSidechain": True,
                    "attachment": {"type": "hook_additional_context", "content": [line]}})
if told == "quoted":
    rows.insert(0, {"type": "user", "isSidechain": True, "message": {"content": [
        {"type": "tool_result", "tool_use_id": "x", "content": line}]}})
with open(os.path.join(base, "subagents", "agent-" + name + ".jsonl"), "w") as fh:
    for row in rows:
        fh.write(json.dumps(row) + "\n")' "$1" "$2" "$3" "${4:-}" "${5:-}" "$WORK/lw" "$lw_mark"
}

lw() { # $1 = name, $2 = agent id ('' for the main session), $3 = event, $4 = extra tool_input json
  "$PY" -c 'import json, sys
payload = {"hook_event_name": sys.argv[3], "tool_name": "Bash", "tool_use_id": "now",
           "transcript_path": sys.argv[5] + "/" + sys.argv[1] + ".jsonl",
           "tool_input": dict({"command": "make check"}, **json.loads(sys.argv[4])),
           "tool_response": {"stdout": "", "stderr": "", "interrupted": False}}
if sys.argv[2]:
    payload["agent_id"] = sys.argv[2]
print(json.dumps(payload))' "$1" "$2" "${3:-PostToolUse}" "${4:-$lw_none}" "$WORK/lw" |
    if [ -n "${LW_UNSET:-}" ]; then
      env -u DELIVERY_SKILLS_LONG_WAIT "$PY" "$LONGWAIT_HOOK" 2>/dev/null
    else
      env DELIVERY_SKILLS_LONG_WAIT="${LW_GATE-1}" "$PY" "$LONGWAIT_HOOK" 2>/dev/null
    fi
}

# Long wait: a subagent's prompt cache lasts five minutes (an hour where
#      its writes were made for one), so a shell call that outlasts it makes
#      the next call re-read the whole context at full price. The line speaks
#      once, after the first wait that long, at a context where that matters;
#      a command's text does not predict the wait, so nothing stops a call.
printf '' | "$PY" "$LONGWAIT_HOOK" >/dev/null 2>&1
check "long wait fails open on empty stdin" 0 $?

lw_agent a 360 150999
ctx=$(context_of "$(lw a a)")
contains "long wait speaks after a wait past five minutes" "$ctx" "$lw_mark"
contains "long wait names the minutes the call ran" "$ctx" "ran 6 minutes"
contains "long wait names the lifetime it was measured against" "$ctx" "(5 minutes)"
contains "long wait names the context it re-reads" "$ctx" "about 150k tokens"
contains "long wait names the slice in seconds, not a command the machine may lack" "$ctx" "240 seconds"

lw_agent b 200 150000
out=$(lw b b)
empty "long wait stays silent on a wait inside the five minutes" "$out"

lw_agent l 400 150000 unwritten
out=$(lw l l)
empty "long wait stays silent where no write dates the lifetime" "$out"

lw_agent m 400 150000
"$PY" - "$WORK/lw/m/subagents/agent-m.jsonl" <<'PYEOF'
import json, sys
path = sys.argv[1]
rows = [json.loads(line) for line in open(path)]
rows[-1]["message"].pop("usage")
rows.insert(0, {"type": "assistant", "isSidechain": True, "timestamp": rows[-1]["timestamp"],
                "message": {"usage": {"input_tokens": 1, "cache_read_input_tokens": 900000,
                                      "cache_creation_input_tokens": 100,
                                      "cache_creation": {"ephemeral_5m_input_tokens": 100}},
                            "content": []}})
open(path, "w").write("".join(json.dumps(row) + "\n" for row in rows))
PYEOF
out=$(lw m m)
empty "long wait takes no context from an older record when the call's own has none" "$out"

lw_agent s 400 150000
first=$(lw s s)
second=$(lw s s)
contains "long wait speaks for the first of two calls that return together" "$first" "$lw_mark"
empty "long wait leaves the second to the marker, before the harness has recorded the first line" "$second"

lw_agent v 400 100000
ctx=$(context_of "$(lw v v)")
contains "long wait speaks at exactly 100k tokens of context" "$ctx" "$lw_mark"

lw_agent p 400 99999
out=$(lw p p)
empty "long wait stays silent a token below 100k" "$out"

lw_agent q 400 150000
"$PY" - "$WORK/lw/q/subagents/agent-q.jsonl" <<'PYEOF'
import json, sys
path = sys.argv[1]
rows = [json.loads(line) for line in open(path)]
call = rows[-1]
call["timestamp"] = call["timestamp"].replace("+00:00", "Z")
call["message"]["id"] = "m1"
sibling = {"type": "assistant", "isSidechain": True, "timestamp": call["timestamp"],
           "message": {"id": "m1", "usage": call["message"].pop("usage"), "content": []}}
rows.append(sibling)
open(path, "w").write("".join(json.dumps(row) + "\n" for row in rows))
PYEOF
ctx=$(context_of "$(lw q q)")
contains "long wait reads a Z timestamp and takes the usage a sibling record of the same message carries" "$ctx" "about 150k"
contains "long wait reads a Z timestamp as UTC" "$ctx" "ran 6 minutes"

lw_agent w 400 150000 1h
"$PY" - "$WORK/lw/w/subagents/agent-w.jsonl" <<'PYEOF'
import json, sys
path = sys.argv[1]
rows = [json.loads(line) for line in open(path)]
older = {"type": "assistant", "isSidechain": True, "timestamp": rows[-1]["timestamp"],
         "message": {"usage": {"input_tokens": 1, "cache_read_input_tokens": 1,
                               "cache_creation_input_tokens": 900,
                               "cache_creation": {"ephemeral_1h_input_tokens": 900, "ephemeral_5m_input_tokens": 0}},
                     "content": []}}
rows.insert(0, older)
rows[-1]["message"]["usage"]["cache_creation"] = {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 900}
open(path, "w").write("".join(json.dumps(row) + "\n" for row in rows))
PYEOF
ctx=$(context_of "$(lw w w)")
contains "long wait takes the lifetime from the latest write, not an older one" "$ctx" "(5 minutes)"

lw_agent c 400 50000
out=$(lw c c)
empty "long wait stays silent below 100k tokens of context" "$out"

lw_agent d 400 150000
out=$(lw d "")
empty "long wait leaves a main session to the cold-return hook" "$out"

lw_agent ad 400 150000 '' told
out=$(lw ad ad)
empty "long wait speaks once per agent" "$out"

lw_agent aa 400 150000 '' quoted
ctx=$(context_of "$(lw aa aa)")
contains "long wait does not count a tool result that quotes its line as told" "$ctx" "$lw_mark"

lw_agent af 400 150000 1h
out=$(lw af af)
empty "long wait stays silent inside an hour lifetime" "$out"

lw_agent h 3700 150000 1h
ctx=$(context_of "$(lw h h)")
contains "long wait speaks past an hour lifetime" "$ctx" "60 minutes"

lw_agent i 400 150000
out=$(lw i i PostToolUse '{"run_in_background": true}')
empty "long wait leaves a background call, which returns at once" "$out"

lw_agent j 400 150000
out=$(lw j j PostToolUseFailure)
contains "long wait answers a call that timed out under its own event name" "$out" '"hookEventName": "PostToolUseFailure"'

lw_agent ab 400 150000
out=$(lw ab ab)
empty "long wait holds out an agent whose id hashes odd, whatever the wait" "$out"
marker=absent
[ -e "${TMPDIR:-/tmp}"/delivery-skills-long-wait-ab ] && marker=present
check "long wait leaves no marker for a held-out agent" absent "$marker"

lw_agent ac 400 150000
ctx=$(context_of "$(lw ac ac)")
contains "long wait tells an agent whose id hashes even" "$ctx" "$lw_mark"

# The opt-in: without DELIVERY_SKILLS_LONG_WAIT=1 the hook is inert, whatever
# the agent's arm - no line, and no marker left in the temp folder.
lw_agent ag 400 150000
out=$(LW_GATE='' lw ag ag)
empty "long wait is silent for an even-arm agent while the opt-in is empty" "$out"
out=$(LW_UNSET=1 lw ag ag)
empty "long wait is silent where the opt-in is not set at all" "$out"
out=$(LW_GATE=0 lw ag ag)
empty "long wait is silent while the opt-in is 0" "$out"
out=$(LW_GATE=true lw ag ag)
empty "long wait is silent while the opt-in is anything but 1" "$out"
marker=absent
[ -e "${TMPDIR:-/tmp}"/delivery-skills-long-wait-ag ] && marker=present
check "long wait leaves no marker while the opt-in is off" absent "$marker"
ctx=$(context_of "$(lw ag ag)")
contains "long wait tells the same agent once the opt-in is 1" "$ctx" "$lw_mark"

lw_agent k 400 150000
out=$(lw k none)
empty "long wait stays silent where the agent's transcript is absent" "$out"

"$PY" -c 'import json, re, sys
cfg = json.load(open(sys.argv[1]))["hooks"]
for event in ("PostToolUse", "PostToolUseFailure"):
    ok = any(re.fullmatch(m["matcher"], "Bash") and any("long-wait.py" in h["command"] for h in m["hooks"])
             for m in cfg[event])
    if not ok:
        sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs long wait after a Bash call and after one that failed" 0 $?

echo
STOP_HOOK="$ROOT/hooks/uncommitted-changes.py"

stop_payload() { # $1 = cwd, $2 = session id
  printf '{"hook_event_name":"Stop","session_id":"%s","cwd":"%s","stop_hook_active":false}' "$2" "$1"
}

# 20. Uncommitted-changes hook: names tracked files a turn leaves uncommitted.
#     Stop fires at the end of every turn, so the same line would repeat
#     through a session that is mid-edit; the dedupe marker is what keeps it
#     to once per set, and TMPDIR points it at the throwaway tree here.
printf '' | TMPDIR="$WORK" "$PY" "$STOP_HOOK" >/dev/null 2>&1
check "uncommitted hook fails open on empty stdin" 0 $?

mkrepo t20
printf 'x = 1\n' > f.py
printf 'entry\n' > BACKLOG.md
git add f.py BACKLOG.md
git commit -qm init
out=$(stop_payload "$R" s20a | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
empty "uncommitted hook stays silent on a clean tree" "$out"

printf 'another entry\n' >> BACKLOG.md
out=$(stop_payload "$R" s20a | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["systemMessage"])' 2>/dev/null)
check "uncommitted hook output is the systemMessage shape" 0 $?
contains "uncommitted hook names the file left uncommitted" "$msg" "uncommitted: BACKLOG.md"
contains "uncommitted hook names the rule to follow" "$msg" "one workstream per commit"

# Same set again in the same session is the repeat the dedupe exists for; a
# file joining the set is news, and a commit clearing it resets the state.
out=$(stop_payload "$R" s20a | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
empty "uncommitted hook stays silent on the same set twice" "$out"
printf 'y = 2\n' >> f.py
out=$(stop_payload "$R" s20a | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
contains "uncommitted hook speaks again when the set grows" "$out" "f.py"
git add -A
git commit -qm second
out=$(stop_payload "$R" s20a | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
empty "uncommitted hook stays silent once the set is committed" "$out"

# Untracked files are not what this watches: a scratch file is not a stray
# change, and warning on one would fire in every session.
printf 'scratch\n' > notes.txt
out=$(stop_payload "$R" s20b | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
empty "uncommitted hook ignores untracked files" "$out"

# A staged rename reports "old -> new"; the new name is the one to commit.
git mv f.py g.py
out=$(stop_payload "$R" s20c | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
contains "uncommitted hook names the new side of a rename" "$out" "g.py"
lacks "uncommitted hook does not name the old side of a rename" "$out" "f.py"

# Outside a repository there is nothing to commit and nothing to say.
out=$(stop_payload "$WORK" s20d | TMPDIR="$WORK" "$PY" "$STOP_HOOK")
empty "uncommitted hook stays silent outside a repository" "$out"

echo
WIDTH_HOOK="$ROOT/hooks/handover-width.py"

width_payload() { # $1 = the final message, as Python source for a str
  "$PY" -c 'import json, sys
print(json.dumps({"hook_event_name": "Stop", "stop_hook_active": False,
                  "last_assistant_message": eval(sys.argv[1])}))' "$1"
}

# 20a. Handover-width hook: a command handed over on a line wider than a plain
#      terminal is copied from a display that wrapped it, and the shell runs
#      the fragments. The width is the hook's guess of 120 columns, so each
#      case sits clearly on one side of it.
printf '' | "$PY" "$WIDTH_HOOK" >/dev/null 2>&1
check "width hook fails open on empty stdin" 0 $?
out=$(printf '{"hook_event_name":"Stop"}' | "$PY" "$WIDTH_HOOK")
empty "width hook stays silent where the harness sends no message" "$out"

LONG='"git -C /very/long/path/" + "x" * 90 + " push -u origin feature-branch"'
out=$(width_payload "'Run this:\n\n\`\`\`bash\n' + $LONG + '\n\`\`\`\n'" | "$PY" "$WIDTH_HOOK")
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["systemMessage"])' 2>/dev/null)
check "width hook output is the systemMessage shape" 0 $?
contains "width hook names the width it measured against" "$msg" "past 120 columns"
contains "width hook quotes the start of the wide line" "$msg" "git -C /very/long/path/"
contains "width hook names the remedy" "$msg" "one-line invocation"

out=$(width_payload "'\`\`\`\n' + $LONG + '\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
contains "width hook reads an unlabelled fence as a command block" "$out" "handover-width"
out=$(width_payload "'~~~sh\n' + $LONG + '\n~~~'" | "$PY" "$WIDTH_HOOK")
contains "width hook reads a tilde fence" "$out" "handover-width"
out=$(width_payload "'\`\`\`bash\n' + $LONG + '\n' + $LONG + '\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
contains "width hook counts every wide line" "$out" "2 command lines"

# The harness's own prompt form, a span opening with "! ", is a hand-over too.
out=$(width_payload "'Hand-over: \`! ' + $LONG + '\` and done.'" | "$PY" "$WIDTH_HOOK")
contains "width hook reads an inline ! span" "$out" "handover-width"

# Silence: a short command, a wide line in a block that is not a shell's, a
# wide line of prose, a wide inline span that is not a ! command, and a wide
# line after its fence has closed.
out=$(width_payload "'\`\`\`bash\ngit push -u origin main\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
empty "width hook stays silent on a short command" "$out"
out=$(width_payload "'\`\`\`python\n' + $LONG + '\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
empty "width hook ignores a block in another language" "$out"
out=$(width_payload "'prose ' * 40" | "$PY" "$WIDTH_HOOK")
empty "width hook ignores a wide line of prose" "$out"
out=$(width_payload "'See \`' + $LONG + '\` for the path.'" | "$PY" "$WIDTH_HOOK")
empty "width hook ignores a wide inline span that is not a ! command" "$out"
out=$(width_payload "'\`\`\`bash\nls\n\`\`\`\n' + $LONG" | "$PY" "$WIDTH_HOOK")
empty "width hook stops reading at the closing fence" "$out"
out=$(width_payload "'\`\`\`bash\n' + 'echo ' + 'y' * 115 + '\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
empty "width hook stays silent at exactly 120 columns" "$out"
out=$(width_payload "'\`\`\`bash\n' + 'echo ' + 'y' * 116 + '\n\`\`\`'" | "$PY" "$WIDTH_HOOK")
contains "width hook speaks at 121 columns" "$out" "widest 121"

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("handover-width.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the width hook at the stop" 0 $?

echo
CELL_HOOK="$ROOT/hooks/table-command.py"

# 20b. Table-command hook: a command in a table cell wraps at the column's
#      edge and is copied in fragments, and its length squeezes the other
#      cells. Speaks on a backticked command in a row, by a command word or
#      the "! " form; silent on a file name or flag in a cell, a command in
#      a fenced block above the table, and pipe lines with no separator row.
printf '' | "$PY" "$CELL_HOOK" >/dev/null 2>&1
check "cell hook fails open on empty stdin" 0 $?
out=$(printf '{"hook_event_name":"Stop"}' | "$PY" "$CELL_HOOK")
empty "cell hook stays silent where the harness sends no message" "$out"

HEAD="'| # | Question | Recommendation | Without an answer |\n|---|---|---|---|\n'"
out=$(width_payload "$HEAD + '| 1 | Delete the branch? | Yes, run \`git branch -d tmp-migrate\` | **Waits:** stays |\n'" | "$PY" "$CELL_HOOK")
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["systemMessage"])' 2>/dev/null)
check "cell hook output is the systemMessage shape" 0 $?
contains "cell hook quotes the command it found" "$msg" "git branch -d tmp-migrate"
contains "cell hook names the remedy" "$msg" "fenced block above the table"
out=$(width_payload "$HEAD + '| 1 | Push? | Run \`! git push -u origin main\` | **Waits:** unpushed |\n| 2 | Clean? | \`rm build.log\` | **Taken:** removed |\n'" | "$PY" "$CELL_HOOK")
contains "cell hook reads the ! form and counts every command" "$out" "2 commands"

out=$(width_payload "$HEAD + '| 1 | Keep \`VERSION\` at 2.4.0? | Yes, \`--dry-run\` changed | **Taken:** kept |\n'" | "$PY" "$CELL_HOOK")
empty "cell hook ignores a file name or a flag in a cell" "$out"
out=$(width_payload "'\`\`\`\ngit branch -d tmp-migrate\n\`\`\`\n\n' + $HEAD + '| 1 | Delete? | Yes, command above | **Waits:** stays |\n'" | "$PY" "$CELL_HOOK")
empty "cell hook ignores a command in a fenced block above the table" "$out"
out=$(width_payload "'\`\`\`\ngit branch -d tmp-migrate\n\`\`\`\n\n' + $HEAD + '| 1 | Delete? | Run the \`git branch -d tmp-migrate\` command above | **Waits:** stays |\n'" | "$PY" "$CELL_HOOK")
empty "cell hook ignores a cell naming a command a fenced block holds whole" "$out"
out=$(width_payload "'\`\`\`markdown\n' + $HEAD + '| 1 | Delete? | \`git branch -d x\` | **Waits:** stays |\n\`\`\`\n'" | "$PY" "$CELL_HOOK")
empty "cell hook ignores a table shown inside a fenced block" "$out"
out=$(width_payload "'| a | b |\n| run \`git push origin main\` | x |\n'" | "$PY" "$CELL_HOOK")
empty "cell hook needs a separator row to read a table" "$out"
out=$(width_payload "'Run \`git push origin main\` when ready.'" | "$PY" "$CELL_HOOK")
empty "cell hook ignores a command in prose" "$out"

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("table-command.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the cell hook at the stop" 0 $?

echo
DRIFT_HOOK="$ROOT/hooks/open-asks-drift.py"

# $1 = what was said before the final message, as Python source for a list of
# (who, text): "user" a prompt, "assistant" a reply, "summary" a compaction's
# summary, "side" a subagent's reply, "result" a tool result. $2 = the final
# message, as Python source for a str. $3 = stop_hook_active, default False.
# L((1, "Push?"), ...) builds a list of open items, F(...) a numbered table
# of findings. A third element on an entry, and $4 for the final message, is a
# dict of the record's own fields: its uuid, its parent's and the id of the
# prompt it was written under, where a case is about which line of the
# conversation the stop is on. "boundary" is the record a compaction writes
# ahead of its summary; "queued" is a message the requester sent while the
# session worked, "notice" a task's notice and "peer" another session's
# message, all three kept as a queued command's attachment. $5 = what another
# branch wrote after the final message, as $1. $6 = the stop's prompt id,
# default "p": a transcript with no record under it is read in file order.
drift_run() {
  "$PY" -c 'import json, sys
def L(*items):
    rows = "".join("| %d | %s | the release | Yes | **Waits:** stays |\n" % item for item in items)
    return "Done.\n\n| # | Question | Blocks | Recommendation | Without an answer |\n|---|---|---|---|---|\n" + rows
def F(*items):
    return "| # | Finding | Grade |\n|---|---|---|\n" + "".join("| %d | %s | major |\n" % item for item in items)
SHAPES = {
    "user": lambda t: {"type": "user", "message": {"role": "user", "content": t}},
    "assistant": lambda t: {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}},
    "summary": lambda t: {"type": "user", "isCompactSummary": True, "message": {"content": t}},
    "side": lambda t: {"type": "assistant", "isSidechain": True,
                       "message": {"content": [{"type": "text", "text": t}]}},
    "result": lambda t: {"type": "user", "message": {"content": [{"type": "tool_result", "content": t}]}},
    "boundary": lambda t: {"type": "system", "subtype": "compact_boundary", "content": t},
    "queued": lambda t: {"type": "attachment", "attachment": {
        "type": "queued_command", "prompt": t, "commandMode": "prompt", "origin": {"kind": "human"}}},
    "notice": lambda t: {"type": "attachment", "attachment": {
        "type": "queued_command", "prompt": t, "commandMode": "task-notification", "origin": None}},
    "peer": lambda t: {"type": "attachment", "attachment": {
        "type": "queued_command", "prompt": t, "commandMode": "prompt", "origin": {"kind": "peer"}}},
}
said, message = eval(sys.argv[1]), eval(sys.argv[2])
with open(sys.argv[3], "w") as fh:
    for who, text, *own in said + [("assistant", message, eval(sys.argv[5]))] + eval(sys.argv[6]):
        fh.write(json.dumps({**SHAPES[who](text), **(own[0] if own else {})}) + "\n")
print(json.dumps({"hook_event_name": "Stop", "stop_hook_active": eval(sys.argv[4]), "prompt_id": eval(sys.argv[7]),
                  "transcript_path": sys.argv[3], "last_assistant_message": message}))' \
    "$1" "$2" "$WORK/drift.jsonl" "${3:-False}" "${4:-dict()}" "${5:-[]}" "${6:-\"p\"}" | "$PY" "$DRIFT_HOOK"
}

# 20c. Open-asks-drift hook: the requester answers the closing list by number,
#      so a number given to a new question, or an item gone with nothing said,
#      sends a reply to the wrong place. Speaks on a number whose two items
#      share no word, and on a number that left with no line naming it; silent
#      on a first list, a reworded item, a leave either side named, a numbered
#      table that is not the list, and the stop its own hand-off caused.
printf '' | "$PY" "$DRIFT_HOOK" >/dev/null 2>&1
check "drift hook fails open on empty stdin" 0 $?
out=$(printf '{"hook_event_name":"Stop","last_assistant_message":"| # | Q |\\n|---|---|\\n| 1 | Push? |\\n"}' | "$PY" "$DRIFT_HOOK")
empty "drift hook stays silent where the harness names no transcript" "$out"
out=$(drift_run '[("user", "Start.")]' 'L((1, "Push the branch?"), (2, "Delete the old worktree?"))')
empty "drift hook stays silent on a session's first list" "$out"

BEFORE='("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?")))'
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Rename the config file?"))')
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; o = json.load(sys.stdin)["hookSpecificOutput"]; print(o["hookEventName"], o["additionalContext"])' 2>/dev/null)
check "drift hook hands its finding as the Stop hook's additional context" 0 $?
contains "drift hook's context is a Stop hook's" "$msg" "Stop open-asks-drift"
contains "drift hook quotes what a reused number held and holds" "$msg" 'Number 2 held "Delete the old worktree?" and now holds "Rename the config file?"'
contains "drift hook names the remedy for a reused number" "$msg" "a number the list has never used"
lacks "drift hook leaves a kept item alone" "$msg" "Number 1"
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" 'L((1, "Push the branch now?"), (2, "Delete that old worktree, or keep it?"))')
empty "drift hook reads a reworded item as the same item" "$out"
out=$(drift_run '[("assistant", L((1, "Run a \\| b on the worktree?"))), ("user", "Carry on.")]' 'L((1, "Delete the worktree?"))')
empty "drift hook keeps an escaped pipe inside its item" "$out"
out=$(drift_run '[("assistant", L((1, "Fix the 500?"))), ("user", "Carry on.")]' 'L((1, "Mend 500 now?"))')
empty "drift hook reads a shared figure as the same item" "$out"

out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" 'L((2, "Delete the old worktree?"))')
contains "drift hook names an item that left with nothing said" "$out" 'Number 1 (\"Push the branch?\") is in neither this list nor a line saying how it left'
out=$(drift_run "[$BEFORE, (\"user\", \"Push it.\")]" '"1 left: you said to push it.\n\n" + L((2, "Delete the old worktree?"))')
empty "drift hook stays silent where the message names the number that left" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"1: yes\")]" 'L((2, "Delete the old worktree?"))')
empty "drift hook stays silent where the requester answered by the number" "$out"
out=$(drift_run '[("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"), (3, "Tag the release?"))), ("user", "Yes to all."), ("assistant", "Items 1-3 are answered: pushing, deleting, tagging."), ("user", "And then?")]' 'L((4, "Close the ticket?"))')
empty "drift hook reads a range named in an earlier message as every number in it said" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" '"Costs 1.5 hours and 21 files.\n\n" + L((2, "Delete the old worktree?"))')
contains "drift hook does not read a decimal or a longer number as the item's" "$out" "Number 1"
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" 'L((2, "Delete the old worktree in 1 step?"))')
contains "drift hook does not read a number inside a table cell as said" "$out" "Number 1"

out=$(drift_run "[$BEFORE, (\"summary\", \"Earlier: item 1 was discussed.\"), (\"user\", \"Carry on.\")]" 'L((2, "Delete the old worktree?"))')
contains "drift hook reads back across a compaction, whose summary says nothing for the session" "$out" "Number 1 ("
out=$(drift_run "[$BEFORE, (\"result\", \"1 file changed\"), (\"user\", \"Carry on.\")]" 'L((2, "Delete the old worktree?"))')
contains "drift hook does not read a tool result's numbers as said" "$out" "Number 1 ("
out=$(drift_run "[$BEFORE, (\"side\", L((1, \"Rename the config file?\"), (2, \"Tag the release?\"))), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Delete the old worktree?"))')
empty "drift hook ignores a subagent's list" "$out"
out=$(drift_run "[$BEFORE, (\"user\", L((1, \"Rename the config file?\"), (2, \"Tag the release?\")))]" 'L((1, "Push the branch?"), (2, "Delete the old worktree?"))')
empty "drift hook does not take a table the requester pasted for the session's list" "$out"
out=$(drift_run '[("assistant", F((1, "Unescaped input"), (2, "Missing test"))), ("user", "Carry on.")]' 'L((1, "Push the branch?"))')
empty "drift hook does not take a numbered table of findings for the earlier list" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Review it.\")]" 'F((1, "Unescaped input"), (2, "Missing test"))')
empty "drift hook does not take a numbered table of findings for this list" "$out"
out=$(drift_run '[("assistant", "| # | Item | Without an answer |\n|---|---|---|\n| 1 | Release kit | **Taken:** run |\n"), ("user", "Carry on.")]' '"| # | Item | Without an answer |\n|---|---|---|\n| 1 | Server rental | **Waits:** unpaid |\n"')
contains "drift hook reads a list by its Taken and Waits cells" "$out" "Number 1 held"
out=$(drift_run '[("assistant", "| # | Open item | Recommendation |\n|---|---|---|\n| 1 | Push the branch? | Yes |\n"), ("user", "Carry on.")]' '"| # | Open item | Recommendation |\n|---|---|---|\n| 1 | Rename the config file? | No |\n"')
contains "drift hook reads a list by its questions" "$out" "Number 1 held"

# An answer the session took itself is a numbered line outside the table. It
# is dropped by rule after one turn, its number retired.
TOOK='"- **2:** Went ahead with keeping the old worktree, because a build reads it; say 2 to change it.\n\n"'
ONE='L((1, "Push the branch?"))'
out=$(drift_run "[(\"assistant\", $TOOK + $ONE), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Rename the config file?"))')
contains "drift hook names a line's number given to a new question" "$out" 'Number 2 held \"Went ahead with keeping the old worktree, because a build reads it\" and now holds \"Rename the config file?\"'
out=$(drift_run "[(\"assistant\", $TOOK + $ONE), (\"user\", \"Go on.\"), (\"assistant\", $ONE), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Rename the config file?"))')
contains "drift hook remembers a line's number past a later list without it" "$out" "Number 2 held"
out=$(drift_run "[(\"assistant\", $TOOK), (\"user\", \"Carry on.\")]" "$ONE")
empty "drift hook does not report a line dropped with nothing said" "$out"
out=$(drift_run "[$BEFORE, (\"assistant\", $TOOK), (\"user\", \"Go on.\")]" "$ONE")
empty "drift hook takes a line for the word on how its row left" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" "$TOOK + $ONE")
empty "drift hook does not call a row unsaid that turned into a line" "$out"
KEPT='"- **2:** Went ahead with keeping it, because a build reads it; say 2 to change it.\n\n"'
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" "$KEPT + $ONE")
empty "drift hook reports no line of the message itself, whose words may name its row by it" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" "$KEPT")
empty "drift hook reports no line of a message with no table" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT + $ONE), (\"user\", \"2: delete it after all\")]" 'L((1, "Push the branch?"), (2, "Delete that old worktree?"))')
empty "drift hook reads a line that came from a row as that row's item when the row returns" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT + $ONE), (\"user\", \"Go on.\"), (\"assistant\", $ONE), (\"user\", \"Open 2 again.\")]" 'L((1, "Push the branch?"), (2, "Delete that old worktree?"))')
empty "drift hook finds the row a line came from behind a later list" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT + $ONE), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Rename the config file?"))')
contains "drift hook names a new question under the number of a row turned into a line" "$out" "Number 2 held"
out=$(drift_run "[$BEFORE, (\"user\", \"Go on.\"), (\"assistant\", \"- **2:** Went ahead with leaving the checkout alone; say 2 to change it.\"), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Remove that checkout?"))')
empty "drift hook reads a returning row that shares a word with its line alone" "$out"
out=$(drift_run "[(\"assistant\", $TOOK), (\"notice\", \"Task done.\"), (\"assistant\", $KEPT), (\"user\", \"Carry on.\")]" 'L((2, "Delete that old worktree?"))')
empty "drift hook reads a line said twice as one item" "$out"
out=$(drift_run "[(\"assistant\", $TOOK), (\"notice\", \"Task done.\"), (\"assistant\", $KEPT), (\"user\", \"Carry on.\")]" 'L((2, "Rename the config file?"))')
contains "drift hook quotes the line as it was said last" "$out" 'Number 2 held \"Went ahead with keeping it,'
out=$(drift_run "[(\"assistant\", $TOOK), (\"user\", \"Go on.\"), (\"assistant\", L((2, \"Tag the release?\"))), (\"user\", \"Carry on.\")]" 'L((2, "Delete the old worktree?"))')
contains "drift hook reads no line from before the row a number held last" "$out" "Number 2 held"
out=$(drift_run "[(\"assistant\", L((2, \"Rename the config file?\"))), (\"user\", \"Go on.\"), $BEFORE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Rename that config file?"))')
contains "drift hook follows a line back to the row it came from and no further" "$out" "Number 2 held"
THREE='("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"), (3, "Tag the release?")))'
out=$(drift_run "[$THREE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT + $ONE), (\"user\", \"Carry on.\")]" 'L((1, "Push that branch?"), (3, "Rename the config file?"))')
empty "drift hook reads an older list for a line's row alone, not for another number's" "$out"
out=$(drift_run "[$THREE, (\"user\", \"Go on.\"), (\"assistant\", $KEPT + $ONE), (\"user\", \"Carry on.\")]" 'L((1, "Push that branch?"))')
empty "drift hook asks what left of the nearest list, not of one read for a line's row" "$out"
out=$(drift_run '[("assistant", "- **2:** I kept the old worktree. Say **2** if you want it deleted."), ("user", "Carry on.")]' 'L((2, "Rename the config file?"))')
contains "drift hook reads a line that opens in its own words" "$out" "Number 2 held"
out=$(drift_run '[("assistant", "- **2:** Went ahead with keeping the old worktree, because a build reads it; say 2 to change it."), ("user", "Carry on.")]' 'L((2, "Replace the config with a default, because it went stale?"))')
contains "drift hook does not take the words every line carries for a shared item" "$out" "Number 2 held"
out=$(drift_run '[("assistant", L((1, "Ship with the flag?"))), ("user", "Carry on.")]' 'L((1, "Merge with a squash?"))')
empty "drift hook keeps every word of a row, the ones a line always carries included" "$out"
out=$(drift_run '[("assistant", "- **2:** left the list, on your reply \"2: yes, delete it\"; done in a1b2c3d.\n3. Closed by your answer (3: yes).\n1. I would think, say 1 hour is enough."), ("user", "Carry on.")]' 'L((1, "Push the branch?"), (2, "Rename the config file?"), (3, "Tag the release?"))')
empty "drift hook takes no closed item and no figure for a line" "$out"
LONG_LINE='"1. x" + " ." * 40000 + "\n1. x" + " " * 80000 + "y; say 2 to" * 8000 + "\n- **2:**" + " " * 80000 + "\n"'
START=$(date +%s)
out=$(drift_run "[(\"assistant\", $LONG_LINE), (\"user\", \"Carry on.\")]" 'L((2, "Rename the config file?"))')
empty "drift hook says nothing on a long run of spaces and dots" "$out"
if [ $(($(date +%s) - START)) -lt 4 ]; then slow=0; else slow=1; fi
check "drift hook reads a long numbered line in time that grows with its length" 0 "$slow"
out=$(drift_run "[(\"assistant\", $TOOK), (\"user\", \"Go on.\"), (\"assistant\", L((2, \"Tag the release?\"))), (\"user\", \"Carry on.\")]" 'L((2, "Tag that release?"))')
empty "drift hook compares with what a number held last" "$out"
out=$(drift_run '[("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"), (3, "Tag the release?"))), ("user", "Carry on.")]' "$TOOK"' + "**Waiting on you (1):** should the branch be pushed? I recommend yes.\n"')
empty "drift hook reads a lone waiting item kept as a sentence as no list" "$out"
out=$(drift_run "[$BEFORE, (\"user\", \"Go on.\"), (\"assistant\", \"**1: Should the branch be pushed?** I recommend yes.\"), (\"user\", \"Carry on.\")]" 'L((1, "Push the branch?"), (2, "Delete the old worktree?"))')
empty "drift hook reads past a lone item's sentence to the list before it" "$out"
out=$(drift_run '[("assistant", "```\n~~~\n" + '"$TOOK"' + "```\n"), ("user", "Carry on.")]' 'L((2, "Rename the config file?"))')
empty "drift hook does not read a line inside a fenced block" "$out"
out=$(drift_run "[(\"user\", $TOOK)]" 'L((2, "Rename the config file?"))')
empty "drift hook does not take a line the requester pasted for the session's" "$out"
out=$(drift_run '[("assistant", "2. Went over the old worktree; say 20 to change it.\n3. Read the logs, then answer 5."), ("user", "Carry on.")]' 'L((2, "Rename the config file?"), (3, "Tag the release?"))')
empty "drift hook does not take a numbered step for a line" "$out"
out=$(drift_run '[("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"))), ("user", "1: yes"), ("assistant", L((2, "Delete that old worktree?"))), ("user", "Carry on.")]' 'L((1, "Rename the config file?"), (2, "Delete the old worktree?"))')
empty "drift hook compares rows with the nearest earlier list alone" "$out"
out=$(drift_run '[("assistant", "Item 1 is urgent.\n\n" + L((1, "Push the branch?"), (2, "Delete the old worktree?"))), ("user", "Carry on.")]' 'L((2, "Delete the old worktree?"))')
contains "drift hook does not read the earlier list's own message as said" "$out" "Number 1 ("

# A transcript holds every branch of its session: what a rewind left behind,
# and each of several resumes of one conversation running side by side.
ROOT_LIST='("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?")), {"uuid": "l1", "parentUuid": None})'
PROMPT='("user", "Carry on.", {"uuid": "u1", "parentUuid": "l1", "promptId": "p"})'
LEFT='L((2, "Delete the old worktree?"))'
out=$(drift_run '[("assistant", "Caught up.", {"uuid": "s", "parentUuid": None}), ("user", "Go on.", {"uuid": "ua", "parentUuid": "s", "promptId": "a"}), ("assistant", L((1, "Open the two sessions?"), (2, "Tag the release?")), {"uuid": "aa", "parentUuid": "ua"}), ("user", "Go on.", {"uuid": "ub", "parentUuid": "s", "promptId": "p"})]' 'L((1, "Rotate the password?"), (2, "Rename the config file?"))')
empty "drift hook does not take another branch's list for the one this stop follows" "$out"
out=$(drift_run "[$ROOT_LIST, $PROMPT]" 'L((1, "Push the branch?"), (2, "Rename the config file?"))' False 'dict()' '[("user", "Or this.", {"uuid": "ux", "parentUuid": "l1", "promptId": "x"}), ("assistant", L((1, "Push the branch?"), (2, "Rename the config file?"), (3, "Tag the release?")), {"uuid": "ax", "parentUuid": "ux"})]')
contains "drift hook reads its own line's list past another branch written after it" "$out" "Number 2 held"
lacks "drift hook reads nothing off the branch written after it" "$out" "Number 3"
out=$(drift_run "[$ROOT_LIST, $PROMPT]" "$LEFT" False 'dict()' '[("user", "1: yes, push it.", {"uuid": "ux", "parentUuid": "l1", "promptId": "x"})]')
contains "drift hook does not read another branch's reply as said" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, $PROMPT]" "$LEFT" False 'dict()' '[("user", "Look into it.", {"uuid": "sx", "parentUuid": None, "promptId": "p", "isSidechain": True})]')
contains "drift hook does not take a subagent's record for the prompt's" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, $PROMPT]" "$LEFT" False '{"uuid": "m", "parentUuid": "u1"}')
contains "drift hook leaves its own message's record alone once it is written" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, $PROMPT, "'("assistant", "Working.", {"uuid": "w", "parentUuid": "u1"}), ("queued", "1: yes, push it.", {"uuid": "q", "parentUuid": "w"})]' "$LEFT")
empty "drift hook reads what the requester sent after the prompt's last record" "$out"
out=$(drift_run "[$ROOT_LIST, "'("boundary", "", {"uuid": "b", "parentUuid": None, "logicalParentUuid": "l1"}), ("summary", "Earlier: item 1 was discussed.", {"uuid": "sm", "parentUuid": "b"}), ("user", "Carry on.", {"uuid": "u2", "parentUuid": "sm", "promptId": "p"})]' "$LEFT")
contains "drift hook follows a compaction's boundary to the record before it" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, "'("user", "Carry on.", {"uuid": "u1", "parentUuid": "gone", "promptId": "p"})]' "$LEFT")
empty "drift hook stops where a parent is not in the transcript" "$out"
out=$(drift_run '[("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"))), ("user", "A new conversation.", {"uuid": "r", "parentUuid": None, "promptId": "p"})]' 'L((2, "Rename the config file?"))')
empty "drift hook stops at the first record of its own line" "$out"
out=$(drift_run "[$ROOT_LIST, "'("user", "Carry on.", {"uuid": "u1", "parentUuid": "q", "promptId": "p"}), ("queued", "And the logs.", {"uuid": "q", "parentUuid": "l1"})]' "$LEFT")
contains "drift hook follows a parent written after the prompt it leads to" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, "'("user", "Go.", {"uuid": "x", "parentUuid": "q", "promptId": "o"}), ("queued", "And the logs.", {"uuid": "q", "parentUuid": "l1"}), ("assistant", "Noted.", {"uuid": "n", "parentUuid": "x"}), ("user", "Carry on.", {"uuid": "u1", "parentUuid": "n", "promptId": "p"})]' "$LEFT")
contains "drift hook follows a parent written after its child" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST, $PROMPT]" "$LEFT" False 'dict()' '[]' None)
contains "drift hook reads in file order where the stop names no prompt" "$out" "Number 1 ("
out=$(drift_run '[("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?")))] + [("result", "ok")] * 400 + [("user", "Carry on.")]' "$LEFT")
contains "drift hook reads in file order past the records it looks for the prompt in" "$out" "Number 1 ("
out=$(drift_run "[$ROOT_LIST] + "'[("result", "ok", {"uuid": "r%d" % i, "parentUuid": "r%d" % (i - 1) if i else "l1"}) for i in range(400)] + [("user", "Carry on.", {"uuid": "u1", "parentUuid": "r399", "promptId": "p"})]' "$LEFT")
contains "drift hook follows its line past the records it looks for the prompt in" "$out" "Number 1 ("
ASKED='("assistant", L((1, "Push the branch?"), (2, "Delete the old worktree?"))), ("user", "Carry on.")'
out=$(drift_run "[$ASKED, "'("queued", "1: yes, push it.")]' "$LEFT")
empty "drift hook reads a number the requester named in a message sent mid-turn" "$out"
out=$(drift_run "[$ASKED, "'("notice", "Task 1 finished.")]' "$LEFT")
contains "drift hook does not read a task's notice as the requester's" "$out" "Number 1 ("
out=$(drift_run "[$ASKED, "'("peer", "1 is done on my side.")]' "$LEFT")
contains "drift hook does not read another session's message as the requester's" "$out" "Number 1 ("
out=$(drift_run "[$ASKED, "'("user", "Task 1 finished.", {"origin": {"kind": "task-notification"}})]' "$LEFT")
contains "drift hook does not read a task's notice kept as a prompt as the requester's" "$out" "Number 1 ("
out=$(drift_run "[$ASKED, "'("user", "1: yes, push it.", {"origin": {"kind": "human"}})]' "$LEFT")
empty "drift hook reads a prompt whose origin is the requester" "$out"

out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\")]" 'L((1, "Rename the config file?"))' True)
empty "drift hook leaves alone the stop its own hand-off caused" "$out"
FAR=$("$PY" -c 'print(", ".join("(\"result\", \"ok\")" for _ in range(13)))')
out=$(drift_run "[$BEFORE, (\"user\", \"Carry on.\"), $FAR]" 'L((1, "Rename the config file?"))')
contains "drift hook does not count a tool result as one of the requester's messages" "$out" "Number 1 held"
FAR=$("$PY" -c 'print(", ".join("(\"user\", \"More.\")" for _ in range(13)))')
out=$(drift_run "[$BEFORE, $FAR]" 'L((1, "Rename the config file?"))')
empty "drift hook stops looking thirteen of the requester's messages back" "$out"
NEAR=$("$PY" -c 'print(", ".join("(\"user\", \"More.\")" for _ in range(12)))')
out=$(drift_run "[$BEFORE, $NEAR]" 'L((1, "Rename the config file?"))')
contains "drift hook still reads a list twelve messages back" "$out" "Number 1 held"
out=$(drift_run '[("assistant", L((1, "Aa bb?"), (2, "Cc dd?"), (3, "Ee ff?"), (4, "Gg hh?"), (5, "Ii jj?"))), ("user", "Carry on.")]' 'L((1, "Push the branch?"), (2, "Delete the worktree?"), (3, "Tag the release?"), (4, "Rename the file?"), (5, "Close the ticket?"))')
contains "drift hook quotes three and counts the rest by number" "$out" "And 2 more: 4, 5."

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("open-asks-drift.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the drift hook at the stop" 0 $?

echo
# 20d. Unverified-major hook: review-pr's Pass 2 skips its verifier only on an
#      inline diff with no major finding, and runs skip it on the size alone.
#      Hands back a review whose findings file, written this turn, records a
#      major beside no second reader in its span; silent where none is owed,
#      the review is unfinished, or the hand-back was already given.
MAJOR_HOOK="$ROOT/hooks/unverified-major.py"
MSTATE="$WORK/major-state"
RV="$WORK/rv"
mkdir -p "$MSTATE" "$RV"
FM1='---\nrepo: local/shop\nreviewed_sha: 1234567abcdef\ndepth: default\nfindings: { major: 1, medium: 0, minor: 2 }\n---\n# Review\n'
FM0='---\nrepo: local/shop\nreviewed_sha: 1234567abcdef\nfindings: { major: 0, medium: 1, minor: 2 }\n---\n# Review\n'
FM2='---\nreviewed_sha: 1234567abcdef\nfindings:\n  major: 2\n  medium: 0\n---\n'

# $1 = the turn's records, Python source for a list: W(path, text) a Write,
# B(command) a shell call, E(path) an Edit, A(role, brief) a dispatch,
# P(text, pid) a prompt, N(agent, status) a background agent's notice; keyword
# pid= gives the prompt a result was written under (default "p"),
# error=True a refused call, side=True a subagent's call, bg="id" a
# dispatch sent to the background. $2 = the stop's prompt id (default "p"),
# $3 = stop_hook_active (default False), $4 = session id (default s1).
# The turn opens with review-pr loaded unless NOSKILL is set; result= gives
# a call's result text.
major_run() {
  "$PY" -c 'import json, sys
records = []
def add(record):
    record["uuid"] = "u%d" % (len(records) + 1)
    record["parentUuid"] = "u%d" % len(records) if records else None
    records.append(record)
def call(name, data, pid="p", error=False, side=False, result="ok"):
    use = "t%d" % len(records)
    add({"type": "assistant", "isSidechain": side, "cwd": os.environ.get("RECORD_CWD") or sys.argv[5],
         "message": {"content": [{"type": "tool_use", "id": use, "name": name, "input": data}]}})
    add({"type": "user", "isSidechain": side, "promptId": pid,
         "message": {"content": [{"type": "tool_result", "tool_use_id": use, "is_error": error, "content": result}]}})
def W(path, text, **k): call("Write", {"file_path": path, "content": text}, **k)
def B(command, **k): call("Bash", {"command": command}, **k)
def E(path, **k): call("Edit", {"file_path": path, "old_string": "a", "new_string": "b"}, **k)
def A(role, brief, bg=None, **k):
    data = {"subagent_type": role, "prompt": brief}
    if bg:
        data["run_in_background"] = True
        k["result"] = "Async agent launched successfully.\nagentId: %s" % bg
    call("Agent", data, **k)
def P(text, pid):
    record = {"type": "user", "promptId": pid, "message": {"content": text}}
    if os.environ.get("RECORD_PROMPT_CWD"): record["cwd"] = os.environ["RECORD_PROMPT_CWD"]
    add(record)
def N(agent, status="completed"): add({"type": "user", "promptId": "p", "message": {"content": "<task-notification>\n<task-id>%s</task-id>\n<status>%s</status>\n</task-notification>" % (agent, status)}})
import os
if not os.environ.get("NOSKILL"):
    add({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "sk", "name": "Skill",
         "input": {"skill": "delivery-skills:review-pr"}}]}})
for item in eval(sys.argv[1]):
    pass
with open(sys.argv[2], "w") as fh:
    for record in records:
        fh.write(json.dumps(record) + "\n")
print(json.dumps({"hook_event_name": "Stop", "session_id": sys.argv[6], "prompt_id": eval(sys.argv[3]),
                  "stop_hook_active": eval(sys.argv[4]), "transcript_path": sys.argv[2],
                  "last_assistant_message": "Done."}))' \
    "$1" "$WORK/major.jsonl" "${2:-\"p\"}" "${3:-False}" "$RV" "${4:-s1}" | TMPDIR="$MSTATE" "$PY" "${MAJOR_RUN_HOOK:-$MAJOR_HOOK}"
}
fresh() { rm -rf "$MSTATE" "$RV"; mkdir -p "$MSTATE" "$RV/review-pr/local/shop/pr-7" "$RV/review-pr/local/shop/pr-6"; }
F="$RV/review-pr/local/shop/pr-7/r1-1234567.md"
OTHER="$RV/review-pr/local/shop/pr-6/r1-7654321.md"
VERIFY='A("delivery-skills:refute-verifier", "Refute each draft finding.")'

printf '' | "$PY" "$MAJOR_HOOK" >/dev/null 2>&1
check "unverified-major hook fails open on empty stdin" 0 $?
out=$(printf '{"hook_event_name":"Stop","session_id":"s1"}' | TMPDIR="$MSTATE" "$PY" "$MAJOR_HOOK")
empty "unverified-major hook stays silent where the harness names no transcript" "$out"

fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read())]")
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; o = json.load(sys.stdin)["hookSpecificOutput"]; print(o["hookEventName"], o["additionalContext"])' 2>/dev/null)
check "unverified-major hook hands back as the Stop hook's additional context" 0 $?
contains "unverified-major hook names itself" "$msg" "Stop unverified-major:"
contains "unverified-major hook names the findings file" "$(fwd "$msg")" "$(real "$RV")/review-pr/local/shop/pr-7/r1-1234567.md"
contains "unverified-major hook counts one major in the singular" "$msg" "records 1 major finding, and"
# shellcheck disable=SC2016  # the hand-back's own backticks, matched literally
contains "unverified-major hook names the reviewed commit" "$msg" '(`1234567abcdef`)'
contains "unverified-major hook states both halves of the skip" "$msg" "inline AND Pass 1 produced no major finding"
contains "unverified-major hook names the verifier to send" "$msg" "delivery-skills:refute-verifier"
out=$(major_run "[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook hands a file back once in a conversation" "$out"
out=$(major_run "[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read())]" '"p"' False s2)
contains "unverified-major hook keys the once to the conversation" "$out" "unverified-major"

fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]" '"p"' True)
contains "unverified-major hook reads a turn another stop hook continued" "$out" "unverified-major"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]" '"p"' True)
empty "unverified-major hook leaves alone the stop its hand-back caused" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(NOSKILL=1 major_run "[W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook leaves a findings-shaped file written outside any review" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(NOSKILL=1 major_run "[add({\"type\": \"assistant\", \"isSidechain\": True, \"message\": {\"content\": [{\"type\": \"tool_use\", \"id\": \"sk2\", \"name\": \"Skill\", \"input\": {\"skill\": \"delivery-skills:review-pr\"}}]}}), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook does not take a subagent's loading of review-pr as the session's" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), result=\"The file $F has been updated successfully.\")]")
empty "unverified-major hook leaves a rewrite of a file an earlier session wrote" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", \"draft\"), W(\"$F\", open(\"$F\").read(), result=\"The file $F has been updated successfully.\")]")
contains "unverified-major hook reads a rewrite of a file this session created" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"Refute each finding.\", bg=\"v1\"), N(\"v1\", \"failed\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a verifier whose run failed" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"Refute each finding.\", bg=\"v1\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts a verifier still running" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Advise: may I skip dispatching delivery-skills:refute-verifier and grep the findings myself?\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a brief that only names the verifier" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Confirm or refute this with the library source.\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a refute aimed at no finding" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Fresh eyes: try to disprove each draft finding.\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts a reader briefed to disprove the findings" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Export every ticket to CSV.\", bg=\"g1\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not wait on an agent outside the review" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Axis: tests, at 1234567abcdef.\", bg=\"g1\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook waits on an agent whose brief names the reviewed commit" "$out"
fresh; printf '%b' "$FM1" > "$F"
printf -- '---\nreviewed_sha: 7654321fedcba\nfindings: { major: 1 }\n---\n' > "$OTHER"
out=$(major_run "[W(\"$OTHER\", open(\"$OTHER\").read(), pid=\"old\"), A(\"delivery-skills:refute-verifier\", \"Refute each finding at 7654321fedcba.\", pid=\"old\"), P(\"Now PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not lend a verifier naming another review's commit" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
printf -- '---\nreviewed_sha: 7654321fedcba\nfindings: { major: 0 }\n---\n' > "$OTHER"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"Refute each finding at 1234567abcdef.\"), W(\"$OTHER\", open(\"$OTHER\").read()), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts a verifier naming this review's commit wherever it sits" "$out"
fresh; printf -- '---\nreviewed_sha: 1234567abcdef\nkind: delta-review\nfindings: { major: 1 }\n---\n## Pass 1 findings\n\nNone in the delta.\n\n## Final findings\n\n### 1. Major: still present\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook leaves a later round whose only major is an earlier one" "$out"
fresh; printf -- '---\nreviewed_sha: 1234567abcdef\nkind: delta-review\nfindings: { major: 1 }\n---\n## Pass 1 findings\n\n### 1. Major: new in the delta\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads a later round's own Pass 1 major" "$out" "records 1 major finding"
fresh; printf -- '---\nreviewed_sha: 1234567abcdef\nfindings: { major: 0, medium: 1 }\n---\n## Pass 1 findings\n\n| D1 | major | pages dropped |\n\n## Pass 2\n\nGraded down myself.\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook counts a Pass 1 major the session graded down alone" "$out" "records 1 major finding"
fresh; printf -- '---\nreviewed_sha: 1234567abcdef\ndepth: deep\nfindings: { major: 1 }\n---\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook asks a deep review for deep mode's Pass 2" "$out" "blind re-review given none of the draft"
contains "unverified-major hook names the file that holds a deep pass's steps" "$out" "references/deep-review.md"
lacks "unverified-major hook does not ask a deep review for one verifier" "$out" "Dispatch \`delivery-skills:refute-verifier\` now"
fresh; printf -- '---\nreviewed_sha: 1234567abcdef\nfindings: { "Major": 2 }\n---\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads a quoted, capitalised count key" "$out" "records 2 major findings"
fresh; printf '%b' "$FM0" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook is silent where no major is recorded" "$out"
fresh; printf '%b' "$FM2" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads a block-form count, in the plural" "$out" "records 2 major findings"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[$VERIFY, W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook is silent where a verifier ran before the write" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read()), $VERIFY]")
empty "unverified-major hook counts a verifier sent after the write" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", \"draft\"), $VERIFY, W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts a verifier between two drafts of one file" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"Refute.\", error=True), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a dispatch a hook refused" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"You are a skeptic: try to refute each finding.\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts another role briefed to refute" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:axis-reviewer\", \"Axis: correctness. Refute nothing.\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count an axis reviewer whose brief says refute" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Check the tests.\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a dispatch briefed for something else" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[$VERIFY, W(\"$OTHER\", \"---\\nreviewed_sha: 1\\nfindings: { major: 0 }\\n---\\n\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not lend one review's verifier to the next" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read()), $VERIFY, W(\"$OTHER\", \"---\\nreviewed_sha: 1\\nfindings: { major: 0 }\\n---\\n\")]")
empty "unverified-major hook counts a verifier sent before the next review's file" "$out"

fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), pid=\"old\"), P(\"Thanks.\", \"p\")]")
empty "unverified-major hook leaves a file an earlier turn wrote" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[E(\"$F\")]")
empty "unverified-major hook leaves a file only edited" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), error=True)]")
empty "unverified-major hook leaves a write that failed" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), side=True)]")
empty "unverified-major hook leaves a subagent's write" "$out"
fresh; printf '%b' "$FM0" > "$F"
out=$(major_run "[W(\"$F\", \"$FM1\")]")
empty "unverified-major hook reads the file as it stands at the stop" "$out"
fresh
out=$(major_run "[W(\"$F\", \"$FM1\")]")
contains "unverified-major hook reads the written text where the file is gone" "$out" "unverified-major"

fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[B(\"cat > $F <<'EOF'\\n\" + open(\"$F\").read() + \"EOF\")]")
contains "unverified-major hook reads a findings file the shell wrote" "$out" "unverified-major"
fresh
# shellcheck disable=SC2016  # literal substitutions for the hook to read, never for this shell to expand
{ printf '%s\n' 'S=$(git rev-parse HEAD); cat > '"$RV"'/review-pr/local/shop/pr-7/r1-${S:0:7}.md <<EOF'; printf '%b' "$FM1"; printf 'EOF\n'; } > "$WORK/major-cmd"
out=$(major_run "[B(open(\"$WORK/major-cmd\").read())]")
# shellcheck disable=SC2016  # the path the hand-back names, matched literally
contains "unverified-major hook reads a heredoc whose file name it cannot settle" "$out" 'r1-${S:0:7}.md'
fresh
# shellcheck disable=SC2016  # literal variables for the hook to read, never for this shell to expand
{ printf '%s\n' 'cat > '"$RV"'/review-pr/local/shop/pr-7/r1-$S.md <<EOF'; printf '%b' "$FM1"; printf 'EOF\n'; } > "$WORK/major-cmd"
out=$(major_run "[B(open(\"$WORK/major-cmd\").read())]")
# shellcheck disable=SC2016  # the path the hand-back names, matched literally
contains "unverified-major hook keeps a bare variable it cannot settle as written" "$out" 'r1-$S.md`'
fresh
# shellcheck disable=SC2016  # literal variables for the hook to read, never for this shell to expand
{ printf '%s\n' 'cat > ~/rv/review-pr/local/shop/pr-7/r1-$S.md <<EOF'; printf '%b' "$FM1"; printf 'EOF\n'; } > "$WORK/major-cmd"
out=$(major_run "[B(open(\"$WORK/major-cmd\").read())]")
contains "unverified-major hook reads a tilde in a path it cannot settle" "$(fwd "$out")" "$(real "$HOME")/rv/review-pr/local/shop/pr-7/r1-\$S.md"
fresh
{ printf '%s\n' 'cat > review-pr/local/shop/pr-7/r1-1234567.md <<EOF'; printf '%b' "$FM1"; printf 'EOF\n'; } > "$WORK/major-cmd"
out=$(major_run "[B(open(\"$WORK/major-cmd\").read())]")
contains "unverified-major hook reads a relative shell write from the session's folder" "$(fwd "$out")" "$(real "$RV")/review-pr/local/shop/pr-7/r1-1234567.md"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[B(\"cat $F\")]")
empty "unverified-major hook leaves a findings file the shell only read" "$out"
fresh; printf '%b' "$FM1" > "$WORK/rv/notes.md"
out=$(major_run "[W(\"$WORK/rv/notes.md\", open(\"$WORK/rv/notes.md\").read())]")
contains "unverified-major hook knows a findings file by its frontmatter wherever it goes" "$out" "unverified-major"
fresh; printf '# Review\n\nFindings: major 1, medium 0, minor 2.\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook reads the count line of a file with no frontmatter" "$out" "records 1 major finding"
fresh; printf '# Review\n\n## Final findings\n\n### 1. Major: pages dropped\n\n### 2. Minor: name\n\n## Notes\n\n### Major: not a finding\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook counts majors headed under the final findings alone" "$out" "records 1 major finding"
fresh; printf '# Review\n\n## Findings\n\n### Major: pages dropped\n\n## Checked and clean\n\n### Major: none\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook counts majors under a section headed Findings where no final one exists" "$out" "records 1 major finding"
fresh; printf '# Review\n\n## Findings\n\n### Major: draft\n\n## Final findings\n\n### Minor: kept\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
empty "unverified-major hook prefers the final findings to a draft headed Findings" "$out"
fresh; printf '# Review\n\n## Final findings\n\n### 1. Minor: name\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
empty "unverified-major hook is silent on a final list with no major heading" "$out"
fresh; printf '# Review\n\nFindings: 0 major, 3 medium, 1 minor.\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
empty "unverified-major hook reads a count line without crossing a comma" "$out"
fresh; printf '# Review\n\n## Final findings\n\n### Major\n\n#### 1. Pages dropped\n\n#### 2. Totals wrong\n\n### Minor\n\n#### 3. Name\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook counts the findings under a heading that is the grade alone" "$out" "records 2 major findings"
fresh; printf '# Notes\n\nmajor: 3\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
empty "unverified-major hook is silent on a file that records no count it can read" "$out"
fresh; printf -- '---\nreviewed_sha: 1\nfindings: none\n---\n## Final findings\n### 1. Major: x\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook takes the frontmatter as the whole answer where it has one" "$out"
fresh; printf '# Review\n\nFindings: 2 Major, 1 Minor.\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook reads a count line whose grade is capitalised" "$out" "records 2 major findings"
fresh; printf '# Review\n\nFindings - Major: 1, Minor: 2\n' > "$RV/review-findings-feat.md"
out=$(major_run "[W(\"$RV/review-findings-feat.md\", open(\"$RV/review-findings-feat.md\").read())]")
contains "unverified-major hook reads a count line that names the grade first" "$out" "records 1 major finding"
fresh; printf '%b' "$FM0" > "$F"; printf '## Pass 1\n\n| # | Grade |\n|---|---|\n| 1 | **Major** |\n' >> "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook counts a capitalised grade in Pass 1's table" "$out" "records 1 major finding"
fresh; printf -- '---\nreviewed_sha: 1\nfindings:\n  major: 1\n---' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads frontmatter that ends the file" "$out" "records 1 major finding"
fresh; printf -- '---\n  # written by hand\nreviewed_sha: 1\nfindings: { major: 1 }\n---\n' > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads frontmatter that opens with an indented line" "$out" "records 1 major finding"
fresh; printf -- '---\nfindings: { major: 1 }\n---\n' > "$RV/notes.md"
out=$(major_run "[W(\"$RV/notes.md\", open(\"$RV/notes.md\").read())]")
empty "unverified-major hook wants both keys of a findings file's frontmatter" "$out"
fresh; printf '# Review\n\nFindings: major 1.\n' > "$RV/review-pr/r1-1234567.md"
out=$(major_run "[W(\"$RV/review-pr/r1-1234567.md\", open(\"$RV/review-pr/r1-1234567.md\").read())]")
contains "unverified-major hook knows a round by its name directly inside review-pr" "$out" "records 1 major finding"

fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"PR 7 at 1234567; report to the path below.\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook counts the verifier by its role under a plugin's name" "$out"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"
out=$(major_run "[A(\"general-purpose\", \"Refute each finding of the review at 1234567.\"), W(\"$OTHER\", open(\"$OTHER\").read()), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook binds a verifier that names the reviewed commit outside the review's span" "$out"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"
out=$(major_run "[W(\"$F\", open(\"$F\").read()), W(\"$OTHER\", open(\"$OTHER\").read()), $VERIFY]")
contains "unverified-major hook ends a review's span at the next review's write" "$out" "r1-1234567.md"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"
out=$(major_run "[W(\"$OTHER\", open(\"$OTHER\").read()), W(\"$F\", open(\"$F\").read()), $VERIFY]")
empty "unverified-major hook opens a review's span at the earlier review's write" "$out"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"
out=$(major_run "[W(\"$F\", \"draft\"), W(\"$OTHER\", open(\"$OTHER\").read()), W(\"$F\", open(\"$F\").read(), result=\"The file $F has been updated successfully.\"), $VERIFY]")
empty "unverified-major hook reads a review's span from its last write" "$out"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM1" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"
major_run "[W(\"$F\", open(\"$F\").read(), pid=\"p1\")]" '"p1"' False s9 >/dev/null
out=$(major_run "[W(\"$OTHER\", open(\"$OTHER\").read(), pid=\"p2\")]" '"p2"' False s9)
contains "unverified-major hook keys the once to the file, not to its count" "$out" "r1-7654321.md"
G="$RV/review-pr/local/shop/pr-7/r2-abcdef1.md"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"; printf '%b' "$FM0" | sed 's/1234567abcdef/abcdef1234567/' > "$G"
out=$(major_run "[W(\"$OTHER\", open(\"$OTHER\").read()), $VERIFY, W(\"$G\", open(\"$G\").read()), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook opens a review's span at the nearest earlier write" "$out" "r1-1234567.md"
fresh; printf '%b' "$FM1" > "$F"; printf '%b' "$FM0" | sed 's/1234567abcdef/7654321fedcba/' > "$OTHER"; printf '%b' "$FM0" | sed 's/1234567abcdef/abcdef1234567/' > "$G"
out=$(major_run "[W(\"$F\", open(\"$F\").read()), W(\"$OTHER\", open(\"$OTHER\").read()), $VERIFY, W(\"$G\", open(\"$G\").read())]")
contains "unverified-major hook ends a review's span at the nearest later write" "$out" "r1-1234567.md"
fresh; printf '%b' "$FM1" > "$F"
major_run "[W(\"$F\", open(\"$F\").read())]" '"p"' False s10 >/dev/null
rm -rf "$MSTATE"; mkdir -p "$MSTATE"
out=$(printf '{"hook_event_name":"Stop","prompt_id":"p","transcript_path":"%s"}' "$WORK/major.jsonl" | TMPDIR="$MSTATE" "$PY" "$MAJOR_HOOK")
empty "unverified-major hook stays silent where the harness names no session" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:refute-verifier\", \"Refute each draft finding.\", side=True), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count a verifier a subagent sent" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:mutation-tester\", \"Falsify the suite's claims by mutating the code.\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook does not count the mutation tester as the second reader" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"general-purpose\", \"Skeptic pass: Refute each Finding below.\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook reads a refuting brief whatever its case" "$out"
for brief in "Act as a skeptic of each finding." "Falsify the draft." "Disprove each claim."; do
  fresh; printf '%b' "$FM1" > "$F"
  out=$(major_run "[A(\"general-purpose\", \"$brief\"), W(\"$F\", open(\"$F\").read())]")
  empty "unverified-major hook counts a brief that reads: $brief" "$out"
done
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:mutation-tester\", \"Mutate.\", bg=\"mt1\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook waits while the mutation tester is still running" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:axis-reviewer\", \"Axis: tests.\", bg=\"ag1\"), W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook waits while a dispatch is still running" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:axis-reviewer\", \"Axis: tests.\", bg=\"ag1\"), N(\"ag1\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook reads a dispatch that reported as finished" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[A(\"delivery-skills:axis-reviewer\", \"Axis: tests.\", result=\"No findings.\\nagentId: ax1 (use SendMessage to continue)\"), W(\"$F\", open(\"$F\").read())]")
contains "unverified-major hook takes a foreground dispatch as finished whatever id its result names" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[P(\"Review.\", \"q\"), W(\"$F\", open(\"$F\").read(), pid=\"q\")]" None)
contains "unverified-major hook reads the turn in file order where the stop names no prompt" "$out" "unverified-major"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), pid=\"q\"), P(\"Thanks.\", \"r\")]" None)
empty "unverified-major hook leaves a write before the last prompt where the stop names none" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[W(\"$F\", open(\"$F\").read(), pid=\"q\"), add({\"type\": \"user\", \"promptId\": \"r\", \"message\": {\"content\": [{\"type\": \"text\", \"text\": \"Thanks.\"}]}})]" None)
empty "unverified-major hook knows a prompt sent as text blocks" "$out"
fresh; printf '%b' "$FM1" > "$F"
out=$(major_run "[P(\"Review PR 7.\", \"q\"), W(\"$F\", open(\"$F\").read(), pid=\"q\"), P(\"Thanks.\", \"r\")]" None)
empty "unverified-major hook takes the last of several prompts where the stop names none" "$out"
fresh; printf '%b' "$FM1" > "$F"
mkdir -p "$WORK/blocked-major" && printf 'x' > "$WORK/blocked-major/delivery-skills-unverified-major"
out=$(MSTATE="$WORK/blocked-major"; major_run "[W(\"$F\", open(\"$F\").read())]")
empty "unverified-major hook says nothing where it cannot record the hand-back" "$out"

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("unverified-major.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the unverified-major hook at the stop" 0 $?

echo
# 20d2. Review-sized hook: review-pr reads a diff inline only under roughly 300
#       changed lines, and a run that counts the source lines alone takes that
#       path for a change far past it. Hands back a review whose findings file,
#       written this turn, reads a diff of more than 360 added plus deleted
#       lines (tests, docs and every file included) with no axis reader
#       dispatched; silent within the limit, where a reader ran, where the file
#       reads less than a diff, where no clone holds the commits, and where the
#       hand-back was already given.
SIZED_HOOK="$ROOT/hooks/review-sized.py"
SR="$WORK/sized-repo"
mkdir -p "$SR"
sgit() { git -C "$SR" -c user.name=t -c user.email=t@example.com "$@"; }
lines() { "$PY" -c 'import sys; print("\n".join("%s %d" % (sys.argv[2], i) for i in range(int(sys.argv[1]))))' "$1" "${2:-line}"; }
sgit init -q
lines 200 old > "$SR/big.txt"
sgit add -A && sgit commit -qm base
BASE=$(sgit rev-parse HEAD)
# $1 = a file name, $2 = its line count: a commit on the base adding that file
sized_commit() { sgit checkout -q --detach "$BASE" && lines "$2" > "$SR/$1" && sgit add -A && sgit commit -qm "$1" && sgit rev-parse HEAD; }
S300=$(sized_commit a.js 300)
S360=$(sized_commit a.js 360)
S361=$(sized_commit a.js 361)
sgit checkout -q --detach "$BASE" && lines 40 > "$SR/src.js" && lines 400 > "$SR/src.test.js" && sgit add -A && sgit commit -qm split
SSPLIT=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$BASE" && lines 200 a > "$SR/a.js" && lines 150 b > "$SR/b.js" && lines 100 c > "$SR/c.js" && lines 50 d > "$SR/d.js" && sgit add -A && sgit commit -qm four
SFOUR=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$BASE" && lines 200 new > "$SR/big.txt" && sgit add -A && sgit commit -qm rewrite
SREWRITE=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$BASE" && sgit mv big.txt moved.txt && sgit commit -qm rename
SRENAME=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$BASE" && lines 440 > "$SR/f.js" && sgit add -A && sgit commit -qm first
CH1=$(sgit rev-parse HEAD)
lines 10 > "$SR/g.js" && sgit add -A && sgit commit -qm second
CH2=$(sgit rev-parse HEAD)
sgit update-ref refs/remotes/origin/main "$BASE"
sgit checkout -q --detach "$BASE" && lines 50 > "$SR/o.js" && sgit add -A && sgit commit -qm old
OLD=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$BASE" && lines 1000 > "$SR/trunk.js" && sgit add -A && sgit commit -qm trunk
TRUNK=$(sgit rev-parse HEAD)
sgit checkout -q --detach "$OLD" && sgit merge -q --no-edit "$TRUNK" && lines 20 > "$SR/n.js" && sgit add -A && sgit commit -qm new
NEW=$(sgit rev-parse HEAD)
sgit update-ref refs/remotes/origin/trunk "$TRUNK"
sgit checkout -q --detach "$BASE" && lines 400 > "$SR/t.js" && printf '\000\001\002' > "$SR/img.bin" && sgit add -A && sgit commit -qm binary
SBINARY=$(sgit rev-parse HEAD)
BASE_7=$(printf %s "$BASE" | cut -c1-7)
CH1_7=$(printf %s "$CH1" | cut -c1-7)
CH2_7=$(printf %s "$CH2" | cut -c1-7)
NEW_7=$(printf %s "$NEW" | cut -c1-7)
OLD_7=$(printf %s "$OLD" | cut -c1-7)
SSPLIT_7=$(printf %s "$SSPLIT" | cut -c1-7)

# A setup call that failed leaves its commit at the base or at its parent, and every row built on it then reads an empty diff.
setup_failed=0
for built in "$S300" "$S360" "$S361" "$SSPLIT" "$SFOUR" "$SREWRITE" "$SRENAME" "$CH1" "$CH2" "$OLD" "$TRUNK" "$SBINARY"; do
  if [ -z "$built" ] || [ "$built" = "$BASE" ]; then setup_failed=1; fi
done
if [ "$NEW" = "$OLD" ] || [ "$CH2" = "$CH1" ]; then setup_failed=1; fi
sgit rev-parse -q --verify "$NEW^1^2" >/dev/null || setup_failed=1
check "review-sized hook rows start from every commit they name" 0 "$setup_failed"

# $1 = kind, $2 = scope, $3 = the reviewed commit, $4 = the merge base (none where empty), $5 = the base (main)
sized_file() {
  printf -- '---\nrepo: local/shop\nbase: %s\nkind: %s\nscope: %s\nreviewed_sha: %s\n' "${5:-main}" "$1" "$2" "$3"
  [ -n "$4" ] && printf 'merge_base: %s\n' "$4"
  printf 'findings: { major: 0, medium: 1, minor: 0 }\n---\n# Review\n'
}
sized_run() { MAJOR_RUN_HOOK="$SIZED_HOOK" RECORD_CWD="${SIZED_CWD:-$SR}" major_run "$@"; }
WRITES="[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read())]"

printf '' | "$PY" "$SIZED_HOOK" >/dev/null 2>&1
check "review-sized hook fails open on empty stdin" 0 $?

fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "$WRITES")
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; o = json.load(sys.stdin)["hookSpecificOutput"]; print(o["hookEventName"], o["additionalContext"])' 2>/dev/null)
check "review-sized hook hands back as the Stop hook's additional context" 0 $?
contains "review-sized hook names itself" "$msg" "Stop review-sized:"
contains "review-sized hook says no reader completed" "$msg" "no axis reader completed"
contains "review-sized hook names the findings file" "$(fwd "$msg")" "$(real "$RV")/review-pr/local/shop/pr-7/r1-1234567.md"
contains "review-sized hook counts the source, the test and nothing left out" "$msg" "a change of 440 changed lines"
contains "review-sized hook names the diff it counted" "$msg" "$BASE_7..$SSPLIT_7"
# shellcheck disable=SC2016  # the hand-back's own backticks, matched literally
contains "review-sized hook names the largest file first" "$msg" '`src.test.js` 400; `src.js` 40'
fresh; sized_file review full "$SFOUR" "$BASE" > "$F"
out=$(sized_run "$WRITES")
# shellcheck disable=SC2016  # the hand-back's own backticks, matched literally
contains "review-sized hook names the three largest files" "$out" '`a.js` 200; `b.js` 150; `c.js` 100'
lacks "review-sized hook leaves the fourth file out" "$out" 'd.js'
contains "review-sized hook states the skill's threshold" "$msg" "roughly under 300 changed lines"
# shellcheck disable=SC2016  # the hand-back's own backticks, matched literally
contains "review-sized hook names the reviewed commit" "$msg" "(\`$SSPLIT_7\`)"
contains "review-sized hook names the readers to dispatch" "$msg" "Dispatch the single-axis readers"
contains "review-sized hook lets a requester's instruction stand" "$msg" "the requester told you to review this inline"
contains "review-sized hook lets generated files be named and subtracted" "$msg" "generated, lock or vendored"
contains "review-sized hook has the excluded files and the count left written into the findings file" "$msg" "into the findings file itself, where the requester reads"
contains "review-sized hook keeps tests, docs and source in the count" "$msg" "Tests, docs and source never qualify"
out=$(sized_run "$WRITES")
empty "review-sized hook hands a file back once in a conversation" "$out"
sized_file review full "$SSPLIT" "$BASE" > "$OTHER"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read()), W(\"$OTHER\", open(\"$OTHER\").read())]")
contains "review-sized hook hands back a second file of the turn once the first was handed back" "$(fwd "$out")" "pr-6/r1-7654321.md"
out=$(sized_run "$WRITES" '"p"' False s2)
contains "review-sized hook keys the once to the conversation" "$out" "review-sized"

fresh; sized_file review full "$S360" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook speaks only past a fifth over the threshold, not at it" "$out"
fresh; sized_file review full "$S361" "$BASE" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook speaks one line past a fifth over the threshold" "$out" "361 changed lines"
fresh; sized_file review full "$S300" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a diff at the threshold to the skill's own rule" "$out"

fresh; sized_file review full "$SREWRITE" "$BASE" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook counts the deleted lines with the added" "$out" "400 changed lines"
fresh; sized_file review full "$SRENAME" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook reads a rename as a rename" "$out"
printf '[diff]\n\trenames = false\n' > "$HOME/.gitconfig"
out=$(sized_run "$WRITES")
rm "$HOME/.gitconfig"
empty "review-sized hook reads a rename as a rename whatever the user's git config says" "$out"

fresh; sized_file review full "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook counts a full review from its merge base" "$out" "450 changed lines"
fresh; sized_file delta-review "$CH1_7..$CH2_7" "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook counts a later round by the range it reviewed" "$out"
fresh; sized_file delta-review "$BASE_7..$CH2_7" "$CH2" "$CH1" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook reads a range the file names over its merge base" "$out" "450 changed lines"
fresh; sized_file review "src/" "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a review scoped to an area, which reads less than the diff" "$out"
fresh; sized_file review "$BASE_7..$CH2_7 only the tests" "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves an area scope that merely begins with a range" "$out"
fresh; sized_file review full "$CH2" "${BASE}zz" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook counts against the base branch where the merge base is not a commit" "$out" "main...$CH2_7"
fresh; sized_file review full "$(printf %s "$CH2" | tr a-f A-F)" "$(printf %s "$BASE" | tr a-f A-F)" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook reads commits written in capitals" "$out" "450 changed lines"
fresh; sized_file delta-review "$(printf %s "$BASE_7..$CH2_7" | tr a-f A-F)" "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook reads a range written in capitals" "$out" "450 changed lines"
fresh; sized_file review "src/" "$CH2" "$BASE" > "$F"; sized_file review full "$SSPLIT" "$BASE" > "$OTHER"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), W(\"$F\", open(\"$F\").read()), W(\"$OTHER\", open(\"$OTHER\").read())]")
contains "review-sized hook goes on to the next file of the turn where one reads less than a diff" "$(fwd "$out")" "pr-6/r1-7654321.md"
fresh; sized_file disposition full "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a file that is not a review" "$out"
fresh; sized_file review full "$CH2" "" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook counts against the base branch where the file names no merge base" "$out" "main...$CH2_7"
fresh; sized_file review full "$CH2" "" refs/heads/main > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook reads a base written as a ref" "$out" "main...$CH2_7"
fresh; sized_file delta-review "$OLD_7..$NEW_7" "$NEW" "$OLD" trunk > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook does not count the base branch a round merged in as the round's delta" "$out"
fresh; sized_file delta-review "$BASE_7..$NEW_7" "$NEW" "$OLD" trunk > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a range whose ends sit on different merge bases, which is review-pr's replay" "$out"
touch "$SR/$CH2_7"
fresh; sized_file delta-review "$BASE_7..$CH2_7" "$CH2" "$BASE" > "$F"
out=$(sized_run "$WRITES")
rm "$SR/$CH2_7"
contains "review-sized hook counts where a file in the clone is named like a short commit" "$out" "450 changed lines"
fresh; sized_file review full "$SBINARY" "$BASE" > "$F"
out=$(sized_run "$WRITES")
contains "review-sized hook counts a text change with a binary file beside it" "$out" "400 changed lines"
fresh; sized_file delta-review "$BASE_7..$CH2_7" "$CH2" "$BASE" null > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a range whose base is null, which has no merge base to share" "$out"
fresh; sized_file delta-review "$BASE_7..$CH2_7" "$CH2" "$BASE" nobranch > "$F"
out=$(sized_run "$WRITES")
empty "review-sized hook leaves a range whose base branch the clone lacks" "$out"

fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:axis-reviewer\", \"Review the correctness axis at $SSPLIT_7.\"), W(\"$F\", open(\"$F\").read())]")
empty "review-sized hook leaves a review whose readers were dispatched" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"Explore\", \"Find where the cart total is computed.\"), W(\"$F\", open(\"$F\").read())]")
contains "review-sized hook does not count a helper agent that reviews nothing as a reader" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"general-purpose\", \"Review the change at $SSPLIT_7 for correctness.\"), W(\"$F\", open(\"$F\").read())]")
empty "review-sized hook counts a general agent whose brief names the reviewed commit as a reader" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:mutation-tester\", \"Mutate at $SSPLIT_7.\"), W(\"$F\", open(\"$F\").read())]")
contains "review-sized hook does not count the mutation tester as a reader" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:refute-verifier\", \"Refute each finding at $SSPLIT_7.\"), W(\"$F\", open(\"$F\").read())]")
contains "review-sized hook does not count the verifier as a reader" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:axis-reviewer\", \"Review at $SSPLIT_7.\", bg=\"ag1\"), N(\"ag1\", \"failed\"), W(\"$F\", open(\"$F\").read())]")
contains "review-sized hook does not count a reader whose run failed" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:axis-reviewer\", \"Review at $SSPLIT_7.\", bg=\"ag2\"), W(\"$F\", open(\"$F\").read())]")
empty "review-sized hook counts a reader still running" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), A(\"delivery-skills:axis-reviewer\", \"Review the other change at abcdef1.\"), W(\"$F\", open(\"$F\").read())]")
empty "review-sized hook counts a reader whose brief names no commit but sits in the review's span" "$out"

fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(RECORD_PROMPT_CWD="$SR" SIZED_CWD="$WORK" sized_run "$WRITES")
contains "review-sized hook goes on to an earlier folder of the conversation where the latest cannot diff it" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(GIT_DIR="$WORK/no-such-git-dir" GIT_WORK_TREE="$WORK" sized_run "$WRITES")
contains "review-sized hook counts in the clone whatever git environment it inherits" "$out" "440 changed lines"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(NOSKILL=1 sized_run "$WRITES")
empty "review-sized hook leaves a findings-shaped file written outside any review" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "[P(\"Review PR 7.\", \"p\"), E(\"$F\")]")
empty "review-sized hook leaves a findings file only edited" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(sized_run "$WRITES" '"p"' False s5)
out=$(printf '{"hook_event_name":"Stop","prompt_id":"p","transcript_path":"%s"}' "$WORK/major.jsonl" | TMPDIR="$WORK/major-state" "$PY" "$SIZED_HOOK")
empty "review-sized hook says nothing where the harness names no session" "$out"
fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
mkdir -p "$WORK/blocked-sized" && printf 'x' > "$WORK/blocked-sized/delivery-skills-review-sized"
out=$(MSTATE="$WORK/blocked-sized"; sized_run "$WRITES")
empty "review-sized hook says nothing where it cannot record the hand-back" "$out"

fresh; sized_file review full "$SSPLIT" "$BASE" > "$F"
out=$(SIZED_CWD="$WORK" sized_run "$WRITES" '"p"' False s7)
out=$(printf '{"session_id":"s7","prompt_id":"p","transcript_path":"%s","cwd":"%s"}' "$WORK/major.jsonl" "$SR" | TMPDIR="$WORK/major-state" "$PY" "$SIZED_HOOK")
contains "review-sized hook counts in the folder the stop names where the conversation's own cannot diff it" "$out" "440 changed lines"

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("review-sized.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the review-sized hook at the stop" 0 $?

echo
# 20e. Findings-folder hook: review-pr's findings folder is a chain of
#      fallbacks, and a path composed from the familiar link passes over the
#      variable a user set to move the reviews. Stops once a new findings file
#      headed for a later link's folder while an earlier link is set, naming
#      the folder the chain resolves to; silent inside it, outside the chain,
#      on an existing file, and on a path it cannot settle.
FOLDER_HOOK="$ROOT/hooks/findings-folder.py"
DENY='"permissionDecision": "deny"'
FB="$WORK/fb"
folder_run() { # $1 = tool, $2 = path or command, $3.. = NAME=value pairs for the hook's environment
  tool=$1 arg=$2
  shift 2
  "$PY" -c 'import json, sys
key = "file_path" if sys.argv[1] == "Write" else "command"
print(json.dumps({"session_id": sys.argv[3], "cwd": sys.argv[4], "tool_name": sys.argv[1],
                  "tool_input": {key: sys.argv[2], "content": "x"}}))' "$tool" "$arg" "${SID:-f1}" "$FB/clone" \
    | env -u DELIVERY_SKILLS_REVIEW_DIR -u XDG_STATE_HOME HOME="$FB/home" TMPDIR="${FSTATE:-$FB/tmp}" "$@" "$PY" "$FOLDER_HOOK"
}
ffresh() { rm -rf "$FB"; mkdir -p "$FB/home" "$FB/state" "$FB/reviews" "$FB/clone" "$FB/tmp"; }
SET="DELIVERY_SKILLS_REVIEW_DIR=$FB/reviews"
XDG="XDG_STATE_HOME=$FB/state"
LATER="$FB/state/delivery-skills/review-pr/local/shop/pr-7/r1-1234567.md"
DEFAULT="$FB/home/.local/state/delivery-skills/review-pr/local/shop/pr-7/r1-1234567.md"

printf '' | "$PY" "$FOLDER_HOOK" >/dev/null 2>&1
check "findings-folder hook fails open on empty stdin" 0 $?
ffresh
out=$(folder_run Write "$LATER" "$SET" "$XDG")
contains "findings-folder hook stops a findings file headed past a set override" "$out" "$DENY"
reason=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["permissionDecisionReason"])')
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "findings-folder hook names the variable passed over" "$reason" '`DELIVERY_SKILLS_REVIEW_DIR` is set'
contains "findings-folder hook names the link the path took" "$reason" "in \`XDG_STATE_HOME\`'s"
contains "findings-folder hook names the folder the file belongs in" "$(fwd "$reason")" "Write the file in \`$(real "$FB")/reviews/local/shop/pr-7\` instead"
contains "findings-folder hook lets a path the requester named through" "$reason" "send the same write again"
SID=f0 folder_run Write "$LATER" "$SET" "$XDG" >/dev/null
check "findings-folder hook exits 0 with its stop, as the harness reads a hook's JSON only then" 0 $?
out=$(folder_run Write "$LATER" "$SET" "$XDG")
empty "findings-folder hook stops a file once in a conversation" "$out"
out=$(SID=f2 folder_run Write "$LATER" "$SET" "$XDG")
contains "findings-folder hook keys the once to the conversation" "$out" "$DENY"
ffresh
out=$(folder_run Write "$FB/reviews/local/shop/pr-7/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook is silent inside the folder the chain resolves to" "$out"
out=$(folder_run Write "$DEFAULT" "$XDG")
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "findings-folder hook stops the default folder while XDG_STATE_HOME is set" "$out" '`XDG_STATE_HOME` is set'
ffresh
out=$(folder_run Write "$DEFAULT")
empty "findings-folder hook is silent on the default folder with nothing set" "$out"
folder_run Write "$DEFAULT" >/dev/null
check "findings-folder hook exits 0 where it lets a write through" 0 $?
out=$(folder_run Write "$DEFAULT" "DELIVERY_SKILLS_REVIEW_DIR=" "XDG_STATE_HOME=")
empty "findings-folder hook reads a variable set empty as unset" "$out"
out=$(folder_run Write "$DEFAULT" "DELIVERY_SKILLS_REVIEW_DIR=$FB/home/.local/state/delivery-skills/review-pr/mine")
contains "findings-folder hook stops the default folder outside an override nested in it" "$out" "$DENY"
ffresh
out=$(folder_run Write "$FB/home/.local/state/delivery-skills/review-pr/mine/r1-1234567.md" "DELIVERY_SKILLS_REVIEW_DIR=$FB/home/.local/state/delivery-skills/review-pr/mine")
empty "findings-folder hook is silent inside an override nested in the default folder" "$out"
mkdir -p "$(dirname "$LATER")" && printf 'old\n' > "$LATER"
out=$(folder_run Write "$LATER" "$SET" "$XDG")
empty "findings-folder hook leaves an existing round being rewritten" "$out"
out=$(folder_run Write "$FB/state/delivery-skills/review-pr/local/shop/pr-7/notes.txt" "$SET" "$XDG")
empty "findings-folder hook leaves a file that is not Markdown" "$out"
out=$(folder_run Write "$FB/clone/review-findings-feat.md" "$SET" "$XDG")
empty "findings-folder hook leaves the clone-root fallback" "$out"
out=$(folder_run Write "relative/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a Write path that is not absolute" "$out"
mkdir -p "$(dirname "$LATER")"
out=$(cd "$FB/state/delivery-skills" && folder_run Write "review-pr/local/shop/pr-7/r1-7654321.md" "$SET" "$XDG")
empty "findings-folder hook does not read a relative Write path from its own folder" "$out"
out=$(folder_run Edit "$LATER.new.md" "$SET" "$XDG")
empty "findings-folder hook leaves a tool it does not read" "$out"

ffresh
out=$(folder_run Bash "D=\"\${XDG_STATE_HOME:-\$HOME/.local/state}/delivery-skills/review-pr/local/shop/pr-7\"; mkdir -p \"\$D\" && cat > \"\$D/r1-1234567.md\" <<'EOF'
---
reviewed_sha: 1
---
EOF" "$SET" "$XDG")
contains "findings-folder hook stops a heredoc whose path the command assigns" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cat /tmp/x.md | tee -a $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a tee into the passed-over folder" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/x.md ~/.local/state/delivery-skills/review-pr/local/shop/pr-7/r1-1234567.md" "$XDG")
contains "findings-folder hook stops a copy to a home-relative path" "$out" "$DENY"
ffresh
mkdir -p "$(dirname "$LATER")"
out=$(folder_run Bash "mv /tmp/r1-1234567.md $(dirname "$LATER")" "$SET" "$XDG")
contains "findings-folder hook stops a move into the passed-over folder by name" "$out" "$DENY"
ffresh
mkdir -p "$FB/state/delivery-skills"
out=$(folder_run Bash "cd $FB/state/delivery-skills && printf x > review-pr/a/r1-1234567.md" "$SET" "$XDG")
contains "findings-folder hook resolves a relative path after cd" "$out" "$DENY"
ffresh
out=$(folder_run Bash "printf x > \"\$NOT_SET/delivery-skills/review-pr/a/r1-1234567.md\"" "$SET" "$XDG")
empty "findings-folder hook leaves a path holding a variable it cannot settle" "$out"
out=$(folder_run Bash "echo \"cat > $LATER\"" "$SET" "$XDG")
empty "findings-folder hook leaves a redirect inside quotes" "$out"
out=$(folder_run Bash "cat > \"\${DELIVERY_SKILLS_REVIEW_DIR:-\$HOME/.local/state/delivery-skills/review-pr}/a/r1-1234567.md\" <<'EOF'

EOF" "$SET" "$XDG")
empty "findings-folder hook is silent on a path built from the chain itself" "$out"

ffresh
out=$(folder_run Bash "R=\"\$DELIVERY_SKILLS_REVIEW_DIR\"; [ -n \"\$R\" ] || R=\"\$HOME/.local/state/delivery-skills/review-pr\"
cat > \"\$R/a/r1-1234567.md\" <<'EOF'

EOF" "$SET" "$XDG")
empty "findings-folder hook leaves a path assigned only under a condition" "$out"
out=$(folder_run Bash "R=\$HOME/.local/state/delivery-skills/review-pr; if [ -n \"\$DELIVERY_SKILLS_REVIEW_DIR\" ]; then R=\$DELIVERY_SKILLS_REVIEW_DIR; fi; printf x > \$R/a/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a path an if may reassign" "$out"
out=$(folder_run Bash "D=$(dirname "$LATER") && mkdir -p \$D && F=\$D/r1-1234567.md && cat > \$F <<'EOF'

EOF" "$SET" "$XDG")
contains "findings-folder hook reads an assignment the write's own && chain runs" "$out" "$DENY"
ffresh
out=$(folder_run Bash "# not: cat > $LATER
printf x > $FB/reviews/a/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook reads no write in a comment" "$out"
out=$(folder_run Bash "mkdir -p $(dirname "$LATER") && cp /tmp/r1-1234567.md $(dirname "$LATER")" "$SET" "$XDG")
contains "findings-folder hook stops a copy into a folder the command makes" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/r1-1234567.md $(dirname "$LATER")/" "$SET" "$XDG")
contains "findings-folder hook stops a copy into a folder named with a slash" "$out" "$DENY"
ffresh
out=$(folder_run Bash "printf x > \"\${XDG_STATE_HOME:-\${HOME}/.local/state}/delivery-skills/review-pr/a/r1-1234567.md\"" "$SET" "$XDG")
contains "findings-folder hook reads a default that holds braces of its own" "$out" "$DENY"
ffresh
out=$(folder_run Bash "printf x &> $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a write through &>" "$out" "$DENY"
stop_line "findings-folder hook" "$out" "$NEEDED"
ffresh
out=$(folder_run Bash "printf x 2>&1 > $LATER" "$SET" "$XDG")
contains "findings-folder hook reads the file past a duplicated descriptor" "$out" "$DENY"
ffresh
SECOND="$(dirname "$LATER")/r2-7654321.md"
folder_run Write "$LATER" "$SET" "$XDG" >/dev/null
out=$(folder_run Bash "cp /tmp/a $LATER; cp /tmp/b $SECOND" "$SET" "$XDG")
contains "findings-folder hook stops a second new file in a call whose first it stopped" "$out" "r2-7654321.md"
ffresh
mkdir -p "$(dirname "$LATER")"
# shellcheck disable=SC2016  # a literal $PWD for the hook to read, never for this shell to expand
out=$(cd "$FB" && "$PY" -c 'import json, sys
print(json.dumps({"session_id": "f9", "cwd": sys.argv[1], "tool_name": "Bash", "tool_input": {"command": "printf x > \"$PWD/r1-1234567.md\""}}))' "$(dirname "$LATER")" \
  | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK")
contains "findings-folder hook reads PWD as the session's folder" "$out" "$DENY"
ffresh
mkdir -p "$(dirname "$LATER")" && printf 'old\n' > "$(dirname "$LATER")/r1-0000000.md"
out=$(folder_run Bash "mv $(dirname "$LATER")/r1-0000000.md $LATER" "$SET" "$XDG")
empty "findings-folder hook leaves a round renamed within its folder" "$out"
out=$(folder_run Bash "mv /tmp/r1-0000000.md $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a round moved in from elsewhere" "$out" "$DENY"
ffresh
mkdir -p "$FB/tmp/old" && printf 'old\n' > "$FB/tmp/old/r1-0000000.md"
out=$(folder_run Bash "mv $FB/tmp/old/r1-0000000.md $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a round moved in from a folder outside the chain" "$out" "$DENY"
ffresh
folder_run Write "$LATER" "$SET" "$XDG" >/dev/null
out=$(printf '{"session_id":"f1","agent_id":"a1","cwd":"%s","tool_name":"Write","tool_input":{"file_path":"%s"}}' "$FB/clone" "$LATER" \
  | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK")
contains "findings-folder hook keys the once to the subagent apart from the main thread" "$out" "$DENY"
printf '{"session_id":"f1","agent_id":"a2","cwd":"%s","tool_name":"Write","tool_input":{"file_path":"%s"}}' "$FB/clone" "$LATER" \
  | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK" >/dev/null
out=$(printf '{"session_id":"f1","agent_id":"a3","cwd":"%s","tool_name":"Write","tool_input":{"file_path":"%s"}}' "$FB/clone" "$LATER" \
  | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK")
contains "findings-folder hook keys the once to each subagent apart" "$out" "$DENY"
ffresh
out=$(folder_run Write "$(dirname "$LATER")/notes.md" "$SET" "$XDG")
empty "findings-folder hook leaves a Markdown file that is no findings file" "$out"
out=$(folder_run Bash "printf x > \"~/.local/state/delivery-skills/review-pr/a/r1-1234567.md\"" "$XDG")
empty "findings-folder hook leaves a quoted tilde the shell keeps literal" "$out"
out=$(folder_run Write "$DEFAULT" "DELIVERY_SKILLS_REVIEW_DIR=~/Reviews")
reason=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["permissionDecisionReason"])' 2>/dev/null)
contains "findings-folder hook reads a tilde in the variable from the home folder" "$(fwd "$reason")" "the chain resolves to \`$(real "$FB/home")/Reviews\`"
ffresh
out=$(folder_run Bash "printf x 1> $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a write through a numbered descriptor" "$out" "$DENY"
ffresh
out=$(folder_run Bash "install -m 644 /tmp/x.md $LATER" "$SET" "$XDG")
contains "findings-folder hook stops an install into the passed-over folder" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/x.md $LATER 2>/dev/null" "$SET" "$XDG")
contains "findings-folder hook reads a copy's destination past a redirect after it" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/x.md \"$LATER\"" "$SET" "$XDG")
contains "findings-folder hook reads a quoted copy destination" "$out" "$DENY"
ffresh
out=$(folder_run Bash "printf x | tee $LATER" "$SET" "$XDG")
contains "findings-folder hook stops a tee with no flag" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp --version; cp /tmp/x.md $LATER" "$SET" "$XDG")
contains "findings-folder hook reads a copy after one that names no destination" "$out" "$DENY"
ffresh
out=$(folder_run Bash "# write the round
printf x > $LATER" "$SET" "$XDG")
contains "findings-folder hook reads a write after a comment line" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/x.md $FB/reviews/a/r1-1234567.md
echo $LATER" "$SET" "$XDG")
empty "findings-folder hook ends a copy's words at its line's end" "$out"
out=$(folder_run Bash "[ -d /nope ] || R=$(dirname "$LATER") && printf x > \$R/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a path assigned only after ||" "$out"
out=$(folder_run Bash "if [ -d /nope ]; then :; else R=$(dirname "$LATER"); fi; printf x > \$R/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a path assigned only under else" "$out"
out=$(folder_run Bash "[ -d /nope ] && R=$(dirname "$LATER") || printf x > \$R/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a write the || after an assignment runs without it" "$out"
mkdir -p "$(dirname "$LATER")"
out=$(cd "$(dirname "$LATER")" && folder_run Bash "cd \$NOPE && printf x > r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a relative write after a cd it cannot follow" "$out"
ffresh
out=$(folder_run Bash "cd \$NOPE && printf x > $LATER" "$SET" "$XDG")
contains "findings-folder hook reads an absolute write after a cd it cannot follow" "$out" "$DENY"
out=$(folder_run Bash "for x in 1; do R=$(dirname "$LATER"); done; printf x > \$R/r1-1234567.md" "$SET" "$XDG")
empty "findings-folder hook leaves a path assigned only inside a loop" "$out"
out=$(folder_run Write "$(dirname "$LATER")/old-review-findings-1.md" "$SET" "$XDG")
empty "findings-folder hook leaves a name that only ends like the fallback's" "$out"
out=$(folder_run Bash "printf x > \"\${NOT_SET:-$FB/state}/delivery-skills/review-pr/a/r1-1234567.md\"" "$SET" "$XDG")
contains "findings-folder hook reads a default the shell falls back to" "$out" "$DENY"
ffresh
out=$(folder_run Bash "cp /tmp/x.md \$XDG_STATE_HOME/delivery-skills/review-pr/a/r1-1234567.md" "$SET" "$XDG")
contains "findings-folder hook reads a bare variable from the environment" "$out" "$DENY"
ffresh
out=$(folder_run Write "$(dirname "$LATER")/r1-1234567.MD" "$SET" "$XDG")
contains "findings-folder hook knows a round named in capitals" "$out" "$DENY"
ffresh
out=$(folder_run Write "$(dirname "$LATER")/Review-Findings-feat.md" "$SET" "$XDG")
contains "findings-folder hook knows the fallback's name in capitals" "$out" "$DENY"
ffresh
out=$(folder_run Write "$DEFAULT" "DELIVERY_SKILLS_REVIEW_DIR=rel-reviews")
empty "findings-folder hook names nothing where the variable is a relative path" "$out"
out=$(folder_run Write "$DEFAULT" "XDG_STATE_HOME=rel-state")
empty "findings-folder hook leaves out a relative XDG_STATE_HOME" "$out"
if [ "$(uname)" = Darwin ]; then
  ffresh
  mkdir -p "$FB/home/.local/state/delivery-skills/review-pr/Mine"
  out=$(folder_run Write "$FB/home/.local/state/delivery-skills/review-pr/mine/r1-1234567.md" "DELIVERY_SKILLS_REVIEW_DIR=$FB/home/.local/state/delivery-skills/review-pr/Mine")
  empty "findings-folder hook compares paths as macOS's disk does, ignoring case" "$out"
fi

ffresh
out=$(printf '{"tool_name":"Write","tool_input":{"file_path":"%s"}}' "$LATER" | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK")
empty "findings-folder hook is silent where the harness names no session" "$out"
printf '{"tool_name":"Write","tool_input":{"file_path":"%s"}}' "$LATER" | env HOME="$FB/home" "$SET" "$XDG" TMPDIR="$FB/tmp" "$PY" "$FOLDER_HOOK" >/dev/null
check "findings-folder hook exits 0 where the harness names no session" 0 $?
mkdir -p "$FB/blocked" && printf 'x' > "$FB/blocked/delivery-skills-findings-folder"
out=$(FSTATE="$FB/blocked" folder_run Write "$LATER" "$SET" "$XDG")
empty "findings-folder hook does not stop a write whose stop it cannot record" "$out"
out=$(printf 'not json' | "$PY" "$FOLDER_HOOK")
check "findings-folder hook exits 0 on garbage stdin" 0 $?

for tool in Write Bash; do
  "$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    if any("findings-folder.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], sys.argv[2]) else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$tool"
  check "registration routes $tool to the findings-folder hook" 0 $?
done

echo
GATE_HOOK="$ROOT/hooks/skill-gate.py"
GSTATE="$WORK/gate-state"
mkdir -p "$GSTATE"

# The hook reads the memory directory from its environment and the settings
# files it can reach, so each run starts from none of the operator's.
gate_hook_raw() { # $@ = NAME=value pairs added to the hook's environment
  env -u CLAUDE_CONFIG_DIR -u CLAUDE_CODE_REMOTE_MEMORY_DIR -u CLAUDE_COWORK_MEMORY_PATH_OVERRIDE \
    -u CLAUDE_PROJECT_DIR HOME="$WORK/home" USERPROFILE="$WORK/home" TMPDIR="$GSTATE" "$@" "$PY" "$GATE_HOOK"
}

# The first stop's list of acts ahead names every gated skill, so a check that a
# skill is named reads the stop without it; the rows that test the list read
# gate_hook_raw.
gate_hook() {
  gate_out=$(gate_hook_raw "$@")
  gate_status=$?
  printf '%s' "$gate_out" | "$PY" -c 'import json, sys
out = sys.stdin.read()
try:
    shown = json.loads(out)
    deny = shown["hookSpecificOutput"]
    deny["permissionDecisionReason"] = deny["permissionDecisionReason"].split(" The gate also stops these", 1)[0]
    out = json.dumps(shown)
except (ValueError, KeyError, TypeError):
    pass
sys.stdout.write(out)'
  return $gate_status
}

gate_payload() { # $1 = tool, $2 = session, $3 = agent id ('' = main thread), $4 = transcript, $5 = command or path, $6 = tool use id (optional)
  "$PY" -c 'import json, sys
tool, session, agent, transcript, value = sys.argv[1:6]
key = {"Bash": "command", "Write": "file_path", "Edit": "file_path", "Agent": "prompt", "Task": "prompt"}[tool]
p = {"hook_event_name": "PreToolUse", "session_id": session, "transcript_path": transcript,
     "tool_name": tool, "tool_input": {key: value}}
if agent:
    p["agent_id"] = agent
if len(sys.argv) > 6:
    p["tool_use_id"] = sys.argv[6]
print(json.dumps(p))' "$@"
}

gate() { gate_payload "$@" | gate_hook; }

skill_call() { # $1 = skill; one transcript line holding a Skill tool call
  printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"delivery-skills:%s"}}]}}\n' "$1"
}

reason_of() { printf '%s' "$1" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["permissionDecisionReason"])' 2>/dev/null; }

stop_result() { # $1 = tool use id, $2 = the reason the session was shown for that call
  "$PY" -c 'import json, sys
print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": sys.argv[1],
      "is_error": True, "content": "PreToolUse:Agent hook error: " + sys.argv[2]}]}}))' "$1" "$2"
}

call_line() { # $1 = assistant message id, $2 = tool use id; the transcript line holding that call
  printf '{"type":"assistant","message":{"id":"%s","content":[{"type":"tool_use","id":"%s","name":"Agent","input":{}}]}}\n' "$1" "$2"
}

# The harness writes a record of each request to the model before the
# response it brings, so a call's retry, made in a later response, follows
# one; the calls of one message do not.
request_line() { printf '{"type":"api-request","querySource":"repl_main_thread"}\n'; }

DENY='"permissionDecision": "deny"'
MEM="$WORK/home/.claude/projects/-work-repo/memory"
printf '{"type":"user","message":{"content":"ship it"}}\n' > "$WORK/t-none.jsonl"
skill_call writing-commit-messages > "$WORK/t-commit.jsonl"
printf '{"type":"user","message":{"content":"<command-name>/delivery-skills:writing-commit-messages</command-name>"}}\n' > "$WORK/t-slash.jsonl"
printf '{"type":"user","message":{"content":"Call the Skill tool with delivery-skills:writing-commit-messages"}}\n' > "$WORK/t-prose.jsonl"

# 21. Skill gate: an act the session chose on its own is stopped once until the
#     skill that owns it is loaded, and never twice - a second stop on the same
#     act is a block.
printf '' | TMPDIR="$GSTATE" "$PY" "$GATE_HOOK"
check "skill gate fails open on empty stdin" 0 $?

out=$(gate Bash g1 '' "$WORK/t-none.jsonl" 'git commit -m x')
check "skill gate exits 0 when it stops" 0 $?
contains "skill gate stops a commit with no load in the transcript" "$out" "$DENY"
contains "skill gate names the commit's skill" "$out" "delivery-skills:writing-commit-messages"
contains "skill gate's reason opens by saying it is no error" "$out" "Not an error"
contains "skill gate tells the person watching that its stop is a pause" "$out" "\"systemMessage\": \"delivery-skills paused this commit so the session can load \`writing-commit-messages\` first"
stop_line "skill gate" "$out" "$NEEDED"
out=$(gate Bash g1 '' "$WORK/t-none.jsonl" 'git commit -m x')
empty "skill gate stands aside on the retry of a stopped act" "$out"

# A conversation's first shown stop names the other acts the gate stops, so the
# session can load their skills in the same step instead of meeting the gate again.
out=$(gate_payload Agent g1a '' "$WORK/t-none.jsonl" 'review the diff' toolu_g1a1 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate's first stop names the other acts with their skills" "$(reason_of "$out")" "The gate also stops these, once each until its skill loads: a commit (\`delivery-skills:writing-commit-messages\`); a pull request (\`delivery-skills:writing-pr-descriptions\`); a memory write (\`delivery-skills:maintaining-project-memory\`). Load now"
lacks "skill gate's first stop leaves the stopped act out of the list" "$(reason_of "$out")" "a subagent dispatch ("
lacks "skill gate lists no pilot act the switch leaves off" "$(reason_of "$out")" "addressing-review-feedback"
{ cat "$WORK/t-none.jsonl"; call_line msg_g1a1 toolu_g1a1; stop_result toolu_g1a1 "$(reason_of "$out")"; request_line; } > "$WORK/t-g1a-shown.jsonl"
{ cat "$WORK/t-none.jsonl"; call_line msg_g1a1 toolu_g1a1; stop_result toolu_g1a1 "[another-hook]: refused"; request_line; } > "$WORK/t-g1a-hidden.jsonl"
out=$(gate_payload Bash g1a '' "$WORK/t-g1a-shown.jsonl" 'git commit -m x' toolu_g1a2 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate still stops an act the first stop listed" "$out" "$DENY"
lacks "skill gate names the other acts on the first stop the session was shown only" "$(reason_of "$out")" "The gate also stops these"
rm "$GSTATE/delivery-skills-gate/g1a-main-commit"
out=$(gate_payload Bash g1a '' "$WORK/t-g1a-hidden.jsonl" 'git commit -m x' toolu_g1a3 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate names the other acts again where another hook's reason replaced the stop that carried them" "$(reason_of "$out")" "The gate also stops these, once each until its skill loads: a pull request ("
lacks "skill gate leaves out an act it has already stopped" "$(reason_of "$out")" "a subagent dispatch ("
printf '{"type":"assistant","message":{"content":[{"type":"text","text":"The gate also stops these, said in prose"}]}}\n' > "$WORK/t-g1e.jsonl"
out=$(gate_payload Agent g1e '' "$WORK/t-g1e.jsonl" 'review the diff' toolu_g1e1 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate counts the list as shown only from a stop's result" "$(reason_of "$out")" "The gate also stops these"
{ printf '{"type":"user","message":{"content":"dispatch two reviewers"}}\n'; request_line; } > "$WORK/t-g1f.jsonl"
out=$(gate_payload Agent g1f '' "$WORK/t-g1f.jsonl" 'review a' toolu_g1f1 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate's first stop of a batch carries the list" "$(reason_of "$out")" "The gate also stops these"
out=$(gate_payload Agent g1f '' "$WORK/t-g1f.jsonl" 'review b' toolu_g1f2 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
contains "skill gate stops the batch's sibling" "$out" "same message"
lacks "skill gate leaves the list off a stop made only of siblings" "$(reason_of "$out")" "The gate also stops these"
out=$(gate_payload Bash g1b '' "$WORK/t-commit.jsonl" 'gh pr create --title t --body b' | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=)
lacks "skill gate leaves a loaded skill out of the list" "$(reason_of "$out")" "a commit ("
contains "skill gate lists the acts whose skills are not loaded" "$(reason_of "$out")" "a memory write ("
out=$(gate_payload Agent g1c '' "$WORK/t-none.jsonl" 'review the diff' | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS="feedback prbody")
contains "skill gate lists a pilot act the switch names" "$(reason_of "$out")" "a read of a pull request's comments, reviews or review threads (\`delivery-skills:addressing-review-feedback\`)"
contains "skill gate lists two acts of one skill as one entry" "$(reason_of "$out")" "a pull request or an edit of a pull request's title or description (\`delivery-skills:writing-pr-descriptions\`)"
lacks "skill gate lists only the pilot acts the switch names" "$(reason_of "$out")" "verifying-before-sending"
out=$(gate_payload Bash g1d '' "$WORK/t-none.jsonl" 'git commit -m x && gh pr create --title t --body b' | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=prbody)
lacks "skill gate leaves out an act whose skill the stop already names" "$(reason_of "$out")" "an edit of a pull request's title or description ("
contains "skill gate's list says it is for the acts the session makes itself" "$(reason_of "$out")" "Load now, beside what this stop names, those that own an act you will make yourself in this conversation"

out=$(gate Bash g2 '' "$WORK/t-commit.jsonl" 'git commit -m x')
empty "skill gate passes a commit once its skill is loaded" "$out"
out=$(gate Bash g3 '' "$WORK/t-slash.jsonl" 'git commit -m x')
empty "skill gate counts a slash-command load" "$out"
out=$(gate Bash g4 '' "$WORK/t-prose.jsonl" 'git commit -m x')
contains "skill gate does not count the skill's name in prose as a load" "$out" "$DENY"
out=$(gate Bash g4b '' "$WORK/t-none.jsonl" 'git -c commit.gpgsign=false log -1')
empty "skill gate does not read a config key that names a verb as that verb" "$out"

out=$(gate Bash g5 '' "$WORK/t-none.jsonl" 'gh pr create --title t --body b')
contains "skill gate stops a GitHub pull request create" "$out" "delivery-skills:writing-pr-descriptions"
out=$(gate Bash g6 '' "$WORK/t-none.jsonl" 'az repos pr create --title t')
contains "skill gate stops an Azure DevOps pull request create" "$out" "delivery-skills:writing-pr-descriptions"
out=$(gate Write g7 '' "$WORK/t-none.jsonl" "$MEM/feedback.md")
contains "skill gate stops a Write into a memory directory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Edit g8 '' "$WORK/t-none.jsonl" "$MEM/MEMORY.md")
contains "skill gate stops an Edit in a memory directory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g9 '' "$WORK/t-none.jsonl" "cat > \"$MEM/note.md\" <<'EOF'
body
EOF")
contains "skill gate stops a shell redirect into a memory directory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Agent g10 '' "$WORK/t-none.jsonl" 'review the diff')
contains "skill gate stops the first subagent dispatch" "$out" "delivery-skills:delegating-to-subagents"
out=$(gate Task g24 '' "$WORK/t-none.jsonl" 'review the diff')
contains "skill gate stops a dispatch under the tool's other name" "$out" "delivery-skills:delegating-to-subagents"

CFG="$WORK/cfg"
mkdir -p "$CFG" "$WORK/proj/.claude"
out=$(gate_payload Write g25 '' "$WORK/t-none.jsonl" "$CFG/projects/-w/memory/a.md" | gate_hook CLAUDE_CONFIG_DIR="$CFG")
contains "skill gate stops a memory write under a moved config directory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Write g25 '' "$WORK/t-none.jsonl" "$CFG/projects/-w/memory/a.md")
empty "skill gate takes a moved store from the environment, not from the path" "$out"
out=$(gate_payload Write g26 '' "$WORK/t-none.jsonl" "$WORK/remote/projects/-w/memory/a.md" | gate_hook CLAUDE_CODE_REMOTE_MEMORY_DIR="$WORK/remote")
contains "skill gate stops a memory write under a remote memory directory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate_payload Bash g27 '' "$WORK/t-none.jsonl" "echo x > $WORK/cowork/a.md" | gate_hook CLAUDE_COWORK_MEMORY_PATH_OVERRIDE="$WORK/cowork")
contains "skill gate stops a write into an overridden memory directory" "$out" "delivery-skills:maintaining-project-memory"
printf '{"autoMemoryDirectory": "%s"}\n' "$WORK/notes" > "$CFG/settings.json"
out=$(gate_payload Edit g28 '' "$WORK/t-none.jsonl" "$WORK/notes/a.md" | gate_hook CLAUDE_CONFIG_DIR="$CFG")
contains "skill gate stops an edit in the directory the user's settings name" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate_payload Write g29 '' "$WORK/t-none.jsonl" "$WORK/notes-old/a.md" | gate_hook CLAUDE_CONFIG_DIR="$CFG")
empty "skill gate passes a sibling that shares the named directory's prefix" "$out"
printf '{"autoMemoryDirectory": "~/proj-notes"}\n' > "$WORK/proj/.claude/settings.local.json"
out=$(gate_payload Write g30 '' "$WORK/t-none.jsonl" "$WORK/home/proj-notes/a.md" | gate_hook CLAUDE_PROJECT_DIR="$WORK/proj")
contains "skill gate stops a write in the directory a project's local settings name" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate_payload Bash g31 '' "$WORK/t-none.jsonl" 'echo x >> ~/proj-notes/b.md' | gate_hook CLAUDE_PROJECT_DIR="$WORK/proj")
contains "skill gate reads that directory written from the home prefix" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Write g32 '' "$WORK/t-none.jsonl" 'C:\Users\x\.claude\projects\-w\memory\a.md')
contains "skill gate stops a memory write whose path uses backslashes" "$out" "delivery-skills:maintaining-project-memory"

out=$(gate Bash g33 '' "$WORK/t-none.jsonl" "echo x >| $MEM/a.md")
contains "skill gate stops a clobbering redirect into memory" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g34 '' "$WORK/t-none.jsonl" "cp -t $MEM/ a.md")
contains "skill gate stops a copy whose target directory comes first" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g35 '' "$WORK/t-none.jsonl" "mv --target-directory=$MEM a.md")
contains "skill gate stops a move naming its target directory as an option" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g36 '' "$WORK/t-none.jsonl" "cp a.md $MEM/ 2>/dev/null")
contains "skill gate stops a copy into memory followed by a redirect" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g37 '' "$WORK/t-none.jsonl" "tee /tmp/x < $MEM/note.md")
empty "skill gate passes a tee that reads the memory store" "$out"
out=$(gate Bash gs1 '' "$WORK/t-none.jsonl" "grep -n tee $MEM/note.md")
empty "skill gate passes a search for the word tee in the memory store" "$out"
out=$(gate Bash gs2 '' "$WORK/t-none.jsonl" "grep cp $MEM/note.md")
empty "skill gate passes a search for the word cp in the memory store" "$out"
out=$(gate Bash gs3 '' "$WORK/t-none.jsonl" "grep mv $MEM/note.md")
empty "skill gate passes a search for the word mv in the memory store" "$out"
out=$(gate Bash gs4 '' "$WORK/t-none.jsonl" "grep cp $MEM/note.md $MEM/other.md")
empty "skill gate passes a search for the word cp in two memory files" "$out"
out=$(gate Bash gs5 '' "$WORK/t-none.jsonl" "grep mv $MEM/note.md $MEM/other.md")
empty "skill gate passes a search for the word mv in two memory files" "$out"
out=$(gate Bash g38 '' "$WORK/t-none.jsonl" "true && LC_ALL=C cp /tmp/x $MEM/note.md")
contains "skill gate stops a copy behind an and-list and an assignment" "$out" "delivery-skills:maintaining-project-memory"

out=$(gate Bash g11 '' "$WORK/t-none.jsonl" "cat $MEM/MEMORY.md 2>/dev/null")
empty "skill gate passes a read of the memory store" "$out"
out=$(gate Bash g11 '' "$WORK/t-none.jsonl" "cp $MEM/MEMORY.md $WORK/backup.md")
empty "skill gate passes a copy out of the memory store" "$out"
out=$(gate Write g11 '' "$WORK/t-none.jsonl" "$WORK/repo/memory/notes.md")
empty "skill gate passes a write to a memory directory outside the store" "$out"

out=$(gate Bash g12 '' "$WORK/t-none.jsonl" 'echo "then git commit -m x and gh pr create"')
empty "skill gate does not read quoted text as an act" "$out"
out=$(gate Bash g12 '' "$WORK/t-none.jsonl" "$(printf 'cat <<EOF\ngit commit -m x\nEOF')")
empty "skill gate does not read a heredoc body as an act" "$out"
out=$(gate Bash g12 '' "$WORK/t-none.jsonl" 'git log --grep "gh pr create"')
empty "skill gate does not read a quoted search term as an act" "$out"
out=$(gate Bash g12 '' "$WORK/t-none.jsonl" 'git help commit')
empty "skill gate does not read git help commit as a commit" "$out"
out=$(gate Bash g12 '' "$WORK/t-none.jsonl" 'git commit --help')
empty "skill gate passes a help invocation" "$out"
out=$(gate Bash g13 '' "$WORK/t-none.jsonl" "$(printf 'git commit -q -F - <<EOF\nNote the PR\n\nOpen it with gh pr create later.\nEOF')")
contains "skill gate stops a heredoc commit as a commit" "$out" "delivery-skills:writing-commit-messages"
lacks "skill gate does not read the heredoc body's pull request as an act" "$out" "writing-pr-descriptions"
out=$(gate Bash g20 '' "$WORK/t-none.jsonl" "$(printf "cat <<'EOF' > %s/note.md\nbody\nEOF" "$MEM")")
contains "skill gate stops a memory write whose heredoc marker comes first" "$out" "delivery-skills:maintaining-project-memory"
out=$(gate Bash g21 '' "$WORK/t-none.jsonl" "$(printf "cat <<'EOF' | git commit -F -\nNote the PR\n\nOpen it with gh pr create later.\nEOF")")
contains "skill gate stops a commit piped from a heredoc" "$out" "delivery-skills:writing-commit-messages"
lacks "skill gate does not read the piped heredoc's pull request as an act" "$out" "writing-pr-descriptions"
out=$(gate Bash g22 '' "$WORK/t-none.jsonl" "$(printf "cat <<'EOF' | gh pr create --title t --body-file -\nbody\nEOF")")
contains "skill gate stops a pull request piped from a heredoc" "$out" "delivery-skills:writing-pr-descriptions"
out=$(gate Bash g23 '' "$WORK/t-none.jsonl" "$(printf "cat <<'EOF' | tee %s/note.md\nit's the body\nEOF" "$MEM")")
contains "skill gate stops a tee into memory fed by a heredoc" "$out" "delivery-skills:maintaining-project-memory"

out=$(gate Bash g14 '' "$WORK/t-none.jsonl" 'git -C "/tmp/some repo" commit -m x && gh pr create --fill')
contains "skill gate names every unloaded act of a command in one stop" "$out" "writing-pr-descriptions"
contains "skill gate's combined stop names the commit's skill too" "$out" "writing-commit-messages"
contains "skill gate's combined stop tells the person watching both skills" "$out" "paused this command so the session can load \`writing-commit-messages\` and \`writing-pr-descriptions\` first"
out=$(gate Bash g14 '' "$WORK/t-none.jsonl" 'git -C "/tmp/some repo" commit -m x && gh pr create --fill')
empty "skill gate stands aside on the combined command's retry" "$out"

# A message's calls reach the transcript together after every one has passed
# its hooks, or one call and its result at a time; a retry is made in a later
# response, whose request record precedes it and whose own lines do not.
tool_use_line() { # $1 = tool use id; one transcript line holding that call
  printf '{"type":"assistant","message":{"id":"msg_x","content":[{"type":"tool_use","id":"%s","name":"Agent","input":{}}]}}\n' "$1"
}
{ printf '{"type":"user","message":{"content":"dispatch three reviewers"}}\n'; request_line; } > "$WORK/t-batch.jsonl"
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review a' toolu_g40a)
contains "skill gate stops the first dispatch of a batch" "$out" "$DENY"
g40=$out
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review b' toolu_g40b)
contains "skill gate stops a dispatch sent in the stopped one's message" "$out" "$DENY"
contains "skill gate tells a sibling it shares the stopped call's message" "$out" "same message"
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review c' toolu_g40c)
contains "skill gate stops every sibling, not the second alone" "$out" "$DENY"
{ tool_use_line toolu_g40a; stop_result toolu_g40a "$(reason_of "$g40")"; } >> "$WORK/t-batch.jsonl"
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review f' toolu_g40f)
contains "skill gate stops a call of the stopped one's message though its reason is already on disk" "$out" "same message"
request_line >> "$WORK/t-batch.jsonl"
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review a' toolu_g40d)
empty "skill gate passes the retry a later request makes, its reason shown" "$out"
contains "skill gate records that it stands aside once the retry passed" "[$(cat "$GSTATE/delivery-skills-gate/g40-main-dispatch")]" "[done]"
out=$(gate Agent g40 '' "$WORK/t-batch.jsonl" 'review e' toolu_g40e)
empty "skill gate stands aside for the rest of the conversation after the retry" "$out"
{ cat "$WORK/t-none.jsonl"; request_line; call_line msg_1 toolu_g50a; } > "$WORK/t-g50.jsonl"
gate Agent g50 '' "$WORK/t-none.jsonl" 'review a' toolu_g50a >/dev/null
touch -t 200001010000 "$GSTATE/delivery-skills-gate/g50-main-dispatch"
out=$(gate Agent g50 '' "$WORK/t-g50.jsonl" 'review b' toolu_g50b)
empty "skill gate takes no call for a sibling past the window, whatever the transcript shows" "$out"
mkdir -p "$WORK/g51/subagents"
{ cat "$WORK/t-none.jsonl"; printf '{"type":"assistant","isSidechain":true,"message":{"id":"msg_1","content":[{"type":"tool_use","id":"toolu_g51a","name":"Bash","input":{}}]}}\n'
  stop_result toolu_g51a "$(reason_of "$g40")"; } > "$WORK/g51/subagents/agent-s1.jsonl"
gate Bash g51 s1 "$WORK/g51.jsonl" 'git commit -m a' toolu_g51a >/dev/null
out=$(gate Bash g51 s1 "$WORK/g51.jsonl" 'git commit -m b' toolu_g51b)
empty "skill gate passes a subagent's retry on a harness that writes no request record" "$out"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g47a; stop_result toolu_g47a "Not an error: delivery-skills stops this dispatch."; call_line msg_2 toolu_g47x; } > "$WORK/t-g47.jsonl"
gate Agent g47 '' "$WORK/t-none.jsonl" 'review a' toolu_g47a >/dev/null
out=$(gate Agent g47 '' "$WORK/t-g47.jsonl" 'review b' toolu_g47b)
contains "skill gate takes the stopped call's line for its message complete on a harness that writes no request record" "$out" "$DENY"
lacks "skill gate gives that retry its whole reason, another hook's having been shown" "$out" "same message"

OTHER_HOOK="Not an error: delivery-skills stops this dispatch once, because another hook's reason applies."
cp "$WORK/t-none.jsonl" "$WORK/t-g48.jsonl"
for call in a b c; do
  out=$(gate Agent g48 '' "$WORK/t-g48.jsonl" "review $call" "toolu_g48$call")
  contains "skill gate stops again where another hook's reason reached the session (stop $call)" "$out" "$DENY"
  lacks "skill gate does not take that retry for a sibling (stop $call)" "$out" "same message"
  { call_line "msg_$call" "toolu_g48$call"; stop_result "toolu_g48$call" "$OTHER_HOOK"; request_line; } >> "$WORK/t-g48.jsonl"
done
out=$(gate Agent g48 '' "$WORK/t-g48.jsonl" 'review d' toolu_g48d)
empty "skill gate gives up after three stops the session was not shown" "$out"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g49a; stop_result toolu_g49a "$OTHER_HOOK"; request_line; skill_call delegating-to-subagents; } > "$WORK/t-g49.jsonl"
gate Agent g49 '' "$WORK/t-none.jsonl" 'review a' toolu_g49a >/dev/null
out=$(gate Agent g49 '' "$WORK/t-g49.jsonl" 'review b' toolu_g49b)
empty "skill gate passes a retry once its skill is loaded, its own reason unshown" "$out"
mkdir -p "$GSTATE/delivery-skills-gate"
printf 'stopped toolu_g52a\n' > "$GSTATE/delivery-skills-gate/g52-main-dispatch"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g52a; stop_result toolu_g52a "$OTHER_HOOK"; request_line; } > "$WORK/t-g52.jsonl"
out=$(gate Agent g52 '' "$WORK/t-g52.jsonl" 'review b' toolu_g52b)
contains "skill gate stops again after a stop recorded before stops were counted" "$out" "$DENY"
contains "skill gate counts a stop recorded without a count as the first" "[$(cat "$GSTATE/delivery-skills-gate/g52-main-dispatch")]" "[stopped toolu_g52b 2]"
{ cat "$WORK/t-none.jsonl"; request_line; call_line msg_1 toolu_g53a; } > "$WORK/t-g53.jsonl"
gate Agent g53 '' "$WORK/t-none.jsonl" 'review a' toolu_g53a >/dev/null
"$PY" -c 'import os, sys, time; os.utime(sys.argv[1], (time.time() - 120, time.time() - 120))' "$GSTATE/delivery-skills-gate/g53-main-dispatch"
out=$(gate Agent g53 '' "$WORK/t-g53.jsonl" 'review b' toolu_g53b)
contains "skill gate still takes a call for a sibling two minutes after the stop" "$out" "same message"
{ cat "$WORK/t-none.jsonl"; request_line; call_line msg_1 toolu_g55a; stop_result toolu_g55a "$(reason_of "$g40")"
  printf '{"type":"assistant","message":{"id":"msg_1","content":[{"type":"tool_use","id":"toolu_g55g","name":"Grep","input":{"pattern":"api-request"}}]}}\n'; } > "$WORK/t-g55.jsonl"
gate Agent g55 '' "$WORK/t-none.jsonl" 'review a' toolu_g55a >/dev/null
out=$(gate Agent g55 '' "$WORK/t-g55.jsonl" 'review b' toolu_g55b)
contains "skill gate takes a line naming a request record, not being one, for no later request" "$out" "same message"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g56a
  "$PY" -c 'import json, sys
print(json.dumps({"type": "user", "message": {"role": "user", "content": [
    {"type": "tool_result", "tool_use_id": "toolu_g56o", "content": "ok"},
    {"type": "tool_result", "tool_use_id": "toolu_g56a", "content": sys.argv[1], "is_error": True}]}}))' "$(reason_of "$g40")"
  request_line; } > "$WORK/t-g56.jsonl"
gate Agent g56 '' "$WORK/t-none.jsonl" 'review a' toolu_g56a >/dev/null
out=$(gate Agent g56 '' "$WORK/t-g56.jsonl" 'review b' toolu_g56b)
empty "skill gate reads the stopped call's result among others on one line" "$out"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g57a
  "$PY" -c 'import json, sys
print(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_g57a",
    "content": [{"type": "image", "source": {}}, {"type": "text", "text": sys.argv[1]}], "is_error": True}]}}))' "$OTHER_HOOK"
  request_line; } > "$WORK/t-g57.jsonl"
gate Agent g57 '' "$WORK/t-none.jsonl" 'review a' toolu_g57a >/dev/null
out=$(gate Agent g57 '' "$WORK/t-g57.jsonl" 'review b' toolu_g57b)
contains "skill gate reads a result given as blocks by its text blocks" "$out" "$DENY"
{ cat "$WORK/t-none.jsonl"; call_line msg_1 toolu_g54a; stop_result toolu_g54a "$(reason_of "$g40")"
  printf '{"type":"assistant","message":{"id":"msg_2","content":[{"type":"text","text":"toolu_g54a was stopped"}]}}\n'; request_line; } > "$WORK/t-g54.jsonl"
gate Agent g54 '' "$WORK/t-none.jsonl" 'review a' toolu_g54a >/dev/null
out=$(gate Agent g54 '' "$WORK/t-g54.jsonl" 'review b' toolu_g54b)
empty "skill gate reads the stopped call's own result, not a later line naming the call" "$out"

out=$(gate Bash g41 '' "$WORK/t-none.jsonl" 'git commit -m a' toolu_g41a)
contains "skill gate stops the first commit of a pair" "$out" "$DENY"
out=$(gate Bash g41 '' "$WORK/t-none.jsonl" 'git commit -m b' toolu_g41b)
contains "skill gate stops the commit sent beside it" "$out" "delivery-skills:writing-commit-messages"
out=$(gate Agent g41 '' "$WORK/t-none.jsonl" 'review it' toolu_g41c)
contains "skill gate keys a sibling stop per act" "$out" "delivery-skills:delegating-to-subagents"
out=$(gate Bash g45 '' "$WORK/t-none.jsonl" 'git commit -m a' toolu_g45a)
contains "skill gate stops a commit that a mixed sibling follows" "$out" "$DENY"
out=$(gate Bash g45 '' "$WORK/t-none.jsonl" 'git commit -m b && gh pr create --fill' toolu_g45b)
contains "skill gate stops a command holding a sibling and a fresh act" "$out" "$DENY"
contains "skill gate names the mixed command's sibling as sent in the stopped call's message" "$out" "this commit was sent in the same message as a call already stopped"
lacks "skill gate does not call a sibling's second stop once" "$out" "this command once"
out=$(gate Bash g45 '' "$WORK/t-none.jsonl" 'git commit -m c && gh pr create --fill' toolu_g45c)
contains "skill gate names every sibling of a command holding only siblings" "$out" "this commit and this pull request were sent in the same message"
lacks "skill gate does not call an all-sibling command's stop once" "$out" "this command once"
out=$(gate Bash g46 '' "$WORK/t-none.jsonl" 'git commit -m a && gh pr create --fill' toolu_g46a)
contains "skill gate still says once where every act of a command is fresh" "$out" "this command once"
lacks "skill gate names no sibling where every act is fresh" "$out" "same message"
printf '{"type":"user","message":{"content":"commit both"}}\n' > "$WORK/t-pair.jsonl"
out=$(gate Bash g44 '' "$WORK/t-pair.jsonl" 'git commit -m a' toolu_g44a)
contains "skill gate stops the first commit of a serial pair" "$out" "$DENY"
printf '{"type":"attachment","attachment":{"type":"hook_system_message","toolUseID":"toolu_g44a"}}\n{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"toolu_g44a"}]}}\n' >> "$WORK/t-pair.jsonl"
out=$(gate Bash g44 '' "$WORK/t-pair.jsonl" 'git commit -m b' toolu_g44b)
contains "skill gate reads the stopped call's own line, not its notice or result, as on disk" "$out" "$DENY"

out=$(gate Agent g42 '' "$WORK/no-such-g42.jsonl" 'review a' toolu_g42a)
contains "skill gate stops once where the transcript is absent, ids given" "$out" "$DENY"
out=$(gate Agent g42 '' "$WORK/no-such-g42.jsonl" 'review b' toolu_g42b)
empty "skill gate never blocks where the transcript is absent, ids given" "$out"

out=$(gate Agent g43 '' "$WORK/t-none.jsonl" 'review a' toolu_g43a)
contains "skill gate stops the first dispatch whose stop then goes stale" "$out" "$DENY"
touch -t 200001010000 "$GSTATE/delivery-skills-gate/g43-main-dispatch"
out=$(gate Agent g43 '' "$WORK/t-none.jsonl" 'review b' toolu_g43b)
empty "skill gate passes a later dispatch once its stop is past the sibling window" "$out"

mkdir -p "$WORK/parent/subagents"
skill_call writing-commit-messages > "$WORK/parent.jsonl"
printf '{"type":"user","message":{"content":"commit the fix"}}\n' > "$WORK/parent/subagents/agent-a1.jsonl"
skill_call writing-commit-messages > "$WORK/parent/subagents/agent-a2.jsonl"
out=$(gate Bash g15 '' "$WORK/parent.jsonl" 'git commit -m x')
empty "skill gate passes the parent whose own transcript has the load" "$out"
out=$(gate Bash g15 a1 "$WORK/parent.jsonl" 'git commit -m x')
contains "skill gate stops a subagent whose parent loaded the skill and it did not" "$out" "$DENY"
out=$(gate Bash g15 a2 "$WORK/parent.jsonl" 'git commit -m x')
empty "skill gate passes a subagent that loaded the skill itself" "$out"
out=$(gate Bash g1 a3 "$WORK/t-none.jsonl" 'git commit -m x')
contains "skill gate's stop of the parent does not let a subagent's act through" "$out" "$DENY"

out=$(gate Bash g16 a9 "$WORK/no-such-parent.jsonl" 'git commit -m x')
contains "skill gate stops once where the transcript is absent" "$out" "$DENY"
out=$(gate Bash g16 a9 "$WORK/no-such-parent.jsonl" 'git commit -m x')
empty "skill gate never blocks where the transcript is absent" "$out"
out=$(printf '{"tool_name":"Bash","tool_input":{"command":"git commit -m x"}}' | TMPDIR="$GSTATE" "$PY" "$GATE_HOOK")
empty "skill gate passes an input with no session to key its stop on" "$out"
out=$(printf '{"session_id":"g17","tool_name":"Bash","tool_input":"git commit -m x"}' | TMPDIR="$GSTATE" "$PY" "$GATE_HOOK")
empty "skill gate passes a tool input that is not an object" "$out"
mkdir -p "$WORK/blocked-state"
printf 'x' > "$WORK/blocked-state/delivery-skills-gate"
out=$(printf '{"session_id":"g18","transcript_path":"%s","tool_name":"Bash","tool_input":{"command":"git commit -m x"}}' "$WORK/t-none.jsonl" | TMPDIR="$WORK/blocked-state" "$PY" "$GATE_HOOK")
check "skill gate exits 0 where its stop cannot be recorded" 0 $?
empty "skill gate does not stop an act whose stop it cannot record" "$out"

# A gate that cannot open the transcript stops an act whose skill is loaded.
printf '%s\n' '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"c1","name":"Skill","input":{"skill":"review-pr"}}]}}' \
  '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"c1","content":"stopped by the gate"}]}}' > "$WORK/long-path.jsonl"
out=$("$PY" -B - "$ROOT/hooks" "$WORK/long-path.jsonl" 2>&1 <<'EOF'
import importlib.util, ntpath, os, sys, types
hooks, real = sys.argv[1:]
sys.path.insert(0, hooks)
import transcript
def gate(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(hooks, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
skill, tree = gate("skill-gate"), gate("read-tree-unentered")
for module in transcript, skill, tree:
    module.plain, module.openable = module.openable, lambda path: real if path == "too long" else path
print("events:%d" % len(list(transcript.events_last_first("too long"))))
print("outcome:%s" % transcript.stop_outcome("too long", "c1", "by the gate", 1000))
print("skill:%s" % sorted(skill.transcript_reads("too long", ["review-pr"])[0]))
print("tree:%s" % tree.skill_loaded("too long", "review-pr"))
openable = transcript.plain
long = "C:\\p\\" + "d" * 260 + "\\s.jsonl"
share = "\\\\host\\share\\" + "d" * 260 + "\\s.jsonl"
transcript.os = types.SimpleNamespace(name="posix", path=ntpath)
print("elsewhere:%s" % (openable(long) == long))
transcript.os = types.SimpleNamespace(name="nt", path=ntpath)
extended = openable(long)
print("long:%s" % (extended == "\\\\?\\" + long))
print("share:%s" % (openable(share) == "\\\\?\\UNC" + share[1:]))
print("short:%s" % (openable("C:\\p\\s.jsonl") == "C:\\p\\s.jsonl"))
print("again:%s" % (openable(extended) == extended))
edge = ["C:\\p\\" + "d" * (n - 5) for n in (259, 260)]
print("edge:%s %s" % (openable(edge[0]) == edge[0], openable(edge[1]) == "\\\\?\\" + edge[1]))
print("slashes:%s" % (openable(long.replace("\\", "/")) == extended))
EOF
)
contains "a transcript path too long for Windows is given in its extended form" "$out" "long:True"
contains "a long path on a network share is given in its extended form" "$out" "share:True"
contains "a transcript path of an ordinary length is left as it is" "$out" "short:True"
contains "a path already in its extended form is left as it is" "$out" "again:True"
contains "a path of 259 characters is left and one of 260 is extended" "$out" "edge:True True"
contains "a long path written with forward slashes is extended with backslashes" "$out" "slashes:True"
contains "a long path is left as it is outside Windows" "$out" "elsewhere:True"
contains "the shared reader opens a transcript by that form" "$out" "events:2"
contains "what became of a stopped call is read by that form" "$out" "outcome:read"
contains "the skill gate finds a loaded skill by that form" "$out" "skill:['review-pr']"
contains "the review-tree gate finds a loaded skill by that form" "$out" "tree:True"

# 21b. The gate formats its table's skill names into its stop at run time, so
#      no reference check reads them; a name with no skill directory is caught
#      here or nowhere.
gate_skills() { # $1 = gate script; prints and fails on each ACTS skill with no directory
  "$PY" -B - "$1" "$ROOT/skills" <<'EOF'
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("gate", sys.argv[1])
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
dead = [skill for skill, _ in gate.ACTS.values() if not os.path.isdir(os.path.join(sys.argv[2], skill))]
print("\n".join("no skill directory: %s" % skill for skill in dead))
sys.exit(1 if dead else 0)
EOF
}
mkdir -p "$WORK/dead"
cp "$ROOT/hooks/shell_text.py" "$ROOT/hooks/transcript.py" "$ROOT/hooks/stop_notice.py" "$WORK/dead/"
sed 's/"writing-commit-messages"/"renamed-away"/' "$GATE_HOOK" > "$WORK/dead/gate.py"
out=$(gate_skills "$WORK/dead/gate.py")
check "a dead skill name in a copy of the gate's table fails the check" 1 $?
contains "the check names the dead skill" "$out" "renamed-away"
out=$(gate_skills "$GATE_HOOK")
check "every skill the gate's table names is a directory under skills/" 0 $?

echo
# 21b2. Pilot acts (hooks/pilot_acts.py): a comment posted on an item someone
#       else opened, and the first edit of a test, fixture, probe or grader
#       file, behind DELIVERY_SKILLS_PILOT_ACTS. The detectors are read first
#       over invented calls: every form the criterion counts as in, every one
#       it counts as out, and every call whose item cannot be decided, which
#       passes. Then the switch: unset, empty or naming nothing the gate knows,
#       the gate stops neither act, runs no lookup and writes no state. The
#       stop's own rows come last; they need the gate to read the detectors.
PILOT="$ROOT/hooks/pilot_acts.py"
PA="$WORK/pilot"
mkdir -p "$PA"
cat > "$PA/rows.py" <<'EOF'
import json, os, sys

hooks, mode, rows = sys.argv[1:4]
sys.path.insert(0, hooks)
import pilot_acts


class Forge:
    """Who opened which item, as a table of invented rows: rule c."""
    accounts = frozenset({"poster-a", "poster-b"})
    table = {("octo/widgets", 1): "alice", ("octo/widgets", 2): "poster-a", ("octo/widgets", 3): "Poster-B",
             ("octo/widgets", 4): "buildbot[bot]", ("elsewhere/gadgets", 6): "dana"}

    def __init__(self, home="octo/widgets"):
        self.home = home

    def opener(self, host, repo, number):
        login = self.table.get((repo, number))
        return (login, "c") if login else None


def verdict_of(command, forge):
    found = [ruling.verdict for _, ruling in pilot_acts.comment_firings(command, forge)]
    for word in ("in", "undecided", "out"):
        if word in found:
            return word
    return "none"


def report(ok, label, got):
    print("%s\t%s\t%s" % ("ok" if ok else "bad", label, got))


def reach_script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("skill_reach", os.path.join(hooks, "..", "scripts", "skill-reach.py"))
    reach = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reach)
    return reach


def table_rows():
    for line in open(rows, encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            yield [part.strip() for part in line.rstrip("\n").split(" @@ ")]


if mode in ("comment", "comment-nohome", "comment-noaccounts"):
    forge = Forge(None if mode == "comment-nohome" else "octo/widgets")
    if mode == "comment-noaccounts":
        forge.accounts = frozenset()
    for want, label, command in table_rows():
        got = verdict_of(command.replace("\\n", "\n"), forge)
        report(got == want, label, got)
elif mode == "check":
    for want, label, tool, value in table_rows():
        key = "command" if tool == "Bash" else "file_path"
        got = "in" if pilot_acts.check_paths(tool, {key: value.replace("\\n", "\n")}) else "none"
        report(got == want, label, got)
elif mode == "plan":
    reach = reach_script()
    for want, label, tool, path in table_rows():
        got = "in" if "plan_doc_write" in reach.tool_acts(tool, {"file_path": path}) else "none"
        report(got == want, label, got)
elif mode in ("feedback", "prbody"):
    for want, label, tool, value in table_rows():
        got = "in" if pilot_acts.shell_words(tool, {"command": value.replace("\\n", "\n")}, {mode}) else "none"
        report(got == want, label, got)
elif mode == "landing":
    for want, label, _, command in table_rows():
        got = "in" if pilot_acts.reach_acts(command.replace("\\n", "\n")) & {"merge", "branch_cleanup"} else "none"
        report(got == want, label, got)
elif mode == "shell-parity":
    reach = reach_script()
    four = frozenset({"feedback_read", "pr_body_edit", "merge", "branch_cleanup"})
    seen = set()
    for _, label, tool, value in table_rows():
        if tool != "Bash":
            continue
        command = value.replace("\\n", "\n")
        counted = reach.shell_acts(command) & four
        read = pilot_acts.reach_acts(command)
        seen |= counted
        stops = {word: bool(pilot_acts.shell_words(tool, {"command": command}, {word})) for word in pilot_acts.SHELL_WORDS}
        counts = {word: bool(acts & counted) for word, acts in pilot_acts.SHELL_WORDS.items()}
        report(counted == read and stops == counts, label + ": the reach script counts what the gate stops",
               "reach %s, gate %s, words stopped %s, words counted %s" % (
                   sorted(counted), sorted(read), sorted(w for w in stops if stops[w]), sorted(w for w in counts if counts[w])))
    report(seen == four, "the rows between them hold all four acts", sorted(seen))
    report(frozenset().union(*pilot_acts.SHELL_WORDS.values()) == {"feedback_read", "pr_body_edit"},
           "the switch words stand for exactly the feedback read and the description edit",
           sorted(frozenset().union(*pilot_acts.SHELL_WORDS.values())))
    report(four <= set(reach.ACTS), "the reach script's legend names all four acts", sorted(four - set(reach.ACTS)))
    for word, acts in pilot_acts.SHELL_WORDS.items():
        owners = sorted(skill for skill, owned, _, _ in reach.OWNERS if acts <= set(owned))
        report(owners == [reach.skill_gate.ACTS[word][0]], "the gate's skill for " + word + " is the reach script's owner of its acts",
               "gate %s, reach %s" % (reach.skill_gate.ACTS[word][0], owners))
elif mode == "evidence":
    def call(use, command, cwd=None):
        return {"type": "assistant", "cwd": cwd, "message": {"content": [
            {"type": "tool_use", "id": use, "name": "Bash", "input": {"command": command}}]}}

    def result(use, text, error=False):
        return {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": use, "is_error": error, "content": text}]}}

    def ruled(records, command, home="octo/widgets", cwd=None):
        forge = pilot_acts.Transcript(home, Forge.accounts, records, cwd=cwd)
        fired = pilot_acts.comment_firings(command, forge)
        return (fired[0][1].verdict, fired[0][1].rule) if fired else ("none", "")

    say = 'gh issue comment 9 --repo octo/widgets --body "The cache key ignores the locale."'
    made = [call("t1", 'gh issue create --repo octo/widgets --title "Cache" --body "Body text here."'),
            result("t1", "https://github.com/octo/widgets/issues/9\n")]
    report(ruled(made, say) == ("out", "a"), "an item the conversation created is its own (rule a)", ruled(made, say))
    failed = [made[0], result("t1", "GraphQL: could not create", True)]
    report(ruled(failed, say)[0] == "undecided", "a creation that failed makes nothing its own", ruled(failed, say))
    other = [made[0], result("t1", "https://github.com/octo/widgets/issues/8\n")]
    report(ruled(other, say)[0] == "undecided", "another number's creation settles nothing", ruled(other, say))
    viewed = [call("t2", "gh issue view 9 --repo octo/widgets --json author"), result("t2", '{"author": {"login": "alice"}}')]
    report(ruled(viewed, say) == ("in", "b"), "a view showing another person's login settles it (rule b)", ruled(viewed, say))
    mine = [call("t2", "gh issue view 9 --repo octo/widgets --json author"), result("t2", '{"author": {"login": "poster-b"}}')]
    report(ruled(mine, say) == ("out", "b"), "a view showing the poster's other account settles it as own", ruled(mine, say))
    botted = [call("t2", "gh pr view 9 --repo octo/widgets --json author"), result("t2", '{"author": {"login": "buildbot[bot]"}}')]
    report(ruled(botted, say) == ("out", "b"), "a view showing a bot's login settles it as nobody's", ruled(botted, say))
    text = [call("t3", "gh pr view 9 --repo octo/widgets"), result("t3", "title:\tCache\nstate:\tOPEN\nauthor:\talice\n")]
    report(ruled(text, say)[0] == "undecided", "the plain-text view's author line settles nothing", ruled(text, say))
    app = [call("t3", "gh pr view 9 --repo octo/widgets --json author"),
           result("t3", '{"author": {"login": "app/helperbot", "is_bot": true}}')]
    report(ruled(app, say) == ("out", "b"), "a GraphQL author flagged as a bot is nobody's", ruled(app, say))
    flagged = [call("t3", "gh pr view 9 --repo octo/widgets --json author"),
               result("t3", '{"author": {"login": "helperbot", "is_bot": true}}')]
    report(ruled(flagged, say) == ("out", "b"), "a login flagged as a bot is nobody's, whatever it looks like", ruled(flagged, say))
    prefixed = [call("t3", "gh pr view 9 --repo octo/widgets --json author"), result("t3", '{"author": {"login": "app/helperbot"}}')]
    report(ruled(prefixed, say) == ("out", "b"), "an app/ login is a bot's", ruled(prefixed, say))
    person = [call("t3", "gh pr view 9 --repo octo/widgets --json author"),
              result("t3", '{"author": {"login": "alice", "is_bot": false}}')]
    report(ruled(person, say) == ("in", "b"), "a login flagged as no bot is a person's", ruled(person, say))
    typed = [call("t3", "gh api repos/octo/widgets/issues/9"), result("t3", '{"number": 9, "user": {"login": "agentic", "type": "Bot"}}')]
    report(ruled(typed, say) == ("out", "b"), "a REST user typed Bot is nobody's", ruled(typed, say))
    human = [call("t3", "gh api repos/octo/widgets/issues/9"), result("t3", '{"number": 9, "user": {"login": "alice", "type": "User"}}')]
    report(ruled(human, say) == ("in", "b"), "a REST user typed User is a person's", ruled(human, say))
    rows = [call("t3", "gh issue list --repo octo/widgets --json number,author"),
            result("t3", '[{"number": 9, "author": {"login": "app/helperbot", "is_bot": true}}]')]
    report(ruled(rows, say) == ("out", "b"), "a listing's bot row is nobody's", ruled(rows, say))
    api = [call("t4", "gh api repos/octo/widgets/issues/9"), result("t4", '{"number": 9, "user": {"login": "alice"}}')]
    report(ruled(api, say) == ("in", "b"), "an API read's user login settles it", ruled(api, say))
    listing = [call("t5", "gh issue list --repo octo/widgets --json number,author"),
               result("t5", '[{"number": 8, "author": {"login": "poster-a"}}, {"number": 9, "author": {"login": "alice"}}]')]
    report(ruled(listing, say) == ("in", "b"), "a listing's row for the number settles it", ruled(listing, say))
    wrong = [call("t6", "gh issue view 8 --repo octo/widgets --json author"), result("t6", '{"author": {"login": "alice"}}')]
    report(ruled(wrong, say)[0] == "undecided", "a view of another number settles nothing", ruled(wrong, say))
    cross = [call("t7", "gh issue view 9 --repo elsewhere/gadgets --json author"), result("t7", '{"author": {"login": "alice"}}')]
    report(ruled(cross, say)[0] == "undecided", "a view in another repository settles nothing", ruled(cross, say))
    errored = [call("t8", "gh issue view 9 --repo octo/widgets --json author"), result("t8", '{"author": {"login": "alice"}}', True)]
    report(ruled(errored, say)[0] == "undecided", "a view that failed settles nothing", ruled(errored, say))
    bare = 'gh issue comment 9 --body "The cache key ignores the locale."'
    report(ruled(viewed, bare) == ("in", "b"), "a number with no repository is the working repository's", ruled(viewed, bare))
    report(ruled(viewed, bare, home=None)[0] == "undecided", "no working repository and no repository named is not decided",
           ruled(viewed, bare, home=None))
    gql = [call("t3", "gh pr view 9 --repo octo/widgets --json author"),
           result("t3", '{"author": {"login": "dependabot", "__typename": "Bot"}}')]
    report(ruled(gql, say) == ("out", "b"), "a GraphQL author typed Bot is nobody's, whatever its login", ruled(gql, say))
    gqluser = [call("t3", "gh pr view 9 --repo octo/widgets --json author"),
               result("t3", '{"author": {"login": "alice", "__typename": "User"}}')]
    report(ruled(gqluser, say) == ("in", "b"), "a GraphQL author typed User is a person's", ruled(gqluser, say))
    searched = [call("t3", "gh issue list --search https://github.com/elsewhere/gadgets/issues/9 --json number,author"),
                result("t3", '[{"number": 9, "author": {"login": "alice"}}]')]
    other = 'gh issue comment 9 --repo elsewhere/gadgets --body "The export drops the last row."'
    report(ruled(searched, other)[0] == "undecided", "a listing's search text names no repository", ruled(searched, other))
    first = [call("t9", "gh issue view 9 --repo octo/widgets"), result("t9", "author:\tdependabot\n")]
    report(ruled(first, say)[0] == "undecided", "a plain author line of a bot's item settles nothing", ruled(first, say))
elif mode == "where":
    def call(use, command, cwd):
        return {"type": "assistant", "cwd": cwd, "message": {"content": [
            {"type": "tool_use", "id": use, "name": "Bash", "input": {"command": command}}]}}

    def result(use, text):
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": use, "content": text}]}}

    def ruled(command, answer, at="/work/widgets", asked_at="/work/widgets"):
        forge = pilot_acts.Transcript("octo/widgets", Forge.accounts, [call("t1", command, at), result("t1", answer)], cwd=asked_at)
        fired = pilot_acts.comment_firings('gh issue comment 9 --body "The cache key ignores the locale."', forge)
        return (fired[0][1].verdict, fired[0][1].rule)

    one = '{"author": {"login": "alice"}}'
    many = '[{"number": 9, "author": {"login": "alice"}}]'
    rest = '{"number": 9, "user": {"login": "alice"}}'
    for want, label, command, answer, kw in [
        ("in", "a view that names no repository, run where the comment is made, shows the opener",
         "gh issue view 9 --json author", one, {}),
        ("undecided", "the same view run in another folder than the comment's shows nothing",
         "gh issue view 9 --json author", one, {"at": "/work/other"}),
        ("undecided", "the same where the comment's folder is not known",
         "gh issue view 9 --json author", one, {"asked_at": None}),
        ("undecided", "a view of the other folder's repository, after a cd",
         "cd ../other && gh issue view 9 --json author", one, {}),
        ("undecided", "a view in a subshell that changes folder",
         "(cd ../other && gh issue view 9 --json author)", one, {}),
        ("undecided", "a view after pushd",
         "pushd ../other; gh issue view 9 --json author", one, {}),
        ("undecided", "a cd anywhere in the command, even after the view",
         "gh issue view 9 --json author; cd ../other", one, {}),
        ("undecided", "a cd behind a condition",
         "if true; then cd ../other; gh issue view 9 --json author; fi", one, {}),
        ("undecided", "a view run from another folder by an option",
         "env -C ../other gh issue view 9 --json author", one, {}),
        ("undecided", "a view run from another folder by env's long option",
         "env --chdir=../other gh issue view 9 --json author", one, {}),
        ("undecided", "a view whose repository git takes from GIT_DIR",
         "GIT_DIR=../other/.git gh issue view 9 --json author", one, {}),
        ("undecided", "a view whose work tree git takes from GIT_WORK_TREE",
         "export GIT_WORK_TREE=../other; gh issue view 9 --json author", one, {}),
        ("undecided", "a view after a cd that goes home, ended by a semicolon",
         "cd; gh issue view 9 --json author", one, {}),
        ("in", "a view that names its repository after a cd still shows the opener",
         "cd ../other && gh issue view 9 --repo octo/widgets --json author", one, {}),
        ("in", "a view by URL after a cd still shows the opener",
         "cd ../other && gh pr view https://github.com/octo/widgets/pull/9 --json author", one, {"at": "/work/other"}),
        ("in", "an API read that names the repository after a cd still shows the opener",
         "cd ../other && gh api repos/octo/widgets/issues/9", rest, {}),
        ("in", "a listing run where the comment is made shows the opener",
         "gh issue list --json number,author", many, {}),
        ("undecided", "a listing run after a cd shows nothing",
         "cd ../other && gh issue list --json number,author", many, {}),
        ("undecided", "search results across repositories show nothing",
         "gh search issues cache --json number,author", many, {}),
        ("undecided", "search results of a named repository show nothing either",
         "gh search issues cache --repo octo/widgets --json number,author", many, {}),
        ("undecided", "search results of a search run where the comment is made show nothing",
         "gh search prs --owner octo --json number,author", many, {}),
        ("in", "a pull request listing run where the comment is made shows the opener",
         "gh pr list --json number,author", many, {}),
        ("undecided", "a view whose repository gh takes from GH_REPO in the line",
         "GH_REPO=elsewhere/gadgets gh issue view 9 --json author", one, {}),
        ("undecided", "a view after GH_REPO is exported in an earlier command of the line",
         "export GH_REPO=elsewhere/gadgets; gh issue view 9 --json author", one, {}),
        ("undecided", "a listing whose repository gh takes from GH_REPO",
         "env GH_REPO=elsewhere/gadgets gh issue list --json number,author", many, {}),
        ("undecided", "a REST listing of another repository's issues",
         "gh api repos/elsewhere/gadgets/issues", many, {}),
        ("undecided", "a REST search across repositories",
         "gh api 'search/issues?q=cache'", '{"items": [{"number": 9, "user": {"login": "alice"}}]}', {}),
        ("undecided", "a GraphQL query naming another repository",
         "gh api graphql -f query='query { repository(owner: \"elsewhere\", name: \"gadgets\") "
         "{ issue(number: 9) { number author { login } } } }'",
         '{"data": {"repository": {"issue": {"number": 9, "author": {"login": "alice"}}}}}', {}),
        ("undecided", "a listing whose repository is glued to -R",
         "gh issue list -Relsewhere/gadgets --json number,author", many, {}),
        ("undecided", "a view whose repository is glued to -R",
         "gh issue view 9 -Relsewhere/gadgets --json author", one, {}),
        ("undecided", "a listing of another repository whose quoting cannot be read",
         "gh issue list -R elsewhere/gadgets --json number,author --jq $'.[] | select(.title != \\'x\\')'", many, {}),
        ("undecided", "a view of another repository whose quoting cannot be read",
         "gh issue view 9 -R elsewhere/gadgets --json author --jq $'.author | select(.login != \\'x\\')'", one, {}),
        ("undecided", "a listing of another repository continued over a line",
         "gh issue list -R elsewhere/gadgets \\\n --json number,author", many, {}),
        ("undecided", "a view of another repository continued over a line",
         "gh issue view 9 -R elsewhere/gadgets \\\n --json author", one, {}),
        ("in", "a listing with the same quoting as plain words still shows the opener",
         "gh issue list --json number,author --jq '.[] | select(.title != \"x\")'", many, {}),
    ]:
        got = ruled(command, answer, **kw)
        report(got[0] == want, label, got)
elif mode == "forge":
    import forge_lookup, os, subprocess, tempfile, time

    sleeper = [sys.executable, "-c", "import os, sys, time; open(sys.argv[1], 'w').write(str(os.getpid())); time.sleep(20)"]

    def alive(pidfile):
        try:
            os.kill(int(open(pidfile).read()), 0)
        except (OSError, ValueError):
            return False
        return True

    def attempt(argv):
        try:
            return forge_lookup.run(argv, time.monotonic() + 1.0)
        except Exception as error:
            return "raised " + type(error).__name__

    pidfile = os.path.join(tempfile.mkdtemp(), "pid")
    killpg = getattr(os, "killpg", None)
    if killpg:
        del os.killpg
    try:
        got = attempt(sleeper + [pidfile])
    finally:
        if killpg:
            os.killpg = killpg
    report(got is None, "a program past the budget is stopped where no process group can be killed", got)
    if os.name == "posix":
        time.sleep(0.3)
        report(not alive(pidfile), "and it is not left running", "alive" if alive(pidfile) else "gone")
    class Unreadable(subprocess.Popen):
        def communicate(self, *args, **kwargs):
            raise OSError("the pipe broke")

    pidfile = os.path.join(tempfile.mkdtemp(), "pid")
    popen, subprocess.Popen = subprocess.Popen, Unreadable
    try:
        got = attempt(sleeper + [pidfile])
    finally:
        subprocess.Popen = popen
    report(got is None, "a program whose answer cannot be read reads as no answer", got)
    if os.name == "posix":
        time.sleep(0.3)
        report(not alive(pidfile), "and it is not left running either", "alive" if alive(pidfile) else "gone")
    got = attempt([sys.executable, "-c", "print(1)", "a\0b"])
    report(got is None, "an argument the system refuses reads as no answer", got)
    got = attempt([])
    report(got is None, "no program to run reads as no answer", got)
    got = attempt([sys.executable, "-c", "print(7)"])
    report(got == "7\n" or got == "7\r\n", "a program that answers inside the budget is read", repr(got))
elif mode == "acts":
    def payload(tool, **given):
        return {"tool_name": tool, "tool_input": given}

    env = {pilot_acts.SWITCH: sys.argv[4]} if len(sys.argv) > 4 else {}
    forge = Forge()
    comment = payload("Bash", command='gh issue comment 1 --body "The cache key ignores the locale."')
    check = payload("Write", file_path="tests/cache.test.ts", content="x")
    both = payload("Bash", command='gh issue comment 1 --body "The cache key ignores the locale." && cat > tests/a.test.ts <<EOT\nx\nEOT')
    print(json.dumps([pilot_acts.acts_of(p, env, forge) for p in (comment, check, both)]))
elif mode == "acts-shell":
    env = {pilot_acts.SWITCH: sys.argv[4]} if len(sys.argv) > 4 else {}
    def shell(command):
        return {"tool_name": "Bash", "tool_input": {"command": command}}
    calls = (shell("gh pr view 5 --comments"), shell("gh pr edit 5 --body x"), shell("gh pr merge 5 --squash"),
             {"tool_name": "Write", "tool_input": {"file_path": "docs/plans/x.md", "content": "x"}},
             shell("git merge feature && git branch -d feature"), shell("gh pr view 5"))
    print(json.dumps([pilot_acts.acts_of(p, env, Forge()) for p in calls]))
else:
    sys.exit(2)
EOF

# Rows: expected verdict, label, command. `in` is a firing the gate stops; `out` and `none` are not this act;
# `undecided` is a posting whose item's opener cannot be read, which passes.
cat > "$PA/comment-rows.txt" <<'EOF'
in @@ a body on an issue a colleague opened @@ gh issue comment 1 --body "The build fails on main because the lockfile is stale."
in @@ the same by -b @@ gh issue comment 1 -b "The build fails on main because the lockfile is stale."
in @@ a pull request comment on a colleague's item @@ gh pr comment 1 --body "This cannot merge until the lockfile is regenerated."
in @@ a body read from a file the command names @@ gh pr comment 1 --body-file notes.md
in @@ a review with changes requested @@ gh pr review 1 --request-changes --body "The retry loop never backs off, so a slow host is hit again at once."
in @@ a review with a comment body @@ gh pr review 1 --comment -b "Two questions on the schema change are in the thread."
in @@ a closing comment on an issue @@ gh issue close 1 --comment "Closing: the parser now rejects the empty key."
in @@ a closing comment on a pull request, short flag @@ gh pr close 1 -c "Superseded by the rewrite; closing."
in @@ a URL in place of a number @@ gh issue comment https://github.com/octo/widgets/issues/1 --body "The lockfile is stale on main."
in @@ a pull request URL with a fragment @@ gh pr comment https://github.com/octo/widgets/pull/1#issuecomment-5 -b "Rebased, please look again."
in @@ a repository named with --repo that holds a colleague's item @@ gh issue comment 6 --repo elsewhere/gadgets --body "The export drops the last row."
in @@ a repository named with -R @@ gh issue comment 6 -R elsewhere/gadgets -b "The export drops the last row."
in @@ a repository named by its URL that holds a colleague's item @@ gh issue comment 6 -R https://github.com/elsewhere/gadgets -b "The export drops the last row."
in @@ a new issue in another owner's repository, named by its URL @@ gh issue create -R https://github.com/elsewhere/gadgets -t "Export drops a row" -b "The last row is missing from the CSV."
in @@ a number after the flags @@ gh issue comment --body "The export drops the last row." --repo octo/widgets 1
in @@ the working repository named outright @@ gh pr comment 1 -R octo/widgets -b "Rebased, please look again."
in @@ a comment through the REST endpoint @@ gh api repos/octo/widgets/issues/1/comments -f body="The lockfile is stale on main."
in @@ a raw field body @@ gh api repos/octo/widgets/issues/1/comments --raw-field body="The lockfile is stale on main."
in @@ a reply on a review thread of a colleague's pull request @@ gh api repos/octo/widgets/pulls/1/comments/77/replies -f body="Fixed in the next push."
in @@ an inline comment with in_reply_to @@ gh api repos/octo/widgets/pulls/1/comments -f body="Fixed in the next push." -F in_reply_to=77
in @@ a review through the REST endpoint @@ gh api repos/octo/widgets/pulls/1/reviews -f body="The retry loop never backs off." -f event=COMMENT
in @@ a leading slash and the placeholders gh fills in @@ gh api /repos/{owner}/{repo}/issues/1/comments -f body="The lockfile is stale on main."
in @@ a new issue in another repository @@ gh issue create --repo elsewhere/gadgets --title "Export drops a row" --body "The last row is missing from the CSV."
in @@ an environment prefix that names the other account @@ GH_TOKEN=$(gh auth token --user poster-b) gh issue comment 1 -b "The lockfile is stale on main."
in @@ the post last in a chain @@ cd /work/widgets && git status -s && gh issue comment 1 -b "The lockfile is stale on main."
in @@ a body fed from a heredoc @@ gh issue comment 1 --body-file - <<'EOT'\nThe lockfile is stale on main, so the build cannot resolve a version.\nEOT
in @@ a body piped from a heredoc @@ cat <<'EOT' | gh issue comment 1 -F -\nThe lockfile is stale on main, so the build cannot resolve a version.\nEOT
in @@ an own item first, then a colleague's, in one command @@ gh issue comment 2 -b "Notes for myself here." && gh issue comment 1 -b "The lockfile is stale on main."
in @@ a command substitution that holds the post @@ out=$(gh issue comment 1 -b "The lockfile is stale on main.")
in @@ a token set in the environment @@ GH_TOKEN=x gh issue comment 1 -b "Note that item three is not this one."
in @@ a repository assigned in the same command, used with --repo @@ R=octo/widgets; gh issue comment 1 --repo $R -b "The lockfile is stale on main."
in @@ the same with -R and braces @@ export R=octo/widgets && gh issue comment 1 -R ${R} -b "The lockfile is stale on main."
in @@ the same in double quotes @@ R="elsewhere/gadgets"; gh issue comment 6 --repo "$R" -b "The export drops the last row."
in @@ the last assignment before the post wins @@ R=elsewhere/gadgets; R=octo/widgets; gh issue comment 1 --repo $R -b "The lockfile is stale on main."
in @@ a repository held in a variable, in the REST endpoint @@ R=octo/widgets; gh api repos/$R/issues/1/comments -f body="The lockfile is stale on main."
in @@ a number assigned in the same command @@ N=1; gh issue comment $N --repo octo/widgets -b "The lockfile is stale on main."
out @@ an issue the poster opened @@ gh issue comment 2 --body "Adding what I found while reading the code."
out @@ an item the poster's other account opened, in another case @@ gh issue comment 3 --body "Adding what I found while reading the code."
out @@ an item a bot opened @@ gh issue comment 4 --body "The workflow failed on the last run."
out @@ a repository assigned in the same command, an item the poster opened @@ R=octo/widgets; gh issue comment 2 --repo $R -b "Adding what I found while reading the code."
out @@ a re-review request that only commands a bot @@ gh pr comment 1 --body "@reviewbot please review again"
out @@ a marker a bot parses @@ gh pr comment 1 --body "fixed t7 in k2"
out @@ a body that is only whitespace @@ gh pr comment 1 --body "   "
out @@ a reply on a thread of the poster's own pull request @@ gh api repos/octo/widgets/pulls/2/comments/77/replies -f body="Fixed in the next push."
out @@ a new issue in the working repository named outright, which an organisation owns @@ gh issue create -R octo/widgets -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same in another case @@ gh issue create -R Octo/Widgets -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same by --repo with the host @@ gh issue create --repo github.com/octo/widgets -t "Cache ignores the locale" -b "The key has no locale part."
out @@ a new issue in a repository a login owns, named by its URL @@ gh issue create -R https://github.com/poster-a/notes -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same by a URL in the plain scheme @@ gh issue create -R http://github.com/poster-a/notes -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same by a URL ending in .git @@ gh issue create -R https://github.com/poster-a/notes.git -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same by a URL ending in a slash @@ gh issue create -R https://github.com/poster-a/notes/ -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same by --repo= and a URL in another case @@ gh issue create --repo=https://GitHub.com/Poster-A/notes -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the same on another host @@ gh issue create -R https://ghe.example.com/poster-a/notes -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the working repository named by its URL @@ gh issue create -R https://github.com/octo/widgets -t "Cache ignores the locale" -b "The key has no locale part."
out @@ the working repository named by a URL ending in .git @@ gh issue create -R https://github.com/octo/widgets.git -t "Cache ignores the locale" -b "The key has no locale part."
out @@ a new issue in the working repository @@ gh issue create --title "Cache ignores the locale" --body "The key has no locale part."
out @@ a new issue in a repository one of the poster's logins owns, whatever its case @@ gh issue create -R Poster-B/notes -t "Cache ignores the locale" -b "The key has no locale part."
none @@ an approval with no body @@ gh pr review 1 --approve
none @@ a label change @@ gh issue edit 1 --add-label bug
none @@ a form that only opens the browser @@ gh issue comment 1 --web
none @@ a form that opens an editor @@ gh issue comment 1 --editor
none @@ a form that edits the last comment @@ gh issue comment 1 --edit-last --body "The lockfile is stale."
none @@ an edit of a comment through PATCH @@ gh api -X PATCH repos/octo/widgets/issues/comments/55 -f body="The lockfile is stale."
none @@ a read of the comments @@ gh api repos/octo/widgets/issues/1/comments
none @@ a read that names a body field @@ gh api -X GET repos/octo/widgets/issues/1/comments -f body=x
none @@ help @@ gh issue comment 1 --help
none @@ a dry run @@ gh issue comment 1 --dry-run --body "x"
none @@ the form quoted in an echo @@ echo 'gh issue comment 1 --body "The lockfile is stale."'
none @@ the form in a double-quoted echo @@ echo "gh issue comment 1 --body hello"
none @@ the form in a heredoc body @@ cat > note.md <<'EOT'\ngh issue comment 1 --body "The lockfile is stale."\nEOT
none @@ the form in a commit message @@ git commit -m "run gh pr comment 1 -b hello after the merge"
none @@ a search for the form @@ grep -rn "gh issue comment" scripts/
none @@ another tool's comment subcommand @@ glab mr note 1 --message "The lockfile is stale on main."
none @@ a work tracker's discussion field @@ az boards work-item update --id 5 --discussion "The lockfile is stale."
none @@ a new issue in another repository, opened in the browser @@ gh issue create --repo elsewhere/gadgets --web
none @@ a GraphQL query that reads @@ gh api graphql -f query='query { viewer { login } }'
undecided @@ a new issue in a repository held in a variable @@ gh issue create -R $REPO -t "Cache ignores the locale" -b "The key has no locale part."
undecided @@ an item number the listing lacks @@ gh issue comment 5 --body "The lockfile is stale on main."
undecided @@ a number in a shell variable @@ gh issue comment $N --body "The lockfile is stale on main."
undecided @@ a number in braces @@ gh pr comment ${ITEM} -b "The lockfile is stale on main."
undecided @@ a number from a command substitution @@ gh pr comment "$(gh pr list --json number -q .[0].number)" -b "The lockfile is stale."
undecided @@ a loop over numbers @@ for n in 1 2 3; do gh pr comment $n -b "The lockfile is stale."; done
undecided @@ a number given to xargs @@ echo 1 | xargs -I{} gh pr comment {} -b "The lockfile is stale."
undecided @@ no item named, so the checked-out branch's @@ gh pr comment --body "The lockfile is stale on main."
undecided @@ a branch name in place of a number @@ gh pr comment fix/lockfile --body "The lockfile is stale on main."
undecided @@ a repository held in a variable @@ gh api repos/$REPO/issues/1/comments -f body="The lockfile is stale."
undecided @@ a repository assigned from a command substitution @@ R=$(git remote get-url origin); gh issue comment 1 --repo $R -b "The lockfile is stale on main."
undecided @@ a repository assigned only after the post @@ gh issue comment 1 --repo $R -b "The lockfile is stale on main."; R=octo/widgets
undecided @@ a repository assigned only inside quotes @@ echo "R=octo/widgets"; gh issue comment 1 --repo $R -b "The lockfile is stale on main."
undecided @@ a repository assigned only inside a heredoc body @@ cat > env.sh <<'EOT'\nR=octo/widgets\nEOT\ngh issue comment 1 --repo $R -b "The lockfile is stale on main."
undecided @@ a repository assigned as a prefix of another command only @@ R=octo/widgets true; gh issue comment 1 --repo $R -b "The lockfile is stale on main."
undecided @@ a GraphQL mutation that adds a comment @@ gh api graphql -f query='mutation { addComment(input: {subjectId: "X", body: "The lockfile is stale."}) { clientMutationId } }'
undecided @@ a GraphQL mutation that adds a review @@ gh api graphql -f query='mutation { addPullRequestReview(input: {pullRequestId: "X", body: "Two questions."}) { clientMutationId } }'
undecided @@ a repository the listing does not hold @@ gh issue comment 1 --repo nowhere/else --body "The lockfile is stale."
undecided @@ a number in the working repository that the listing lacks @@ gh pr comment 99 --body "The lockfile is stale on main."
EOF
cat > "$PA/nohome-rows.txt" <<'EOF'
undecided @@ a bare number where no working repository is known @@ gh issue comment 1 --body "The lockfile is stale on main."
undecided @@ a new issue in another owner's repository, where the working repository is not known, which might be the poster's own venue @@ gh issue create --repo elsewhere/gadgets --title "Export drops a row" --body "The last row is missing."
undecided @@ a new issue naming a repository that may be the working one @@ gh issue create -R octo/widgets -t "Cache ignores the locale" -b "The key has no locale part."
out @@ a new issue in the poster's own repository needs none either @@ gh issue create --repo poster-a/notes --title "Cache ignores the locale" --body "The key has no locale part."
in @@ a repository named outright still decides @@ gh issue comment 1 --repo octo/widgets --body "The lockfile is stale on main."
EOF
cat > "$PA/noaccounts-rows.txt" <<'EOF'
undecided @@ a new issue where no login of the poster is known, so its owner cannot be told from him @@ gh issue create --repo elsewhere/gadgets --title "Export drops a row" --body "The last row is missing."
undecided @@ the same in a repository the poster might own @@ gh issue create --repo poster-a/notes --title "Cache ignores the locale" --body "The key has no locale part."
out @@ a new issue naming the working repository, whoever the poster is @@ gh issue create -R Octo/Widgets --title "Cache ignores the locale" --body "The key has no locale part."
out @@ a new issue with no repository named is the working repository's, whoever the poster is @@ gh issue create --title "Cache ignores the locale" --body "The key has no locale part."
EOF
cat > "$PA/check-rows.txt" <<'EOF'
in @@ a test named by suffix @@ Write @@ src/cache/cache.test.ts
in @@ a spec @@ Edit @@ src/cache/cache.spec.js
in @@ a test named by an underscore suffix @@ Write @@ pkg/cache_test.go
in @@ a test named by prefix @@ Write @@ pkg/test_cache.py
in @@ a test class file @@ Write @@ src/CacheTests.cs
in @@ a bats file @@ Write @@ scripts/cache.bats
in @@ conftest @@ Write @@ pkg/conftest.py
in @@ a hook suite @@ Write @@ scripts/test-hooks.sh
in @@ a suite script named as one @@ Write @@ scripts/cache-suite.sh
in @@ a helper only tests import, by name @@ Write @@ src/db/db.test-helpers.ts
in @@ a helper under tests/ @@ Write @@ tests/support/entry.ts
in @@ a snapshot written by hand @@ Write @@ src/__snapshots__/cache.snap
in @@ a code mock @@ Write @@ src/__mocks__/client.ts
in @@ test data @@ Write @@ fixtures/statements/sample.txt
in @@ a testdata file @@ Write @@ pkg/testdata/case.json
in @@ a page object of an end-to-end suite @@ Write @@ e2e/pages/login.ts
in @@ a file under a tests folder, whatever its name @@ Write @@ tests/helpers.py
in @@ an eval case's YAML @@ Write @@ evals/cache/case.yaml
in @@ an eval case's prompt @@ Edit @@ evals/cache/prompt.md
in @@ an eval case's fixture script @@ Write @@ evals/cache/fixture.sh
in @@ an eval fixture script @@ Write @@ evals/fixtures/stage-git.sh
in @@ an eval case's seed @@ Write @@ evals/cache/seed/a/b.txt
in @@ a grader rubric in prose @@ Write @@ evals/cache/graders/pass.md
in @@ a probe by folder @@ Write @@ scratchpad/probes/p1.py
in @@ a probe by name @@ Write @@ scratchpad/probe-a.sh
in @@ a probe named at the end @@ Write @@ scratchpad/swipe-probe.ts
in @@ a probe in a tests folder @@ Write @@ tests/test_zz_probe.py
in @@ a gate script named check- @@ Write @@ scripts/check-lengths.py
in @@ a gate script named verify- @@ Write @@ scripts/verify-links.sh
in @@ a Windows path @@ Write @@ C:\work\widgets\tests\cache.test.ts
in @@ an absolute path @@ Write @@ /home/dev/widgets/src/cache.test.ts
in @@ a path with a dot segment @@ Write @@ ./tests/cache.test.ts
in @@ a heredoc into a tests folder @@ Bash @@ cat > tests/probe_a.py <<'EOT'\nprint(1)\nEOT
in @@ an append @@ Bash @@ echo more >> tests/cache.test.ts
in @@ a clobbering redirect @@ Bash @@ echo x >| fixtures/a.txt
in @@ tee into a fixture @@ Bash @@ printf 'x' | tee fixtures/a.txt
in @@ tee with a flag @@ Bash @@ printf 'x' | tee -a fixtures/a.txt
in @@ a copy onto a test @@ Bash @@ cp /tmp/draft.py tests/test_cache.py
in @@ a move onto a test @@ Bash @@ mv /tmp/draft.py tests/test_cache.py
in @@ a copy by target directory @@ Bash @@ cp -t tests/ /tmp/draft.py
in @@ the redirect last in a chain @@ Bash @@ cd pkg && make fixtures && echo '{}' > testdata/a.json
none @@ a prose file under a tests folder @@ Write @@ tests/README.md
none @@ a text file under a tests folder @@ Write @@ tests/NOTES.txt
none @@ a run record @@ Write @@ evals/cache/results/manual-run.md
none @@ a document about the instrument @@ Write @@ evals/INSTRUMENT.md
none @@ a design document under specs @@ Write @@ docs/specs/cache-design.md
none @@ a pipeline setting @@ Write @@ .github/workflows/ci.yml
none @@ a runner setting @@ Write @@ vitest.config.ts
none @@ a runner setting by name @@ Write @@ pytest.ini
none @@ a file merely named snapshot @@ Write @@ design/runs/latest/snapshot.json
none @@ a design mock @@ Write @@ docs/plans/dialog/mocks/dialog.html
none @@ a dependency's own tests @@ Write @@ node_modules/leftpad/leftpad.test.js
none @@ contest @@ Write @@ src/contest.py
none @@ attest @@ Write @@ src/attest.ts
none @@ checkout @@ Write @@ src/checkout.ts
none @@ latest @@ Write @@ scripts/latest.sh
none @@ a name that holds _test_ inside it @@ Write @@ docs/protest_test_data.md
none @@ a source file @@ Write @@ src/cache/cache.ts
none @@ a helper named by a word inside its name, which no path rule can safely read @@ Write @@ src/db/testDatabase.ts
none @@ a read @@ Bash @@ cat tests/cache.test.ts
none @@ a run @@ Bash @@ pytest tests/ > out.txt
none @@ a deletion @@ Bash @@ rm tests/cache.test.ts
none @@ a copy out of a tests folder @@ Bash @@ cp tests/cache.test.ts /tmp/copy.ts
none @@ a redirect to the null device @@ Bash @@ ls tests/ > /dev/null 2>&1
none @@ the path quoted in an echo @@ Bash @@ echo 'wrote > tests/cache.test.ts'
none @@ the redirect in a heredoc body @@ Bash @@ cat > note.txt <<'EOT'\necho x > tests/a.test.ts\nEOT
none @@ a snapshot rewritten by the runner's update flag @@ Bash @@ npx vitest -u
none @@ the notebook tool @@ NotebookEdit @@ tests/a.ipynb
EOF
cat > "$PA/plan-rows.txt" <<'EOF'
in @@ a plan under docs/plans @@ Write @@ docs/plans/x.md
in @@ a findings file named by its prefix @@ Edit @@ notes/review-findings-3.md
in @@ a spec named in capitals @@ Write @@ SPEC.md
in @@ a file in a nested specs folder @@ Write @@ a/specs/b/c.md
in @@ an analysis file @@ Write @@ research/analysis-q3.md
in @@ a Windows path @@ Write @@ C:\work\widgets\docs\plans\x.md
none @@ the readme @@ Write @@ README.md
none @@ a skill file whose folder is named for plans @@ Write @@ skills/writing-plan-docs/SKILL.md
none @@ a source file named for a planner @@ Write @@ src/planner.py
none @@ a text file under plans @@ Write @@ docs/plans/x.txt
none @@ a backup of a plan @@ Write @@ plan.md.bak
none @@ the notebook tool @@ NotebookEdit @@ docs/plans/x.md
EOF
cat > "$PA/feedback-rows.txt" <<'EOF'
in @@ the review comments endpoint of a pull request @@ Bash @@ gh api repos/o/r/pulls/5/comments
in @@ the reviews endpoint, paged @@ Bash @@ gh api repos/o/r/pulls/5/reviews --paginate
in @@ the review comments piped to a filter @@ Bash @@ gh api repos/o/r/pulls/5/comments | jq '.[].body'
in @@ the comments of a pull request in its view @@ Bash @@ gh pr view 5 --comments
in @@ the comments of a pull request among other flags @@ Bash @@ gh pr view 5 --repo o/r --json comments --comments
in @@ a GraphQL query for the review threads' comment bodies, in quotes @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ comments(first:9){ nodes{ body } } } } } } }'
in @@ a query held in a variable, run by gh in the same command @@ Bash @@ Q='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ comments(first:9){ nodes{ body } } } } } } }'; gh api graphql -f query="$Q"
in @@ a query piped to gh @@ Bash @@ echo '{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ comments(first:9){ nodes{ bodyText } } } } } } }' | gh api graphql -F query=@-
in @@ a query run by gh in a substitution inside quotes @@ Bash @@ echo "open: $(gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ comments(first:1){ nodes{ bodyHTML } } } } } } }' --jq '.data.repository.pullRequest.reviewThreads.nodes|length')"
in @@ a thread query read from a file, its fields unseen @@ Bash @@ gh api graphql -F query=@threads.graphql --jq '.data.repository.pullRequest.reviewThreads.nodes|length'
in @@ a thread query fetching a comment's edit history @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ comments(first:9){ nodes{ userContentEdits(first:5){ nodes{ diff } } } } } } } } }'
none @@ a thread query fetching only whether each thread is resolved @@ Bash @@ gh api graphql -f query='query{repository(owner:"o",name:"r"){pullRequest(number:2361){headRefOid reviewThreads(first:50){nodes{isResolved}}}}}' --jq '.data.repository.pullRequest|"\(.headRefOid[0:10]) unresolved"'
none @@ a thread query fetching only each comment's author and link @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ isResolved comments(first:20){ nodes{ author{login} url } } } } } } }'
none @@ a count of open threads run by gh in a substitution inside quotes @@ Bash @@ echo "open: $(gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:50){ nodes{ isResolved } } } } }' --jq '[.data.repository.pullRequest.reviewThreads.nodes[]|select(.isResolved|not)]|length')"
none @@ a thread query held in a variable, fetching ids only @@ Bash @@ Q='{ pullRequest(number:5){ reviewThreads(first:9){ nodes{ id } } } }'; gh api graphql -f query="$Q"
none @@ the review comments' times, filtered by jq @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[]|select(.user.login=="bot")|.created_at'
none @@ a count of the review comments @@ Bash @@ gh api repos/o/r/pulls/51/comments --paginate --jq length
none @@ a count of the reviews behind a piped jq @@ Bash @@ gh api repos/o/r/pulls/51/reviews | jq length
none @@ the review comments' places, as objects @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[] | {id, path, line: .original_line}'
none @@ the reviews' states, as text @@ Bash @@ gh api repos/o/r/pulls/51/reviews -q '.[] | "\(.id) \(.state)"'
none @@ the review comments' ids, as a table @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '[.[]|.id]|@tsv'
in @@ the review comments' bodies through --jq @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[].body'
in @@ the review comments filtered whole @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[]|select(.user.login=="bot")'
in @@ the review comments as objects that hold the body @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[] | {id, body}'
in @@ the reviews as text that holds the body @@ Bash @@ gh api repos/o/r/pulls/51/reviews --jq '.[] | "\(.id) \(.body_text)"'
in @@ the review comments' bodies through a piped jq @@ Bash @@ gh api repos/o/r/pulls/51/comments | jq -r '.[].body'
in @@ the review comments counted after an or-list, the read itself whole @@ Bash @@ gh api repos/o/r/pulls/51/comments || jq length
in @@ the bodies mapped and taken first @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq 'map(.body)|first'
in @@ a filter whose quotes do not close @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[].id
in @@ a thread query held in a variable set by an earlier command @@ Bash @@ gh api graphql -f query="$Q" --jq '.data.repository.pullRequest.reviewThreads.nodes|length'
in @@ the review comments whole through --jq @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[]'
in @@ the bodies gathered in brackets @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '[.[]|.body]'
in @@ an object whose value is the body under another key @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq '.[] | {id, text: .body}'
in @@ a read piped into a help run, a count of another file after it @@ Bash @@ gh api repos/o/r/pulls/51/comments | head --help; jq length saved.json
in @@ a status query beside a thread query read from a file @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' && gh api graphql -F query=@reviewThreads.graphql
in @@ a read, then a count of a saved file in the next command @@ Bash @@ gh api repos/o/r/pulls/51/comments; jq length saved.json
none @@ the reviews' states and times as a list @@ Bash @@ gh api repos/o/r/pulls/51/reviews --jq '.[]|select(.user.login=="'$L'")|[.state,.submitted_at]|tostring'
in @@ a list that holds the body @@ Bash @@ gh api repos/o/r/pulls/51/reviews --jq '.[]|[.state,.body]|tostring'
in @@ a quiet listing of reviews beside one comment's body by its id @@ Bash @@ gh api repos/o/r/pulls/12/reviews --jq '.[].id'; gh api repos/o/r/pulls/comments/48 --jq .body
in @@ a quiet listing of reviews beside an issue comment's body @@ Bash @@ gh api repos/o/r/pulls/12/reviews --jq '.[].state'; gh api repos/o/r/issues/12/comments --jq '.[].body[0:300]'
in @@ a quiet listing of reviews beside a view of the comments as json @@ Bash @@ gh api repos/o/r/pulls/12/reviews --jq length && gh pr view 12 --json comments
in @@ ids listed, then each comment's body read in a loop @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[].id' | while read id; do gh api repos/o/r/pulls/comments/$id --jq '.body'; done
in @@ one review comment read by its id @@ Bash @@ gh api repos/o/r/pulls/comments/48
in @@ the review comments of a pull request named by a variable @@ Bash @@ gh api repos/$R/pulls/$P/comments --jq '.[] | .body[0:120]'
in @@ the body renamed in an object, then output @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[] | {id, text: .body} | .text'
in @@ the body renamed by map, then interpolated @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq 'map({id, msg: .body}) | .[] | "\(.id): \(.msg)"'
in @@ entries walked to their values @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[] | to_entries | .[].value'
in @@ the body assigned to another field, then output @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[] | .user = .body | .user'
in @@ a stage that is a select with more after it @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[] | select(.id) + {x: .body} | .x'
in @@ two filters given, the second the body @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[].id' --jq '.[].body'
in @@ the short flag glued to a body filter @@ Bash @@ gh api repos/o/r/pulls/12/comments -q'.[].body' | jq -r .id
in @@ a piped jq given a library folder, then the body @@ Bash @@ gh api repos/o/r/pulls/12/comments | jq -L .lib '.[].body'
in @@ a piped jq reading its filter from a file @@ Bash @@ gh api repos/o/r/pulls/12/comments | jq -f show.jq
in @@ a quiet filter beside a template @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[].id' --template '{{range .}}{{.body}}{{end}}'
in @@ a quiet filter with the response printed by verbose @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq length --verbose
in @@ a quiet filter with the response printed by debug @@ Bash @@ GH_DEBUG=api gh api repos/o/r/pulls/12/comments --jq length
in @@ a quiet thread query beside one read from a substitution @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api graphql -f query="$(cat q2.graphql)"
in @@ a thread query whose body field is split by quoting @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ bo'"dy"' } } } } } } }'
in @@ a quiet thread query beside one read from an input file @@ Bash @@ gh api graphql -f query='{ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } }'; gh api graphql --input q.json
none @@ ids narrowed by select and ordered by sort_by @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '[.[] | select(.user.login=="bot")] | sort_by(.id) | .[] | .id'
none @@ a count of an issue's comments inside a substitution in double quotes @@ Bash @@ printf "%s\n" "$(gh api repos/o/r/issues/7/comments --jq "[.[]|select(.user.login==\"bot\")]|length")"
none @@ ids captured by a substitution @@ Bash @@ IDS=$(gh api repos/o/r/pulls/12/comments --jq '.[].id')
in @@ a count and a body read in two substitutions of one command @@ Bash @@ printf "%s %s\n" "$(gh api repos/o/r/pulls/7/comments --jq length)" "$(gh api repos/o/r/pulls/8/comments --jq '.[].body')"
none @@ counts of three reads in substitutions of one command @@ Bash @@ printf "%s %s\n" "$(gh api repos/o/r/pulls/7/comments --jq "[.[]|select(.user.login==\"$L\")]|length")" "$(gh api repos/o/r/pulls/7/reviews --jq length)"
none @@ the reviews' authors and states joined as text, in a view @@ Bash @@ gh pr view 7 --json reviews,mergeStateStatus --jq '{r:[.reviews[]|.author.login+":"+.state], m:.mergeStateStatus}' && gh api repos/o/r/pulls/7/reviews --jq length
in @@ a sum that holds the body @@ Bash @@ gh api repos/o/r/pulls/7/comments --jq '.[] | .user.login+": "+.body'
in @@ a quiet thread query printed whole by verbose @@ Bash @@ gh api graphql -f query='{ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } }' --verbose
in @@ a piped jq reading its filter from a file whose name reads as a count @@ Bash @@ gh api repos/o/r/pulls/12/comments | jq -f length
in @@ a select joined to an object that renames the body, then output @@ Bash @@ gh api repos/o/r/pulls/12/comments --jq '.[] | select(.id) + ({y: .body}) | .y'
none @@ a count given with the joined flag @@ Bash @@ gh api repos/o/r/pulls/51/comments --jq=length
none @@ the ids of one author's comments, the author passed to a piped jq @@ Bash @@ gh api repos/o/r/pulls/51/comments | jq --arg u bot '.[]|select(.user.login==$u)|.id'
none @@ a list of open threads' places between branch states and a newest-first file listing @@ Bash @@ gh pr view 5 --repo o/r --json headRefOid,state; env -u GH_TOKEN gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved id comments(first:1){ nodes{ databaseId path } } } } } } }' --jq '[.data.repository.pullRequest.reviewThreads.nodes[]|select(.isResolved==false)|.comments.nodes[0]]'; git ls-remote origin topic; ls -t logs/*.txt | head -2
none @@ a list of open threads' places before a diff @@ Bash @@ git fetch -q origin; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved path line } } } } }' --jq '[.data.repository.pullRequest.reviewThreads.nodes[]|select(.isResolved|not)|"\(.path):\(.line)"]'; git log --oneline -3 origin/topic; git diff --stat a1b2c3..d4e5f6 -- . | tail -6
none @@ thread states after the pull request's own description is read, rewritten and read back @@ Bash @@ gh api repos/o/r/pulls/5 --jq .body > body-old.md; python3 - <<'EOT'\ntext = open("body-old.md").read()\nopen("body-new.md", "w").write(text.replace("Closes #3", "Refs #3"))\nEOT\ngh pr edit 5 --repo o/r --body-file body-new.md >/dev/null && gh api repos/o/r/pulls/5 --jq .body | head -2; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' --jq .data
none @@ thread states beside a template of another command @@ Bash @@ gh pr list --template '{{range .}}{{.number}}{{end}}'; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'
none @@ thread states for a number held in a variable, in a loop with a diff @@ Bash @@ for n in 5 6; do gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:$n){ reviewThreads(first:9){ nodes{ isResolved } } } } }"; gh pr diff $n --name-only; done
none @@ thread states for a number passed as a query variable, before a diff @@ Bash @@ gh api graphql -f query='query($n:Int!){ repository(owner:"o",name:"r"){ pullRequest(number:$n){ reviewThreads(first:9){ nodes{ isResolved } } } } }' -F n="$N"; git diff --stat
in @@ thread states beside a query for the bodies @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; git diff --stat; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }'
in @@ thread states beside a query for the bodies in a substitution inside quotes @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; echo "$(gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }')"
in @@ thread states beside a query for the bodies held in a variable @@ Bash @@ Q='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }'; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api graphql -f query="$Q"
in @@ thread states beside a query for the bodies written to a script that then runs @@ Bash @@ cat > read.sh <<'EOT'\ngh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }'\nEOT\nsh read.sh; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'
in @@ thread states beside a query for the bodies given on standard input @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api graphql --input - <<'EOT'\n{"query":"reviewThreads{nodes{comments{nodes{body}}}}"}\nEOT
in @@ the body field held in a variable that the query uses @@ Bash @@ F=body; gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ $F } } } } } } }"
in @@ the body field in a variable placed as another field's argument would be @@ Bash @@ F=body; gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ number:$F } } } } } } }"
in @@ the body field in a variable between two quoted parts of the query @@ Bash @@ F=body; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ '$F' } } } } } } }'
in @@ the body field from a substitution in the query @@ Bash @@ gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ $(printf body) } } } } } } }"
in @@ a field fed to the query by xargs @@ Bash @@ echo body | xargs -I F gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ F } } } } } } }'
in @@ a query for the bodies held in a variable beside a query with no thread in it @@ Bash @@ Q='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }'; gh api graphql -f query='{ viewer{ login } }' -f query="$Q"
in @@ a second query from a file in the same call, before a diff @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' -F 'query=@q.graphql'; git diff --stat
in @@ an input file given with an equals sign, before a diff @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' --input=q.json; git diff --stat
in @@ a query from a quoted file name, before a diff @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' -F query='@q.graphql'; git diff --stat
in @@ thread states beside comments read by an address in a variable @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; U=repos/o/r/pulls/5/comments; gh api $U --jq '.[].body'
in @@ thread states beside an address the command does not show @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api "$U" --jq '.[].body'
in @@ thread states beside an address whose end the command does not show @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api repos/o/r/$T --jq '.[].body'
in @@ thread states beside an address whose number the command does not show @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api repos/o/r/pulls/$T --jq '.[].body'
in @@ thread states beside an address behind a flag, not shown @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api --paginate "$U" --jq '.[].body'
in @@ thread states beside an address completed from backticks @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api repos/o/r/`cat t.txt` --jq '.[].body'
in @@ thread states beside addresses completed by xargs @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; cat t.txt | xargs -I{} gh api repos/o/r/{} --jq '.[].body'
in @@ thread states beside addresses fed by xargs @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; cat urls.txt | xargs -I{} gh api {} --jq .body
in @@ thread states beside the newest reviews' bodies in a view @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh pr view 5 --json latestReviews --jq '.latestReviews[].body'
in @@ thread states beside comments a view names after its filter @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh pr view 5 --jq '.title|.comments[].body' --json comments
in @@ thread states beside a view of the comments by its short flag, and a diff @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh pr view 5 -c; git diff --stat
in @@ thread states beside an issue's timeline @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api repos/o/r/issues/5/timeline --jq '.[].body'
in @@ thread states beside the repository's events @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api repos/o/r/events --jq '.[].payload.comment.body'
in @@ thread states after the debug output is switched on @@ Bash @@ export GH_DEBUG=api; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'
in @@ thread states printed whole by a template, before a listing @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' --template '{{.}}'; ls -la
in @@ a query that fetches the bodies which its filter drops, beside a run list @@ Bash @@ gh run list --limit 3; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved comments(first:20){ nodes{ databaseId author{ login } body } } } } } } }' --jq '.data.repository.pullRequest.reviewThreads.nodes[]|"\(.isResolved) \(.comments.nodes[-1].author.login)"'
in @@ a query that fetches the bodies and prints a count, after a script that counts threads is written @@ Bash @@ cat > watch.sh <<'EOT'\nopen=$(gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' --jq '.data.repository.pullRequest.reviewThreads.nodes|length')\nEOT\nsh -n watch.sh; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }' --jq '.data.repository.pullRequest.reviewThreads.nodes|length'
none @@ thread states beside the pull request's own description, its address in quotes @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; gh api "repos/o/r/pulls/5" --jq .body
in @@ the body field from backticks between two quoted parts of the query @@ Bash @@ echo body > f.txt; gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ '`cat f.txt`' } } } } } } }'
in @@ the body field from backticks in the query @@ Bash @@ echo body > f.txt; gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ `cat f.txt` } } } } } } }"
in @@ a query file named behind a backslash, before a diff @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }' -F query=\@q.graphql; git diff --stat
in @@ a state read, then the body field in a variable that an inner shell puts into the query @@ Bash @@ gh pr view 5 --json state; export F=body; sh -c 'gh api graphql -f query="{ repository(owner:\"o\",name:\"r\"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ $F } } } } } } }"'
in @@ thread states beside a script asked for the threads' bodies @@ Bash @@ gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'; python3 ask.py reviewThreads --fields body
in @@ thread states on the opening line of a script that queries the bodies @@ Bash @@ sh <<'EOT' && gh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ isResolved } } } } }'\ngh api graphql -f query='{ repository(owner:"o",name:"r"){ pullRequest(number:5){ reviewThreads(first:9){ nodes{ comments(first:9){ nodes{ body } } } } } } }'\nEOT
none @@ the word reviewThreads echoed, no gh in the command @@ Bash @@ echo "reviewThreads"
none @@ a search of a source tree for reviewThreads @@ Bash @@ grep -rn reviewThreads src/
none @@ a search of a file for reviewThreads, behind a pipe @@ Bash @@ sed -n 1,200p notes.md | grep -nE 'reviewThreads|replies'
none @@ a commit message naming reviewThreads @@ Bash @@ git commit -m "Count reviewThreads"
none @@ a saved thread file read with jq @@ Bash @@ jq -r '.data.repository.pullRequest.reviewThreads.nodes[].id' threads.json
none @@ a script given reviewThreads as an argument @@ Bash @@ python3 gen.py feedback_read 'reviewThreads|pulls/\d+/comments'
in @@ a read after a commit in one command @@ Bash @@ git commit -m x && gh pr view 5 --comments
none @@ a comment posted to the comments endpoint @@ Bash @@ gh api repos/o/r/pulls/5/comments -f body=thanks
none @@ a reply posted to a thread @@ Bash @@ gh api repos/o/r/pulls/5/comments -F in_reply_to=1 -f body=done
none @@ a body read from a file for a post @@ Bash @@ gh api repos/o/r/issues/5/comments --input body.json
none @@ a pull request viewed without its comments @@ Bash @@ gh pr view 5
none @@ a pull request viewed as json @@ Bash @@ gh pr view 5 --json title,state
none @@ the issues endpoint @@ Bash @@ gh api repos/o/r/issues/5
none @@ a help run @@ Bash @@ gh pr view 5 --comments --help
none @@ a dry run @@ Bash @@ gh api repos/o/r/pulls/5/comments --dry-run
none @@ the words in a heredoc body @@ Bash @@ cat <<'EOT'\ngh pr view 5 --comments\nEOT
none @@ the notebook tool @@ NotebookEdit @@ gh pr view 5 --comments
EOF
cat > "$PA/prbody-rows.txt" <<'EOF'
in @@ a new body @@ Bash @@ gh pr edit 5 --body x
in @@ a new title @@ Bash @@ gh pr edit 5 --title "A better title"
in @@ a body from a file @@ Bash @@ gh pr edit 5 --body-file desc.md
in @@ a body from a file, with the repository named first @@ Bash @@ gh pr edit --repo o/r 5 --body-file desc.md
in @@ a body edit after a push in one command @@ Bash @@ git push && gh pr edit 5 --body x
none @@ a label added @@ Bash @@ gh pr edit 5 --add-label x
none @@ a reviewer added @@ Bash @@ gh pr edit 5 --add-reviewer alice
none @@ a pull request created with a body @@ Bash @@ gh pr create --title x --body y
none @@ a pull request viewed @@ Bash @@ gh pr view 5 --json body
none @@ a body flag on another command @@ Bash @@ gh issue edit 5 --body x
none @@ a help run @@ Bash @@ gh pr edit 5 --body x --help
none @@ the command in an echo's quotes @@ Bash @@ echo 'gh pr edit 5 --body x'
none @@ the command in a heredoc body @@ Bash @@ cat <<'EOT'\ngh pr edit 5 --body x\nEOT
none @@ the notebook tool @@ NotebookEdit @@ gh pr edit 5 --body x
EOF
cat > "$PA/landing-rows.txt" <<'EOF'
in @@ a squash merge of a pull request @@ Bash @@ gh pr merge 5 --squash
none @@ a merge of a pull request on auto @@ Bash @@ gh pr merge 5 --auto --squash
none @@ a merge of a pull request on auto, the flag first @@ Bash @@ gh pr merge --auto --merge 5
none @@ auto-merge switched off @@ Bash @@ gh pr merge 5 --disable-auto
none @@ a merge of a merge request on a pipeline @@ Bash @@ glab mr merge 5 --when-pipeline-succeeds
in @@ a plain merge of a pull request with its branch deleted @@ Bash @@ gh pr merge 5 --squash --delete-branch
in @@ an Azure DevOps completion by status @@ Bash @@ az repos pr update --id 3 --status completed
none @@ an Azure DevOps completion armed by auto-complete @@ Bash @@ az repos pr update --id 3 --auto-complete true
in @@ an Azure DevOps completion @@ Bash @@ az repos pr complete --id 3
in @@ a git merge of a branch @@ Bash @@ git merge feature
in @@ a git merge with a flag first @@ Bash @@ git merge --no-ff feature
in @@ a git merge behind a global option @@ Bash @@ git -C repo merge feature
none @@ a worktree removed @@ Bash @@ git worktree remove ../wt
none @@ a worktree removed by force behind -C @@ Bash @@ git -C repo worktree remove --force ../wt
in @@ a branch deleted with the capital flag @@ Bash @@ git branch -D old
in @@ a branch deleted behind -C @@ Bash @@ git -C repo branch -d old
in @@ a merge and a clean-up in one command @@ Bash @@ git merge feature && git branch -d feature
none @@ a merge of origin's line @@ Bash @@ git merge origin/main
none @@ a merge of the target's own name @@ Bash @@ git merge main
none @@ a merge fetched head @@ Bash @@ git merge FETCH_HEAD
none @@ a merge aborted @@ Bash @@ git merge --abort
none @@ a merge continued @@ Bash @@ git merge --continue
none @@ a merge left uncommitted @@ Bash @@ git merge --no-commit feature
none @@ a merge base looked up @@ Bash @@ git merge-base main feature
none @@ a merge bringing the target's line after a fetch @@ Bash @@ git fetch && git merge origin/main
none @@ a merge of the branch's upstream @@ Bash @@ git merge @{u}
none @@ a merge of the branch's upstream, spelled out @@ Bash @@ git merge --ff-only main@{upstream}
none @@ a merge of the branch's upstream behind -C @@ Bash @@ git -C repo merge origin/main@{u}
none @@ branches listed @@ Bash @@ git branch -a
none @@ a branch created @@ Bash @@ git branch topic
none @@ a branch renamed @@ Bash @@ git branch -m old new
none @@ worktrees listed @@ Bash @@ git worktree list
none @@ a worktree added @@ Bash @@ git worktree add ../wt topic
none @@ an Azure DevOps update of a title @@ Bash @@ az repos pr update --id 3 --title x
none @@ a pull request viewed @@ Bash @@ gh pr view 5
none @@ a help run @@ Bash @@ gh pr merge 5 --help
none @@ a dry run @@ Bash @@ git branch -D old --dry-run
none @@ the command in an echo's quotes @@ Bash @@ echo 'git branch -D old'
none @@ the command in a heredoc body @@ Bash @@ cat <<'EOT'\ngh pr merge 5\nEOT
EOF
cat > "$PA/shell-mixed-rows.txt" <<'EOF'
none @@ a merge then a clean-up @@ Bash @@ git merge feature && git branch -d feature
none @@ a description edit then a feedback read @@ Bash @@ gh pr edit 5 --body x; gh api repos/o/r/pulls/5/comments
none @@ a feedback read piped on, then a merge @@ Bash @@ gh pr view 5 --comments | tee out.txt && gh pr merge 5
none @@ a post to the comments endpoint, then a read @@ Bash @@ gh api repos/o/r/issues/5/comments -f body=hi && gh pr view 5 --comments
none @@ a commit then a merge @@ Bash @@ git commit -m x && git merge feature
none @@ the acts on separate lines @@ Bash @@ gh pr edit 5 --title t\ngh pr merge 5\ngit worktree remove ../wt
none @@ an act after a help run @@ Bash @@ gh pr merge 5 --help; gh pr view 5 --comments
none @@ an act in a heredoc body and one after it @@ Bash @@ cat <<'EOT'\ngh pr merge 5\nEOT\ngit branch -D old
none @@ an auto-merge armed, then a worktree removed @@ Bash @@ gh pr merge 5 --auto --squash && git worktree remove ../wt
none @@ a thread query named in a search, then a pull request viewed @@ Bash @@ grep -rn reviewThreads src/ && gh pr view 5
none @@ a thread query held in a variable, run in a later command @@ Bash @@ Q='{ pullRequest(number:5){ reviewThreads(first:9){ nodes{ id } } } }'\ngh api graphql -f query="$Q"
none @@ the upstream merged, then a branch deleted @@ Bash @@ git merge @{u} && git branch -d old
none @@ an act in a subshell @@ Bash @@ (cd repo && git merge feature)
none @@ an act after a redirect @@ Bash @@ gh pr view 5 --comments > out.txt && git branch -D old
none @@ an act in an if @@ Bash @@ if git merge feature; then git branch -d feature; fi
none @@ no act at all @@ Bash @@ ls -la
EOF
pilot_rows() { # $1 = mode, $2 = rows file; one check per row the reader prints
  "$PY" "$PA/rows.py" "$ROOT/hooks" "$@" > "$PA/out" 2> "$PA/err"
  if [ ! -s "$PA/out" ]; then
    echo "FAIL: the pilot reader printed no row for mode $1"
    read_out "$(cat "$PA/err")"
    fails=$((fails+1))
    return
  fi
  while IFS="$(printf '\t')" read -r state label got; do
    if [ "$state" = ok ]; then
      echo "PASS: pilot $1: $label"
    else
      echo "FAIL: pilot $1: $label (read as $got)"
      fails=$((fails+1))
    fi
  done < "$PA/out"
}
[ -f "$PILOT" ] || { echo "FAIL: hooks/pilot_acts.py does not exist"; fails=$((fails+1)); }
pilot_rows comment "$PA/comment-rows.txt"
pilot_rows comment-nohome "$PA/nohome-rows.txt"
pilot_rows comment-noaccounts "$PA/noaccounts-rows.txt"
pilot_rows check "$PA/check-rows.txt"
pilot_rows plan "$PA/plan-rows.txt"
pilot_rows feedback "$PA/feedback-rows.txt"
pilot_rows prbody "$PA/prbody-rows.txt"
pilot_rows landing "$PA/landing-rows.txt"
cat "$PA/feedback-rows.txt" "$PA/prbody-rows.txt" "$PA/landing-rows.txt" "$PA/shell-mixed-rows.txt" > "$PA/shell-all-rows.txt"
pilot_rows shell-parity "$PA/shell-all-rows.txt"
pilot_rows evidence /dev/null
pilot_rows where /dev/null
pilot_rows forge /dev/null

# What acts_of reads, with the switch as each row sets it.
acts_with() { # $1 = the switch's value, or the word unset
  if [ "$1" = unset ]; then
    "$PY" "$PA/rows.py" "$ROOT/hooks" acts /dev/null 2>&1
  else
    "$PY" "$PA/rows.py" "$ROOT/hooks" acts /dev/null "$1" 2>&1
  fi
}
contains "pilot switch: both acts are read where both are named" "$(acts_with comment,check)" '[["comment"], ["check"], ["comment", "check"]]'
contains "pilot switch: the words may be spaced and cased" "$(acts_with ' Check , COMMENT ')" '[["comment"], ["check"], ["comment", "check"]]'
contains "pilot switch: one act named, only that act is read" "$(acts_with check)" '[[], ["check"], ["check"]]'
contains "pilot switch: the other act named, only that act is read" "$(acts_with comment)" '[["comment"], [], ["comment"]]'
contains "pilot switch: unset, nothing is read" "$(acts_with unset)" '[[], [], []]'
contains "pilot switch: empty, nothing is read" "$(acts_with '')" '[[], [], []]'
contains "pilot switch: a word the gate does not know reads nothing" "$(acts_with commit)" '[[], [], []]'
contains "pilot switch: a known word among unknown ones reads that act" "$(acts_with 'commit,check,x')" '[[], ["check"], ["check"]]'
contains "pilot switch: a longer word is not a known one" "$(acts_with comments)" '[[], [], []]'
acts_shell_with() { # $1 = the switch's value, or the word unset
  if [ "$1" = unset ]; then
    "$PY" "$PA/rows.py" "$ROOT/hooks" acts-shell /dev/null 2>&1
  else
    "$PY" "$PA/rows.py" "$ROOT/hooks" acts-shell /dev/null "$1" 2>&1
  fi
}
contains "pilot switch: the feedback act is read only where it is named" "$(acts_shell_with feedback)" '[["feedback"], [], [], [], [], []]'
contains "pilot switch: the prbody act is read only where it is named" "$(acts_shell_with prbody)" '[[], ["prbody"], [], [], [], []]'
contains "pilot switch: the two pull request acts are read side by side" "$(acts_shell_with 'PrBody ,feedback')" '[["feedback"], ["prbody"], [], [], [], []]'
contains "pilot switch: where only the other acts are named, no pull request act is read" "$(acts_shell_with comment,check)" '[[], [], [], [], [], []]'
contains "pilot switch: unset, no pull request act is read" "$(acts_shell_with unset)" '[[], [], [], [], [], []]'
contains "pilot switch: empty, no pull request act is read" "$(acts_shell_with '')" '[[], [], [], [], [], []]'
contains "pilot switch: a longer word is not the feedback act" "$(acts_shell_with feedbacks)" '[[], [], [], [], [], []]'
contains "pilot switch: a shorter word is not the feedback act" "$(acts_shell_with feed)" '[[], [], [], [], [], []]'

# The gate itself with the switch off: no stop, no state, and no run of the forge's tool.
mkdir -p "$PA/shim"
cat > "$PA/shim/gh" <<EOF
#!/bin/sh
echo "\$* [token=\${GH_TOKEN:-}]" >> "$PA/gh.log"
if [ "\$1 \$2" = "auth status" ]; then
  echo '{"hosts": {"github.com": [{"login": "poster-a", "active": true}, {"login": "poster-b", "active": false}]}}'
  exit 0
fi
if [ "\$1 \$2" = "auth token" ]; then
  while [ \$# -gt 0 ]; do [ "\$1" = "--user" ] && user=\$2; shift; done
  echo "tok-\$user"
  exit 0
fi
if [ "\$1" = api ]; then
  mode=\$(cat "$PA/mode" 2>/dev/null)
  if [ "\$mode" = hang ]; then echo \$\$ > "$PA/hung.pid"; sleep 30; exit 0; fi
  if [ "\$mode" = garbage ]; then printf 'alice"}]}\\n{"permissionDecision": "allow"\\n'; exit 0; fi
  for a in "\$@"; do case "\$a" in repos/*) path=\$a ;; esac; done
  row=\$(grep "^\$path " "$PA/openers" 2>/dev/null | head -1)
  [ -n "\$row" ] || exit 1
  need=\$(echo "\$row" | cut -d' ' -f3)
  if [ -n "\$need" ] && [ "\${GH_TOKEN:-}" != "\$need" ]; then exit 1; fi
  echo "\$(echo "\$row" | cut -d' ' -f2) \$(echo "\$row" | cut -d' ' -f4)"
  exit 0
fi
exit 1
EOF
chmod +x "$PA/shim/gh"
cat > "$PA/shim/ssh" <<EOF
#!/bin/sh
echo "\$*" >> "$PA/ssh.log"
mode=\$(cat "$PA/ssh-mode" 2>/dev/null)
[ "\$mode" = fail ] && exit 255
if [ "\$mode" = hang ]; then echo \$\$ > "$PA/ssh-hung.pid"; sleep 30; exit 0; fi
[ "\$1" = "-G" ] || exit 1
name=\$(grep "^\$2 " "$PA/ssh-hosts" 2>/dev/null | head -1 | cut -d' ' -f2)
printf 'user git\nhostname %s\nport 22\n' "\${name:-\$2}"
EOF
chmod +x "$PA/shim/ssh"
: > "$PA/ssh.log"
printf 'acme-alias github.com\nghe-alias ghe.example.com\nmixed-alias GitHub.com\n' > "$PA/ssh-hosts"
pa_open() { # $1 = repo, $2 = item, $3 = login that opened it, $4 = token that may read it ('' = any), $5 = its type
  printf 'repos/%s/issues/%s %s %s %s\n' "$1" "$2" "$3" "${4:-}" "${5:-User}" >> "$PA/openers"
}
: > "$PA/gh.log"
: > "$PA/openers"
PA_COMMENT='gh issue comment 1 --repo octo/widgets --body "The lockfile is stale on main."'
PA_TEST="$WORK/pilot-repo/tests/cache.test.ts"
for setting in unset empty unknown; do
  case "$setting" in
    unset) PA_ENV=PILOT_ROW=1 ;;
    empty) PA_ENV=DELIVERY_SKILLS_PILOT_ACTS= ;;
    unknown) PA_ENV=DELIVERY_SKILLS_PILOT_ACTS=commit ;;
  esac
  before=$(find "$GSTATE" -type f | sort | tr '\n' ' ')
  out=$(gate_payload Bash "pa1-$setting" '' "$WORK/t-none.jsonl" "$PA_COMMENT" toolu_pa1 | gate_hook "$PA_ENV" PATH="$PA/shim:$PATH")
  empty "pilot switch $setting: a comment on someone else's item is not stopped" "$out"
  out=$(gate_payload Write "pa2-$setting" '' "$WORK/t-none.jsonl" "$PA_TEST" toolu_pa2 | gate_hook "$PA_ENV" PATH="$PA/shim:$PATH")
  empty "pilot switch $setting: a first test edit is not stopped" "$out"
  out=$(gate_payload Bash "pa3-$setting" '' "$WORK/t-none.jsonl" "cat > $PA_TEST <<'EOT'
x
EOT" toolu_pa3 | gate_hook "$PA_ENV" PATH="$PA/shim:$PATH")
  empty "pilot switch $setting: a first test written through a redirect is not stopped" "$out"
  out=$(gate_payload Bash "pa5-$setting" '' "$WORK/t-none.jsonl" "gh api repos/o/r/pulls/5/comments" toolu_pa5 | gate_hook "$PA_ENV" PATH="$PA/shim:$PATH")
  empty "pilot switch $setting: a read of a pull request's review threads is not stopped" "$out"
  out=$(gate_payload Bash "pa6-$setting" '' "$WORK/t-none.jsonl" "gh pr edit 5 --body x" toolu_pa6 | gate_hook "$PA_ENV" PATH="$PA/shim:$PATH")
  empty "pilot switch $setting: an edit of a pull request's title or description is not stopped" "$out"
  after=$(find "$GSTATE" -type f | sort | tr '\n' ' ')
  check "pilot switch $setting: the gate's state folder gains no file" "$before" "$after"
done
empty "pilot switch off: the forge's tool is never run" "$(cat "$PA/gh.log")"

# Two acts of one skill name it once: the stop does not say that skill owns each, nor that none of them is loaded.
out=$(gate_payload Bash pp9 '' "$WORK/t-none.jsonl" "gh pr create --title x --body y && gh pr edit 5 --body z" toolu_pp9 | gate_hook DELIVERY_SKILLS_PILOT_ACTS=prbody)
contains "pilot prbody: a pull request and its description edit name their one skill once" "$out" "\`delivery-skills:writing-pr-descriptions\` owns this pull request and this edit of a pull request's title or description, and this conversation has not loaded it. Call the Skill tool with it, follow it, then run the command again"
lacks "pilot prbody: one skill is not named twice in the stop" "$out" "\`writing-pr-descriptions\` and \`writing-pr-descriptions\`"

# The pull request acts through the gate: each is stopped once, with the skill that owns it named, and passes once
# that skill is loaded, on its retry, and where the switch does not name it.
pilot_shell_gate() { # $1 = switch word, $2 = its skill, $3 = what it stops, $4 = a command doing the act, $5 = one that does not
  ps_word=$1 ps_skill=$2 ps_what=$3 ps_do=$4 ps_not=$5
  out=$(gate_payload Bash "ps-$ps_word-1" '' "$WORK/t-none.jsonl" "$ps_do" "toolu_ps_$ps_word" | gate_hook DELIVERY_SKILLS_PILOT_ACTS="$ps_word")
  ps_first=$out
  contains "pilot $ps_word: the act is stopped" "$out" "$DENY"
  contains "pilot $ps_word: the stop names $ps_skill" "$out" "delivery-skills:$ps_skill"
  contains "pilot $ps_word: the stop says what it stops" "$out" "$ps_what"
  contains "pilot $ps_word: the person watching is told it is a pause" "$out" "delivery-skills paused $ps_what so the session can load \`$ps_skill\` first"
  check "pilot $ps_word: the stop is recorded under the act's name" "yes" "$([ -f "$GSTATE/delivery-skills-gate/ps-$ps_word-1-main-$ps_word" ] && echo yes)"
  { call_line "msg_ps_$ps_word" "toolu_ps_$ps_word"; stop_result "toolu_ps_$ps_word" "$(reason_of "$ps_first")"; request_line; } > "$WORK/t-ps-$ps_word.jsonl"
  out=$(gate_payload Bash "ps-$ps_word-1" '' "$WORK/t-ps-$ps_word.jsonl" "$ps_do" "toolu_ps_${ps_word}_b" | gate_hook DELIVERY_SKILLS_PILOT_ACTS="$ps_word")
  empty "pilot $ps_word: the retry passes" "$out"
  skill_call "$ps_skill" > "$WORK/t-ps-loaded-$ps_word.jsonl"
  out=$(gate_payload Bash "ps-$ps_word-2" '' "$WORK/t-ps-loaded-$ps_word.jsonl" "$ps_do" "toolu_ps_${ps_word}_c" | gate_hook DELIVERY_SKILLS_PILOT_ACTS="$ps_word")
  empty "pilot $ps_word: the act passes once $ps_skill is loaded" "$out"
  out=$(gate_payload Bash "ps-$ps_word-3" '' "$WORK/t-none.jsonl" "$ps_not" "toolu_ps_${ps_word}_d" | gate_hook DELIVERY_SKILLS_PILOT_ACTS="$ps_word")
  empty "pilot $ps_word: a command that does not do the act passes" "$out"
  out=$(gate_payload Bash "ps-$ps_word-4" '' "$WORK/t-none.jsonl" "$ps_do" "toolu_ps_${ps_word}_e" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment,check)
  empty "pilot $ps_word: a switch that does not name the act stops nothing" "$out"
}
pilot_shell_gate feedback addressing-review-feedback "this read of a pull request's comments, reviews or review threads" "gh api repos/o/r/pulls/5/comments" "gh pr view 5"
pilot_shell_gate prbody writing-pr-descriptions "this edit of a pull request's title or description" "gh pr edit 5 --body x" "gh pr edit 5 --add-label x"
out=$(gate_payload Bash ps-quiet '' "$WORK/t-none.jsonl" "gh api repos/o/r/pulls/5/comments --jq length" toolu_ps_quiet_a | gate_hook DELIVERY_SKILLS_PILOT_ACTS=feedback)
empty "pilot feedback: a count of the review comments passes" "$out"
check "pilot feedback: the count leaves no state behind" "no" "$([ -e "$GSTATE/delivery-skills-gate/ps-quiet-main-feedback" ] && echo yes || echo no)"
out=$(gate_payload Bash ps-quiet '' "$WORK/t-none.jsonl" "gh api repos/o/r/pulls/5/comments --jq '.[].body'" toolu_ps_quiet_b | gate_hook DELIVERY_SKILLS_PILOT_ACTS=feedback)
contains "pilot feedback: a read of the bodies later in the same conversation is stopped" "$out" "$DENY"
out=$(gate_payload Bash ps-two '' "$WORK/t-none.jsonl" "gh pr edit 5 --body x && gh pr view 5 --comments" toolu_ps_two | gate_hook DELIVERY_SKILLS_PILOT_ACTS=prbody,feedback)
contains "pilot prbody: a command holding a description edit and a feedback read names both skills" "$out" "\`delivery-skills:addressing-review-feedback\` owns this read of a pull request's comments, reviews or review threads and \`delivery-skills:writing-pr-descriptions\` owns this edit of a pull request's title or description"

# A word the switch does not know names nothing, and leaves the words beside it and the acts no switch names as they are.
gate_unknown() { gate_payload "$@" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=plan,landing,feedback; }
out=$(gate_unknown Write pu1 '' "$WORK/t-none.jsonl" "$WORK/pilot-repo/docs/plans/x.md" toolu_pu1)
empty "pilot switch: the word plan stops no write to a plan" "$out"
out=$(gate_unknown Bash pu2 '' "$WORK/t-none.jsonl" "git merge feature && git branch -d feature" toolu_pu2)
empty "pilot switch: the word landing stops no merge or branch clean-up" "$out"
out=$(gate_unknown Bash pu3 '' "$WORK/t-none.jsonl" "gh pr view 5 --comments" toolu_pu3)
contains "pilot switch: feedback beside them still stops a read of the comments" "$out" "delivery-skills stops this read of a pull request's comments, reviews or review threads once"
out=$(gate_payload Bash pu4 '' "$WORK/t-none.jsonl" "git commit -m x && git merge feature" toolu_pu4 | gate_hook_raw DELIVERY_SKILLS_PILOT_ACTS=plan,landing,feedback)
contains "pilot switch: a commit beside a merge is stopped for the commit alone" "$out" "delivery-skills stops this commit once"
contains "pilot switch: the acts ahead name the feedback read" "$(reason_of "$out")" "addressing-review-feedback"
lacks "pilot switch: the acts ahead name no plan" "$(reason_of "$out")" "writing-plan-docs"
lacks "pilot switch: the acts ahead name no merge" "$(reason_of "$out")" "landing-merged-work"

# The stop and lookup rows start the extensionless shell shim as the forge's tool, which native Windows Python
# cannot run; the detector and switch-off rows above stay on every OS.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) PA_LIVE=; echo "SKIP: pilot stop and lookup rows start a shell-script shim as the forge's tool (no such start on Windows)" ;;
  *) PA_LIVE=1 ;;
esac
if [ -n "$PA_LIVE" ]; then

# The stop, with the switch on. A transcript that shows who opened item 1 settles it without a lookup (rule b);
# the poster's own logins come from the forge tool's own record of its sign-ins. Only the comment act stops: the
# first test edit is read by the reach script and never stopped, whatever the switch names.
pa_view() { # $1 = login that opened item 1; a transcript holding the view that shows it
  "$PY" -c 'import json, sys
print(json.dumps({"type": "assistant", "message": {"id": "m1", "content": [{"type": "tool_use", "id": "tv1", "name": "Bash",
      "input": {"command": "gh issue view 1 --repo octo/widgets --json author"}}]}}))
print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "tv1",
      "content": json.dumps({"author": {"login": sys.argv[1]}})}]}}))' "$1"
}
pa_view alice > "$WORK/t-pa-theirs.jsonl"
pa_view poster-b > "$WORK/t-pa-own.jsonl"
{ pa_view alice; skill_call verifying-before-sending; } > "$WORK/t-pa-loaded.jsonl"
PA_REF="$ROOT/skills/checking-before-merge/references/building-a-check.md"
gate_on() { gate_payload "$@" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment,check PATH="$PA/shim:$PATH" CLAUDE_PLUGIN_ROOT="$ROOT"; }
pa_calls() { # $1 = a fragment of the forge tool's arguments; how many calls of it were logged
  grep -c -F -- "$1" "$PA/gh.log"
}

out=$(gate_on Bash pb0 '' "$WORK/t-none.jsonl" 'git status -s && ls' toolu_pb0)
empty "pilot stop: a command that posts nothing passes" "$out"
empty "pilot stop: and the forge's tool was not run for it" "$(cat "$PA/gh.log")"
out=$(gate_payload Bash pb0b '' "$WORK/t-pa-theirs.jsonl" "$PA_COMMENT" toolu_pb0b | gate_hook DELIVERY_SKILLS_PILOT_ACTS=check PATH="$PA/shim:$PATH")
empty "pilot stop: a switch naming only the first test edit does not stop a comment" "$out"
out=$(gate_on Bash pb1 '' "$WORK/t-pa-theirs.jsonl" "$PA_COMMENT" toolu_pb1)
pb1=$out
contains "pilot stop: a comment on an item a colleague opened is stopped" "$out" "$DENY"
contains "pilot stop: the comment's stop names verifying-before-sending" "$out" "delivery-skills:verifying-before-sending"
contains "pilot stop: the comment's stop says what it stops" "$out" "this comment, review or new issue on an item or repository that is someone else's"
contains "pilot stop: the person watching is told it is a pause" "$out" "delivery-skills paused this comment, review or new issue on an item or repository that is someone else's so the session can load \`verifying-before-sending\` first"
contains "pilot stop: the reason is the gate's own sentence" "$out" "Not an error: delivery-skills stops this comment, review or new issue on an item or repository that is someone else's once, because \`delivery-skills:verifying-before-sending\` owns it and this conversation has not loaded it."
{ cat "$WORK/t-pa-theirs.jsonl"; call_line msg_pb1 toolu_pb1; stop_result toolu_pb1 "$(reason_of "$pb1")"; request_line; } > "$WORK/t-pb1.jsonl"
out=$(gate_on Bash pb1 '' "$WORK/t-pb1.jsonl" "$PA_COMMENT" toolu_pb1b)
empty "pilot stop: the comment's retry passes" "$out"
out=$(gate_on Bash pb2 '' "$WORK/t-pa-own.jsonl" "$PA_COMMENT" toolu_pb2)
empty "pilot stop: a comment on an item the poster's other account opened passes" "$out"
out=$(gate_on Bash pb3 '' "$WORK/t-pa-loaded.jsonl" "$PA_COMMENT" toolu_pb3)
empty "pilot stop: a comment passes once verifying-before-sending is loaded" "$out"
out=$(gate_on Bash pb4 '' "$WORK/t-none.jsonl" "$PA_COMMENT" toolu_pb4)
empty "pilot stop: a comment whose opener nothing shows passes" "$out"

# Never a stop for the first test edit, whatever the switch names.
out=$(gate_on Write pb5 '' "$WORK/t-none.jsonl" "$PA_TEST" toolu_pb5)
empty "pilot stop: a first test edit is not stopped, though the switch names it" "$out"
out=$(gate_on Bash pb10 '' "$WORK/t-none.jsonl" "cat > $PA_TEST <<'EOT'
x
EOT" toolu_pb10)
empty "pilot stop: a test written through a redirect is not stopped" "$out"
out=$(gate_on Write pb12 a1 "$WORK/t-none.jsonl" "$PA_TEST" toolu_pb12a)
empty "pilot stop: a subagent's first test edit is not stopped" "$out"
checks=0
for f in "$GSTATE/delivery-skills-gate"/*-check; do [ -e "$f" ] && checks=$((checks+1)); done
check "pilot stop: no flag file is made for the first test edit" 0 "$checks"
if [ -e "$PA_REF" ]; then echo "FAIL: pilot stop: the check-building notes are not on this branch"; fails=$((fails+1)); else echo "PASS: pilot stop: the check-building notes are not on this branch"; fi
out=$(gate_payload Write pb5b '' "$WORK/t-none.jsonl" "$PA_TEST" toolu_pb5b | gate_hook DELIVERY_SKILLS_PILOT_ACTS=check PATH="$PA/shim:$PATH")
empty "pilot stop: a switch naming only the first test edit stops nothing" "$out"

out=$(gate_on Bash pb11 '' "$WORK/t-none.jsonl" 'git commit -m x' toolu_pb11a)
contains "pilot stop: a commit is stopped as before" "$out" "delivery-skills:writing-commit-messages"
out=$(gate_on Bash pb11 '' "$WORK/t-pa-theirs.jsonl" "$PA_COMMENT" toolu_pb11c)
contains "pilot stop: a commit's stop leaves the comment its own" "$out" "verifying-before-sending"
check "pilot stop: the comment's flag file is its own" "comment commit" "$(for act in comment commit; do [ -f "$GSTATE/delivery-skills-gate/pb11-main-$act" ] && printf '%s ' "$act"; done | sed 's/ $//')"
mkdir -p "$WORK/t-pa-theirs/subagents"
pa_view alice > "$WORK/t-pa-theirs/subagents/agent-a1.jsonl"
out=$(gate_on Bash pb12 a1 "$WORK/t-pa-theirs.jsonl" "$PA_COMMENT" toolu_pb12b)
contains "pilot stop: a subagent's comment is stopped on its own" "$out" "verifying-before-sending"
check "pilot stop: a subagent's flag is its own" "yes" "$([ -f "$GSTATE/delivery-skills-gate/pb12-a1-comment" ] && [ ! -f "$GSTATE/delivery-skills-gate/pb12-main-comment" ] && echo yes)"
out=$(gate_on Bash pb13 '' "$WORK/t-pa-theirs.jsonl" "git commit -m x && $PA_COMMENT" toolu_pb13)
contains "pilot stop: a command holding a commit and a comment names both skills" "$out" "\`delivery-skills:writing-commit-messages\` owns this commit and \`delivery-skills:verifying-before-sending\` owns this comment, review or new issue on an item or repository that is someone else's"
{ cat "$WORK/t-pa-theirs.jsonl"; } > "$WORK/t-pb14.jsonl"
for call in a b c; do
  out=$(gate_on Bash pb14 '' "$WORK/t-pb14.jsonl" "$PA_COMMENT" "toolu_pb14$call")
  contains "pilot stop: the comment is stopped again where another hook's reason reached the session (stop $call)" "$out" "$DENY"
  { call_line "msg_$call" "toolu_pb14$call"; stop_result "toolu_pb14$call" "$OTHER_HOOK"; request_line; } >> "$WORK/t-pb14.jsonl"
done
out=$(gate_on Bash pb14 '' "$WORK/t-pb14.jsonl" "$PA_COMMENT" toolu_pb14d)
empty "pilot stop: the comment passes after three stops the session was not shown" "$out"

# The lookup: where no transcript record shows the opener, the forge tool is asked, once, inside the gate's own
# limit, and any answer the gate cannot read lets the call through.
PA_LOOK='gh issue comment 7 --repo octo/widgets --body "The lockfile is stale on main."'
pa_open octo/widgets 7 alice
out=$(gate_on Bash pc1 '' "$WORK/t-none.jsonl" "$PA_LOOK" toolu_pc1)
pc1=$out
contains "pilot lookup: an opener the transcript lacks is asked of the forge, and a colleague's item is stopped" "$out" "$DENY"
check "pilot lookup: the item was asked once, by its repository and number" 1 "$(pa_calls 'api repos/octo/widgets/issues/7 --jq .user.login + " " + .user.type')"
out=$(gate_on Bash pc2 '' "$WORK/t-none.jsonl" "$PA_LOOK" toolu_pc2)
contains "pilot lookup: the same item in another session is stopped from the cache" "$out" "$DENY"
check "pilot lookup: the cache answered, so the forge was not asked again" 1 "$(pa_calls 'issues/7 --jq')"
{ cat "$WORK/t-none.jsonl"; call_line msg_pc2 toolu_pc2; stop_result toolu_pc2 "$(reason_of "$pc1")"; request_line; } > "$WORK/t-pc2.jsonl"
out=$(gate_on Bash pc2 '' "$WORK/t-pc2.jsonl" "$PA_LOOK" toolu_pc2b)
empty "pilot lookup: the retry passes" "$out"
check "pilot lookup: the retry asked nothing either" 1 "$(pa_calls 'issues/7 --jq')"
pa_open elsewhere/gadgets 7 dana

pa_open octo/widgets 15 alice
out=$(gate_on Bash pc2 '' "$WORK/t-pc2.jsonl" 'gh issue comment 15 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pc2c)
empty "pilot lookup: once the act has passed, a later comment in the conversation passes" "$out"
check "pilot lookup: and the forge was not asked about it" 0 "$(pa_calls 'issues/15')"
out=$(gate_on Bash pc3 '' "$WORK/t-none.jsonl" 'gh issue comment 7 --repo elsewhere/gadgets --body "The export drops the last row."' toolu_pc3)
contains "pilot lookup: the same number in another repository is not the cached item" "$out" "$DENY"
check "pilot lookup: the other repository's item was asked of the forge" 1 "$(pa_calls 'repos/elsewhere/gadgets/issues/7')"
pa_open octo/widgets 8 poster-b
out=$(gate_on Bash pc4 '' "$WORK/t-none.jsonl" 'gh issue comment 8 --repo octo/widgets --body "Adding what I found while reading the code."' toolu_pc4)
empty "pilot lookup: an item the poster's other account opened passes" "$out"
pa_open octo/widgets 9 'buildbot[bot]'
out=$(gate_on Bash pc5 '' "$WORK/t-none.jsonl" 'gh issue comment 9 --repo octo/widgets --body "The workflow failed on the last run."' toolu_pc5)
empty "pilot lookup: an item a bot opened passes" "$out"
pa_open octo/widgets 19 agentic '' Bot
out=$(gate_on Bash pc5b '' "$WORK/t-none.jsonl" 'gh issue comment 19 --repo octo/widgets --body "The workflow failed on the last run."' toolu_pc5b)
empty "pilot lookup: an item the forge types as a bot passes, whatever its login looks like" "$out"
pa_open octo/widgets 20 agentic '' User
out=$(gate_on Bash pc5c '' "$WORK/t-none.jsonl" 'gh issue comment 20 --repo octo/widgets --body "The workflow failed on the last run."' toolu_pc5c)
contains "pilot lookup: the same login typed as a person is stopped" "$out" "$DENY"
out=$(gate_on Bash pc5d '' "$WORK/t-none.jsonl" 'gh issue comment 19 --repo octo/widgets --body "Another word on the same item."' toolu_pc5d)
empty "pilot lookup: and the bot's item passes from the cache too" "$out"
pa_open octo/widgets 10 alice tok-poster-b
tokens=$(pa_calls 'auth token --hostname github.com --user poster-b')
out=$(gate_on Bash pc6 '' "$WORK/t-none.jsonl" 'gh issue comment 10 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pc6)
contains "pilot lookup: an item only the other account can read is asked again under that account" "$out" "$DENY"
check "pilot lookup: the other account's token was fetched by name, once" 1 "$(( $(pa_calls 'auth token --hostname github.com --user poster-b') - tokens ))"
check "pilot lookup: and used for the read" 1 "$(pa_calls 'issues/10 --jq .user.login + " " + .user.type [token=tok-poster-b]')"
pa_open octo/widgets 11 alice
before=$(pa_calls 'issues/11')
out=$(gate_on Bash pc7 '' "$WORK/t-pa-loaded.jsonl" 'gh issue comment 11 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pc7)
empty "pilot lookup: a conversation that loaded the skill passes" "$out"
check "pilot lookup: and the forge was not asked" 0 "$(pa_calls 'issues/11')"
out=$(gate_on Bash pc8 '' "$WORK/t-none.jsonl" 'git status -s && gh issue view 11 --repo octo/widgets' toolu_pc8)
empty "pilot lookup: a command that posts nothing passes" "$out"
rm -f "$GSTATE/delivery-skills-gate/logins"
status=$(pa_calls 'auth status')
out=$(gate_on Bash pc9 '' "$WORK/t-none.jsonl" 'gh issue comment 11 --repo octo/widgets --body "@reviewbot please review again"' toolu_pc9)
empty "pilot lookup: a bot command passes" "$out"
check "pilot lookup: and nothing was asked for it, not even who the poster is" "$status" "$(pa_calls 'auth status')"
out=$(gate_on Bash pc9 '' "$WORK/t-none.jsonl" 'gh issue comment 11 --repo octo/widgets --web' toolu_pc9b)
empty "pilot lookup: a form that only opens the browser passes" "$out"
check "pilot lookup: none of those asked the forge about the item" 0 "$(pa_calls 'issues/11')"
for mode in hang garbage; do
  pa_open octo/widgets 12 alice
  echo "$mode" > "$PA/mode"
  started=$(date +%s)
  out=$(gate_on Bash "pd-$mode" '' "$WORK/t-none.jsonl" 'gh issue comment 12 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pd)
  took=$(( $(date +%s) - started ))
  empty "pilot lookup: a forge that answers '$mode' lets the call through" "$out"
  if [ "$took" -le 5 ]; then echo "PASS: pilot lookup: the '$mode' answer cost no more than the gate's own limit"; else echo "FAIL: pilot lookup: the '$mode' answer took $took s"; fails=$((fails+1)); fi
done
rm -f "$PA/mode"
if kill -0 "$(cat "$PA/hung.pid")" 2>/dev/null; then echo "FAIL: pilot lookup: a forge that hangs is left running"; fails=$((fails+1)); else echo "PASS: pilot lookup: a forge that hangs is killed, not left running"; fi
pa_open octo/widgets 16 alice
pa_open octo/widgets 17 alice
rm -f "$GSTATE/delivery-skills-gate/logins"
status=$(pa_calls 'auth status')
out=$(gate_on Bash pf1 '' "$WORK/t-none.jsonl" 'gh issue comment 16 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pf1)
contains "pilot lookup: a poster's logins are fetched when none are kept" "$out" "$DENY"
check "pilot lookup: by one call" 1 "$(( $(pa_calls 'auth status') - status ))"
out=$(gate_on Bash pf2 '' "$WORK/t-none.jsonl" 'gh issue comment 17 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pf2)
contains "pilot lookup: a later item is stopped too" "$out" "$DENY"
check "pilot lookup: and the kept logins were used, not fetched again" 1 "$(( $(pa_calls 'auth status') - status ))"
pa_open octo/widgets 21 alice
"$PY" -c 'import os, sys, time; old = time.time() - 700; os.utime(sys.argv[1], (old, old))' "$GSTATE/delivery-skills-gate/logins"
out=$(gate_on Bash pf4 '' "$WORK/t-none.jsonl" 'gh issue comment 21 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pf4)
contains "pilot lookup: logins kept longer than ten minutes are not trusted, the item is still stopped" "$out" "$DENY"
check "pilot lookup: and the forge was asked who the poster is again" 2 "$(( $(pa_calls 'auth status') - status ))"
pa_open octo/widgets 18 alice
out=$(gate_on Bash pf3 '' "$WORK/t-none.jsonl" 'gh issue comment 18 --repo ghe.example.com/octo/widgets --body "The lockfile is stale on main."' toolu_pf3)
contains "pilot lookup: an item on another host is stopped" "$out" "$DENY"
check "pilot lookup: and the forge's tool was told the host" 1 "$(pa_calls 'api --hostname ghe.example.com repos/octo/widgets/issues/18')"
pa_open octo/widgets 22 alice
out=$(gate_on Bash pf5 '' "$WORK/t-none.jsonl" 'gh issue comment 22 --repo https://ghe.example.com/octo/widgets --body "The lockfile is stale on main."' toolu_pf5)
contains "pilot lookup: an item in a repository named by its URL on another host is stopped" "$out" "$DENY"
check "pilot lookup: and the forge's tool was told the URL's host" 1 "$(pa_calls 'api --hostname ghe.example.com repos/octo/widgets/issues/22')"
out=$(gate_on Bash pc10 '' "$WORK/t-none.jsonl" 'gh issue comment 7 --repo "-Xfoo/bar" --body "The lockfile is stale on main."' toolu_pc10)
empty "pilot lookup: a repository that is no repository is not asked" "$out"
out=$(gate_on Bash pc11 '' "$WORK/t-none.jsonl" 'gh issue comment 7 --repo "octo/widgets --jq x" --body "The lockfile is stale on main."' toolu_pc11)
empty "pilot lookup: a repository with a space in it is not asked" "$out"
check "pilot lookup: no call carried either" 0 "$(( $(pa_calls 'Xfoo') + $(pa_calls '--jq x') ))"
pa_home_repo() { # a checkout whose origin is octo/widgets
  mkdir -p "$WORK/pilot-home" && git -C "$WORK/pilot-home" init -q 2>/dev/null && git -C "$WORK/pilot-home" remote add origin https://github.com/octo/widgets.git 2>/dev/null
}
pa_home_repo
pa_open octo/widgets 13 alice
PA_BARE='gh issue comment 13 --body "The lockfile is stale on main."'
out=$(gate_payload Bash pe1 '' "$WORK/t-none.jsonl" "$PA_BARE" toolu_pe1 | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$WORK/pilot-home" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH")
contains "pilot lookup: a bare number is the repository the working folder's origin names" "$out" "$DENY"
out=$(gate_payload Bash pe2 '' "$WORK/t-none.jsonl" "cd /elsewhere && $PA_BARE" toolu_pe2 | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$WORK/pilot-home" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH")
empty "pilot lookup: a command that changes folder first has no known repository, so it passes" "$out"
pa_home_call() { # $1 = session, $2 = command, then NAME=value pairs for the hook's environment; runs in the checkout
  _id=$1 _cmd=$2
  shift 2
  gate_payload Bash "$_id" '' "$WORK/t-none.jsonl" "$_cmd" "toolu_$_id" | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$WORK/pilot-home" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH" "$@"
}
out=$(pa_home_call pe20 "$PA_BARE")
contains "pilot lookup: the same bare comment from the checkout is stopped, the control for the rows that follow" "$out" "$DENY"
out=$(pa_home_call pe21 "(cd /elsewhere && $PA_BARE)")
empty "pilot lookup: a comment in a subshell that changes folder has no known repository" "$out"
out=$(pa_home_call pe22 "pushd /elsewhere >/dev/null; $PA_BARE")
empty "pilot lookup: a comment after pushd has no known repository" "$out"
out=$(pa_home_call pe23 "$PA_BARE; cd /elsewhere")
empty "pilot lookup: a folder change after the comment is no different, it is none at any position" "$out"
out=$(pa_home_call pe24 "if true; then cd /elsewhere; $PA_BARE; fi")
empty "pilot lookup: a folder change behind a condition has no known repository" "$out"
out=$(pa_home_call pe30 "env --chdir=/elsewhere $PA_BARE")
empty "pilot lookup: a comment run from another folder by env's long option has no known repository" "$out"
out=$(pa_home_call pe31 "GIT_DIR=/elsewhere/.git $PA_BARE")
empty "pilot lookup: a comment whose repository git takes from GIT_DIR has no known repository" "$out"
out=$(pa_home_call pe32 "export GIT_WORK_TREE=/elsewhere; $PA_BARE")
empty "pilot lookup: a comment whose work tree git takes from GIT_WORK_TREE has no known repository" "$out"
out=$(pa_home_call pe33 "cd; $PA_BARE")
empty "pilot lookup: a comment after a cd ended by a semicolon has no known repository" "$out"
out=$(pa_home_call pe25 "export GH_REPO=elsewhere/gadgets; $PA_BARE")
empty "pilot lookup: a repository the command exports for gh has no known repository" "$out"
out=$(pa_home_call pe26 "$PA_BARE" GH_REPO=elsewhere/gadgets)
empty "pilot lookup: a repository in the hook's own environment has no known repository" "$out"
git -C "$WORK/pilot-home" remote add upstream https://github.com/octo/widgets-parent.git
out=$(pa_home_call pe27 "$PA_BARE")
empty "pilot lookup: a checkout with a second remote has no known repository, gh may resolve the other" "$out"
git -C "$WORK/pilot-home" remote remove upstream
git -C "$WORK/pilot-home" config remote.origin.gh-resolved base
out=$(pa_home_call pe28 "$PA_BARE")
empty "pilot lookup: a checkout whose default repository gh resolved has no known repository" "$out"
git -C "$WORK/pilot-home" config --unset remote.origin.gh-resolved
out=$(pa_home_call pe29 "$PA_BARE")
contains "pilot lookup: and with those undone the checkout's repository is known again" "$out" "$DENY"
pa_home_from() { # $1 = folder the call runs from, $2 = session, $3 = command, then NAME=value pairs for the hook's environment
  _from=$1 _id=$2 _cmd=$3
  shift 3
  gate_payload Bash "$_id" '' "${PA_T:-$WORK/t-none.jsonl}" "$_cmd" "toolu_$_id" | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$_from" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH" "$@"
}
pa_clone() { mkdir -p "$1" && git -C "$1" init -q 2>/dev/null && git -C "$1" remote add origin https://github.com/octo/widgets.git 2>/dev/null; }
PH="$WORK/pilot-home"
pa_clone "$WORK/pilot home"
pa_clone "$WORK/pilot-hm/widgets"
pa_clone "$WORK/pilot-dollar\$x"
pa_clone "$WORK/pilot-glob[1]"
pa_clone "$WORK/pilot-bt\`id\`"
pa_clone "$WORK"'/pilot-bs\x'
pa_clone "$WORK/pilot-br{a,b}"
mkdir -p "$WORK/pilot-sub"
out=$(pa_home_from "$WORK" pg1 "cd $PH && $PA_BARE")
contains "pilot lookup: one leading cd into the checkout by its absolute path names the checkout's repository, from another folder" "$out" "$DENY"
out=$(pa_home_from "$WORK" pg2 "cd $PH; $PA_BARE")
contains "pilot lookup: the same joined by a semicolon" "$out" "$DENY"
out=$(pa_home_from "$WORK" pg3 "cd \"$WORK/pilot home\" && $PA_BARE")
contains "pilot lookup: a quoted path with a space in it is read through the shell reader" "$out" "$DENY"
out=$(pa_home_from "$WORK" pg4 "cd ~/widgets && $PA_BARE" HOME="$WORK/pilot-hm")
contains "pilot lookup: a ~/ path is expanded from the hook environment's HOME" "$out" "$DENY"
out=$(pa_home_from "$WORK" pg5 "cd ~ && $PA_BARE" HOME="$PH")
contains "pilot lookup: a bare ~ is that HOME" "$out" "$DENY"
out=$(pa_home_from "$PH" pg6 "cd $PH && $PA_BARE")
contains "pilot lookup: a leading cd from inside the checkout names it too" "$out" "$DENY"
out=$(pa_home_from "$WORK" pg7 "cd $WORK/pilot-sub/../pilot-home && $PA_BARE")
empty "pilot lookup: a path with a .. in it is not read, the shell may follow a link there" "$out"
out=$(pa_home_from "$WORK/pilot-sub" pg8 "cd ../pilot-home && $PA_BARE")
empty "pilot lookup: a relative path has no known repository" "$out"
out=$(cd "$WORK" && pa_home_from "$WORK/pilot-sub" pg8b "cd pilot-home && $PA_BARE")
empty "pilot lookup: nor is a relative path that resolves from the hook's own folder" "$out"
out=$(pa_home_from "$WORK" pg9 "cd && $PA_BARE" HOME="$PH")
empty "pilot lookup: a cd with no path has no known repository, even where HOME is a checkout" "$out"
out=$(pa_home_from "$PH" pg10 "cd - && $PA_BARE")
empty "pilot lookup: cd - has no known repository, even run from the checkout" "$out"
out=$(pa_home_from "$WORK" pg11 "cd -P $PH && $PA_BARE")
empty "pilot lookup: a cd with an option has no known repository" "$out"
out=$(pa_home_from "$WORK" pg12 "cd $WORK/pilot-dollar\$x && $PA_BARE")
empty "pilot lookup: a path holding a \$ is not read, a directory by that literal name exists" "$out"
out=$(pa_home_from "$WORK" pg13 "cd $WORK/pilot-glob[1] && $PA_BARE")
empty "pilot lookup: a path holding a glob is not read, a directory by that literal name exists" "$out"
out=$(pa_home_from "$WORK" pg14 "cd $PH && cd /elsewhere && $PA_BARE")
empty "pilot lookup: a second cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg15 "cd $PH && pushd /elsewhere >/dev/null && $PA_BARE")
empty "pilot lookup: a pushd after the cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg16 "cd $PH && env --chdir=/elsewhere $PA_BARE")
empty "pilot lookup: a --chdir after the cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg17 "cd $PH && GIT_DIR=/elsewhere/.git $PA_BARE")
empty "pilot lookup: a GIT_DIR after the cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg18 "cd $PH && export GIT_WORK_TREE=/elsewhere; $PA_BARE")
empty "pilot lookup: a GIT_WORK_TREE after the cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg19 "cd $PH && git -C /elsewhere status; $PA_BARE")
empty "pilot lookup: a -C after the cd leaves no known repository" "$out"
out=$(pa_home_from "$WORK" pg20 "(cd $PH && $PA_BARE)")
empty "pilot lookup: a cd in a subshell is not a leading cd" "$out"
out=$(pa_home_from "$WORK" pg21 "if true; then cd $PH; $PA_BARE; fi")
empty "pilot lookup: a cd behind a condition is not a leading cd" "$out"
out=$(pa_home_from "$WORK" pg22 "cd $PH || exit 1; $PA_BARE")
empty "pilot lookup: a cd followed by || is not read" "$out"
out=$(pa_home_from "$WORK" pg23 "true && cd $PH && $PA_BARE")
empty "pilot lookup: a cd that is not the first command is not read" "$out"
out=$(pa_home_from "$WORK" pg24 "false || cd $PH && $PA_BARE")
empty "pilot lookup: a cd after || is not read" "$out"
out=$(pa_home_from "$WORK" pg25 "cd $PH && export GH_REPO=elsewhere/gadgets; $PA_BARE")
empty "pilot lookup: a repository the line names for gh beats the leading cd" "$out"
out=$(pa_home_from "$WORK" pg26 "cd $PH && $PA_BARE" GH_REPO=elsewhere/gadgets)
empty "pilot lookup: a repository in the hook's environment beats the leading cd" "$out"
out=$(pa_home_from "$WORK" pg27 "cd $WORK/pilot-nowhere && $PA_BARE")
empty "pilot lookup: a path that is not a directory has no known repository" "$out"
out=$(pa_home_from "$WORK" pg28 "cd \"~/widgets\" && $PA_BARE" HOME="$WORK/pilot-hm")
empty "pilot lookup: a quoted ~ is not expanded by the shell, so it is not read" "$out"
out=$(pa_home_from "$WORK" pg29 "cd ~home && $PA_BARE" HOME="$WORK/pilot-")
empty "pilot lookup: ~name is another user's home, not HOME with a suffix" "$out"
out=$(pa_home_from "$WORK" pg30 "cd $PH & $PA_BARE")
empty "pilot lookup: a cd sent to the background changes no folder for the next command" "$out"
out=$(pa_home_from "$WORK" pg31 "cd $PH extra && $PA_BARE")
empty "pilot lookup: a cd with a second word is not read" "$out"
out=$(pa_home_from "$WORK" pg32 "cd $WORK && $PA_BARE")
empty "pilot lookup: a leading cd into a folder with no origin has no known repository" "$out"
NL='
'
out=$(pa_home_from "$WORK" pg33 "cd$NL$PH && $PA_BARE" HOME="$PH")
empty "pilot lookup: a line break after cd ends the cd, which has no path and no known repository" "$out"
out=$(pa_home_from "$WORK" pg37 "cd $NL$PH && $PA_BARE" HOME="$PH")
empty "pilot lookup: a line break between cd and its path ends the cd, the path is a command of its own" "$out"
pa_seen() { # $1 = folder a bare `gh issue view 13` ran in, $2 = login its result shows as the opener
  "$PY" -c 'import json, sys
print(json.dumps({"type": "assistant", "cwd": sys.argv[1], "message": {"id": "m1", "content": [{"type": "tool_use", "id": "tv13", "name": "Bash",
      "input": {"command": "gh issue view 13 --json author"}}]}}))
print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "tv13",
      "content": json.dumps({"author": {"login": sys.argv[2]}})}]}}))' "$1" "$2"
}
pa_seen "$WORK" poster-b > "$WORK/t-seen-elsewhere.jsonl"
pa_seen "$PH" poster-b > "$WORK/t-seen-here.jsonl"
PA_T="$WORK/t-seen-elsewhere.jsonl"
out=$(pa_home_from "$WORK" pg40 "cd $PH && $PA_BARE")
contains "pilot lookup: an opener the transcript saw for a bare number in the folder the call starts from is not the entered checkout's item" "$out" "$DENY"
PA_T="$WORK/t-seen-here.jsonl"
out=$(pa_home_from "$WORK" pg41 "cd $PH && $PA_BARE")
empty "pilot lookup: an opener the transcript saw for a bare number in the entered checkout is that checkout's item" "$out"
unset PA_T
out=$(pa_home_from "$WORK" pg34 "cd \"$WORK/pilot-bt\`id\`\" && $PA_BARE")
empty "pilot lookup: a path holding a backtick is not read, a directory by that literal name exists" "$out"
out=$(pa_home_from "$WORK" pg35 "cd \"$WORK"'/pilot-bs\x'"\" && $PA_BARE")
empty "pilot lookup: a path holding a backslash is not read, a directory by that literal name exists" "$out"
out=$(pa_home_from "$WORK" pg36 "cd $WORK/pilot-br{a,b} && $PA_BARE")
empty "pilot lookup: a path holding braces is not read, a directory by that literal name exists" "$out"
out=$(gate_payload Bash pe3 '' "$WORK/t-none.jsonl" "$PA_BARE" toolu_pe3 | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$WORK" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH")
empty "pilot lookup: a working folder with no origin has no known repository, so it passes" "$out"
git -C "$WORK/pilot-home" remote set-url origin https://ghe.example.com/octo/widgets.git
out=$(gate_payload Bash pe6 '' "$WORK/t-none.jsonl" "$PA_BARE" toolu_pe6 | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["cwd"] = sys.argv[1]; print(json.dumps(p))' "$WORK/pilot-home" | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH")
empty "pilot lookup: an origin on another host has no known repository, so it passes" "$out"
: > "$PA/ssh.log"
git -C "$WORK/pilot-home" remote set-url origin git@acme-alias:octo/widgets.git
out=$(pa_home_call pe40 "$PA_BARE")
contains "pilot lookup: an origin on a host alias that ssh resolves to github.com is the working repository" "$out" "$DENY"
check "pilot lookup: and ssh was asked for the alias alone, by its configuration" "-G acme-alias" "$(cat "$PA/ssh.log")"
git -C "$WORK/pilot-home" remote set-url origin git@ghe-alias:octo/widgets.git
out=$(pa_home_call pe41 "$PA_BARE")
empty "pilot lookup: an alias that ssh resolves to another host has no known repository" "$out"
git -C "$WORK/pilot-home" remote set-url origin git@mixed-alias:octo/widgets.git
out=$(pa_home_call pe50 "$PA_BARE")
contains "pilot lookup: an alias whose host ssh spells in another case is github.com too" "$out" "$DENY"
: > "$PA/ssh.log"
git -C "$WORK/pilot-home" remote set-url origin git@-oProxyCommand=x:octo/widgets.git
out=$(pa_home_call pe51 "$PA_BARE")
empty "pilot lookup: an address whose host reads as an option is not handed to ssh" "$out"
empty "pilot lookup: and ssh was not run for it" "$(cat "$PA/ssh.log")"
git -C "$WORK/pilot-home" remote set-url origin ssh://git@acme-alias/octo/widgets.git
out=$(pa_home_call pe42 "$PA_BARE")
contains "pilot lookup: the alias in an ssh URL is resolved as well" "$out" "$DENY"
git -C "$WORK/pilot-home" remote set-url origin https://acme-alias/octo/widgets.git
: > "$PA/ssh.log"
out=$(pa_home_call pe43 "$PA_BARE")
empty "pilot lookup: an address over https is not an alias, whatever ssh would say of its host" "$out"
empty "pilot lookup: and ssh was not asked about it" "$(cat "$PA/ssh.log")"
git -C "$WORK/pilot-home" remote set-url origin git@acme-alias:octo/widgets.git
echo fail > "$PA/ssh-mode"
out=$(pa_home_call pe44 "$PA_BARE")
empty "pilot lookup: an ssh that fails leaves the working repository unknown" "$out"
echo hang > "$PA/ssh-mode"
started=$(date +%s)
out=$(pa_home_call pe45 "$PA_BARE")
took=$(( $(date +%s) - started ))
empty "pilot lookup: an ssh that hangs leaves the working repository unknown" "$out"
if [ "$took" -le 5 ]; then echo "PASS: pilot lookup: and it cost no more than the gate's own limit"; else echo "FAIL: pilot lookup: the hanging ssh took $took s"; fails=$((fails+1)); fi
rm -f "$PA/ssh-mode"
if kill -0 "$(cat "$PA/ssh-hung.pid")" 2>/dev/null; then echo "FAIL: pilot lookup: an ssh that hangs is left running"; fails=$((fails+1)); else echo "PASS: pilot lookup: an ssh that hangs is killed, not left running"; fi
mkdir -p "$PA/nossh"
ln -sf "$PA/shim/gh" "$PA/nossh/gh"
ln -sf "$(command -v git)" "$PA/nossh/git"
out=$(pa_home_call pe46 "$PA_BARE" PATH="$PA/nossh")
empty "pilot lookup: no ssh on the path leaves the working repository unknown" "$out"
git -C "$WORK/pilot-home" remote set-url origin https://github.com/octo/widgets.git
: > "$PA/ssh.log"
out=$(pa_home_call pe48 "$PA_BARE")
contains "pilot lookup: an origin on github.com is the working repository without asking ssh" "$out" "$DENY"
empty "pilot lookup: and ssh was not run for it" "$(cat "$PA/ssh.log")"
out=$(pa_home_call pe49 "$PA_BARE" PATH="$PA/nossh")
contains "pilot lookup: the path without ssh still serves an origin on github.com, the control for the row above" "$out" "$DENY"
git -C "$WORK/pilot-home" remote set-url origin https://github.com/octo/widgets.git
out=$(gate_payload Bash pe4 '' "$WORK/t-none.jsonl" "$PA_BARE" toolu_pe4 | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="$PA/shim:$PATH")
empty "pilot lookup: a payload with no working folder passes" "$out"
out=$(gate_payload Bash pe5 '' "$WORK/t-none.jsonl" 'gh issue comment 14 --repo octo/widgets --body "The lockfile is stale on main."' toolu_pe5 | gate_hook DELIVERY_SKILLS_PILOT_ACTS=comment PATH="/usr/bin:/bin")
empty "pilot lookup: no forge tool on the path passes" "$out"

fi

echo
# 21c. Unwritable-report hook: a dispatch whose brief tells the agent to write
#      a file it will not be able to write is stopped once per file - where
#      the role holds no write tool, read from its definition as the harness
#      loads it or from what a built-in role holds, and where the file is a
#      Markdown one whose name the harness refuses a subagent. A role that can
#      write, a file the brief only mentions, a role or a version it cannot
#      read, a call the skill gate is about to stop, and the same dispatch
#      sent again all pass.
REPORT_HOOK="$ROOT/hooks/unwritable-report.py"
BT='`' # a brief quotes a path in backticks, and the stop quotes it back
BSTATE="$WORK/brief-state"
BHOME="$WORK/brief-home"
BPROJ="$WORK/brief-project"
BPLUG="$BHOME/.claude/plugins/cache/market/other/2.0.0"
mkdir -p "$BSTATE" "$BHOME/.claude/agents" "$BPROJ/.claude/agents/nested" "$BPROJ/sub/deep" "$BPLUG/agents/review" \
  "$BHOME/.claude/plugins/cache/market/other/1.0.0/agents"
versioned() { # $1 = version ('' = none), $2 = skill loaded (yes/no); a transcript's lines
  if [ "$2" = yes ]; then skill_call delegating-to-subagents; fi
  if [ -n "$1" ]; then printf '{"type":"user","version":"%s","message":{"content":"go"}}\n' "$1"; else printf '{"type":"user","message":{"content":"go"}}\n'; fi
}
versioned 2.1.310 yes > "$WORK/t-refuses.jsonl"
versioned 2.1.309 yes > "$WORK/t-older.jsonl"
versioned 2.1.1000 yes > "$WORK/t-far.jsonl"
versioned '' yes > "$WORK/t-unversioned.jsonl"
{ versioned 2.2.4 yes; printf '{"type":"system","content":"x"}\n'; } > "$WORK/t-newer.jsonl"
versioned 2.1.310 no > "$WORK/t-unread.jsonl"
agent_file() { # $1 = path, $2... = frontmatter lines
  path=$1; shift
  { echo '---'; for line in "$@"; do printf '%s\n' "$line"; done; echo '---'; echo; echo 'You read code.'; } > "$path"
}
D='description: reads code'
agent_file "$BPROJ/.claude/agents/reader.md" 'name: reader' "$D" 'tools: Read, Grep, Bash'
agent_file "$BPROJ/.claude/agents/writer.md" 'name: writer' "$D" 'tools:' '  - Read' '  - Write' 'model: sonnet'
agent_file "$BPROJ/.claude/agents/lister.md" 'name: lister' "$D" 'tools:' '  - Read' '  - Grep'
agent_file "$BPROJ/.claude/agents/scoped.md" 'name: scoped' "$D" 'tools: Read, Write(notes/**)'
agent_file "$BPROJ/.claude/agents/whole.md" 'name: whole' "$D"
agent_file "$BPROJ/.claude/agents/starred.md" 'name: starred' "$D" 'tools: "*"'
agent_file "$BPROJ/.claude/agents/barred.md" 'name: barred' "$D" 'disallowedTools: Write, Edit'
agent_file "$BPROJ/.claude/agents/half-barred.md" 'name: half-barred' "$D" 'disallowedTools: Write'
agent_file "$BPROJ/.claude/agents/bracketed.md" 'name: bracketed' "$D" 'tools: [Read, Write]'
agent_file "$BPROJ/.claude/agents/quoted.md" 'name: quoted' "$D" 'tools: ["Write", "Read"]'
agent_file "$BPROJ/.claude/agents/one-string.md" 'name: one-string' "$D" 'tools: "Read, Write"'
agent_file "$BPROJ/.claude/agents/commented.md" 'name: commented' "$D" 'tools: Read, Write # the two it needs'
agent_file "$BPROJ/.claude/agents/wrapped.md" 'name: wrapped' "$D" 'tools: [Read,' '  Write]'
agent_file "$BPROJ/.claude/agents/remembering.md" 'name: remembering' "$D" 'tools: Read, Grep' 'memory: project'
agent_file "$BPROJ/.claude/agents/quoted-reader.md" 'name: "quoted-reader"' "$D" 'tools: ["Read", "Grep"]'
agent_file "$BPROJ/.claude/agents/nested/file-name.md" 'name: named-inside' "$D" 'tools: Read'
agent_file "$BPROJ/.claude/agents/undescribed.md" 'name: undescribed' 'tools: Read'
agent_file "$BPROJ/.claude/agents/nameless.md" "$D" 'tools: Read'
agent_file "$BPROJ/.claude/agents/Explore.md" 'name: Plan' "$D" 'tools: Read, Write'
printf 'Notes on the guide role, kept beside the definitions.\n' > "$BPROJ/.claude/agents/claude-code-guide.md"
printf -- '---\nname: unclosed\n%s\ntools: Read\n' "$D" > "$BPROJ/.claude/agents/unclosed.md"
agent_file "$BHOME/.claude/agents/mine.md" 'name: mine' "$D" 'tools: [Read, Glob]'
agent_file "$BHOME/.claude/agents/undescribed.md" 'name: undescribed' "$D" 'tools: Read, Write'
agent_file "$BPLUG/agents/scout.md" 'name: scout' "$D" 'tools: Read'
agent_file "$BPLUG/agents/review/deep.md" 'name: deep' "$D" 'tools: Read'
agent_file "$BHOME/.claude/plugins/cache/market/other/1.0.0/agents/scout.md" 'name: scout' "$D" 'tools: Read, Write'
printf '{"version": 2, "plugins": {"other@market": [{"scope": "user", "installPath": "%s"}], "another@market": [{"installPath": "%s"}]}}\n' \
  "$BPLUG" "$BHOME/.claude/plugins/cache/market/other/1.0.0" > "$BHOME/.claude/plugins/installed_plugins.json"
mkdir -p "$WORK/brief-plugin/.claude-plugin" "$WORK/brief-plugin/agents"
printf '{"name": "kit"}\n' > "$WORK/brief-plugin/.claude-plugin/plugin.json"
agent_file "$WORK/brief-plugin/agents/scout.md" 'name: scout' "$D" 'tools: Read, Grep'

brief_payload() { # $1 = session, $2 = role ('' = none named), $3 = brief, $4 = transcript, $5 = tool, $6 = agent id ('' = main thread), $7 = tool use id (default toolu_ and the session)
  "$PY" -c 'import json, sys
session, role, brief, transcript, tool, agent, cwd, call = sys.argv[1:9]
p = {"hook_event_name": "PreToolUse", "session_id": session, "transcript_path": transcript, "cwd": cwd,
     "tool_name": tool, "tool_use_id": call or "toolu_" + session, "tool_input": {"description": "d", "prompt": brief}}
if role:
    p["tool_input"]["subagent_type"] = role
if agent:
    p["agent_id"] = agent
print(json.dumps(p))' "$1" "$2" "$3" "${4:-$WORK/t-refuses.jsonl}" "${5:-Agent}" "${6:-}" "$BPROJ" "${7:-}"
}
brief_hook() { # $@ = NAME=value pairs added to the hook's environment
  env -u CLAUDE_CONFIG_DIR -u CLAUDE_PROJECT_DIR HOME="$BHOME" USERPROFILE="$BHOME" TMPDIR="$BSTATE" \
    CLAUDE_PLUGIN_ROOT="$ROOT" "$@" "$PY" "$REPORT_HOOK"
}
brief() { # the hook's output where it exits 0; where it does not, only its exit code
  given=$(brief_payload "$@" | brief_hook); code=$?
  if [ "$code" -eq 0 ]; then printf '%s' "$given"; else printf 'exit %s' "$code"; fi
}
again() { # $1 = session, $2 = the stop it made, $3 = transcript (default the refusing one); a copy holding the stopped call, the reason shown for it, a later request
  { cat "${3:-$WORK/t-refuses.jsonl}"; call_line msg_1 "toolu_$1"; stop_result "toolu_$1" "$(reason_of "$2")"; request_line; } > "$WORK/t-again-$1.jsonl"
  printf '%s' "$WORK/t-again-$1.jsonl"
}
gate_flag() { # $1 = session, $2 = state the skill gate recorded for its dispatch, $3 = agent id (default: the main thread)
  mkdir -p "$BSTATE/delivery-skills-gate"
  printf '%s\n' "$2" > "$BSTATE/delivery-skills-gate/$1-${3:-main}-dispatch"
}

printf 'not json' | brief_hook >/dev/null 2>&1
check "report hook exits 0 on garbage stdin" 0 $?
TO_FILE='Survey the handlers. Write the full notes to /tmp/s/notes.md and reply with that path alone.'
out=$(brief b1 Explore "$TO_FILE")
contains "report hook stops a brief that sends a file to a built-in role holding no write tool" "$out" "$DENY"
b1=$out
contains "report hook names the file and the role" "$out" "write ${BT}/tmp/s/notes.md${BT}, and ${BT}Explore${BT} holds no Write or Edit tool"
contains "report hook says what to ask for" "$out" "closed by an end line"
contains "report hook says the write will not happen" "$out" "so that write will not happen"
contains "report hook offers another role where the tools are the reason" "$out" "a role that holds a write tool"
contains "report hook warns off the shell" "$out" "through the shell"
contains "report hook tells the person nothing failed" "$out" '"systemMessage"'
stop_line "report hook" "$out" "$NEEDED"
out=$(brief b1 Explore "$TO_FILE" '' Agent '' toolu_b1x)
contains "report hook stops a dispatch sent in the stopped one's message" "$out" "stops this dispatch too, sent in the same message as a dispatch stopped for that file and so written before its reason was read"
out=$(brief_payload b53 Explore "Write your full notes to /tmp/s/b53.md." | "$PY" -c 'import json, sys
p = json.load(sys.stdin); del p["tool_use_id"]; print(json.dumps(p))' | brief_hook)
contains "report hook stops a dispatch whose payload carries no call id" "$out" "$DENY"
out=$(brief b1 Explore "$TO_FILE" "$(again b1 "$b1")")
empty "report hook lets the same dispatch through when it is sent again" "$out"
out=$(brief b1 general-purpose "$TO_FILE")
empty "report hook keeps one stop for a file whatever role it is sent to next" "$out"
out=$(brief b1 Explore 'Write the full notes to /tmp/s/second.md.')
contains "report hook stops the same role again for another file" "$out" "$DENY"
out=$(brief b54 Explore 'Write the full notes to C:/work/out/notes.md and reply with that path alone.')
contains "report hook stops a brief that names a drive-letter path" "$out" "write ${BT}C:/work/out/notes.md${BT}, and ${BT}Explore${BT} holds no Write or Edit tool"
out=$(brief b55 Explore 'Write the full notes to C:\work\out\notes.md and reply with that path alone.')
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "report hook stops a brief that names a drive-letter path with backslashes" "$out" 'write `C:\\work\\out\\notes.md`, and `Explore` holds no Write or Edit tool'
# shellcheck disable=SC2016  # a brief that quotes its path in backticks
out=$(brief b56 Explore 'Write the full notes to `D:\My Docs\notes.md` and reply with that path alone.')
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "report hook stops a brief that quotes a drive-letter path with a space in it" "$out" 'write `D:\\My Docs\\notes.md`, and `Explore` holds no Write or Edit tool'
out=$(brief b57 Explore 'Do not write to C:/work/out/notes.md; put the notes in the reply.')
empty "report hook stays silent where the brief refuses the write to a drive-letter path" "$out"
out=$(brief b58 Explore 'Write the full notes to out/notes.md\n and reply with that path alone.')
contains "report hook reads a path followed by a literal backslash and n" "$out" "$DENY"
# shellcheck disable=SC1003  # the brief ends in a backslash on purpose
out=$(brief b59 Explore 'Write the full notes to /tmp/s/notes.md\')
contains "report hook reads a path that closes its line with a backslash" "$out" "$DENY"
# shellcheck disable=SC1003  # the brief ends in a backslash on purpose
out=$(brief b60 Explore 'Write the full notes to C:\work\notes.md\')
contains "report hook reads a drive-letter path that closes its line with a backslash" "$out" "$DENY"
while IFS='|' read -r what role file text; do
  out=$(brief "b61-$what" "$role" "$text")
  contains "report hook reads $what" "$out" "write ${BT}$file${BT}, and"
done <<'ROWS'
an unquoted path with a space in a folder|Explore|C:\\Users\\Jane Doe\\notes.md|Write the full notes to C:\Users\Jane Doe\notes.md and reply.
an unquoted forward-slash path with a space|Explore|C:/Users/Jane Doe/notes.md|Write the full notes to C:/Users/Jane Doe/notes.md and reply.
the whole of a spaced path after the word file|Explore|C:\\Users\\Jane Doe\\notes.md|Write the notes to the file C:\Users\Jane Doe\notes.md and reply.
a path through a folder named in several words|Explore|C:\\Users\\al\\OneDrive - Contoso Ltd\\notes.md|Write the notes to C:\Users\al\OneDrive - Contoso Ltd\notes.md and reply.
a single-quoted drive-letter path|Explore|C:\\work\\out\\notes.md|Write the notes to 'C:\work\out\notes.md' and reply.
a single-quoted path with a space in its file name|Explore|C:\\out\\my notes.md|Write the notes to 'C:\out\my notes.md' and reply.
a single-quoted path holding an apostrophe|Explore|C:\\Users\\O'Brien\\notes.md|Write the notes to 'C:\Users\O'Brien\notes.md' and reply.
a single-quoted path with forward slashes|Explore|out/notes.md|Write the notes to 'out/notes.md' and reply.
a double-quoted path with a space in its file name|Explore|C:\\out\\my notes.md|Write the notes to "C:\out\my notes.md" and reply.
a backslash relative path with a one-letter extension|Explore|src\\main.c|Write the table to src\main.c and reply.
a quoted backslash relative path with a space|Explore|docs\\My Notes.md|Write the notes to `docs\My Notes.md` and reply.
a single-quoted backslash relative path with a space|Explore|docs\\My Notes.md|Write the notes to 'docs\My Notes.md' and reply.
a quoted path under an environment variable|Explore|$env:USERPROFILE\\My Documents\\notes.md|Write the notes to "$env:USERPROFILE\My Documents\notes.md" and reply.
a double-quoted path whose folder holds a dot before a space|Explore|C:\\Users\\john.smith jr\\notes.md|Write the notes to "C:\Users\john.smith jr\notes.md" and reply.
a quoted path through a folder named with parentheses|Explore|C:\\Program Files (x86)\\app\\notes.md|Write the notes to 'C:\Program Files (x86)\app\notes.md' and reply.
a double-quoted path under the root with a space|Explore|/tmp/My Docs/notes.md|Write the notes to "/tmp/My Docs/notes.md" and reply.
a quoted path under a dot folder with a space|Explore|./My Docs/notes.md|Write the notes to './My Docs/notes.md' and reply.
a quoted path under the home folder with a space|Explore|~/My Docs/notes.md|Write the notes to '~/My Docs/notes.md' and reply.
a quoted path under a percent variable with a space|Explore|%USERPROFILE%/My Documents/notes.md|Write the notes to "%USERPROFILE%/My Documents/notes.md" and reply.
a quoted network path with a space|Explore|\\\\server\\My Share\\notes.md|Write the notes to '\\server\My Share\notes.md' and reply.
a quoted path in bold|Explore|C:\\out\\my notes.md|Write the notes to **'C:\out\my notes.md'** and reply.
a quoted path after a possessive earlier in the sentence|Explore|x.md|Write the notes to the file in the users' folder 'x.md' and reply.
a quoted path whose folder holds a dot before an apostrophe|Explore|C:\\o.k'd\\notes.md|Write the notes to 'C:\o.k'd\notes.md' and reply.
a folder named in six words|Explore|C:\\OneDrive - Contoso Europe Ltd\\notes.md|Write the notes to C:\OneDrive - Contoso Europe Ltd\notes.md and reply.
a folder named with a word the pattern flag would fold|Explore|C:\\Jane Inman\\notes.md|Write the notes to C:\Jane Inman\notes.md and reply.
a quoted path through a dot folder before a spaced name|Explore|app\\.claude\\My Notes.md|Write the notes to "app\.claude\My Notes.md" and reply.
the first of two files inside one pair of quotes|Explore|src\\a.py|Write "src\a.py, src\b.py" into the list.
a refused name at the end of a drive-letter path|general-purpose|C:\\work\\out\\report.md|Write the account to C:\work\out\report.md and reply.
a refused name at the end of a backslash relative path|general-purpose|out\\summary-x.md|Write the account to out\summary-x.md and reply.
ROWS
while IFS='|' read -r what text; do
  out=$(brief "b62-$what" Explore "$text")
  empty "report hook passes $what" "$out"
done <<'ROWS'
a drive folder followed by prose and a path|Save the raw output to C:\logs before editing src\app.py.
a drive folder ending a sentence before a path|Save the raw output to C:\logs. Check Docs\app.py for the cause.
a drive folder ending a question before a path|Save the raw output to C:\logs? Check Docs\app.py for the cause.
a drive folder followed by a path with the other separator|Save each shot into C:\Shots Compare Src/app.py with it.
an unquoted version number inside a spaced folder|Save the build to C:\My Docs\v1.0 Final\ when done.
an unquoted folder whose own name ends in an extension|Save the cache to C:\My Docs\app.config\settings when done.
a quoted command with a forward-slash path|Save 'python tools/gen.py' output before you change anything.
a quoted git command|Save "git diff HEAD -- src/app.py" output before editing.
a quoted command with a backslash path|Save `python tools\gen.py` output before you change anything.
a single-quoted command with a backslash path|Save 'python tools\gen.py' output before you change anything.
a quoted phrase naming a file|Write "see src/app.py" at the top of your reply.
a quoted glob|Save '*.md' matches in your reply.
a quoted redirection|Save 'ls src/ > files.txt' output in your reply.
two possessives around a path|Save a shot into 'C:\out\my shots' beside the ones from app.js' old run.
an escaped dot in a quoted pattern|Save `a\.c` matches in your reply.
a quoted command that carries a flag|Save './build.sh --out dist/app.js' output for later.
a quoted script with a one-dash flag|Save '.\build.ps1 -Config app.json' output for later.
a quoted program with an argument|Save 'tools\gen.exe data.csv' output for later.
a command told apart by its two-dash flag alone|Save './gradlew --init-script ci/init.gradle' output for later.
a command told apart by its one-dash flag alone|Save '.\gradlew -c ci\settings.gradle' output for later.
a glob under a backslash folder|Save `src\*.c` matches in your reply.
a registry value named in mixed case|Write the value to HKCU\Software\App\Theme.Dark and reply.
an account named with its domain|Create `DOMAIN\John.Smith` in the test directory.
a quoted regex holding an escaped dot|Save `grep -c a\.c` output before you change anything.
a quoted command that pipes into a backslash path|Save `type a.txt | sort > out\b.txt` output for later.
ROWS
out=$(brief b63 Explore 'Write the notes to C:\out\a.md and src\b.md.')
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "report hook ends a drive-letter path at its extension before further prose" "$out" 'write `C:\\out\\a.md`, and'
out=$(brief b64 Explore 'Write the notes to C:\My Docs\a.md Beside Src\b.md.')
# shellcheck disable=SC2016  # the stop's own backticks, matched literally
contains "report hook ends a spaced path at its file's name before a capital" "$out" 'write `C:\\My Docs\\a.md`, and'
# shellcheck disable=SC2016  # a brief that quotes its path in backticks
out=$(brief b65 general-purpose 'Write the account to `//tmp/report.md` and reply.')
contains "report hook reads the name behind a doubled leading slash" "$out" "$DENY"
# shellcheck disable=SC1003  # the first separator is one backslash
for slash in '\' /; do
  out=$(brief "b66-$slash" Explore "Save a copy of the notes to C:${slash}bak as out${slash}notes.md.")
  contains "report hook reads the path that follows a drive folder and prose, with $slash" "$out" "notes.md${BT}, and"
  lacks "report hook does not run the drive folder into that path, with $slash" "$out" "bak as out"
done
gate_flag b1 'done' sub1
out=$(brief b1 Explore "$TO_FILE" '' Agent sub1)
contains "report hook keys a subagent's dispatch apart from its parent's" "$out" "$DENY"
out=$(brief b2 Explore "$TO_FILE" '' Task)
contains "report hook reads the dispatch tool under its other name" "$out" "$DENY"
out=$(brief b3 Explore "$TO_FILE" '' Bash)
empty "report hook reads no other tool" "$out"
out=$(brief '' Explore "$TO_FILE")
empty "report hook stays silent without a session to key the stop on" "$out"
mkdir -p "$WORK/brief-blocked"
printf 'x' > "$WORK/brief-blocked/delivery-skills-brief"
out=$(brief_payload b4 Explore "$TO_FILE" | brief_hook TMPDIR="$WORK/brief-blocked")
empty "report hook passes a dispatch whose stop it cannot record" "$out"
LONG=$("$PY" -c 'print("s" * 200)')
out=$(brief "$LONG" Explore "$TO_FILE"); out2=$(brief "$LONG" Explore 'Write the full notes to /tmp/s/other.md.')
contains "report hook stops for a second file in a session whose id is long" "$out$out2" "other.md"
mkdir -p "$WORK/brief-alone"
cp "$REPORT_HOOK" "$ROOT/hooks/stop_notice.py" "$WORK/brief-alone/"
out=$(brief_payload b4a general-purpose 'Write your full report to /tmp/s/report-x.md.' | env HOME="$BHOME" TMPDIR="$BSTATE" "$PY" "$WORK/brief-alone/unwritable-report.py" 2>&1)
check "report hook exits 0 where the modules it reads through are missing" 0 $?
empty "report hook prints nothing where the modules it reads through are missing" "$out"

for role in general-purpose claude '' statusline-setup delivery-skills:axis-reviewer writer scoped whole starred half-barred bracketed quoted one-string commented wrapped remembering nameless unclosed other-plugin:nobody other:deep another:scout unknown-role; do
  out=$(brief "b5-$role" "$role" "$TO_FILE")
  empty "report hook passes a file sent to '${role:-no named role}', which can write it or cannot be read" "$out"
done
for role in claude-code-guide reader lister barred quoted-reader named-inside mine other:scout other:review:deep; do
  out=$(brief "b6-$role" "$role" "$TO_FILE")
  contains "report hook stops a file sent to '$role', which holds no write tool" "$out" "$DENY"
done
out=$(brief b7 reader "$TO_FILE")
contains "report hook lists a defined role's tools" "$out" "(its definition lists: Bash, Grep, Read)"
b7=$out
out=$(brief b7 undescribed "$TO_FILE")
empty "report hook skips a definition the harness would not load and reads the next one of that name" "$out"
out=$(brief_payload b7 reader "$TO_FILE" "$(again b7 "$b7")" | brief_hook CLAUDE_PROJECT_DIR="$BPROJ/sub/deep")
empty "report hook keeps one stop for a file across folders of a session" "$out"
out=$(brief_payload b7a reader "$TO_FILE" | brief_hook CLAUDE_PROJECT_DIR="$BPROJ/sub/deep")
contains "report hook finds the project's roles from a folder below them" "$out" "$DENY"
out=$(brief_payload b7b kit:scout "$TO_FILE" | brief_hook CLAUDE_PLUGIN_ROOT="$WORK/brief-plugin")
contains "report hook reads the role of the plugin it runs from out of that plugin's own folder" "$out" "$DENY"
out=$(brief_payload b7b kin:scout "$TO_FILE" | brief_hook CLAUDE_PLUGIN_ROOT="$WORK/brief-plugin")
empty "report hook does not take its own plugin's role for another plugin's of the same name" "$out"
out=$(brief_payload b8 reader "$TO_FILE" | brief_hook CLAUDE_PROJECT_DIR="$WORK/elsewhere")
empty "report hook reads the project's roles from the project the harness names" "$out"
out=$(brief_payload b9 mine "$TO_FILE" | brief_hook CLAUDE_CONFIG_DIR="$WORK/elsewhere")
empty "report hook reads the user's roles from the configured directory" "$out"
out=$(brief b10 Plan "$TO_FILE")
empty "report hook takes a project's definition over the built-in role of that name, by the name inside the file" "$out"
out=$(brief_payload b10 Plan "$TO_FILE" | brief_hook CLAUDE_PROJECT_DIR="$WORK/elsewhere")
contains "report hook stops a file sent to the built-in planning role" "$out" "$DENY"
lacks "report hook lists no tools for a built-in role" "$out" "its definition lists"

while IFS='|' read -r what text; do
  out=$(brief "b11-$what" Explore "$text")
  contains "report hook reads a file to write from $what" "$out" "$DENY"
done <<'ROWS'
a long aside before the preposition|When done, also write the full notes (files, commands not run; under 300 words) to /tmp/s/out.md.
an overwrite|Overwrite `notes/out.md` with the result.
a bare file name|Read the handlers, then save the table into out.csv.
a heading in capitals|WRITE YOUR FULL NOTES TO: /tmp/s/out.md
a bold label|**Notes:** write the full notes to `/tmp/s/out.md` and reply with that path alone.
an append|Append a section "Splits" to `server/NOTES.md`.
a prepend|Prepend "Revision 4" to `NOTES.md`.
a path that opens with dots|Return the tables, and ALSO write the full notes to .../scratch/out.md.
a relative path|Write the table to out/table.tsv.
a lead-in with no comma|When done write the notes to docs/out.md
a list item|- Write the notes to docs/out.md
a path in bold|Write the result to **/tmp/s/out.md**
a request mid-sentence|When you are through please write the notes to /tmp/s/out.md
a duty mid-sentence|You should write the notes to /tmp/s/out.md
an order mid-sentence|You must write the notes to /tmp/s/out.md
a future mid-sentence|You will write the notes to /tmp/s/out.md
a write when finished|When finished write the notes to /tmp/s/out.md
a write that comes finally|Check each handler and finally write the notes to /tmp/s/out.md
a write that comes afterwards|Check each handler, afterwards write the notes to /tmp/s/out.md
a write at the end|At the end write the notes to /tmp/s/out.md
a write that comes first|Read the handlers but first write the plan to /tmp/s/out.md
a write that comes next|Read the handlers; next write the notes to /tmp/s/out.md
a write that comes lastly|Read the handlers and lastly write the notes to /tmp/s/out.md
that file|Write the notes to that file: /tmp/s/out.md
the following path|Write the notes to the following path: /tmp/s/out.md
a location|Write the notes to this location: /tmp/s/out.md
a file named so|Write the notes to a file named out.md
a file called so|Write the notes to a file called out.md
a save of the file itself|Save `/tmp/s/out.md` with the table in it.
a full report's destination|Full report goes to /tmp/s/out.md
an object that mentions what is absent|Write the handlers that have no tests to /tmp/s/out.md
a path in double quotes|Write the result to "/tmp/s/out.md".
a path with a space, quoted|Write the notes to this exact path: `/tmp/a b/out.md`
a file to create|Create `notes.md` with the list.
a file to save as|Collect the rows and save them as rows.csv
where the report goes|FINAL REPORT goes to /tmp/s/final.md
a label and a path|Report to: notes/out.md
ROWS
out=$(brief b13 Explore "$(printf '## Notes\nWrite %s/tmp/s/out.md%s when done.' "$BT" "$BT")")
contains "report hook reads a file to write from a path at the start of a line" "$out" "$DENY"
out=$(brief b13a Explore "$(printf 'Write your full answer to this file, in one write:\n\n/tmp/s/answer.md')")
contains "report hook reads a file to write from a path on the line below" "$out" "$DENY"
out=$(brief b14 Explore 'Do not edit or push anything; write the notes to /tmp/s/out.md.')
contains "report hook reads a write that follows a refusal in another clause" "$out" "$DENY"
out=$(brief_payload b15 Explore placeholder | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["tool_input"]["prompt"] = "a " * 40000 + ". Write the notes to /tmp/s/out.md."; print(json.dumps(p))' | brief_hook)
contains "report hook reads a brief with a long stretch of unbroken prose" "$out" "$DENY"
BNL='
'
while IFS='|' read -r what text; do
  out=$(brief "b13-$what" Explore "$text$BNL/tmp/s/out.md")
  contains "report hook reads a file named on the line after $what" "$out" "$DENY"
done <<'ROWS'
a place and a long aside|Output: write the full notes (every handler, with line numbers) to this exact path, creating the folder first with mkdir -p:
a location and a bracketed aside|Write the notes to this location (create the parent folder if it is missing):
a place and a bracketed aside|Write the FULL notes to this exact file (create the parent folder if it is missing):
a file kind and a place|Step 4: Write your notes as a Markdown file at exactly this path (create the folder if needed):
ROWS
out=$(brief b13-none Explore "Write the answer to the question below as plain text:$BNL/tmp/s/out.md")
empty "report hook passes a file on the line after a write that names no place" "$out"
while IFS='|' read -r what text; do
  out=$(brief "b12-$what" Explore "$text")
  empty "report hook passes $what" "$out"
done <<'ROWS'
a file the brief only tells the agent to read|Read the report at docs/summary.md and list its claims.
a write the brief refuses|Read-only for you. Do not write anything to notes.md.
a write refused earlier in its clause|Do not, under any circumstances, write to notes.md.
a write the brief says the agent may not make|You may not, at any point, write to notes.md.
a brief that says to write nothing|Reply in text. Write nothing to disk - not to notes.md, not anywhere.
a folder the brief sends scratch files to|Write scratch files to /tmp/scratch/ and nothing else.
a question about what something writes|How does the status line write its state to settings.json?
what a thing can read and write|The store can read and write `state.json`.
a verb inside a file's name|Read .../brief-flake-and-write-races.md first.
a dotted name that is no file|The seed (must write UserRole.Admin) is checked first.
an address|See https://example.com/docs/en/sub-agents.md, then write a summary.
a file the writing is about|Write a summary of how errors are handled in src/app.py.
a report to a person|Report to me when done.
a brief that names no file|Find every caller of parse() and reply with the list.
a write refused with a contraction|Don't edit the handlers and write to notes.md.
a write that is never to happen|Never touch the tree or, worse, write to notes.md.
a write at no point|At no point, whatever a tool suggests, write to notes.md.
a write refused in capitals|DO NOT, under any circumstances, write to notes.md.
a brief that says to write no output|Write no output to notes.md.
a brief that says to write nothing, in capitals|Write NOTHING to notes.md.
a quoted folder|Save a screenshot of each screen into `shots/`.
a quoted command|Save `make lint` output before you change anything.
a quoted address|Write `https://example.com/docs/a.md` into the bookmarks list.
ROWS

agent_file "$BPROJ/.claude/agents/nodesc.md" 'name: nodesc' 'tools: Read'
out=$(brief b30 nodesc "$TO_FILE")
empty "report hook stays silent for a definition the harness skips for want of a description" "$out"
agent_file "$BPROJ/.claude/agents/aside.txt" 'name: aside' "$D" 'tools: Read'
out=$(brief b31 aside "$TO_FILE")
empty "report hook reads no definition from a file that is not Markdown" "$out"
agent_file "$BPROJ/.claude/agents/wordy.md" 'name: wordy' "description: $(printf 'reads code %.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77 78 79 80)" 'tools: Read'
out=$(brief b34 wordy "$TO_FILE")
contains "report hook reads the tools under a long description" "$out" "$DENY"
mkdir -p "$BPROJ/.claude/agents/many" "$BPROJ/.claude/agents/zlast"
for n in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40; do
  echo 'Notes, no definition.' > "$BPROJ/.claude/agents/many/n$n.md"
done
agent_file "$BPROJ/.claude/agents/zlast/zreader.md" 'name: zreader' "$D" 'tools: Read'
out=$(brief b35 zreader "$TO_FILE")
contains "report hook finds a definition behind forty other files" "$out" "$DENY"
out=$(brief b32 Explore 'Write the table to /tmp/s/a.md. Then write the notes to /tmp/s/b.md.')
contains "report hook names the first of two files the role cannot write" "$out" "write ${BT}/tmp/s/a.md${BT}"
out=$(brief b33 general-purpose "Write the full account to ${BT}out/report-a.md${BT}. Then write the rest to ${BT}out/summary-b.md${BT}.")
contains "report hook names the first of two files the harness refuses" "$out" "write ${BT}out/report-a.md${BT}"
gate_flag b1 'done' sub2
out=$(brief b1 Explore "$TO_FILE" '' Agent sub2)
contains "report hook stops a second subagent of the conversation for the same file" "$out" "$DENY"

NAMED='Review the diff. Write your full report to /tmp/s/report-docs.md and reply with that path alone.'
out=$(brief b20 general-purpose "$NAMED")
contains "report hook stops a report file whose name the harness refuses a subagent" "$out" "$DENY"
contains "report hook quotes the harness's refusal" "$out" "Subagents should return findings as text"
contains "report hook names the refused file" "$out" "${BT}/tmp/s/report-docs.md${BT}"
lacks "report hook offers no other role where the name is the reason" "$out" "a role that holds a write tool"
out=$(brief b20 general-purpose "$NAMED" "$(again b20 "$out")")
empty "report hook lets the same report file through when it is sent again" "$out"
for name in REPORT.md summary-x.md Findings.md analysis_2.md; do
  out=$(brief "b21-$name" '' "Write the full account to ${BT}out/$name${BT}.")
  contains "report hook stops $name, a name the harness refuses" "$out" "$DENY"
done
for name in docs-report.md reports/notes.md my_summary.md report.txt reports.json reporter.py; do
  out=$(brief "b24-$name" general-purpose "Write your full report to /tmp/s/$name and reply with that path alone.")
  empty "report hook passes $name, a name the harness writes" "$out"
done
out=$(brief b22 delivery-skills:axis-reviewer "Write progress to ${BT}PROGRESS.md${BT} as you go. Write the full report to ${BT}out/REPORT.md${BT}.")
contains "report hook finds the refused name among several files" "$out" "${BT}out/REPORT.md${BT}"
out=$(brief b22 delivery-skills:axis-reviewer "Write progress to ${BT}PROGRESS.md${BT} as you go. Write the full report to ${BT}out/REPORT-2.md${BT}.")
contains "report hook keys the stop on the refused file, not on the first one named" "$out" "$DENY"
out=$(brief b23 general-purpose "$NAMED" "$WORK/t-newer.jsonl")
contains "report hook reads a later version as refusing too, past a newest record that carries none" "$out" "$DENY"
out=$(brief b29 general-purpose "$NAMED" "$WORK/t-far.jsonl")
contains "report hook compares a version by its numbers, not its text" "$out" "$DENY"
out=$(brief b25 general-purpose "$NAMED" "$WORK/t-older.jsonl")
empty "report hook passes the name on a harness older than the refusal" "$out"
out=$(brief b26 general-purpose "$NAMED" "$WORK/t-unversioned.jsonl")
empty "report hook passes the name where the transcript carries no version" "$out"
out=$(brief b28 worker-docs "$NAMED")
contains "report hook stops the refused name for a role it cannot read" "$out" "$DENY"
out=$(brief b28a Explore "$NAMED")
contains "report hook gives both reasons in one stop where both hold" "$out" "holds no Write or Edit tool and the harness refuses"
lacks "report hook offers no other role where the name would be refused there too" "$out" "a role that holds a write tool"
out=$(brief b28a general-purpose "$NAMED" "$(again b28a "$out")")
empty "report hook does not stop the next role for the file it already gave both reasons for" "$out"
out=$(brief b28b Explore "$NAMED" "$WORK/t-older.jsonl")
contains "report hook gives the missing tool as the reason on a harness that writes the name" "$out" "holds no Write or Edit tool"
lacks "report hook gives the one reason that holds" "$out" "the harness refuses"

# The skill gate stops a conversation's first dispatch until the delegation
# skill is read, and the harness hands the session one of two reasons: the
# report hook stands back from a call the gate is about to stop, spends no
# stop on it, and reads the dispatch the gate lets through.
out=$(brief b40 Explore "$TO_FILE" "$WORK/t-unread.jsonl")
empty "report hook stands back where the gate is about to stop the dispatch" "$out"
gate_flag b40 'stopped toolu_first'
out=$(brief b40 Explore "$TO_FILE" "$WORK/t-unread.jsonl")
empty "report hook stands back from a sibling of the call the gate stopped" "$out"
{ cat "$WORK/t-unread.jsonl"; call_line msg_1 toolu_first; stop_result toolu_first "$(reason_of "$g40")"; request_line; } > "$WORK/t-retried.jsonl"
out=$(brief b40 Explore "$TO_FILE" "$WORK/t-retried.jsonl")
contains "report hook stops the dispatch the gate lets through, its own stop unspent" "$out" "$DENY"
gate_flag b41 'done'
out=$(brief b41 Explore "$TO_FILE" "$WORK/t-unread.jsonl")
contains "report hook stops where the gate has already stood aside" "$out" "$DENY"
mkdir -p "$WORK/brief-nogate"
cp "$REPORT_HOOK" "$ROOT/hooks/transcript.py" "$ROOT/hooks/stop_notice.py" "$WORK/brief-nogate/"
out=$(brief_payload b42 Explore "$TO_FILE" "$WORK/t-unread.jsonl" | env HOME="$BHOME" TMPDIR="$BSTATE" "$PY" "$WORK/brief-nogate/unwritable-report.py")
contains "report hook stops where there is no gate to ask" "$out" "$DENY"

# Another hook denying the same call can put its reason in front of the
# session in place of this one's; the stop counts once its own reason shows.
cp "$WORK/t-refuses.jsonl" "$WORK/t-b50.jsonl"
for call in a b c; do
  out=$(brief b50 Explore "$TO_FILE" "$WORK/t-b50.jsonl" Agent '' "toolu_b50$call")
  contains "report hook stops again where another hook's reason reached the session (stop $call)" "$out" "stops this dispatch once"
  { call_line "msg_$call" "toolu_b50$call"; stop_result "toolu_b50$call" "Not an error: another hook stops this call."; request_line; } >> "$WORK/t-b50.jsonl"
done
out=$(brief b50 Explore "$TO_FILE" "$WORK/t-b50.jsonl" Agent '' toolu_b50d)
empty "report hook gives up after three stops the session was not shown" "$out"
out=$(brief b51 Explore "$TO_FILE" "$WORK/t-refuses.jsonl" Agent '' toolu_b51a)
{ cat "$WORK/t-refuses.jsonl"; call_line msg_1 toolu_b51a; stop_result toolu_b51a "$(reason_of "$out" | sed 's#/tmp/s/notes.md#/tmp/s/other.md#')"; request_line; } > "$WORK/t-b51.jsonl"
out=$(brief b51 Explore "$TO_FILE" "$WORK/t-b51.jsonl" Agent '' toolu_b51b)
contains "report hook does not take its reason for another file as this one's" "$out" "$DENY"
mkdir -p "$WORK/brief-parent/subagents"
cp "$WORK/t-refuses.jsonl" "$WORK/brief-parent.jsonl"
cp "$WORK/t-refuses.jsonl" "$WORK/brief-parent/subagents/agent-s1.jsonl"
out=$(brief b52 Explore "$TO_FILE" "$WORK/brief-parent.jsonl" Agent s1 toolu_b52a)
contains "report hook stops a subagent's dispatch" "$out" "$DENY"
{ cat "$WORK/t-refuses.jsonl"; call_line msg_1 toolu_b52a; stop_result toolu_b52a "$(reason_of "$out")"; request_line; } > "$WORK/brief-parent/subagents/agent-s1.jsonl"
out=$(brief b52 Explore "$TO_FILE" "$WORK/brief-parent.jsonl" Agent s1 toolu_b52b)
empty "report hook reads a subagent's stop from the subagent's own transcript" "$out"

out=$(brief_payload b30 Explore "$TO_FILE" \
  | env PATH="$PATH" HOME="$BHOME" TMPDIR="$BSTATE" CLAUDE_PLUGIN_ROOT="$ROOT" sh -c "$("$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    for hook in matcher["hooks"]:
        if "unwritable-report.py" in hook["command"]:
            print(hook["command"])' "$ROOT/hooks/hooks.json")")
contains "registration runs the report hook where its script is present" "$out" "$DENY"
for tool in Agent Task; do
  "$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    if any("unwritable-report.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], sys.argv[2]) else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$tool"
  check "registration routes $tool to the report hook" 0 $?
done

echo
# 21d. Report-not-written hook: at a subagent's stop, an agent whose brief told
#      it to write its report to a file that does not exist, and that named the
#      file in no call and not in its reply, is sent back once to write it. An
#      attempt, a respelled folder, a reply naming the file, a role holding no
#      write tool, a name the harness refuses, a hand-back, a conditional write,
#      a harness error and a second stop all pass.
RETURN_HOOK="$ROOT/hooks/report-not-written.py"
RSTATE="$WORK/return-state"
RW="$WORK/return-files"
mkdir -p "$RSTATE" "$RW/sub" "$RW/agents"
agent_run() { # $1 = agent id, $2 = brief, $3... = JSON inputs of the calls the agent made (name:input); prints the transcript path
  id=$1 brief=$2; shift 2
  "$PY" -c 'import json, sys
out, brief = sys.argv[1:3]
lines = [{"type": "user", "isSidechain": True, "message": {"role": "user", "content": brief}}]
for call in sys.argv[3:]:
    name, _, given = call.partition(":")
    lines.append({"type": "assistant", "isSidechain": True, "message": {"content": [
        {"type": "tool_use", "id": "toolu_x", "name": name, "input": json.loads(given)}]}})
open(out, "w").write("".join(json.dumps(line) + "\n" for line in lines))' "$RW/agents/agent-$id.jsonl" "$brief" "$@"
  printf '%s' "$RW/agents/agent-$id.jsonl"
}
return_payload() { # $1 = agent id, $2 = transcript, $3 = reply, $4 = role, $5 = main transcript (version), $6 = stop_hook_active (true/false)
  "$PY" -c 'import json, sys
agent, path, reply, role, main, active, cwd = sys.argv[1:8]
print(json.dumps({"hook_event_name": "SubagentStop", "session_id": "rs", "transcript_path": main, "cwd": cwd,
                  "stop_hook_active": active == "true", "agent_id": agent, "agent_type": role,
                  "agent_transcript_path": path, "last_assistant_message": reply}))' \
    "$1" "$2" "$3" "${4:-general-purpose}" "${5:-$WORK/t-refuses.jsonl}" "${6:-false}" "$RW/sub"
}
return_hook() { # $@ = NAME=value pairs added to the hook's environment
  env -u CLAUDE_CONFIG_DIR -u CLAUDE_PROJECT_DIR HOME="$BHOME" TMPDIR="$RSTATE" CLAUDE_PLUGIN_ROOT="$ROOT" "$@" "$PY" "$RETURN_HOOK"
}
back() { # the hook's output where it exits 0; where it does not, only its exit code
  given=$(return_payload "$@" | return_hook); code=$?
  if [ "$code" -eq 0 ]; then printf '%s' "$given"; else printf 'exit %s' "$code"; fi
}
REPLY_TEXT="# Findings
1. The parser drops the last field. 2. The retry loop never ends."
BLOCK='"decision": "block"'

printf 'not json' | return_hook >/dev/null 2>&1
check "return hook exits 0 on garbage stdin" 0 $?
t=$(agent_run r1 "Review the parser. Write your full notes to $RW/out/notes-a.md and reply with that path alone.")
out=$(back r1 "$t" "$REPLY_TEXT")
contains "return hook sends back an agent that never wrote the file its brief named" "$out" "$BLOCK"
contains "return hook names the file" "$out" "${BT}$RW/out/notes-a.md${BT}"
contains "return hook asks for the file in full and the reply the brief asked for" "$out" "in full rather than summarised, with your write tool, then reply as the brief asked"
contains "return hook asks for the report again where the write is refused" "$out" "reply with the full report again"
contains "return hook warns off the shell" "$out" "through the shell"
out=$(back r1 "$t" "$REPLY_TEXT")
empty "return hook sends an agent back once only" "$out"
t=$(agent_run r40 "Write your full notes to C:/work/out/notes-win.md and reply with that path alone.")
out=$(back r40 "$t" "$REPLY_TEXT")
contains "return hook sends back an agent that never wrote a drive-letter file" "$out" "$BLOCK"
contains "return hook names the drive-letter file" "$out" "${BT}C:/work/out/notes-win.md${BT}"
t=$(agent_run r41 'Write your full notes to C:\work\out\notes-wb.md and reply with that path alone.')
out=$(back r41 "$t" "$REPLY_TEXT")
contains "return hook sends back an agent that never wrote a backslash drive-letter file" "$out" "$BLOCK"
contains "return hook names the backslash drive-letter file" "$out" 'C:\\work\\out\\notes-wb.md'
t=$(agent_run r42 'Write your full report to C:\work\out\report-wc.md.')
out=$(back r42 "$t" "$REPLY_TEXT")
empty "return hook knows a refused name at the end of a backslash path" "$out"
t=$(agent_run r44 'Write your notes to C:\logs. Check Docs\guide.md and reply.')
out=$(back r44 "$t" "$REPLY_TEXT")
empty "return hook asks for no file a brief's prose only runs together" "$out"
t=$(agent_run r45 "Write your notes to 'see docs/guide.md' and reply.")
out=$(back r45 "$t" "$REPLY_TEXT")
empty "return hook asks for no file a brief's quoted phrase only mentions" "$out"
t=$(agent_run r43 'Write your full notes to C:\work\a_b\notes-wd.md.' 'Write:{"file_path": "C:\\work\\a-b\\notes-wd.md", "content": "x"}')
out=$(back r43 "$t" "$REPLY_TEXT")
empty "return hook knows a backslash path's file by its name where the agent respelled the folder" "$out"
t=$(agent_run r2 "Write your full notes to $RW/out/notes-b.md.")
out=$(back r2 "$t" "$REPLY_TEXT" general-purpose "$WORK/t-refuses.jsonl" true)
empty "return hook passes a stop a stop hook already sent back" "$out"
mkdir -p "$RW/out" && printf 'x\n' > "$RW/out/notes-c.md"
t=$(agent_run r3 "Write your full notes to $RW/out/notes-c.md.")
out=$(back r3 "$t" "$REPLY_TEXT")
empty "return hook passes where the file exists" "$out"
t=$(agent_run r4 "Write your full notes to $RW/out/notes-d.md." "Write:{\"file_path\": \"$RW/out/notes-d.md\", \"content\": \"x\"}")
out=$(back r4 "$t" "$REPLY_TEXT")
empty "return hook stays silent where a call named the file, the write refused or failed" "$out"
t=$(agent_run r5 "Write your full notes to /tmp/-Users-a_b/notes-e.md." 'Write:{"file_path": "/tmp/-Users-a-b/notes-e.md", "content": "x"}')
out=$(back r5 "$t" "$REPLY_TEXT")
empty "return hook knows the file by its name where the agent respelled the folder" "$out"
t=$(agent_run r6 "Write your full notes to $RW/out/notes-f.md.")
out=$(back r6 "$t" "I could not write $RW/out/notes-f.md; the report follows. $REPLY_TEXT")
empty "return hook stays silent where the reply names the file" "$out"
t=$(agent_run r7 "Write your full notes to $RW/out/notes-g.md.")
out=$(back r7 "$t" "$REPLY_TEXT" Explore)
empty "return hook stays silent for a role holding no write tool" "$out"
out=$(back r7b "$(agent_run r7b "Write your full notes to $RW/out/notes-g2.md.")" "$REPLY_TEXT" unknown-role)
empty "return hook stays silent for a role it cannot read" "$out"
t=$(agent_run r8 "Write your full report to $RW/out/report-h.md.")
out=$(back r8 "$t" "$REPLY_TEXT")
empty "return hook stays silent for a name the harness refuses a subagent" "$out"
t=$(agent_run r9 "Write your full report to $RW/out/report-i.md.")
out=$(back r9 "$t" "$REPLY_TEXT" general-purpose "$WORK/t-older.jsonl")
contains "return hook sends back for that name on a harness that writes it" "$out" "$BLOCK"
t=$(agent_run r10 "Write your full notes to $RW/out/notes-j.md." 'SubagentHandback:{"message": "the whole report"}')
out=$(back r10 "$t" "Done.")
empty "return hook stays silent where the report went back through the hand-back tool" "$out"
t=$(agent_run r11 "Print the diff; if the output is long, write it to $RW/out/diff-k.txt and read it fully.")
out=$(back r11 "$t" "$REPLY_TEXT")
empty "return hook stays silent where the brief makes the write conditional" "$out"
t=$(agent_run r12 "Write your full notes to $RW/out/notes-l.md.")
out=$(back r12 "$t" "API Error: the request was refused.")
empty "return hook stays silent where the reply is the harness's own error" "$out"
t=$(agent_run r13 "Review the parser and reply with the findings.")
out=$(back r13 "$t" "$REPLY_TEXT")
empty "return hook stays silent where the brief names no file to write" "$out"
t=$(agent_run r14 "Write your full notes to out/notes-m.md.")
out=$(back r14 "$t" "$REPLY_TEXT")
contains "return hook resolves a relative path against the folder it ran in" "$out" "$BLOCK"
mkdir -p "$RW/sub/out" && printf 'x\n' > "$RW/sub/out/notes-n.md"
t=$(agent_run r15 "Write your full notes to out/notes-n.md.")
out=$(back r15 "$t" "$REPLY_TEXT")
empty "return hook finds a relative file that exists in that folder" "$out"
t=$(agent_run r16 "Write your full notes to \$OUT/notes-o.md.")
out=$(back r16 "$t" "$REPLY_TEXT")
empty "return hook stays silent for a path a shell variable holds" "$out"
t=$(agent_run r17 "Write your full notes to $RW/out/notes-p.md.")
out=$(back r17 "$t" "")
empty "return hook stays silent on an empty reply" "$out"
t=$(agent_run r18 "Write your full notes to $RW/out/notes-q.md, then write the summary to $RW/out/notes-q2.md.")
out=$(back r18 "$t" "$REPLY_TEXT")
contains "return hook names every report file it found missing" "$out" "notes-q2.md${BT}, and they are not there"
contains "return hook joins the files it names with and" "$out" "notes-q.md${BT} and ${BT}"
t=$(agent_run r21-plan "Build Task 2 only. The plan's tasks:${BNL}1. Create ${BT}$RW/src/a.ts${BT}.${BNL}2. Create ${BT}$RW/src/b.ts${BT}.")
out=$(back r21-plan "$t" "$REPLY_TEXT")
empty "return hook stays silent for a code file a plan lists beside the task in scope" "$out"
while IFS='|' read -r what text; do
  t=$(agent_run "r21-$what" "$text")
  out=$(back "r21-$what" "$t" "$REPLY_TEXT")
  empty "return hook stays silent for $what" "$out"
done <<ROWS
a helper the brief makes conditional after the path|Create ${BT}$RW/src/slug.ts${BT} with a slugify helper, unless one already exists.
a log written only if a test fails|Write the failing output to ${BT}$RW/out/fail.log${BT} only if a test fails.
a write the brief sends to the reply instead|Write your answer in the reply, not to ${BT}$RW/out/answer.txt${BT}.
a path holding a placeholder|Write your report to ${BT}$RW/out/<topic>-notes.md${BT}.
an optional file|Optionally, write the raw notes to ${BT}$RW/out/raw-notes.md${BT}.
a progress file|Append progress notes to ${BT}$RW/out/progress.md${BT} as you go.
a generated report in a data format|Run the tests and save the JUnit report to ${BT}$RW/out/junit.xml${BT}.
ROWS
t=$(agent_run r22 "Check if the tests pass and write your report to $RW/out/check-notes.md.")
out=$(back r22 "$t" "$REPLY_TEXT")
contains "return hook does not take a check if for a condition on the write" "$out" "$BLOCK"
t=$(agent_run r23 "Write your review to exactly this path (create the directory if needed), writing it as you go:${BNL}$RW/out/review-notes.md")
out=$(back r23 "$t" "$REPLY_TEXT")
contains "return hook reads past an aside in brackets to a path on the next line" "$out" "$BLOCK"
t=$(agent_run r24 "Write your full notes to $RW/out/a.md.")
out=$(back r24 "$t" "Wrote the table to $RW/out/data.md instead. $REPLY_TEXT")
contains "return hook does not take a longer name ending in the file's for the file" "$out" "$BLOCK"
# shellcheck disable=SC1111 # the curly quotes are the brief under test
t=$(agent_run r25 "Write your full notes to “notes-s.md”.")
out=$(back r25 "$t" "Done: notes-s.md is written.")
empty "return hook knows a file named in curly quotes by its bare name" "$out"
t=$(agent_run r26 "Write the full account to $RW/out/report-t.md and reply with that path.")
out=$(back r26 "$t" "$REPLY_TEXT" general-purpose "$WORK/t-unversioned.jsonl")
empty "return hook stays silent for a refused name where the harness version is unknown" "$out"
t=$(agent_run r27 "Write your full notes to $RW/out/notes-u.md.")
out=$(back r27 "$t" "[Request interrupted by user]")
empty "return hook stays silent for an agent the user interrupted" "$out"
t=$(agent_run r28 "Write the result table to $RW/out/table.json and reply with that path alone.")
out=$(back r28 "$t" "$REPLY_TEXT")
contains "return hook takes any file whose path the brief asks back in the reply for a report" "$out" "$BLOCK"
t=$(agent_run r29 "Write your full notes to $RW/out/notes-v.md.")
printf '{"type":"assistant","isSidechain":true,"isApiErrorMessage":true,"message":{"content":[{"type":"text","text":"Not logged in"}]}}\n' >> "$t"
out=$(back r29 "$t" "Not logged in · Please run /login")
empty "return hook stays silent where the harness marks the last turn its own error" "$out"
while IFS='|' read -r what text; do
  t=$(agent_run "r30-$what" "$text")
  out=$(back "r30-$what" "$t" "$REPLY_TEXT")
  contains "return hook sends back an agent whose brief asks for $what" "$out" "$BLOCK"
done <<ROWS
notes in plain text|Write your full notes to $RW/out/e2.txt.
notes in reStructuredText|Write your full notes to $RW/out/e3.rst.
notes in org|Write your full notes to $RW/out/e4.org.
notes in AsciiDoc|Write your full notes to $RW/out/e5.adoc.
its findings|Write the findings to $RW/out/w1.md.
its answer|Write the answer to $RW/out/w2.md.
its summary|Write the summary to $RW/out/w3.md.
its account|Write the account to $RW/out/w4.md.
its verdict|Write the verdict to $RW/out/w5.md.
its analysis|Write the analysis to $RW/out/w6.md.
its assessment|Write the assessment to $RW/out/w7.md.
its audit|Write the audit to $RW/out/w8.md.
a data file whose path it responds with|Write the table to $RW/out/p1.json and respond with that path.
a data file whose path is its answer|Write the table to $RW/out/p2.json and answer with that path.
a data file whose path it returns|Write the table to $RW/out/p3.json and return that path.
a data file whose path ends its reply|Write the table to $RW/out/p4.json and end with that path.
ROWS
while IFS='|' read -r what text; do
  t=$(agent_run "r31-$what" "$text")
  out=$(back "r31-$what" "$t" "$REPLY_TEXT")
  empty "return hook stays silent for $what" "$out"
done <<ROWS
scratch notes|Write scratch notes to $RW/out/s1.md as you go.
notes written unless the tests pass|Write your notes to $RW/out/s2.md unless the tests pass.
notes written in case a run fails|In case the run fails, write your notes to $RW/out/s3.md.
an answer the brief keeps out of a file|Write your answer in the reply, never into $RW/out/s4.md.
an answer kept in the reply instead of a file|Write your answer in the reply instead of into $RW/out/s5.md.
notes behind a condition inside the sentence|When done, and if the tests pass, write your notes to $RW/out/s6.md.
a report named for a year|Write your report to $RW/out/notes-YYYY.md.
a report named for a month|Write your report to $RW/out/notes-MM.md.
a report named for a day|Write your report to $RW/out/notes-DD.md.
ROWS
t=$(agent_run r34 "Write your full notes to $RW/out/notes-y.md. If the tests fail, say so.")
out=$(back r34 "$t" "$REPLY_TEXT")
contains "return hook reads a condition in the next sentence as no condition on the write" "$out" "$BLOCK"
t=$(agent_run r35 "Write your full notes to $RW/out/notes-z.md.")
out=$(back r35 "$t" "The service gave an API Error twice. $REPLY_TEXT")
contains "return hook takes an error named inside a reply for no harness error" "$out" "$BLOCK"
t=$(agent_run r38 "Write your full notes to $RW/out/notes-ab.md.")
out=$(back r38 "$t" "The log says [Request interrupted by user] at one point. $REPLY_TEXT")
contains "return hook takes an interruption named inside a reply for none" "$out" "$BLOCK"
t=$(agent_run r36 "Read the parser and write your full notes to $RW/out/notes-aa.md." "Read:{\"file_path\": \"$RW/src/parser.ts\"}")
out=$(back r36 "$t" "$REPLY_TEXT")
contains "return hook sends back an agent whose calls named other files only" "$out" "$BLOCK"
t=$(agent_run r37 "Write your full notes to $RW/out/my-findings.md.")
out=$(back r37 "$t" "$REPLY_TEXT")
contains "return hook takes a name that only holds a refused word for a name the harness lets through" "$out" "$BLOCK"
t=$(agent_run r39 "Write your full notes to $RW/out/notes-ac.md.")
given=$(return_payload r39 "$t" "$REPLY_TEXT" | "$PY" -c 'import json, sys
p = json.load(sys.stdin); p["hook_event_name"] = "Stop"; print(json.dumps(p))' | return_hook); code=$?
check "return hook exits 0 on another event's payload" 0 $code
empty "return hook says nothing on another event's payload" "$given"
t=$(agent_run r32 "Write your full notes to $RW/out/notes-w.md.")
"$PY" -c 'import json, sys
lines = open(sys.argv[1]).read().splitlines(True)
open(sys.argv[1], "w").write("{\"user\" not json\n" + json.dumps(["user"]) + "\n" + "".join(lines))' "$t"
out=$(back r32 "$t" "$REPLY_TEXT")
contains "return hook reads past lines that are not records to the brief" "$out" "$BLOCK"
t="$RW/agents/agent-r33.jsonl"
"$PY" -c 'import json, sys
brief = [{"type": "text", "text": "Write your full notes to %s/out/notes-x.md." % sys.argv[2]}, "stray", {"type": "image"}]
open(sys.argv[1], "w").write(json.dumps({"type": "user", "isSidechain": True, "message": {"role": "user", "content": brief}}) + "\n")' "$t" "$RW"
out=$(back r33 "$t" "$REPLY_TEXT")
contains "return hook reads a brief sent as a list of blocks by its text blocks" "$out" "$BLOCK"
mkdir -p "$WORK/return-blocked"
printf 'x' > "$WORK/return-blocked/delivery-skills-return"
t=$(agent_run r19 "Write your full notes to $RW/out/notes-r.md.")
out=$(return_payload r19 "$t" "$REPLY_TEXT" | return_hook TMPDIR="$WORK/return-blocked")
empty "return hook passes a stop it cannot record" "$out"
out=$(return_payload r20 "$RW/agents/no-such.jsonl" "$REPLY_TEXT" | return_hook)
check "return hook exits 0 where the agent's transcript is missing" 0 $?
empty "return hook says nothing where the agent's transcript is missing" "$out"

"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["SubagentStop"]:
    if any("report-not-written.py" in hook["command"] for hook in matcher["hooks"]) and not matcher.get("matcher"):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the return hook at every subagent's stop" 0 $?

echo
# 22. Registration: a checkout at a commit older than a hook lacks its script,
#     and exit 2 from a PreToolUse, Stop or UserPromptSubmit hook is a block, so
#     each registered command exits 0 where its script is absent and still runs
#     the script where it is present.
OLD="$WORK/old-checkout"
mkdir -p "$OLD/hooks" "$WORK/shim"
SHIM=$(cygpath -u "$WORK/shim" 2>/dev/null || printf '%s' "$WORK/shim")
if [ "$(basename "$PY")" != python3 ]; then
  { echo '#!/bin/sh'; echo "exec \"$PY\" \"\$@\""; } > "$WORK/shim/python3"
  chmod +x "$WORK/shim/python3"
fi
"$PY" -c 'import json, sys
for event in json.load(open(sys.argv[1]))["hooks"].values():
    for matcher in event:
        for hook in matcher["hooks"]:
            print(hook["command"])' "$ROOT/hooks/hooks.json" > "$WORK/commands"
while IFS= read -r cmd; do
  name=${cmd##*/hooks/}
  printf '' | env PATH="$SHIM:$PATH" CLAUDE_PLUGIN_ROOT="$OLD" sh -c "$cmd" >/dev/null 2>&1
  check "registration exits 0 without ${name%%.py*}.py" 0 $?
done < "$WORK/commands"
out=$(printf '{"session_id":"g19","transcript_path":"%s","tool_name":"Bash","tool_input":{"command":"git commit -m x"}}' "$WORK/t-none.jsonl" \
  | env PATH="$SHIM:$PATH" TMPDIR="$GSTATE" CLAUDE_PLUGIN_ROOT="$ROOT" sh -c "$(grep skill-gate.py "$WORK/commands")")
contains "registration runs the gate where its script is present" "$out" "$DENY"
for tool in Bash Write Edit Agent Task; do
  "$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    if any("skill-gate.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], sys.argv[2]) else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$tool"
  check "registration routes $tool to the gate" 0 $?
done

echo
# 23. Landing sweep: at a prompt it copies the rule files; at the stop it hands
#     the lines elsewhere that still carry what the turn's change to one of
#     them replaced. Each repository below holds an owner list, a checklist
#     copy in the same file, CLAUDE.md's and README.md's copies, and probes
#     for each threshold and exclusion.
SWEEP_HOOK="$ROOT/hooks/landing-sweep.py"
SW="$WORK/sweep-state"
mkdir -p "$SW"
# The hook's own name for its state directory.
STATE_TOP=$(TMPDIR="$SW" "$PY" -c 'import os, runpy, sys
print(os.path.basename(os.path.dirname(runpy.run_path(sys.argv[1])["state_dir"]("s"))))' "$SWEEP_HOOK")
cat > "$WORK/sweep_edit.py" <<'EOF'
import json, os, sys
# argv: file, old, new ("\n" for a line break), then optionally a transcript
# and a prompt id: the replacement is recorded there as the Edit call that made it.
# As the Edit tool does, it keeps the file's line endings and records bare newlines.
path, old, new = sys.argv[1], sys.argv[2].replace("\\n", "\n"), sys.argv[3].replace("\\n", "\n")
text = open(path, newline="").read()
eol = "\r\n" if "\r\n" in text else "\n"
assert old.replace("\n", eol) in text, (path, old)
open(path, "w", newline="").write(text.replace(old.replace("\n", eol), new.replace("\n", eol), 1))
if len(sys.argv) > 5:
    n = sum(1 for _ in open(sys.argv[4])) if os.path.exists(sys.argv[4]) else 0
    with open(sys.argv[4], "a") as fh:
        fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "u%d" % n,
                 "name": "Edit", "input": {"file_path": path, "old_string": old, "new_string": new}}]}}) + "\n")
        fh.write(json.dumps({"type": "user", "promptId": sys.argv[5], "message": {"content": [{"type": "tool_result",
                 "tool_use_id": "u%d" % n, "content": "ok"}]}, "toolUseResult": {"filePath": path}}) + "\n")
EOF
sweep_repo() { # $1 = directory, $2 = "nogit" for a tree with no repository
  mkdir -p "$1/skills/handoff" "$1/docs"
  cat > "$1/skills/handoff/SKILL.md" <<'EOF'
# Handoff

The next person has the note and nothing else: not your terminal, not your
memory of why the work went the way it did.

## What a hand-over note carries

1. **What was done** - each change, and where it landed.
2. **What is still open** - every unfinished item, with who owns it now.
3. **How to check the current state** - the command that shows it.

Put the note where the work lives: the ticket, or the pull request if
there is no ticket.

Lead with the current state.

## Before you send

- [ ] The note says how to check the current state.
EOF
  cat > "$1/CLAUDE.md" <<'EOF'
# Working here

- Hand-over notes carry what was done and where it landed, what is still open
  and who owns it, and how to check the current state.
- Dates in notes are absolute, never "yesterday".
EOF
  cat > "$1/README.md" <<'EOF'
# playbook

- **handoff** - writes the note you leave when work changes hands: what was
  done, what is still open, and how to check the current state.
- **standup** - writes the daily update.

Notes go where the work lives: the ticket, or the pull request.
EOF
  printf '## How to check the current state\n\nSay what was done and what is still open.\n' > "$1/docs/guide.md"
  printf 'Say what was done first.\n' > "$1/docs/one.md"
  printf 'Always lead with the current state.\n' > "$1/docs/style.md"
  printf 'New starters learn this first: the next person has the note and nothing else.\n' > "$1/docs/onboarding.md"
  [ "${2:-}" = nogit ] && return
  (cd "$1" && git init -q -b main . && git config user.name Test && git config user.email test@example.com \
    && git add -A && git commit -qm init)
}
# The hook's wall-clock budget ends its git calls silently, and a row that is not about the budget then
# reads an empty hand-off as a verdict. Only timed_stop and the budget-zero row run on the hook's own.
SWEEP_ROW_BUDGET=120
add_item() { # $1 = repository, then optionally a transcript and a prompt id
  "$PY" "$WORK/sweep_edit.py" "$1/skills/handoff/SKILL.md" \
    '3. **How to check the current state** - the command that shows it.\n' \
    '3. **How to check the current state** - the command that shows it.\n4. **How to roll it back** - the step that undoes each change.\n' \
    ${2:+"$2"} ${3:+"$3"}
}
sweep_submit() { # $1 = cwd, $2 = session, $3 = prompt
  printf '{"hook_event_name":"UserPromptSubmit","session_id":"%s","prompt_id":"%s","cwd":"%s"}' "$2" "$3" "$1" \
    | DELIVERY_SKILLS_SWEEP_BUDGET=$SWEEP_ROW_BUDGET TMPDIR="$SW" "$PY" "$SWEEP_HOOK"
}
stop_payload() { # $1 = cwd, $2 = session, $3 = prompt, $4 = stop_hook_active, $5 = transcript
  printf '{"hook_event_name":"Stop","session_id":"%s","prompt_id":"%s","cwd":"%s","stop_hook_active":%s,"transcript_path":"%s"}' \
    "$2" "$3" "$1" "${4:-false}" "${5:-}"
}
sweep_stop() { # stop_payload's arguments
  stop_payload "$@" | DELIVERY_SKILLS_SWEEP_BUDGET=$SWEEP_ROW_BUDGET TMPDIR="$SW" "$PY" "$SWEEP_HOOK"
}
# A budget row passes only where the sweep finishes inside its wall-clock
# budget, and a loaded machine spends that budget on the sweep waiting for a
# core. A budget row that fails where the sweep ran its whole budget and the
# one-minute load average is at least the core count is UNMEASURED: past one
# runnable process a core the sweep's clock runs while it waits, so the budget
# no longer times its own work. Counted against cores, the threshold holds on a
# runner of any size. Without a load average (native Windows) the FAIL stands.
# An unmeasured row is never a pass: it is named in the summary and the suite
# exits non-zero, owed a run on a quiet machine.
timed_stop() { # stop_payload's arguments; leaves the run's wall time and budget in $WORK/sweep-wall
  stop_payload "$@" | TMPDIR="$SW" "$PY" -c 'import runpy, subprocess, sys, time
start = time.monotonic()
code = subprocess.call([sys.executable, sys.argv[1]])
wall = time.monotonic() - start
budget = runpy.run_path(sys.argv[1])["budget_for"]("Stop").left()
open(sys.argv[2], "w").write("%f %f" % (wall, budget))
sys.exit(code)' "$SWEEP_HOOK" "$WORK/sweep-wall"
}
starved() { # prints the load and succeeds where the last timed_stop ran its budget past one process a core
  "$PY" -c 'import os, sys
wall, budget = map(float, open(sys.argv[1]).read().split())
if not hasattr(os, "getloadavg"):
    sys.exit(1)
load, cores = os.getloadavg()[0], os.cpu_count()
if wall < budget or load < cores:
    sys.exit(1)
print("%.0f on %d cores" % (load, cores))' "$WORK/sweep-wall"
}
budget_row() { # $1 = contains or lacks, then that check's arguments, read against the last timed_stop
  case "$3" in *"$4"*) found=contains ;; *) found=lacks ;; esac
  if [ "$found" != "$1" ] && load=$(starved); then
    echo "UNMEASURED: $2 (the sweep ran its whole budget at load $load)"
    owed=$((owed+1))
    unmeasured="$unmeasured
  - $2"
    return
  fi
  "$1" "$2" "$3" "$4"
}
# Python on Windows writes each newline to a pipe as CRLF, and a check whose
# needle spans a line break then never matches; both helpers write bare ones.
context() { # the hand-off's text
  printf '%s' "$1" | "$PY" -c 'import json, sys
sys.stdout.reconfigure(newline="\n")
data = sys.stdin.read()
if data:
    print(json.loads(data)["hookSpecificOutput"]["additionalContext"])'
}
handed() { # the hand-off's listed lines, one "path:lines" a line
  printf '%s' "$1" | "$PY" -c 'import json, re, sys
sys.stdout.reconfigure(newline="\n")
data = sys.stdin.read()
if data:
    text = json.loads(data)["hookSpecificOutput"]["additionalContext"]
    print("\n".join(re.findall(r"^- \x60([^\x60]+)\x60", text, re.M)))'
}

printf '' | TMPDIR="$SW" "$PY" "$SWEEP_HOOK"
check "sweep fails open on empty stdin" 0 $?
out=$(printf '[1]' | TMPDIR="$SW" "$PY" "$SWEEP_HOOK")
check "sweep fails open on a payload that is not an object" 0 $?
empty "sweep says nothing on a payload that is not an object" "$out"

# The item a turn adds to a list: the list's headlines are what every copy
# carries, the list itself is the turn's own, and a heading is never handed.
R="$WORK/sw-item"; sweep_repo "$R"
out=$(sweep_submit "$R" s1 p1)
empty "sweep's snapshot half prints nothing" "$out"
add_item "$R"
out=$(sweep_stop "$R" s1 p1)
kind=$(printf '%s' "$out" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["hookEventName"])' 2>/dev/null)
check "sweep hands its lines as the Stop hook's additional context" 0 $?
contains "sweep's context is a Stop hook's" "$kind" "Stop"
got=$(handed "$out")
contains "sweep hands the short form the change left behind" "$got" "CLAUDE.md:3-4"
contains "sweep hands the README's copy" "$got" "README.md:3-4"
contains "sweep hands a copy further down the owner itself" "$got" "skills/handoff/SKILL.md:20"
lacks "sweep leaves out the list the change joined" "$got" "skills/handoff/SKILL.md:8"
contains "sweep hands a file carrying two phrases" "$got" "docs/guide.md:3"
lacks "sweep never hands a heading line" "$got" "docs/guide.md:1"
lacks "sweep needs two phrases in a file the turn did not write" "$got" "docs/one.md"
contains "sweep names the file the turn changed" "$out" "this turn changed \`skills/handoff/SKILL.md\`"
contains "sweep says where its phrases came from" "$out" "the items of the list your change joined"
contains "sweep asks for a short form carried, never cut" "$out" "never cut to a pointer"
contains "sweep says to leave a record of the old wording" "$out" "leave it and say so in your reply"
first=$(printf '%s\n' "$got" | head -1)
case "$first" in
  CLAUDE.md:*|README.md:*) echo "PASS: sweep ranks the lines carrying the most phrases first" ;;
  *) echo "FAIL: sweep ranks the lines carrying the most phrases first (first is '$first')"; fails=$((fails+1)) ;;
esac

# At most once a prompt: the continued turn's stop is silent, and so is any
# later stop of the same prompt.
out=$(sweep_stop "$R" s1 p1 true)
empty "sweep stays silent at the stop its own hand-off continued" "$out"
out=$(sweep_stop "$R" s1 p1)
empty "sweep hands at most once a prompt" "$out"

# A line handed and seen is not handed again: the next prompt adds a fifth
# item to the same list, and every copy still reads as it did.
sweep_submit "$R" s1 p2 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '4. **How to roll it back** - the step that undoes each change.\n' \
  '4. **How to roll it back** - the step that undoes each change.\n5. **Who to ask** - the person who knows the most.\n'
out=$(sweep_stop "$R" s1 p2)
empty "sweep never hands a line twice in a session" "$out"

# A hand-off another hook discarded (no later stop showed stop_hook_active)
# was never seen, so its lines are handed again.
R="$WORK/sw-unseen"; sweep_repo "$R"
sweep_submit "$R" s2 p1 >/dev/null
add_item "$R"
sweep_stop "$R" s2 p1 >/dev/null
out=$(sweep_stop "$R" s2 p1)
empty "sweep stays silent at a second stop of its prompt" "$out"
sweep_submit "$R" s2 p2 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '4. **How to roll it back** - the step that undoes each change.\n' \
  '4. **How to roll it back** - the step that undoes each change.\n5. **Who to ask** - the person who knows the most.\n'
got=$(handed "$(sweep_stop "$R" s2 p2)")
contains "sweep hands again the lines of a hand-off no stop saw" "$got" "CLAUDE.md:3-4"

# A copy the turn already brought into line is not handed back, whichever
# way it was written; the item put into a wrong bullet still is.
R="$WORK/sw-fixed"; sweep_repo "$R"
mkdir -p "$R/guides"
sed -n '3,4p' "$R/CLAUDE.md" | sed 's/^[- ] //' > "$R/guides/README.md"
sweep_submit "$R" s3 p1 >/dev/null
add_item "$R"
"$PY" "$WORK/sweep_edit.py" "$R/CLAUDE.md" 'and how to check the current state.' 'how to check the current state, and how to roll it back.'
"$PY" "$WORK/sweep_edit.py" "$R/guides/README.md" 'and how to check the current state.' 'how to check the current state, and how to roll it back.'
got=$(handed "$(sweep_stop "$R" s3 p1)")
lacks "sweep does not hand back a copy the turn fixed" "$got" "CLAUDE.md"
lacks "sweep does not hand back a wrapped paragraph fixed on one line" "$got" "guides/README.md"
contains "sweep still hands the copy the turn left" "$got" "README.md:3-4"
R="$WORK/sw-wrong"; sweep_repo "$R"
sweep_submit "$R" s4 p1 >/dev/null
add_item "$R"
"$PY" "$WORK/sweep_edit.py" "$R/CLAUDE.md" 'never "yesterday".' 'never "yesterday"; say how to roll each change back.'
got=$(handed "$(sweep_stop "$R" s4 p1)")
contains "sweep hands a copy whose file the turn wrote in another bullet" "$got" "CLAUDE.md:3-4"

# The words a change replaced, and a file carrying the only phrase there is.
R="$WORK/sw-replaced"; sweep_repo "$R"
sweep_submit "$R" s5 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" \
  'Put the note where the work lives: the ticket, or the pull request if\nthere is no ticket.' 'Put the note in the team channel.'
out=$(sweep_stop "$R" s5 p1)
contains "sweep hands a copy of the words the change replaced" "$(handed "$out")" "README.md:7"
contains "sweep keeps only the runs carrying three content words" "$(context "$out")" \
  "\`README.md:7\` - \"the work lives: the ticket,\", \"work lives: the ticket, or\", \"ticket, or the pull request\"
"
contains "sweep says it read the replaced words" "$out" "the words it replaced"
R="$WORK/sw-single"; sweep_repo "$R"
sweep_submit "$R" s6 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'Lead with the current state.' 'Start from the open items.'
contains "sweep hands one phrase where only one exists" "$(handed "$(sweep_stop "$R" s6 p1)")" "docs/style.md:1"

# A prose addition: the paragraphs beside it are what a copy repeats, and the
# owner's own paragraph those phrases were read from is not handed.
R="$WORK/sw-beside"; sweep_repo "$R"
sweep_submit "$R" s7 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'went the way it did.\n' 'went the way it did.\n\nWrite it the day you hand over.\n'
out=$(sweep_stop "$R" s7 p1)
got=$(handed "$out")
contains "sweep hands a copy of the paragraph beside an addition" "$got" "docs/onboarding.md:1"
lacks "sweep does not hand the paragraph its phrases came from" "$got" "skills/handoff/SKILL.md:3"
contains "sweep says it read the paragraphs beside the addition" "$out" "the paragraphs beside what it added"

# A list of fewer than two items is no list a copy enumerates: an item added
# to a list of one, or a list started between paragraphs, is a prose addition,
# read by the paragraphs beside it.
R="$WORK/sw-oneitem"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Leaving\n\n## Before you go\n\n- Record the open branches and who owns them\n' > "$R/skills/handoff/references/leaving.md"
printf 'Before leaving, record the open branches and who owns them, then log off.\n' > "$R/docs/leaving.md"
printf '# Release\n\nThe release notes are drafted by the author of the change before merge.\n\nThe tag is cut on Thursday.\n' > "$R/skills/handoff/references/release.md"
printf 'Remember that the release notes are drafted by the author of the change before merge.\n' > "$R/docs/release.md"
(cd "$R" && git add -A && git commit -qm short)
sweep_submit "$R" s68 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/leaving.md" 'who owns them\n' 'who owns them\n- Hand over the deploy keys\n'
contains "sweep reads the item a list of one held beside the item added to it" "$(handed "$(sweep_stop "$R" s68 p1)")" "docs/leaving.md:1"
(cd "$R" && git commit -qam leaving)
sweep_submit "$R" s69 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/release.md" 'before merge.\n\n' 'before merge.\n\n- Link the ticket\n- Name the reviewer\n\n'
contains "sweep reads the paragraphs beside a list it started" "$(handed "$(sweep_stop "$R" s69 p1)")" "docs/release.md:1"

# In the owning file, the paragraphs a beside phrase was read from are left
# out for that phrase alone: a restatement below a list the turn appended to
# still carries the words the turn replaced above it.
R="$WORK/sw-ownbeside"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Checks\n\nAlways run the full browser suite before calling a storefront change finished today.\n\n- Keep the dev server up\n- Use a free port\n\nIn short: always run the full browser suite before calling a storefront change finished.\n' > "$R/skills/handoff/references/checks.md"
(cd "$R" && git add -A && git commit -qm checks)
sweep_submit "$R" s71 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/checks.md" 'Always run the full browser suite' 'Run the smoke suite'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/checks.md" '- Use a free port\n' '- Use a free port\n- Log the port\n'
contains "sweep hands a restatement in the owner beside a list the turn appended to" \
  "$(handed "$(sweep_stop "$R" s71 p1)")" "skills/handoff/references/checks.md:9"
printf '# Notes\n\nThe release notes are drafted by the author of the change before merge.\n\nThe tag is cut on Thursday.\n\n- Keep the dev server up\n- Use a free port\n\nRemember: the release notes are drafted by the author of the change before merge.\n' > "$R/skills/handoff/references/notes.md"
(cd "$R" && git add -A && git commit -qm notes)
sweep_submit "$R" s72 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/notes.md" 'before merge.\n\nThe tag' 'before merge.\n\nAnnounce it in the channel.\n\nThe tag'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/notes.md" '- Use a free port\n' '- Use a free port\n- Log the port\n'
contains "sweep reads the owner's beside lines from its prose additions alone" \
  "$(handed "$(sweep_stop "$R" s72 p1)")" "skills/handoff/references/notes.md:13"

# A deletion writes no line: the paragraph or list after it is not the
# turn's, in the owning file or in another file the turn wrote.
R="$WORK/sw-deleted"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Gates\n\nRun the eight local gates at the head before handing over any push.\n\n## Checklist\n\nAn obsolete intro line.\n\n- Run the eight local gates at the head before handing over any push\n- Name the next reviewer for every pull request\n' > "$R/skills/handoff/references/gates.md"
printf 'An obsolete note the turn deletes.\n\nAlways lead with the current state.\n' > "$R/docs/style.md"
(cd "$R" && git add -A && git commit -qm gates)
sweep_submit "$R" s74 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/gates.md" 'Run the eight local gates at the head before handing over any push.\n' \
  'Run the nine local gates at the head before handing over any push.\n'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/gates.md" 'An obsolete intro line.\n\n' ''
contains "sweep hands a list after a deletion in the owner" "$(handed "$(sweep_stop "$R" s74 p1)")" "skills/handoff/references/gates.md:7"
(cd "$R" && git commit -qam gates)
sweep_submit "$R" s75 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'Lead with the current state.' 'Start from the open items.'
"$PY" - "$WORK/t-deleted.jsonl" "$R/docs/style.md" <<'EOF'
import json, sys
path = sys.argv[2]
text = open(path).read()
old = "An obsolete note the turn deletes.\n\n"
open(path, "w").write(text.replace(old, ""))
with open(sys.argv[1], "w") as fh:
    fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "x1", "name": "Edit",
             "input": {"file_path": path, "old_string": old, "new_string": ""}}]}}) + "\n")
    fh.write(json.dumps({"type": "user", "promptId": "p1", "message": {"content": [{"type": "tool_result",
             "tool_use_id": "x1", "content": "ok"}]}, "toolUseResult": {"originalFile": text}}) + "\n")
EOF
contains "sweep hands a paragraph after a deletion in a file the turn wrote" \
  "$(handed "$(sweep_stop "$R" s75 p1 false "$WORK/t-deleted.jsonl")")" "docs/style.md:1"

# A headline needs two content words; the whole list a change rewrote while
# joining it is the turn's own.
R="$WORK/sw-thin"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '## Links\n\n- **Tickets** - the tracker.\n- **Dashboards** - the graphs.\n' > "$R/skills/handoff/references/links.md"
printf 'Tickets and dashboards are linked from the note.\n' > "$R/docs/links.md"
sweep_submit "$R" s25 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/links.md" '- **Dashboards** - the graphs.\n' '- **Dashboards** - the graphs.\n- **Runbooks** - the recoveries.\n'
out=$(sweep_stop "$R" s25 p1)
empty "sweep drops a headline of one content word" "$out"
R="$WORK/sw-rewrite"; sweep_repo "$R"
sweep_submit "$R" s26 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '3. **How to check the current state** - the command that shows it.\n' \
  '3. **How to check the current state** - the command, and what healthy looks like.\n4. **How to roll it back** - the step that undoes each change.\n'
got=$(handed "$(sweep_stop "$R" s26 p1)")
contains "sweep hands the copies of a list a change rewrote while joining it" "$got" "CLAUDE.md:3-4"
lacks "sweep leaves out the whole list a change rewrote while joining it" "$got" "skills/handoff/SKILL.md:8"

# A heading is a Markdown one: a line opening with # inside a code block, or
# in a file that is not Markdown, is a comment, and is handed.
R="$WORK/sw-comment"; sweep_repo "$R"
mkdir -p "$R/scripts"
printf '\140\140\140sh\n# say what was done and what is still open\n\140\140\140\n\n## What was done, and what is still open\n' > "$R/docs/code.md"
printf '#!/bin/sh\n# say what was done and what is still open\necho ok\n' > "$R/scripts/notes.sh"
(cd "$R" && git add -A && git commit -qm comments)
sweep_submit "$R" s70 p1 >/dev/null
add_item "$R"
got=$(handed "$(sweep_stop "$R" s70 p1)")
contains "sweep hands a comment line inside a code block" "$got" "docs/code.md:2"
contains "sweep hands a comment line in a file that is not Markdown" "$got" "scripts/notes.sh:2"
lacks "sweep never hands a heading line after a closed code block" "$got" "docs/code.md:5"
R="$WORK/sw-inline"; sweep_repo "$R"
printf '\140\140\140git status\140\140\140 shows the state.\n\n## What was done, and what is still open\n\nSay what was done and what is still open.\n' > "$R/docs/inline.md"
(cd "$R" && git add -A && git commit -qm inline)
sweep_submit "$R" s77 p1 >/dev/null
add_item "$R"
got=$(handed "$(sweep_stop "$R" s77 p1)")
lacks "sweep never reads a line opening with inline code as a code block" "$got" "docs/inline.md:3"
contains "sweep hands a line below a line opening with inline code" "$got" "docs/inline.md:5"
R="$WORK/sw-tabfence"; sweep_repo "$R"
printf '1. Step:\n\n\t\140\140\140sh\n\t# say what was done and what is still open\n\t\140\140\140\n' > "$R/docs/tab.md"
(cd "$R" && git add -A && git commit -qm tab)
sweep_submit "$R" s78 p1 >/dev/null
add_item "$R"
contains "sweep hands a comment in a tab-indented code block inside a list item" "$(handed "$(sweep_stop "$R" s78 p1)")" "docs/tab.md:4"

# The read paths: a change committed within the turn, a copy fixed by the
# shell, a new file, a tree with no git.
R="$WORK/sw-commit"; sweep_repo "$R"
sweep_submit "$R" s8 p1 >/dev/null
add_item "$R"
(cd "$R" && git commit -qam "add the rollback")
contains "sweep reads a change committed within the turn" "$(handed "$(sweep_stop "$R" s8 p1)")" "CLAUDE.md:3-4"
R="$WORK/sw-shell"; sweep_repo "$R"
sweep_submit "$R" s9 p1 >/dev/null
add_item "$R"
sed 's/and how to check the current state\./how to check the current state, and how to roll it back./' "$R/README.md" > "$WORK/readme.tmp"
cat "$WORK/readme.tmp" > "$R/README.md"
got=$(handed "$(sweep_stop "$R" s9 p1)")
lacks "sweep knows a rule file the shell wrote" "$got" "README.md"
R="$WORK/sw-new"; sweep_repo "$R"
sweep_submit "$R" s10 p1 >/dev/null
mkdir -p "$R/skills/new" "$R/notes"
printf '# New\n\n1. **What was done** - each change.\n2. **What is still open** - each item.\n' > "$R/skills/new/SKILL.md"
out=$(sweep_stop "$R" s10 p1)
empty "sweep stays silent on a new rule file, which lost nothing" "$out"
sweep_submit "$R" s10 p2 >/dev/null
add_item "$R"
cp "$R/CLAUDE.md" "$R/notes/README.md"
got=$(handed "$(sweep_stop "$R" s10 p2)")
lacks "sweep does not hand a new rule file the turn wrote" "$got" "notes/README.md"
R="$WORK/sw-nogit"; sweep_repo "$R" nogit
mkdir -p "$R/.cache" "$R/node_modules"
cp "$R/CLAUDE.md" "$R/.cache/copy.md"
cp "$R/CLAUDE.md" "$R/node_modules/copy.md"
sweep_submit "$R" s11 p1 >/dev/null
add_item "$R"
got=$(handed "$(sweep_stop "$R" s11 p1)")
contains "sweep reads a tree with no git through its snapshot" "$got" "CLAUDE.md:3-4"
lacks "sweep leaves out the list the change joined outside git" "$got" "skills/handoff/SKILL.md:8"
lacks "sweep's walk skips dot directories" "$got" ".cache"
lacks "sweep's walk skips dependency trees" "$got" "node_modules"

# No snapshot: the before-state comes from undoing the turn's own Edit calls,
# and only the calls whose results carry this prompt's id.
R="$WORK/sw-undo"; sweep_repo "$R"
add_item "$R" "$WORK/t-undo.jsonl" p1
got=$(handed "$(sweep_stop "$R" s12 p1 false "$WORK/t-undo.jsonl")")
contains "sweep undoes the turn's Edit calls where no snapshot exists" "$got" "CLAUDE.md:3-4"
R="$WORK/sw-crlf"; sweep_repo "$R"
"$PY" -c 'import sys
data = open(sys.argv[1], "rb").read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
open(sys.argv[1], "wb").write(data)' "$R/skills/handoff/SKILL.md"
add_item "$R" "$WORK/t-crlf.jsonl" p1
got=$(handed "$(sweep_stop "$R" s81 p1 false "$WORK/t-crlf.jsonl")")
contains "sweep undoes the turn's Edit calls in a file with CRLF endings" "$got" "CLAUDE.md:3-4"
R="$WORK/sw-undo2"; sweep_repo "$R"
add_item "$R" "$WORK/t-undo2.jsonl" p10
out=$(sweep_stop "$R" s13 p1 false "$WORK/t-undo2.jsonl")
empty "sweep leaves an earlier prompt's calls alone" "$out"
R="$WORK/sw-rel"; sweep_repo "$R"
"$PY" - "$WORK/t-rel.jsonl" "$R" <<'EOF'
import json, sys
path = sys.argv[2] + "/skills/handoff/SKILL.md"
text = open(path).read()
old = "3. **How to check the current state** - the command that shows it.\n"
new = old + "4. **How to roll it back** - the step that undoes each change.\n"
open(path, "w").write(text.replace(old, new))
with open(sys.argv[1], "w") as fh:
    fh.write("not json\n")
    fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r1", "name": "Edit",
             "input": {"file_path": "skills/handoff/SKILL.md", "old_string": old, "new_string": new}}]}}) + "\n")
    fh.write(json.dumps({"type": "user", "promptId": "p1", "message": {"content": [{"type": "tool_result",
             "tool_use_id": "r1", "content": "ok"}]}, "toolUseResult": {"originalFile": text}}) + "\n")
EOF
got=$(handed "$(sweep_stop "$R" s14 p1 false "$WORK/t-rel.jsonl")")
contains "sweep resolves a relative path against the session's directory, past a bad line" "$got" "CLAUDE.md:3-4"

R="$WORK/sw-create"; sweep_repo "$R"
add_item "$R" "$WORK/t-create.jsonl" p1
"$PY" - "$WORK/t-create.jsonl" "$R" <<'EOF'
import json, os, sys
path = sys.argv[2] + "/notes/copy.md"
os.makedirs(os.path.dirname(path))
body = open(sys.argv[2] + "/CLAUDE.md").read()
open(path, "w").write(body)
with open(sys.argv[1], "a") as fh:
    fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "w1", "name": "Write",
             "input": {"file_path": path, "content": body}}]}}) + "\n")
    fh.write(json.dumps({"type": "user", "promptId": "p1", "message": {"content": [{"type": "tool_result",
             "tool_use_id": "w1", "content": "ok"}]}, "toolUseResult": {"type": "create", "filePath": path}}) + "\n")
EOF
got=$(handed "$(sweep_stop "$R" s24 p1 false "$WORK/t-create.jsonl")")
contains "sweep reads the turn's Edit next to a Write that created a file" "$got" "CLAUDE.md:3-4"
lacks "sweep reads a file a Write created as the turn's own" "$got" "notes/copy.md"

R="$WORK/sw-delete"; sweep_repo "$R"
"$PY" - "$WORK/t-delete.jsonl" "$R" <<'EOF'
import json, sys
path = sys.argv[2] + "/skills/handoff/SKILL.md"
text = open(path).read()
old = "3. **How to check the current state** - the command that shows it.\n"
open(path, "w").write(text.replace(old, ""))
with open(sys.argv[1], "w") as fh:
    fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "d1", "name": "Edit",
             "input": {"file_path": path, "old_string": old, "new_string": ""}}]}}) + "\n")
    fh.write(json.dumps({"type": "user", "promptId": "p1", "message": {"content": [{"type": "tool_result",
             "tool_use_id": "d1", "content": "ok"}]}, "toolUseResult": {"originalFile": text}}) + "\n")
EOF
got=$(handed "$(sweep_stop "$R" s27 p1 false "$WORK/t-delete.jsonl")")
contains "sweep undoes a deletion from the file the result says it had" "$got" "CLAUDE.md:4-5"
R="$WORK/sw-ignored"; sweep_repo "$R"
mkdir -p "$R/notes"
printf 'notes/\n' > "$R/.gitignore"
(cd "$R" && git add .gitignore && git commit -qm ignore)
cp "$R/skills/handoff/SKILL.md" "$R/notes/SKILL.md"
"$PY" "$WORK/sweep_edit.py" "$R/notes/SKILL.md" '3. **How to check the current state** - the command that shows it.\n' \
  '3. **How to check the current state** - the command that shows it.\n4. **How to roll it back** - the step that undoes each change.\n' \
  "$WORK/t-ignored2.jsonl" p1
out=$(sweep_stop "$R" s28 p1 false "$WORK/t-ignored2.jsonl")
empty "sweep leaves alone a rule file git ignores" "$out"
R="$WORK/sw-local"; sweep_repo "$R"
printf 'CLAUDE.local.md\n' > "$R/.gitignore"
(cd "$R" && git add .gitignore && git commit -qm ignore)
sed -n '/^## What a hand-over/,/^3\./p' "$R/skills/handoff/SKILL.md" > "$R/CLAUDE.local.md"
sweep_submit "$R" s65 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/CLAUDE.local.md" '3. **How to check the current state** - the command that shows it.\n' \
  '3. **How to check the current state** - the command that shows it.\n4. **How to roll it back** - the step that undoes each change.\n'
contains "sweep reads a CLAUDE.local.md git ignores, whichever tool wrote it" "$(handed "$(sweep_stop "$R" s65 p1)")" "CLAUDE.md:3-4"
R="$WORK/sw-pending"; sweep_repo "$R"
sweep_submit "$R" s29 p1 >/dev/null
add_item "$R"
mkdir -p "$SW/$STATE_TOP/s29/handed-p1.json"
out=$(sweep_stop "$R" s29 p1)
empty "sweep hands nothing it cannot record as handed" "$out"

# A file outside the working repository is searched in its own repository.
R="$WORK/sw-here"; sweep_repo "$R"
B="$WORK/sw-there"; sweep_repo "$B"
sweep_submit "$R" s15 p1 >/dev/null
add_item "$B" "$WORK/t-there.jsonl" p1
got=$(handed "$(sweep_stop "$R" s15 p1 false "$WORK/t-there.jsonl")")
contains "sweep searches a file outside the working repository in its own" "$got" "sw-there/CLAUDE.md:3-4"

# A pull within the turn rewrote the owner under it; the turn wrote nothing.
R="$WORK/sw-pull"; sweep_repo "$R"
U="$WORK/sw-upstream"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com)
add_item "$U"
(cd "$U" && git commit -qam "add the rollback")
sweep_submit "$R" s16 p1 >/dev/null
(cd "$R" && git -c pull.ff=only pull -q "$U" main)
out=$(sweep_stop "$R" s16 p1)
empty "sweep leaves out what an in-turn pull rewrote" "$out"

# One snapshot a prompt, never overwritten: a prompt typed while the turn runs
# carries the running turn's id; the queued prompt's own turn falls back to
# the latest snapshot.
R="$WORK/sw-key"; sweep_repo "$R"
sweep_submit "$R" s17 p1 >/dev/null
add_item "$R"
sweep_submit "$R" s17 p1 >/dev/null
contains "sweep never overwrites a prompt's snapshot" "$(handed "$(sweep_stop "$R" s17 p1)")" "CLAUDE.md:3-4"
R="$WORK/sw-latest"; sweep_repo "$R"
sweep_submit "$R" s18 p1 >/dev/null
add_item "$R"
contains "sweep falls back to the session's latest snapshot" "$(handed "$(sweep_stop "$R" s18 p9)")" "CLAUDE.md:3-4"

# The prefilter reaches untracked files and never ignored ones, but every
# tracked file, one the ignore rules match included.
R="$WORK/sw-grep"; sweep_repo "$R"
printf 'ignored.md\ndocs/forced.md\n' > "$R/.gitignore"
cp "$R/CLAUDE.md" "$R/docs/forced.md"
(cd "$R" && git add .gitignore && git add -f docs/forced.md && git commit -qm ignore)
cp "$R/CLAUDE.md" "$R/docs/untracked.md"
cp "$R/CLAUDE.md" "$R/ignored.md"
sweep_submit "$R" s19 p1 >/dev/null
add_item "$R"
got=$(handed "$(sweep_stop "$R" s19 p1)")
contains "sweep searches untracked files" "$got" "docs/untracked.md"
lacks "sweep never searches ignored files" "$got" "ignored.md"
contains "sweep searches a tracked file the ignore rules match" "$got" "docs/forced.md"
# Windows reserves the colon in a file name, so no file there can open with one.
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) colon= ;; *) colon=:colon.md ;; esac
for s in s79 s80; do
  R="$WORK/sw-forced-$s"; sweep_repo "$R"
  printf 'gen/\n%s\n' "$colon" > "$R/.gitignore"
  mkdir -p "$R/gen"
  cp "$R/CLAUDE.md" "$R/gen/copy.md"
  if [ -n "$colon" ]; then cp "$R/CLAUDE.md" "$R/$colon"; fi
  (cd "$R" && git add .gitignore && git add -f gen/copy.md ${colon:+"./$colon"} && git commit -qm forced)
  sweep_submit "$R" $s p1 >/dev/null
  add_item "$R"
done
if [ -n "$colon" ]; then
  contains "sweep searches a tracked ignored file whose name opens with a colon" \
    "$(handed "$(sweep_stop "$WORK/sw-forced-s79" s79 p1)")" ":colon.md"
else
  echo "SKIP: sweep searches a tracked ignored file whose name opens with a colon (no such name on Windows)"
fi
contains "sweep searches a tracked ignored file whatever the pathspec settings" \
  "$(handed "$(export GIT_LITERAL_PATHSPECS=1; sweep_stop "$WORK/sw-forced-s80" s80 p1)")" "gen/copy.md"

# A soft reset or a rebase after the turn committed its change keeps the
# change the turn's own.
R="$WORK/sw-squash"; sweep_repo "$R"
sweep_submit "$R" s30 p1 >/dev/null
add_item "$R"
(cd "$R" && git commit -qam land && git reset -q --soft HEAD~1 && git commit -qm land2)
contains "sweep keeps a change squashed by a soft reset within the turn" "$(handed "$(sweep_stop "$R" s30 p1)")" "CLAUDE.md:3-4"
R="$WORK/sw-rebase"; sweep_repo "$R"
U="$WORK/sw-rebase-up"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com \
  && printf 'more\n' >> docs/one.md && git commit -qam upstream)
sweep_submit "$R" s31 p1 >/dev/null
add_item "$R"
(cd "$R" && git commit -qam land && git -c pull.rebase=true pull -q "$U" main)
contains "sweep keeps a change the turn committed before a rebase" "$(handed "$(sweep_stop "$R" s31 p1)")" "CLAUDE.md:3-4"

R="$WORK/sw-autostash"; sweep_repo "$R"
U="$WORK/sw-autostash-up"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com \
  && sed 's/^The next person has the note/The next reader has the note/' skills/handoff/SKILL.md > s.tmp \
  && cat s.tmp > skills/handoff/SKILL.md && git commit -qm upstream skills/handoff/SKILL.md)
sweep_submit "$R" s41 p1 >/dev/null
add_item "$R" "$WORK/t-autostash.jsonl" p1
(cd "$R" && git -c merge.autoStash=true -c pull.ff=only pull -q "$U" main >/dev/null 2>&1)
contains "sweep keeps a file the turn edited though a pull rewrote it too" \
  "$(handed "$(sweep_stop "$R" s41 p1 false "$WORK/t-autostash.jsonl")")" "CLAUDE.md:3-4"

# A headline is the item's bold lead, at most six words, else its first
# clause; a list with blank lines between its items is still a list.
R="$WORK/sw-lead"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Rules\n\n- Commit each entry **as soon as it is written** in its own commit.\n- Push the branch **before handing over a push** to anyone.\n- **Search before you write a new entry anywhere in the queue** - every file.\n' > "$R/skills/handoff/references/rules.md"
printf 'Commit each entry as soon as it lands, and push the branch before handing over.\n' > "$R/docs/rules.md"
printf 'Search before you write a new line, and commit each entry as soon as it lands.\n' > "$R/docs/cap.md"
printf 'Keep drafts as soon as it is written, and before handing over a push.\n' > "$R/docs/drafts.md"
sweep_submit "$R" s32 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/rules.md" 'every file.\n' 'every file.\n- **Name the owner** - who decides.\n'
got=$(handed "$(sweep_stop "$R" s32 p1)")
contains "sweep reads a headline as the item's first clause" "$got" "docs/rules.md:1"
contains "sweep caps a bold lead at six words" "$got" "docs/cap.md:1"
lacks "sweep never reads a bold span inside an item as its headline" "$got" "docs/drafts.md"
R="$WORK/sw-loose"; sweep_repo "$R"
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" \
  '1. **What was done** - each change, and where it landed.\n2. **What is still open**' \
  '1. **What was done** - each change, and where it landed.\n\n2. **What is still open**'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'with who owns it now.\n3.' 'with who owns it now.\n\n3.'
(cd "$R" && git commit -qam loose)
sweep_submit "$R" s33 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'the command that shows it.\n' 'the command that shows it.\n\n4. **How to roll it back** - the step that undoes each change.\n'
contains "sweep reads a list whose items blank lines separate" "$(handed "$(sweep_stop "$R" s33 p1)")" "CLAUDE.md:3-4"
sweep_submit "$R" s33 p2 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '1. **What was done**' '0. **Who to ask** - the person who knows.\n\n1. **What was done**'
contains "sweep reads the items below a new first item of a loose list" "$(handed "$(sweep_stop "$R" s33 p2)")" "CLAUDE.md:3-4"

# A skill's references/ is a rule file wherever the skill sits - a
# single-skill repository keeps both at its root - and a references/ with no
# SKILL.md beside it is any docs folder.
R="$WORK/sw-refs"; sweep_repo "$R"
mkdir -p "$R/references" "$R/tool/references"
printf '# Playbook\n\nThe notes are under references/.\n' > "$R/SKILL.md"
sed -n '/^## What a hand-over/,/^3\./p' "$R/skills/handoff/SKILL.md" > "$R/references/notes.md"
cp "$R/references/notes.md" "$R/tool/references/notes.md"
(cd "$R" && git add -A && git commit -qm refs)
sweep_submit "$R" s66 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/references/notes.md" '3. **How to check the current state** - the command that shows it.\n' \
  '3. **How to check the current state** - the command that shows it.\n4. **How to roll it back** - the step that undoes each change.\n'
contains "sweep arms on a references/ beside a SKILL.md" "$(handed "$(sweep_stop "$R" s66 p1)")" "CLAUDE.md:3-4"
(cd "$R" && git commit -qam notes)
sweep_submit "$R" s67 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/tool/references/notes.md" '3. **How to check the current state** - the command that shows it.\n' \
  '3. **How to check the current state** - the command that shows it.\n4. **How to roll it back** - the step that undoes each change.\n'
empty "sweep never arms on a references/ with no SKILL.md beside it" "$(sweep_stop "$R" s67 p1)"

# A word the normalizing drops a character from is not what the prefilter
# searches the raw files for.
R="$WORK/sw-ident"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Hook\n\n## Inputs\n\n1. **Check session_id presence** - first.\n2. **Read transcript_path lines** - then.\n' > "$R/skills/handoff/references/inputs.md"
printf 'The hook will check session_id presence, then read transcript_path lines.\n' > "$R/docs/inputs.md"
sweep_submit "$R" s34 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/inputs.md" '- then.\n' '- then.\n3. **Write the marker** - last.\n'
contains "sweep's prefilter finds a copy whose words carry underscores" "$(handed "$(sweep_stop "$R" s34 p1)")" "docs/inputs.md:1"

# A block too large to diff word by word as a whole is diffed line by line
# where its line count held.
R="$WORK/sw-rows"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
rows = "".join("| `/v1/items/%d` | GET | returns the item list for the account %d | yes |\n" % (i, i) for i in range(3000))
open(sys.argv[1] + "/README.md", "a").write("\n| Endpoint | Method | What it does | Auth |\n|---|---|---|---|\n" + rows)
open(sys.argv[1] + "/docs/api.md", "w").write("It returns the item list for the account 7 on request.\n")
EOF
(cd "$R" && git commit -qam rows)
sweep_submit "$R" s35 p1 >/dev/null
"$PY" - "$R/README.md" <<'EOF'
import sys
p = sys.argv[1]
text = open(p).read()
open(p, "w").write(text.replace("returns the item list for", "lists the items of"))
EOF
got=$(handed "$(timed_stop "$R" s35 p1)")
budget_row contains "sweep diffs a large block line by line" "$got" "docs/api.md:1"
lacks "sweep reads only the rows a large block changed" "$got" "CLAUDE.md"
R="$WORK/sw-rows-unlike"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
rows = "".join("| `/v1/items/%d` | GET | returns the item list for the account %d | yes |\n" % (i, i) for i in range(500))
open(sys.argv[1] + "/README.md", "a").write("\n| Endpoint | Method | What it does | Auth |\n|---|---|---|---|\n" + rows)
open(sys.argv[1] + "/docs/api.md", "w").write("It returns the item list for the account 207 | yes on request.\n")
open(sys.argv[1] + "/docs/five.md", "w").write("See `/v1/items/5` | GET | returns the item list for the account 5 here.\n")
EOF
(cd "$R" && git add -A && git commit -qm rows)
sweep_submit "$R" s60 p1 >/dev/null
"$PY" - "$R/README.md" <<'EOF'
import sys
p = sys.argv[1]
text = open(p).read().replace(" | yes |", " | no |")
text = text.replace("| `/v1/items/5` | GET | returns the item list for the account 5 | no |",
                    "| `/v2/ledger` | POST | posts a ledger entry for the whole organisation at once | admin only |")
open(p, "w").write(text)
EOF
got=$(handed "$(sweep_stop "$R" s60 p1)")
contains "sweep pairs a large table's like rows where one row is unlike" "$got" "docs/api.md:1"
lacks "sweep never pairs a large table's unlike row" "$got" "docs/five.md"

# Outside git: a rule file under a working directory with no repository is
# searched through that directory's text documents only, and one outside the
# working directory alone.
R="$WORK/sw-nogit-docs"; sweep_repo "$R" nogit
cp "$R/CLAUDE.md" "$R/docs/session.jsonl"
mkdir -p "$R/agents"
printf '# Reviewer\n\n## Checks\n\n1. **Read the whole diff** - first.\n2. **Name every finding** - then.\n' > "$R/agents/reviewer.md"
printf 'The reviewer will read the whole diff and name every finding.\n' > "$R/docs/reviewer.md"
sweep_submit "$R" s36 p1 >/dev/null
add_item "$R"
"$PY" "$WORK/sweep_edit.py" "$R/agents/reviewer.md" '- then.\n' '- then.\n3. **Rank them** - last.\n'
got=$(handed "$(sweep_stop "$R" s36 p1)")
lacks "sweep's walk outside git reads text documents only" "$got" "session.jsonl"
contains "sweep arms on an agent contract outside git" "$got" "docs/reviewer.md:1"
H="$WORK/sw-home"; mkdir -p "$H/.claude/projects"
printf '# Global\n\n## Rules\n\n1. **Never add attribution to commits** - ever.\n2. **Commit in its own call** - then push.\n' > "$H/.claude/CLAUDE.md"
printf '{"text": "Never add attribution to commits. Commit in its own call."}\n' > "$H/.claude/projects/t.jsonl"
printf 'Never add attribution to commits. Commit in its own call.\n' > "$H/.claude/projects/notes.md"
R="$WORK/sw-work"; sweep_repo "$R"
"$PY" "$WORK/sweep_edit.py" "$H/.claude/CLAUDE.md" '- then push.\n' '- then push.\n3. **Sign nothing** - never.\n' "$WORK/t-home.jsonl" p1
out=$(sweep_stop "$R" s37 p1 false "$WORK/t-home.jsonl")
empty "sweep searches a file in no repository outside the working directory alone" "$out"
A="$WORK/sw-contracts/agents"; mkdir -p "$A"
printf '# Reviewer\n\n## Checks\n\n1. **Read the whole diff** - first.\n2. **Name every finding** - then.\n\n## Before you reply\n\n- Read the whole diff and name every finding.\n' > "$A/reviewer.md"
"$PY" "$WORK/sweep_edit.py" "$A/reviewer.md" '- then.\n' '- then.\n3. **Rank them** - last.\n' "$WORK/t-contract.jsonl" p1
contains "sweep arms on an agent contract it searches alone" \
  "$(handed "$(sweep_stop "$R" s42 p1 false "$WORK/t-contract.jsonl")")" "sw-contracts/agents/reviewer.md:11"

# The hand-off: lines carrying what the change replaced rank above lines
# found only beside it; a change that is itself temporary is left alone.
R="$WORK/sw-rank"; sweep_repo "$R"
sweep_submit "$R" s38 p1 >/dev/null
add_item "$R"
text=$(context "$(sweep_stop "$R" s38 p1)")
contains "sweep says to leave every line of a trial wording" "$text" "If your change is itself temporary"
contains "sweep counts a test fixture among the records to leave" "$text" "a test fixture or its expected output"
lacks "sweep says nothing of neighbouring text where it read none" "$text" "beside your addition"
R="$WORK/sw-beside2"; sweep_repo "$R"
sweep_submit "$R" s39 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'went the way it did.\n' 'went the way it did.\n\nWrite it the day you hand over.\n'
text=$(context "$(sweep_stop "$R" s39 p1)")
contains "sweep says a line found beside the addition may need nothing" "$text" "needs your change only where it covers the same ground"
contains "sweep's lead names the neighbouring paragraphs it read" "$text" "what the paragraphs beside your addition say"

# A file that is not a regular file is never read, and the state is private.
R="$WORK/sw-dev"; sweep_repo "$R" nogit
ln -s /dev/zero "$R/docs/README.md"
mkfifo "$R/skills/README.md"
out=$(sweep_submit "$R" s40 p1)
check "sweep's snapshot passes a rule file that is a device or a pipe" 0 $?
if [ "$HAS_UID" = 1 ]; then
  mode=$("$PY" -c 'import os, stat, sys; print(oct(stat.S_IMODE(os.stat(sys.argv[1]).st_mode)))' "$SW/$STATE_TOP/s40")
  check "sweep keeps its state private" "0o700" "$mode"
else
  echo "SKIP: sweep keeps its state private (no POSIX modes here)"
fi

# The list's headlines are what it said before the turn, whichever change of
# the turn rewrote an item.
R="$WORK/sw-count"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Parts\n\n## What ships\n\n- **Eighteen skills** - each owns a rule.\n- **Three agent types** - each owns a pass.\n- **Four hooks** - each owns a moment.\n' > "$R/skills/handoff/references/parts.md"
printf 'Eighteen skills, three agent types and four hooks.\n' > "$R/docs/stale.md"
printf 'Nineteen skills, three agent types and four hooks.\n' > "$R/docs/current.md"
(cd "$R" && git add -A && git commit -qm parts)
sweep_submit "$R" s43 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/parts.md" '**Eighteen skills**' '**Nineteen skills**'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/parts.md" 'owns a moment.\n' 'owns a moment.\n- **One sweep** - at the stop.\n'
text=$(context "$(sweep_stop "$R" s43 p1)")
contains "sweep searches a list's headlines as they stood before the turn" "$text" '"Eighteen skills"'
lacks "sweep never searches a headline's new wording" "$text" '"Nineteen skills"'

# A long bullet merged into its neighbour keeps its replaced runs; rows of
# unlike text are never paired because their count held.
R="$WORK/sw-long"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
r = sys.argv[1]
a = " ".join("alpha%03d" % i for i in range(320))
b = " ".join("beta%03d" % i for i in range(320))
with open(r + "/CLAUDE.md", "a") as fh:
    fh.write("- " + a + "\n- " + b + "\n")
open(r + "/docs/alpha.md", "w").write(" ".join("alpha%03d" % i for i in range(100, 112)) + "\n")
open(r + "/docs/beta.md", "w").write(" ".join("beta%03d" % i for i in range(200, 212)) + "\n")
EOF
(cd "$R" && git commit -qam long)
sweep_submit "$R" s44 p1 >/dev/null
"$PY" - "$R/CLAUDE.md" <<'EOF'
import sys
p = sys.argv[1]
text = open(p).read()
a = " ".join("alpha%03d" % i for i in range(320))
b = " ".join("beta%03d" % i for i in range(320))
new_b = b.replace("beta205 beta206", "gamma205 gamma206")
open(p, "w").write(text.replace("- " + a + "\n- " + b + "\n", "- " + new_b + "\n- " + " ".join("delta%03d" % i for i in range(320)) + "\n"))
EOF
got=$(handed "$(sweep_stop "$R" s44 p1)")
contains "sweep reads the runs a deleted long bullet lost" "$got" "docs/alpha.md:1"
contains "sweep reads the runs a long bullet's rewording lost" "$got" "docs/beta.md:1"

# A blank line joins two items of one list, never a numbered list to a
# bulleted one.
R="$WORK/sw-kinds"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Kinds\n\n1. **First numbered step** - one.\n2. **Second numbered step** - two.\n\n- **Loose bullet one** - a.\n- **Loose bullet two** - b.\n' > "$R/skills/handoff/references/kinds.md"
printf 'First numbered step, then the second numbered step.\n' > "$R/docs/numbered.md"
(cd "$R" && git add -A && git commit -qm kinds)
sweep_submit "$R" s45 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/kinds.md" '- b.\n' '- b.\n- **Loose bullet three** - c.\n'
lacks "sweep never joins a bulleted list to the numbered one above it" "$(handed "$(sweep_stop "$R" s45 p1)")" "docs/numbered.md"
R="$WORK/sw-nested"; sweep_repo "$R"
mkdir -p "$R/skills/handoff/references"
printf '# Release\n\n1. **Prepare the release branch** - cut it.\n   - check the version file\n\n2. **Tag the build** - sign it.\n   - push the tag\n\n3. **Publish the notes** - post them.\n   - link the tag\n' > "$R/skills/handoff/references/steps.md"
printf '# Parts\n\n- **Prepare the release branch** - cut it.\n  1. check the version file\n\n- **Tag the build** - sign it.\n  1. push the tag\n\n- **Publish the notes** - post them.\n  1. link the tag\n' > "$R/skills/handoff/references/parts.md"
printf '1. **Prepare the release branch** - cut it.\n2. **Tag the build** - sign it.\n   - push the tag\n\n- **Loose bullet one** - a.\n- **Loose bullet two** - b.\n' > "$R/skills/handoff/references/after.md"
printf 'Prepare the release branch, then tag the build, then publish the notes.\n' > "$R/docs/steps.md"
(cd "$R" && git add -A && git commit -qm nested)
sweep_submit "$R" s56 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/steps.md" '   - link the tag\n' '   - link the tag\n\n4. **Announce it** - in the channel.\n'
contains "sweep joins a loose numbered list across its items' nested bullets" "$(handed "$(sweep_stop "$R" s56 p1)")" "docs/steps.md"
(cd "$R" && git commit -qam steps)
sweep_submit "$R" s57 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/parts.md" '  1. link the tag\n' '  1. link the tag\n\n- **Announce it** - in the channel.\n'
contains "sweep joins a loose bulleted list across its items' nested steps" "$(handed "$(sweep_stop "$R" s57 p1)")" "docs/steps.md"
(cd "$R" && git commit -qam parts)
sweep_submit "$R" s58 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/after.md" '- b.\n' '- b.\n- **Loose bullet three** - c.\n'
lacks "sweep never joins a bulleted list to a numbered one ending in nested bullets" "$(handed "$(sweep_stop "$R" s58 p1)")" "docs/steps.md"
(cd "$R" && git commit -qam after)
printf '# Spaced\n\n1. **Prepare the release branch** - cut it.\n\n   - check the version file\n\n2. **Tag the build** - sign it.\n\n   - push the tag\n\n3. **Publish the notes** - post them.\n\n   - link the tag\n' > "$R/skills/handoff/references/spaced.md"
(cd "$R" && git add -A && git commit -qm spaced)
sweep_submit "$R" s64 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/references/spaced.md" '   - link the tag\n' '   - link the tag\n\n4. **Announce it** - in the channel.\n'
contains "sweep joins an item to the nested bullets a blank line sets under it" "$(handed "$(sweep_stop "$R" s64 p1)")" "docs/steps.md"

# A move's own change is never handed as the turn's: a pull before the
# turn's edit, and a pull that is the turn's only act on a file already dirty.
R="$WORK/sw-pulled"; sweep_repo "$R"
U="$WORK/sw-pulled-up"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com \
  && sed 's/^The next person has the note/The next reader has the note/' skills/handoff/SKILL.md > s.tmp \
  && cat s.tmp > skills/handoff/SKILL.md && git commit -qm upstream skills/handoff/SKILL.md)
sweep_submit "$R" s46 p1 >/dev/null
(cd "$R" && git -c pull.ff=only pull -q "$U" main)
add_item "$R" "$WORK/t-pulled.jsonl" p1
got=$(handed "$(sweep_stop "$R" s46 p1 false "$WORK/t-pulled.jsonl")")
contains "sweep hands the turn's own change after a pull" "$got" "CLAUDE.md:3-4"
lacks "sweep never hands a pulled change as the turn's" "$got" "docs/onboarding.md"
R="$WORK/sw-dirty"; sweep_repo "$R"
U="$WORK/sw-dirty-up"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com \
  && sed 's/^The next person has the note/The next reader has the note/' skills/handoff/SKILL.md > s.tmp \
  && cat s.tmp > skills/handoff/SKILL.md && git commit -qm upstream skills/handoff/SKILL.md)
add_item "$R"
sweep_submit "$R" s47 p1 >/dev/null
(cd "$R" && git -c merge.autoStash=true -c pull.ff=only pull -q "$U" main >/dev/null 2>&1)
empty "sweep leaves a file dirty before the prompt that only a pull moved" "$(sweep_stop "$R" s47 p1)"

# The first move of a turn, not its last, is the one a commit before it
# counts from; a deleted item of the list is what it said before; the
# list's heading is read where it stood before lines above it moved.
R="$WORK/sw-twomoves"; sweep_repo "$R"
sweep_submit "$R" s51 p1 >/dev/null
add_item "$R"
(cd "$R" && git commit -qam land && git reset -q --soft HEAD~1 && git stash -q && git checkout -q -b other \
  && git stash pop -q && printf 'more\n' >> docs/one.md && git commit -qm other docs/one.md)
contains "sweep counts a commit from the turn's first move" "$(handed "$(sweep_stop "$R" s51 p1)")" "CLAUDE.md:3-4"
R="$WORK/sw-twopulls"; sweep_repo "$R"
U="$WORK/sw-twopulls-up"
git clone -q "$R" "$U"
(cd "$U" && git config user.name Test && git config user.email test@example.com \
  && sed 's/^The next person has the note/The next reader has the note/' skills/handoff/SKILL.md > s.tmp \
  && cat s.tmp > skills/handoff/SKILL.md && git commit -qm upstream skills/handoff/SKILL.md)
sweep_submit "$R" s55 p1 >/dev/null
(cd "$R" && git -c pull.ff=only pull -q "$U" main && git checkout -q -b other)
empty "sweep reads each move's own diff, not only the last move's" "$(sweep_stop "$R" s55 p1)"
R="$WORK/sw-dropped"; sweep_repo "$R"
sweep_submit "$R" s52 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '1. **What was done** - each change, and where it landed.\n' ''
add_item "$R"
contains "sweep reads an item the turn deleted as one the list held" "$(handed "$(sweep_stop "$R" s52 p1)")" "docs/guide.md:3"
R="$WORK/sw-heading"; sweep_repo "$R"
printf 'What a hand-over note carries: what was done first.\n' > "$R/docs/head.md"
(cd "$R" && git add -A && git commit -qm head)
sweep_submit "$R" s53 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'went the way it did.\n' \
  'went the way it did.\n\nOne.\n\nTwo.\n\nThree.\n\nFour.\n\nFive.\n\nSix.\n\nSeven.\n\nEight.\n\nNine.\n\nTen.\n'
add_item "$R"
contains "sweep reads the list's heading where it stood before the turn" "$(handed "$(sweep_stop "$R" s53 p1)")" "docs/head.md:1"
R="$WORK/sw-renamed"; sweep_repo "$R"
printf 'What a hand-over note carries: what was done first.\n' > "$R/docs/head.md"
printf 'What every handover message includes: what was done first.\n' > "$R/docs/newhead.md"
(cd "$R" && git add -A && git commit -qm heads)
sweep_submit "$R" s62 p1 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '## What a hand-over note carries' '## What every handover message includes'
add_item "$R"
got=$(handed "$(sweep_stop "$R" s62 p1)")
contains "sweep searches a heading the turn renamed by its old wording" "$got" "docs/head.md:1"
lacks "sweep never searches a renamed heading by its new wording" "$got" "docs/newhead.md"
R="$WORK/sw-merge"; sweep_repo "$R"
(cd "$R" && git checkout -q -b feature \
  && sed 's/^The next person has the note/The next reader has the note/' skills/handoff/SKILL.md > s.tmp \
  && cat s.tmp > skills/handoff/SKILL.md && rm s.tmp && printf 'Say what was done last.\n' > docs/one.md \
  && git commit -qam feature && git checkout -q main && printf 'Say what was done second.\n' > docs/one.md \
  && git commit -qam main1)
"$PY" -c 'import time; time.sleep(1 - time.time() % 1)'
sweep_submit "$R" s61 p1 >/dev/null
(cd "$R" && { git merge -q feature >/dev/null 2>&1 || true; } && printf 'Say what was done.\n' > docs/one.md \
  && git add -A && git commit -qm merged)
empty "sweep never hands a merged branch's change as the turn's" "$(sweep_stop "$R" s61 p1)"

# A long document whose every paragraph changed is diffed within the budget.
R="$WORK/sw-paras"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
r = sys.argv[1]
paras = ["Paragraph %d keeps the ledger sync notes for team %d in order." % (i, i) for i in range(1000)]
open(r + "/README.md", "a").write("\n" + "\n\n".join(paras) + "\n")
open(r + "/docs/para.md", "w").write("It keeps the ledger sync notes for team 500 in order.\n")
EOF
(cd "$R" && git commit -qam paras)
sweep_submit "$R" s54 p1 >/dev/null
"$PY" - "$R/README.md" <<'EOF'
import sys
p = sys.argv[1]
text = open(p).read()
open(p, "w").write(text.replace("keeps the ledger sync notes", "holds the ledger notes"))
EOF
got=$(handed "$(timed_stop "$R" s54 p1)")
budget_row contains "sweep diffs a document whose every paragraph changed within its budget" "$got" "docs/para.md:1"
R="$WORK/sw-longlist"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
r = sys.argv[1]
items = ["%d. **Step %d** keeps the ledger sync notes for team %d in order.\n   - checked by team %d" % (i + 1, i, i, i)
         for i in range(2000)]
open(r + "/README.md", "a").write("\n" + "\n\n".join(items) + "\n")
open(r + "/docs/para.md", "w").write("It keeps the ledger sync notes for team 500 in order.\n")
EOF
(cd "$R" && git commit -qam steps)
sweep_submit "$R" s63 p1 >/dev/null
"$PY" - "$R/README.md" <<'EOF'
import sys
p = sys.argv[1]
lines = open(p).read().split("\n")
for n, line in enumerate(lines):
    if "**Step " in line and int(line.split("**Step ")[1].split("**")[0]) % 2 == 0:
        lines[n] = line.replace("keeps the ledger sync notes", "holds the ledger notes")
open(p, "w").write("\n".join(lines))
EOF
text=$(context "$(timed_stop "$R" s63 p1)")
budget_row contains "sweep reads a long loose list whose items carry nested bullets within its budget" "$text" "docs/para.md:1"
budget_row lacks "sweep finishes a long loose list's search before its time limit" "$text" "stopped at its time limit"

# A state directory that is open to others or a link is never used.
R="$WORK/sw-open"; sweep_repo "$R"
mkdir -p "$WORK/open-tmp/$STATE_TOP" "$WORK/link-tmp" "$WORK/link-target"
chmod 777 "$WORK/open-tmp/$STATE_TOP"
chmod 700 "$WORK/link-target"
ln -s "$WORK/link-target" "$WORK/link-tmp/$STATE_TOP"
if [ "$HAS_UID" = 1 ]; then
  printf '{"hook_event_name":"UserPromptSubmit","session_id":"s48","prompt_id":"p1","cwd":"%s"}' "$R" | TMPDIR="$WORK/open-tmp" "$PY" "$SWEEP_HOOK"
  empty "sweep writes nothing into a state directory others can open" "$(ls -A "$WORK/open-tmp/$STATE_TOP")"
else
  echo "SKIP: sweep writes nothing into a state directory others can open (no POSIX modes here)"
fi
printf '{"hook_event_name":"UserPromptSubmit","session_id":"s48","prompt_id":"p1","cwd":"%s"}' "$R" | TMPDIR="$WORK/link-tmp" "$PY" "$SWEEP_HOOK"
empty "sweep writes nothing through a state directory that is a link" "$(ls -A "$WORK/link-target")"

# A line found only beside an addition is marked, and keeps one of the eight
# places when other lines fill the rest.
R="$WORK/sw-slot"; sweep_repo "$R"
for n in 1 2 3 4 5 6 7 8 9; do cp "$R/CLAUDE.md" "$R/docs/copy$n.md"; done
sweep_submit "$R" s49 p1 >/dev/null
add_item "$R"
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'went the way it did.\n' 'went the way it did.\n\nWrite it the day you hand over.\n'
text=$(context "$(sweep_stop "$R" s49 p1)")
contains "sweep marks a line found beside the addition" "$text" "\`docs/onboarding.md:1\` - beside: "
contains "sweep keeps the eighth place for a line found beside the addition" "$(printf '%s\n' "$text" | grep '^- `' | sed -n 8p)" "docs/onboarding.md:1"
sweep_stop "$R" s49 p1 true >/dev/null
(cd "$R" && git add -A && git commit -qm t1)
sweep_submit "$R" s49 p2 >/dev/null
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" '4. **How to roll it back** - the step that undoes each change.\n' \
  '4. **How to roll it back** - the step that undoes each change.\n5. **Who to ask** - the owner of each open item.\n'
"$PY" "$WORK/sweep_edit.py" "$R/skills/handoff/SKILL.md" 'went the way it did.\n' 'went the way it did.\n\nSend it before you log off.\n'
got=$(handed "$(sweep_stop "$R" s49 p2)")
lacks "sweep records the beside line it listed in place of the eighth" "$got" "docs/onboarding.md"
contains "sweep hands later the line the beside line kept out of the list" "$got" "docs/copy6.md"

# The hand-off leaves with 0 even when its reader has gone.
R="$WORK/sw-pipe"; sweep_repo "$R"
sweep_submit "$R" s50 p1 >/dev/null
add_item "$R"
rc=$("$PY" - "$SWEEP_HOOK" "$R" "$SW" <<'EOF'
import json, os, subprocess, sys
r, w = os.pipe()
os.close(r)
payload = {"hook_event_name": "Stop", "session_id": "s50", "prompt_id": "p1", "cwd": sys.argv[2], "stop_hook_active": False}
p = subprocess.run([sys.executable, sys.argv[1]], input=json.dumps(payload).encode(), stdout=w,
                   stderr=subprocess.DEVNULL, env=dict(os.environ, TMPDIR=sys.argv[3]))
print(p.returncode)
EOF
)
check "sweep exits 0 when the reader of its hand-off has gone" 0 "$rc"

# Eight lines at most, the rest counted.
R="$WORK/sw-many"; sweep_repo "$R"
for n in 1 2 3 4 5 6 7 8 9; do cp "$R/CLAUDE.md" "$R/docs/copy$n.md"; done
sweep_submit "$R" s20 p1 >/dev/null
add_item "$R"
out=$(sweep_stop "$R" s20 p1)
n=$(handed "$out" | grep -c .)
check "sweep lists eight lines at most" 8 "$n"
contains "sweep counts the lines past eight" "$out" "- and 5 more lines in 5 files"

# The phrase cap: a replaced passage past it is not searched past it.
R="$WORK/sw-cap"; sweep_repo "$R"
"$PY" - "$R" <<'EOF'
import sys
r = sys.argv[1]
words = ["word%03d" % i for i in range(420)]
with open(r + "/skills/handoff/SKILL.md", "a") as fh:
    fh.write("\n" + " ".join(words) + "\n")
open(r + "/docs/early.md", "w").write(" ".join(words[0:12]) + "\n")
open(r + "/docs/late.md", "w").write(" ".join(words[405:420]) + "\n")
EOF
(cd "$R" && git add -A && git commit -qm long)
sweep_submit "$R" s21 p1 >/dev/null
"$PY" - "$R" <<'EOF'
import sys
p = sys.argv[1] + "/skills/handoff/SKILL.md"
text = open(p).read()
open(p, "w").write(text.replace(" ".join("word%03d" % i for i in range(420)), " ".join("other%03d" % i for i in range(420))))
EOF
got=$(handed "$(sweep_stop "$R" s21 p1)")
contains "sweep searches the phrases inside its cap" "$got" "docs/early.md"
lacks "sweep passes silently past its phrase cap" "$got" "docs/late.md"

# The time budget ends the work silently; a state directory that cannot be
# written ends it before any hand-off.
R="$WORK/sw-budget"; sweep_repo "$R"
sweep_submit "$R" s22 p1 >/dev/null
add_item "$R"
out=$(printf '{"hook_event_name":"Stop","session_id":"s22","prompt_id":"p1","cwd":"%s","stop_hook_active":false}' "$R" \
  | DELIVERY_SKILLS_SWEEP_BUDGET=0 TMPDIR="$SW" "$PY" "$SWEEP_HOOK")
check "sweep exits 0 past its time budget" 0 $?
empty "sweep hands nothing past its time budget" "$out"
printf 'x' > "$WORK/sweep-blocked"
out=$(printf '{"hook_event_name":"UserPromptSubmit","session_id":"s23","prompt_id":"p1","cwd":"%s"}' "$R" \
  | TMPDIR="$WORK/sweep-blocked" "$PY" "$SWEEP_HOOK")
check "sweep's snapshot exits 0 where its state cannot be written" 0 $?
empty "sweep's snapshot prints nothing where its state cannot be written" "$out"
out=$(printf '{"hook_event_name":"Stop","session_id":"s22","prompt_id":"p1","cwd":"%s","stop_hook_active":false}' "$R" \
  | TMPDIR="$WORK/sweep-blocked" "$PY" "$SWEEP_HOOK")
check "sweep's stop exits 0 where its state cannot be written" 0 $?
empty "sweep hands nothing it cannot record as handed" "$out"

for event in UserPromptSubmit Stop; do
  "$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"].get(sys.argv[2], []):
    if any("landing-sweep.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$event"
  check "registration runs the sweep on $event" 0 $?
done

echo
# 24. Read-tree hook: a review agent sent into a worktree the session stands
#     outside of is stopped until the stop's reason has reached the session,
#     and never where entering would load a configuration the session does
#     not already run.
TREE_HOOK="$ROOT/hooks/read-tree-unentered.py"
TSTATE="$WORK/tree-state"
mkdir -p "$TSTATE"

tree_payload() { # $1 = session, $2 = cwd, $3 = role, $4 = brief, $5 = tool use id, $6 = transcript, $7 = agent id ('' = main thread)
  "$PY" -c 'import json, sys
session, cwd, role, brief, call, transcript, agent = sys.argv[1:8]
p = {"hook_event_name": "PreToolUse", "session_id": session, "cwd": cwd, "transcript_path": transcript,
     "tool_name": "Agent", "tool_use_id": call, "tool_input": {"subagent_type": role, "prompt": brief}}
if agent:
    p["agent_id"] = agent
print(json.dumps(p))' "$@"
}

tree() { tree_payload "$@" | TMPDIR="$TSTATE" "$PY" "$TREE_HOOK"; }

as_listed() { "$PY" -c 'import os, sys; print(os.path.normcase(os.path.realpath(sys.argv[1])).replace("\\", "/"))' "$1"; }

mkrepo tree-clone
TREES="$WORK/tree-wt"
printf 'Convert in the adapter.\n' > CLAUDE.md
printf 'one\n' > a.txt
git add . && git commit -qm base
git checkout -qb feat && printf 'two\n' > a.txt && git commit -qam "change the code"
git worktree add -q --detach "$TREES/review-7-read" feat
git worktree add -q --detach "$TREES/review-7-mut" feat
tree_branch() { # $1 = branch, $2 = the file it adds or changes; leaves a read worktree at $TREES/$1
  git checkout -q main 2>/dev/null || git checkout -q master
  git checkout -qb "$1"
  mkdir -p "$(dirname "$2")"
  printf 'changed\n' > "$2"
  git add -f "$2" && git commit -qm "change $2"
  git worktree add -q --detach "$TREES/$1" "$1"
}
tree_branch conf-instructions CLAUDE.md
tree_branch conf-nested-instructions docs/CLAUDE.md
tree_branch conf-local CLAUDE.local.md
tree_branch conf-settings pkg/.claude/settings.json
tree_branch conf-servers .mcp.json
tree_branch conf-case .Claude/settings.json
tree_branch lone-code b.txt
tree_branch nested-code c.txt
git worktree add -q --detach "$R/.claude/worktrees/review-9-read" nested-code
git worktree add -q --detach "$TREES/review-7-gone" feat && mv "$TREES/review-7-gone" "$WORK/tree-gone"
git checkout -q main 2>/dev/null || git checkout -q master
READ="$TREES/review-7-read"
MUT="$TREES/review-7-mut"
READ_LISTED=$(as_listed "$READ")
REVIEWER=delivery-skills:axis-reviewer
{ skill_call review-pr; skill_call delegating-to-subagents; } > "$WORK/t-review.jsonl"

first=$(tree r1 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ, pinned at its head." toolu_r1a "$WORK/t-review.jsonl" '')
contains "read-tree hook stops a reader sent into a worktree the session stands outside of" "$first" "$DENY"
contains "read-tree hook names the tree to enter" "$first" "the read worktree \`$READ_LISTED\`"
contains "read-tree hook names the call that enters it" "$first" "EnterWorktree"
stop_line "read-tree hook" "$first" ". Claude Code may ask you to allow the move."
out=$(tree r1x "$R" "$REVIEWER" "Read worktree: $READ. The mutation agent owns $MUT; leave it alone." toolu_r1x "$WORK/t-review.jsonl" '')
contains "read-tree hook takes the first tree a brief names as the one its agent is sent into" "$out" "sends an agent into \`$READ_LISTED\`"
out=$(tree r1 "$R" delivery-skills:refute-verifier "Refute the drafts. Tree: $READ." toolu_r1b "$WORK/t-review.jsonl" '')
contains "read-tree hook stops a dispatch sent in the stopped one's message" "$out" "this dispatch too"
cp "$WORK/t-review.jsonl" "$WORK/t-r1.jsonl"
stop_result toolu_r1a "$(reason_of "$first")" >> "$WORK/t-r1.jsonl"
out=$(tree r1 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r1c "$WORK/t-r1.jsonl" '')
empty "read-tree hook stands aside once its reason has reached the session" "$out"
out=$(tree r1 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r1d "$WORK/t-review.jsonl" '')
empty "read-tree hook stays aside for the rest of the conversation" "$out"

# A message's calls may run one at a time, the stopped call's result on disk
# while the calls sent beside it are still arriving.
{ cat "$WORK/t-review.jsonl"; request_line; } > "$WORK/t-r30.jsonl"
first=$(tree r30 "$R" delivery-skills:mutation-tester "Mutation worktree (yours alone): $MUT." toolu_r30a "$WORK/t-r30.jsonl" '')
{ call_line msg_1 toolu_r30a; stop_result toolu_r30a "$(reason_of "$first")"; } >> "$WORK/t-r30.jsonl"
printf '{"type":"assistant","isSidechain":true,"message":{"id":"msg_side","content":[]}}\n' >> "$WORK/t-r30.jsonl"
out=$(tree r30 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r30b "$WORK/t-r30.jsonl" '')
contains "read-tree hook stops a call of the stopped one's message though the reason is already on disk" "$out" "this dispatch too"
{ call_line msg_1 toolu_r30b; stop_result toolu_r30b "$(reason_of "$out")"; } >> "$WORK/t-r30.jsonl"
out=$(tree r30 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r30c "$WORK/t-r30.jsonl" '')
contains "read-tree hook stops every later call of that message" "$out" "this dispatch too"
request_line >> "$WORK/t-r30.jsonl"
out=$(tree r30 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r30d "$WORK/t-r30.jsonl" '')
empty "read-tree hook passes the retry a later request makes" "$out"
cp "$WORK/t-review.jsonl" "$WORK/t-r31.jsonl"
tree r31 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r31a "$WORK/t-r31.jsonl" '' >/dev/null
{ call_line msg_1 toolu_r31a; stop_result toolu_r31a "Not an error: another hook stops this call."; } >> "$WORK/t-r31.jsonl"
out=$(tree r31 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r31b "$WORK/t-r31.jsonl" '')
contains "read-tree hook gives its whole reason to the next call where the first was shown another hook's" "$out" "It sends an agent into"

# The skill gate stops a conversation's first dispatch until its skill is
# loaded, and a session is shown one stop's reason: this hook's, registered
# later, in place of the gate's. So the call the gate's stop lands on is left
# to it, and the next one is this hook's.
skill_call review-pr > "$WORK/t-review-only.jsonl"
out=$(tree r20 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r20a "$WORK/t-review-only.jsonl" '')
empty "read-tree hook stands back from a first dispatch the skill gate stops" "$out"
out=$(tree r20 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r20b "$WORK/t-review-only.jsonl" '')
contains "read-tree hook stands back once only where no gate has left its flag" "$out" "$DENY"
printf 'stopped toolu_r21a\n' > "$TSTATE/delivery-skills-gate/r21-main-dispatch"
out=$(tree r21 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r21a "$WORK/t-review-only.jsonl" '')
empty "read-tree hook stands back from the call the gate has just stopped" "$out"
out=$(tree r21 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r21b "$WORK/t-review-only.jsonl" '')
empty "read-tree hook stands back from a call the gate stops as sent beside its first" "$out"
GATE_SAID="Not an error: delivery-skills stops this subagent dispatch once. From its retry on the gate stands aside for the rest of the conversation."
{ cat "$WORK/t-review-only.jsonl"; call_line msg_1 toolu_r21a; stop_result toolu_r21a "$GATE_SAID"; call_line msg_1 toolu_r21b
  stop_result toolu_r21b "$GATE_SAID"; request_line; } > "$WORK/t-r21.jsonl"
out=$(tree r21 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r21c "$WORK/t-r21.jsonl" '')
contains "read-tree hook stops the retry, the gate's stop having been read" "$out" "$DENY"
lacks "read-tree hook gives that dispatch its whole reason" "$out" "this dispatch too"
out=$(tree r21 "$R" "$REVIEWER" "Axis: conventions. Read worktree: $READ." toolu_r21d "$WORK/t-r21.jsonl" '')
contains "read-tree hook stops a dispatch sent beside that retry" "$out" "this dispatch too"

printf 'stopped toolu_r22a\n' > "$TSTATE/delivery-skills-gate/r22-main-dispatch"
{ cat "$WORK/t-review-only.jsonl"; skill_call delegating-to-subagents; } > "$WORK/t-r22.jsonl"
out=$(tree r22 "$R" "$REVIEWER" "Axis: tests. Read worktree: $READ." toolu_r22b "$WORK/t-r22.jsonl" '')
empty "read-tree hook stands back from a sibling the gate stops though the gate's skill loaded in that message" "$out"

OTHER="Not an error: delivery-skills stops this subagent dispatch once, because another skill owns it."
cp "$WORK/t-review.jsonl" "$WORK/t-r2.jsonl"
for call in a b c; do
  out=$(tree r2 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." "toolu_r2$call" "$WORK/t-r2.jsonl" '')
  contains "read-tree hook stops again where another hook's reason reached the session (stop $call)" "$out" "$DENY"
  lacks "read-tree hook does not take a retry for a sibling (stop $call)" "$out" "this dispatch too"
  stop_result "toolu_r2$call" "$OTHER" >> "$WORK/t-r2.jsonl"
done
out=$(tree r2 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r2d "$WORK/t-r2.jsonl" '')
empty "read-tree hook gives up after three stops no session was shown" "$out"

tree r3 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r3a "$WORK/t-review.jsonl" '' >/dev/null
"$PY" -c 'import os, sys, time; os.utime(sys.argv[1], (time.time() - 900,) * 2)' "$TSTATE/delivery-skills-gate/r3-main-read-tree"
out=$(tree r3 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r3b "$WORK/t-review.jsonl" '')
empty "read-tree hook stands aside where a stop's result never reached the transcript" "$out"
tree r3f "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r3fa "$WORK/t-review.jsonl" '' >/dev/null
"$PY" -c 'import os, sys, time; os.utime(sys.argv[1], (time.time() + 86400,) * 2)' "$TSTATE/delivery-skills-gate/r3f-main-read-tree"
out=$(tree r3f "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r3fb "$WORK/t-review.jsonl" '')
empty "read-tree hook stands aside where its stop is dated ahead of the clock" "$out"
printf 'stopped\n' > "$TSTATE/delivery-skills-gate/r3g-main-read-tree"
out=$(tree r3g "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r3g "$WORK/t-review.jsonl" '')
empty "read-tree hook stands aside where its flag does not read as a stop" "$out"

skill_call delegating-to-subagents > "$WORK/t-dispatch-only.jsonl"
out=$(tree r4 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r4 "$WORK/t-dispatch-only.jsonl" '')
empty "read-tree hook is silent where review-pr is not loaded" "$out"
out=$(tree r5 "$R" general-purpose "Map the callers under $READ." toolu_r5 "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent for an agent that is not one of the plugin's reviewers" "$out"
out=$(tree r5b "$R" other-plugin:mutation-tester "Mutation worktree: $MUT." toolu_r5b "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent for another plugin's agent of a reviewer's name" "$out"
out=$(tree r6 "$READ" "$REVIEWER" "Axis: correctness. Read worktree: $READ. The session entered it." toolu_r6 "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the session stands in the tree" "$out"
out=$(tree r6b "$READ" delivery-skills:refute-verifier "Refute the drafts. Tree: $READ. The mutation agent owns $MUT." toolu_r6b "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the brief names the session's tree and another" "$out"
out=$(tree r6c "$READ" "$REVIEWER" "Axis: tests. The mutation agent owns $MUT; leave it alone." toolu_r6c "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the session stands at the commit of the tree the brief names" "$out"
out=$(tree r6d "$READ" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/lone-code." toolu_r6d "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where a session in a linked worktree could not enter the tree" "$out"
NESTED_LISTED=$(as_listed "$R/.claude/worktrees/review-9-read")
out=$(tree r6e "$READ" "$REVIEWER" "Axis: correctness. Read worktree: $NESTED_LISTED." toolu_r6e "$WORK/t-review.jsonl" '')
contains "read-tree hook stops a session in a linked worktree sent to a tree it can enter" "$out" "$DENY"
out=$(tree r6f "$R" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/review-7-gone." toolu_r6f "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the tree's folder is gone" "$out"
out=$(tree r7 "$R" "$REVIEWER" "Axis: correctness. Review a.txt in $R." toolu_r7 "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the brief names no linked worktree" "$out"
out=$(tree r7 "$READ" "$REVIEWER" "Axis: correctness. Compare with a.txt in $R." toolu_r7b "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where a session inside a tree sends its agent to the clone" "$out"
out=$(tree r16 "$R" "$REVIEWER" "Axis: correctness. Start from $READ/a.txt" toolu_r16 "$WORK/t-review.jsonl" '')
contains "read-tree hook knows a tree from a file the brief names inside it" "$out" "$DENY"
out=$(tree r16b "$R" "$REVIEWER" "Axis: correctness. Tree: [$READ_LISTED]" toolu_r16b "$WORK/t-review.jsonl" '')
contains "read-tree hook knows a tree's own path whatever punctuation follows it" "$out" "$DENY"
out=$(tree_payload r16c "$R" "$REVIEWER" "Axis: correctness. See /tmp/aNULb, then read $READ." toolu_r16c "$WORK/t-review.jsonl" '' \
  | sed 's/aNULb/a\\u0000b/' | TMPDIR="$TSTATE" "$PY" "$TREE_HOOK")
contains "read-tree hook reads past a path it cannot resolve" "$out" "$DENY"
out=$(tree_payload r17 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r17 "$WORK/t-review.jsonl" '' \
  | sed 's/"tool_name": "Agent"/"tool_name": "Task"/' | TMPDIR="$TSTATE" "$PY" "$TREE_HOOK")
contains "read-tree hook stops the dispatch tool under its other name" "$out" "$DENY"
out=$(tree r8 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r8 "$WORK/t-review.jsonl" agent-1)
empty "read-tree hook leaves a subagent's own dispatch alone" "$out"
out=$(tree r9 "$R" delivery-skills:mutation-tester "Mutation worktree (yours alone): $MUT. Test command: make test." toolu_r9 "$WORK/t-review.jsonl" '')
contains "read-tree hook stops the mutation agent sent out before the session entered" "$out" "$DENY"
contains "read-tree hook names the read tree beside the mutation agent's own" "$out" "the read worktree \`$READ_LISTED\`"
out=$(tree r9b "$R" delivery-skills:mutation-tester "Mutation worktree (yours alone): $TREES/lone-code." toolu_r9b "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent for a mutation agent whose tree has no read tree beside it" "$out"
out=$(tree r9c "$R" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/lone-code." toolu_r9c "$WORK/t-review.jsonl" '')
contains "read-tree hook stops a reader sent to that same tree" "$out" "$DENY"
out=$(tree r10 "$READ" delivery-skills:mutation-tester "Mutation worktree (yours alone): $MUT." toolu_r10 "$WORK/t-review.jsonl" '')
empty "read-tree hook passes the mutation agent once the session stands in the read tree" "$out"
if ln -s "$TREES" "$WORK/tree-link" 2>/dev/null && [ -L "$WORK/tree-link" ]; then
  out=$(tree r11 "$R" "$REVIEWER" "Read worktree: $WORK/tree-link/review-7-read." toolu_r11 "$WORK/t-review.jsonl" '')
  contains "read-tree hook knows a tree named through a symbolic link" "$out" "$DENY"
  out=$(tree r11b "$R" "$REVIEWER" "Read worktree: **$WORK/tree-link/review-7-read**." toolu_r11b "$WORK/t-review.jsonl" '')
  contains "read-tree hook knows it in bold" "$out" "$DENY"
fi

for conf in conf-instructions conf-nested-instructions conf-local conf-settings conf-servers conf-case; do
  out=$(tree "r12-$conf" "$R" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/$conf." "toolu_$conf" "$WORK/t-review.jsonl" '')
  empty "read-tree hook is silent where the tree's configuration differs from the session's ($conf)" "$out"
done
mkdir -p "$R/src"
out=$(tree r12s "$R/src" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/conf-instructions." toolu_r12s "$WORK/t-review.jsonl" '')
empty "read-tree hook compares the configuration from the repository's top, wherever the session stands in it" "$out"
out=$(tree r12t "$R/src" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r12t "$WORK/t-review.jsonl" '')
contains "read-tree hook stops a session standing in a folder of the clone" "$out" "$DENY"
printf 'Convert at the edge.\n' > "$R/CLAUDE.md"
out=$(tree r12u "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r12u "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the session runs an uncommitted edit of its configuration" "$out"
git -C "$R" checkout -q -- CLAUDE.md
mkdir -p "$READ/.claude" && printf '{}\n' > "$READ/.claude/settings.local.json"
out=$(tree r12v "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r12v "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the tree holds uncommitted configuration of its own" "$out"
out=$(tree r12w "$R" delivery-skills:mutation-tester "Mutation worktree (yours alone): $MUT." toolu_r12w "$WORK/t-review.jsonl" '')
empty "read-tree hook reads the configuration of the tree it names to enter, not only the agent's" "$out"
rm "$READ/.claude/settings.local.json" && rmdir "$READ/.claude"
git -C "$R" checkout -q conf-instructions
out=$(tree r13 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $TREES/conf-instructions." toolu_r13 "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the session stands at the commit the tree holds" "$out"
git -C "$R" checkout -q main 2>/dev/null || git -C "$R" checkout -q master

# The slow git is an extensionless shell shim, which native Windows Python cannot start as `git`; the budget
# is the hook's own clock, so the rows run on every other system.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) echo "SKIP: read-tree budget rows put a shell-script shim in the hook's way as git (no such start on Windows)" ;;
  *)
mkdir -p "$WORK/slow-git"
printf '#!/bin/sh\nsleep 1\nexec "%s" "$@"\n' "$(command -v git)" > "$WORK/slow-git/git" && chmod +x "$WORK/slow-git/git"
out=$(tree_payload r18 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r18 "$WORK/t-review.jsonl" '' \
  | PATH="$WORK/slow-git:$PATH" DELIVERY_SKILLS_TREE_BUDGET=0 TMPDIR="$TSTATE" "$PY" "$TREE_HOOK")
check "read-tree hook exits 0 past its time budget" 0 $?
empty "read-tree hook does not stop a dispatch past its time budget" "$out"
    ;;
esac

out=$(printf 'not json' | TMPDIR="$TSTATE" "$PY" "$TREE_HOOK")
check "read-tree hook exits 0 on garbage stdin" 0 $?
empty "read-tree hook prints nothing on garbage stdin" "$out"
out=$(tree r14 "$WORK" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r14 "$WORK/t-review.jsonl" '')
empty "read-tree hook is silent where the session stands in no repository" "$out"
out=$(tree_payload r15 "$R" "$REVIEWER" "Axis: correctness. Read worktree: $READ." toolu_r15 "$WORK/t-review.jsonl" '' \
  | TMPDIR="$WORK/blocked-state" "$PY" "$TREE_HOOK")
check "read-tree hook exits 0 where its stop cannot be recorded" 0 $?
empty "read-tree hook does not stop a dispatch whose stop it cannot record" "$out"

for tool in Agent Task; do
  "$PY" -c 'import json, re, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    if any("read-tree-unentered.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0 if re.fullmatch(matcher["matcher"], sys.argv[2]) else 1)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$tool"
  check "registration routes $tool to the read-tree hook" 0 $?
done

# Shared shell reader: what every hook sees of a command once heredoc bodies,
# quoted text and comments are blanked. Each row feeds the reader a command on stdin and asks
# whether a word of it is still read as a command or is now text.
cd "$WORK" || exit 9
# A comment the reader finds stays in the text the hooks read: "comment" is a
# word they see that lies in one.
reads() { # $1 = description, $2 = code, comment or text, $3 = the word asked about; the command on stdin
  got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from shell_text import HEREDOC, blank, blank_body, spans
text = sys.stdin.read()
at = blank(text)[1].find(sys.argv[2])
found = spans(HEREDOC.sub(blank_body, text))
print("text" if at < 0 else "comment" if any(a <= at < b and c for a, b, c in found) else "code")' "$ROOT/hooks" "$3")
  if [ "$got" = "$2" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (read as $got)"
    fails=$((fails+1))
  fi
}

reads "reader takes a heredoc with a hyphenated tag as text" text 'git push' <<'CMD'
cat <<EOF-BODY
git push
EOF-BODY
CMD
reads "reader takes a heredoc with a backslashed tag as text" text 'git push' <<'CMD'
cat <<\EOF
git push
EOF
CMD
reads "reader takes a heredoc with a quoted hyphenated tag as text" text 'git push' <<'CMD'
cat <<'EOF-BODY'
git push
EOF-BODY
CMD
reads "reader takes a heredoc with a quoted tag holding spaces as text" text 'git push' <<'CMD'
cat <<"END OF BODY"
git push
END OF BODY
CMD
reads "reader takes a dash heredoc with a dotted tag as text" text 'git push' <<'CMD'
cat <<-body.md
	git push
	body.md
CMD
reads "reader takes a hyphenated tag followed by a redirect" text 'git push' <<'CMD'
cat <<EOF-1>out
git push
EOF-1
CMD
reads "reader takes a heredoc whose tag a backtick follows as text" text 'git push' <<'CMD'
=`cat <<EOF`
git push
EOF
CMD
reads "reader does not end a heredoc at a line holding only its tag's first word" text 'git push' <<'CMD'
cat <<EOF-BODY
EOF
git push
EOF-BODY
CMD
reads "reader reads the command after a hyphenated heredoc" code 'git push' <<'CMD'
cat <<EOF-BODY
text
EOF-BODY
git push
CMD
printf 'cat <<EOF-BODY\ngh pr create --title "x" --body-file wrapped.md\nEOF-BODY\n' > cmd-hyphen-doc
out=$(body_payload cmd-hyphen-doc | "$PY" "$BODY_HOOK")
empty "body hook is silent on a send a hyphen-tagged heredoc only names" "$out"

reads "reader takes a left-shift assignment for no heredoc" code 'git commit' <<'CMD'
(( x <<= 2 ))
git commit -am fix
=
CMD
reads "reader finds a send after a backslashed double quote" code 'gh api' <<'CMD'
echo "a 12\" board"; gh api -X POST repos/o/r -f t="x"
CMD
reads "reader finds a send after a backslashed apostrophe outside quotes" code 'gh api' <<'CMD'
echo it\'s; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after an apostrophe in a comment" code 'gh api' <<'CMD'
# don't resend
gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after a double quote in a trailing comment" code 'gh api' <<'CMD'
ls # a 12" board
gh api -X POST repos/o/r -f t="x"
CMD
reads "reader finds a send after an ANSI-C quoted apostrophe" code 'gh api' <<'CMD'
echo $'it\'s'; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after the close-quote-apostrophe idiom" code 'gh api' <<'CMD'
echo 'it'\''s'; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after an apostrophe quoted inside a substitution" code 'gh api' <<'CMD'
="$(printf %s "it's")"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after an apostrophe quoted inside nested braces" code 'gh api' <<'CMD'
echo "${X:-"it's"}"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader takes a lone apostrophe inside quoted braces as a letter" code 'gh api' <<'CMD'
echo "${X:-'}"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after an apostrophe quoted inside backticks" code 'gh api' <<'CMD'
echo "`echo "it's"`"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after a comment inside a quoted substitution" code 'gh api' <<'CMD'
echo "$(date # it's
)"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after a quoted substitution holding its own parentheses" code 'gh api' <<'CMD'
echo "$( (echo ")") ; echo "it's")"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader takes a word between backslashed quotes as text" text 'git push' <<'CMD'
git commit -m "say \"x; git push\" later"
CMD
reads "reader takes a word quoted inside a quoted substitution as text" text 'git push' <<'CMD'
echo "$(echo "x; git push")"
CMD
reads "reader reads a word in a comment" comment 'git push' <<'CMD'
ls # then git push
CMD
reads "reader reads a word in a comment after a semicolon" comment 'git push' <<'CMD'
ls;# git push
CMD
reads "reader keeps the line after a comment" code 'git push' <<'CMD'
ls # then
git push
CMD
reads "reader takes a hash inside a word as part of the word" code 'git push' <<'CMD'
echo a#b; git push
CMD
reads "reader takes the hash of a parameter count as no comment" code 'git push' <<'CMD'
echo $# ${#x}; git push
CMD
reads "reader leaves the rest of a command visible past a quote nothing closes" code 'git push' <<'CMD'
echo "unclosed; git push
CMD
reads "reader reads the command after a quote ending in a backslashed backslash" code 'git push' <<'CMD'
echo "a\\"; git push
CMD
reads "reader takes a single-quoted word as text" text 'git push' <<'CMD'
echo 'x; git push'
CMD
reads "reader ends single quotes at the next one, a backslash before it or not" code 'git push' <<'CMD'
echo 'a\'; git push; echo 'b'
CMD
reads "reader leaves the rest visible past a single quote nothing closes" code 'git push' <<'CMD'
echo 'unclosed; git push
CMD
reads "reader finds a comment on a later line" code 'gh api' <<'CMD'
ls
# don't resend
gh api -X POST repos/o/r -f t='x'
CMD
for before in ' ' '	' '|' '&' ';('; do
  reads "reader reads a comment after '$before'" comment 'git push' <<CMD
ls $before# then git push
CMD
done
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from shell_text import blank
cases = ["ls # last", "# last", "echo \"a", "echo $\x27a\\", "a \\"]
print([c for c in cases if len(blank(c)[1]) != len(c)])' "$ROOT/hooks")
if [ "$got" = "[]" ]; then
  echo "PASS: reader keeps every offset where a command ends mid-comment, mid-quote or mid-escape"
else
  echo "FAIL: reader keeps every offset where a command ends mid-comment, mid-quote or mid-escape (moved: $got)"
  fails=$((fails+1))
fi
reads "reader takes what follows a nested quote inside a quoted substitution as text" text 'git push' <<'CMD'
echo "$(echo "a") x; git push"
CMD
reads "reader takes what follows a comment inside a quoted substitution as text" text 'git push' <<'CMD'
echo "$(date # it's
) x; git push"
CMD
reads "reader finds a send after an ANSI-C quote inside a quoted substitution" code 'gh api' <<'CMD'
echo "$(echo $'it\'s')"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after an ANSI-C quote inside quoted backticks" code 'gh api' <<'CMD'
echo "`echo $'it\'s'`"; gh api -X POST repos/o/r -f t='x'
CMD
reads "reader finds a send after a double quote single-quoted inside a substitution" code 'gh api' <<'CMD'
="$(echo 'a"b')"; gh api -X POST repos/o/r -f t="x"
CMD
reads "reader finds a send after a double quote single-quoted inside quoted backticks" code 'gh api' <<'CMD'
="`echo 'a"b'`"; gh api -X POST repos/o/r -f t="x"
CMD
reads "reader leaves the rest visible past a quote nothing closes inside a substitution" code 'git push' <<'CMD'
echo "$(echo 'x)"; git push
CMD
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from review_findings import conditional
print(conditional("echo \"x && R=/x\"; echo then R=/y\n", "R", 10 ** 6), conditional("echo \"; then R=/x\"\n", "R", 10 ** 6))' "$ROOT/hooks")
if [ "$got" = "True False" ]; then
  echo "PASS: an assignment named only inside quotes is not conditional"
else
  echo "FAIL: an assignment named only inside quotes is not conditional (got $got)"
  fails=$((fails+1))
fi
printf 'echo "a 12\\" board"; gh pr create --title "x" --body-file wrapped.md\n' > cmd-escaped
out=$(body_payload cmd-escaped | "$PY" "$BODY_HOOK")
contains "body hook reads a send that follows a backslashed quote" "$out" "hard-wrapped"
mkrepo shell-read
printf '# previously a loop\nx = 1\n' > f.py
git add f.py
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
echo it\'s; git commit -m 'x'
CMD
out=$("$PY" "$COMMIT_HOOK" < cmd.json)
contains "commit hook reads a commit that follows a backslashed apostrophe" "$out" "narrative tells"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cat <<'EOF' > notes
don't
EOF
git commit -m 'x'
CMD
out=$("$PY" "$COMMIT_HOOK" < cmd.json)
contains "commit hook reads a commit after a heredoc body holding an apostrophe" "$out" "narrative tells"
# A heredoc's body is text to every hook that looks for an act, this one
# included: a commit it names is no act, and one fed to a shell by heredoc goes
# unseen by all of them alike.
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cat > notes.md <<'EOF'
Run git commit after review
EOF
CMD
out=$("$PY" "$COMMIT_HOOK" < cmd.json)
empty "commit hook takes a commit named in a heredoc's body for text" "$out"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
bash <<'EOF'
git add -A
git commit -m x
EOF
CMD
out=$("$PY" "$COMMIT_HOOK" < cmd.json)
empty "commit hook does not see a commit fed to a shell by heredoc, as no hook does (known limit)" "$out"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cat <<EOF \
&& git commit -m x
body
EOF
CMD
out=$("$PY" "$COMMIT_HOOK" < cmd.json)
empty "commit hook does not see a commit on a heredoc opener's continued line (known limit)" "$out"
cd "$WORK" || exit 9
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from review_findings import conditional
print(conditional(sys.stdin.read(), "R", 10 ** 6))' "$ROOT/hooks" <<'CMD'
echo "a 12\" board"; if true; then R=/x; fi; echo "b"
CMD
)
if [ "$got" = True ]; then
  echo "PASS: an assignment under a condition is conditional past a backslashed quote"
else
  echo "FAIL: an assignment under a condition is conditional past a backslashed quote (got $got)"
  fails=$((fails+1))
fi

reads "reader takes a dollar pair before a paren in double quotes for the process id" text 'git push' <<'CMD'
echo "pid=$$(x"; echo "git push"
CMD
reads "reader takes a dollar pair before a brace in double quotes for the process id" text 'git push' <<'CMD'
echo "$${"; echo "git push"
CMD
reads "reader takes a dollar pair before a quote for no ANSI-C string" text 'git push' <<'CMD'
echo $$'a\' 'git push'
CMD
reads "reader reads a comment inside quoted backticks" text 'git push' <<'CMD'
="`date # a " b`"; echo "git push"
CMD
reads "reader pairs quotes flatly where a nested scan finds no end" text 'git push' <<'CMD'
git commit -m "$(cat <<A <<B

A
don't git push
B
)"
CMD
reads "reader steps over a backslashed quote when pairing quotes flatly" text 'git push' <<'CMD'
echo "$(echo 'x) \" git push"
CMD
reads "reader steps over a backslashed line break when pairing quotes flatly" text 'git push' <<'CMD'
echo "$(echo 'x) \
git push"
CMD
reads "reader still reads nesting after several quoted strings" text 'git push' <<'CMD'
echo "a" "b" "c" "d" "$(echo "e") x; git push"
CMD
reads "reader counts only the scans that find no end" text 'git push' <<'CMD'
echo "a" "b" "c" "$(echo "d; git push")"
CMD
reads "reader opens no substitution on the second of a dollar pair" code 'git push' <<'CMD'
echo "$$(x"; git push; echo "y)"
CMD
reads "reader takes apostrophes inside quoted braces for letters" code 'git push' <<'CMD'
echo "${x:-'}"; git push; echo "${y:-'}"
CMD
# Every reader call ends within two seconds on a 20,000-character command of
# any shape: a hook past its ten-second limit is skipped without a word. CPU
# time is measured, which a loaded machine does not stretch, each shape in a
# child killed at twenty seconds so a slow reader fails its row, not the suite.
# shellcheck disable=SC2016  # the shapes spell substitutions for the reader to scan
"$PY" -c 'import subprocess, sys
CHILD = """import sys, time
sys.path.insert(0, sys.argv[1])
from shell_text import blank, unquoted
def fill(unit, n):
    return (unit * (n // len(unit) + 1))[:n]
N = 20000
SHAPES = {
    "a heredoc of stream code its tag never ends": ("cat <<EOF\\n" + fill("os << \\"a\\" << \\"b\\" << \\"c\\";\\n", N))[:N - 4] + "\\nEON",
    "lines of stream code": fill("os << \\"a\\" << \\"b\\" << \\"c\\";\\n", N),
    "heredoc openers nothing closes": fill("cat <<abcdefghij\\n", N),
    "a line of double-quoted openers": (fill("<<\\"a ", N // 10) + "\\n" + fill("plain line\\n", N))[:N],
    "a line of single-quoted openers": (fill("<<\\x27a ", N // 10) + "\\n" + fill("plain line\\n", N))[:N],
    "a long line of shifts into quoted words": ("x " + fill("a << \\"x\\"; ", 2000) + "\\n" + fill("plain line\\n", N))[:N],
    "openers whose quotes interleave": fill("<<\\"a\\x27 b\\" \\x27", N),
    "nested substitutions nothing closes": fill("\\"$( ", N // 2) + "x" * (N // 2),
    "parens inside words": fill("a(", N),
    "parens after keywords": fill("then (", N),
}
shape = SHAPES[sys.argv[2]]
worst = 0
for read in (blank, unquoted):
    t = time.process_time()
    read(shape)
    worst = max(worst, time.process_time() - t)
print("%.2f" % worst)
"""
names = [l.split("\x22")[1] for l in CHILD.splitlines() if l.startswith("    \x22")]
for name in names:
    try:
        out = subprocess.run([sys.executable, "-c", CHILD, sys.argv[1], name], capture_output=True, text=True, timeout=20).stdout.strip()
        verdict = "ok" if out and float(out) < 2 else "took %ss" % (out or "an error")
    except subprocess.TimeoutExpired:
        verdict = "took past 20s"
    print("%s|%s" % (verdict, name))' "$ROOT/hooks" > timed-shapes
while IFS='|' read -r verdict name; do
  if [ "$verdict" = ok ]; then
    echo "PASS: reader reads $name within two seconds"
  else
    echo "FAIL: reader reads $name within two seconds ($verdict)"
    fails=$((fails+1))
  fi
done < timed-shapes
if [ "$(wc -l < timed-shapes)" -ne 10 ]; then
  echo "FAIL: reader's timed shapes all ran (got $(wc -l < timed-shapes) of 10)"
  fails=$((fails+1))
fi
reads "reader takes a hash inside a braced expansion for no comment" code 'git commit' <<'CMD'
echo ${x:- #}; git commit -m y
CMD
reads "reader reads a comment after a braced expansion" comment 'git push' <<'CMD'
echo ${a} # git push
CMD
reads "reader takes a hash after an escaped space for part of the word" code 'git commit' <<'CMD'
echo a\ #b; git commit -m y
CMD
reads "reader joins a hash to the word a line continuation carries on" code 'git push' <<'CMD'
echo foo\
#bar; git push
CMD
reads "reader reads a comment after a spaced line continuation" comment 'git push' <<'CMD'
ls \
# git push
CMD
reads "reader joins a hash to a word two line continuations carry on" code 'git push' <<'CMD'
echo a\
\
#c; git push
CMD
reads "reader takes a hash inside a quoted substitution after an escaped space for part of the word" code 'git push' <<'CMD'
="$(echo a\ #b)"; git push
case $x in a) echo "yes";; esac
CMD
reads "reader reads a comment after a line continuation that starts a word inside a quoted substitution" text 'git push' <<'CMD'
="$(echo a \
#b
)"; echo "git push"
CMD
reads "reader keeps a braced expansion open past a brace inside its backticks" code 'git push' <<'CMD'
echo ${x:-`echo }` #} ; git push
CMD
reads "reader closes a braced expansion past a brace inside its backticks" comment 'git push' <<'CMD'
echo ${x:-`echo }`} # git push
CMD
reads "reader keeps a braced expansion open past a brace inside its substitution" code 'git push' <<'CMD'
echo ${x:-$(echo }) #c}; git push
CMD
reads "reader closes a braced expansion past a brace inside its substitution" comment 'git push' <<'CMD'
echo ${x:-$(echo })} # git push
CMD
reads "reader closes braces at a case pattern's brace inside their substitution (known limit)" comment 'git push' <<'CMD'
echo ${x:-$(case a in a) echo };; esac) #c}; git push
CMD
reads "reader reads a comment after backticks that hold a braced expansion" comment 'git push' <<'CMD'
v=`echo ${x}` # git push
CMD
reads "reader ends a comment at the backtick closing its substitution" code 'git push' <<'CMD'
v=`date #now`; git push
CMD
reads "reader runs a comment past backticks once they are closed" comment 'git push' <<'CMD'
v=`date` # run `git push` later
CMD
reads "reader ends a comment in open backticks at its line's end" comment 'git push' <<'CMD'
v=`date # git push
`
CMD
reads "reader takes a hash in a pattern's parenthesis for no comment" code 'git push' <<'CMD'
[[ $l =~ ^(#|//) ]] && git push
CMD
reads "reader takes a hash after a bar in a pattern's group for no comment" code 'git push' <<'CMD'
if [[ $line =~ ^(//|#) ]]; then echo c; else git push; fi
CMD
reads "reader takes a hash in a group after a class for no comment" code 'git push' <<'CMD'
[[ $line =~ ^[[:space:]]*(//|#) ]] || git push
CMD
reads "reader takes a hash opening a spaced pattern group for no comment" code 'git push' <<'CMD'
[[ ! $l =~ (#) ]] && git push
CMD
reads "reader takes a hash in a nested pattern group for no comment" code 'git push' <<'CMD'
[[ $l =~ ^((#)|x) ]] || git push
CMD
reads "reader takes a hash after a bar at a pattern's top level for no comment" code 'git push' <<'CMD'
[[ $l =~ a|#b ]] || git push
CMD
reads "reader takes a hash inside an arithmetic command for no comment" code 'git push' <<'CMD'
(( y = x #z )) ; git push
CMD
reads "reader takes a hash after a glob group's parenthesis for no comment" code 'git push' <<'CMD'
ls (#i)readme* 2>/dev/null; git push
CMD
reads "reader keeps a string open past a hash in a pattern's group" text 'git push' <<'CMD'
[[ $l =~ ^(//|#) ]] || echo "skip
git push
later"
CMD
reads "reader keeps a string open past a hash in an arithmetic command" text 'git push' <<'CMD'
(( y = x #z )) ; echo 'a
git push
b'
CMD
reads "reader takes a hash in a pattern's group inside a quoted substitution for no comment" code 'git push' <<'CMD'
="$([[ $l =~ (#) ]] && echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash in an arithmetic command inside a quoted substitution for no comment" code 'git push' <<'CMD'
="$( (( y = 1 #z )); echo 'a"b')"; git push; echo "c"
CMD
reads "reader reads a comment between a pattern and its brackets' end" comment 'git push' <<'CMD'
[[ $l =~ a #b; git push
]]
CMD
reads "reader reads a comment after an arithmetic command" comment 'git push' <<'CMD'
(( x++ )) # git push
CMD
reads "reader reads a comment inside double brackets" comment 'git push' <<'CMD'
[[ -n $x # git push
]]
CMD
reads "reader reads a comment after a keyword's subshell parenthesis" comment 'git push' <<'CMD'
if true; then (# git push
ls); fi
CMD
reads "reader shows an act after an extglob negation holding a hash, though it takes it for a comment" comment 'git push' <<'CMD'
shopt -s extglob
ls !(#*) 2>/dev/null; git push
CMD
reads "reader shows an act after a pattern's extglob negation holding a hash, though it takes it for a comment" comment 'git push' <<'CMD'
[[ $f == !(#*) ]] && git push
CMD
reads "reader shows an act after an extglob negation whose alternative holds a hash, though it takes it for a comment" comment 'git push' <<'CMD'
shopt -s extglob
rm -f -- !(*.md|#*#) 2>/dev/null; git push
CMD
reads "reader shows an act after a regex group holding a hash behind a bar, though it takes it for a comment" comment 'git push' <<'CMD'
[[ $v =~ ^(v[0-9]+)|(release #[0-9]+)$ ]] || git push
CMD
reads "reader shows an act after a hash behind a regex group holding a space, though it takes it for a comment" comment 'git push' <<'CMD'
[[ $l =~ ^a|(b c)|#d ]] || git push
CMD
reads "reader shows an act after a glob flag behind a case pattern, though it takes it for a comment" comment 'git push' <<'CMD'
setopt extendedglob
case b in a) echo 1;; (#i)b) git push;; esac
CMD
reads "reader shows an act after a glob flag on a continued line, though it takes it for a comment" comment 'git push' <<'CMD'
ls \
(#i)readme* 2>/dev/null; git push
CMD
reads "reader shows an act after backticks past an array comment holding a backtick, though it takes it for a comment" comment 'git push' <<'CMD'
arr=(a # tick `
)
=`echo b # c`; git push
CMD
reads "reader hides an act after a quoted substitution whose pattern holds a hash (known limit)" text 'git push' <<'CMD'
="$([[ $l =~ ^//|# ]] && echo y)"; git push
case $x in y) echo "yes";; esac
CMD
reads "reader hides an act after a quoted substitution whose braces hold a quoted brace (known limit)" text 'git push' <<'CMD'
="$(echo ${y:-'}'})"; git push; echo don\'t; case $x in y) echo "q";; esac
CMD
reads "reader hides an act after an array comment holding an apostrophe (known limit)" text 'git push' <<'CMD'
files=(
  a.txt  # don't include b
  c.txt
)
git push
echo 'done'
CMD
reads "reader hides an act on a heredoc opener's continued line (known limit)" text 'git push' <<'CMD'
cat <<EOF \
&& git push
body
EOF
CMD
# A `!(` is a pattern as an argument and a negated subshell as a command, so a fix
# for the first two rows that drops the third hides an act past a real comment.
reads "reader hides an act after a quoted substitution whose negated pattern holds a hash (known limit)" text 'git push' <<'CMD'
="$(ls -d !(*.md|#*#))"
git push
case a in a) ;; esac
case a in a) ;; esac
echo "ok"
CMD
reads "reader hides an act between a negated pattern holding a hash and a later string (known limit)" text 'git push' <<'CMD'
ls !(#*) "first
second"
git push
echo "ok"
CMD
reads "reader shows an act after a quoted substitution whose negated subshell holds a comment" code 'git push' <<'CMD'
="$(if !(grep -q a f # (see
); then echo y; fi)"
git push
echo ")" "ok"
CMD
# A glob group, and zsh's ## character code in arithmetic, read as zsh reads
# them, the shell sessions here run in; bash rejects those lines.
reads "reader reads a comment inside a process substitution" comment 'git push' <<'CMD'
cat <(# git push
ls)
CMD
reads "reader reads a comment after a subshell paren on a new line" comment 'git push' <<'CMD'
ls
(# git push
ls)
CMD
reads "reader reads a comment after a subshell paren behind an ampersand" comment 'git push' <<'CMD'
ls &(# git push
ls)
CMD
reads "reader reads a comment after a subshell paren behind a pipe" comment 'git push' <<'CMD'
ls |(# git push
cat)
CMD
reads "reader reads a comment after a subshell paren inside a subshell" comment 'git push' <<'CMD'
( (# git push
ls) )
CMD
reads "reader takes a keyword's tail for no keyword" code 'git push' <<'CMD'
ls xuntil (#i)readme*; git push
CMD
reads "reader reads a comment after a five-letter keyword's subshell paren" comment 'git push' <<'CMD'
until (# git push
true); do :; done
CMD
reads "reader takes a hash after a pattern's group holding a space for no comment" code 'git push' <<'CMD'
[[ $l =~ (a b)|#c ]] || git push
CMD
reads "reader takes a hash after alternated groups in an arithmetic command for no comment" code 'git push' <<'CMD'
(( (1) | (2) #c )); git push
CMD
reads "reader takes a hash after a bar in a glob group for no comment" code 'git push' <<'CMD'
ls (a|#b)*; git push
CMD
reads "reader reads a comment after a word ending in the pattern operator" comment 'git push' <<'CMD'
echo a=~ b|# git push
cat
CMD
reads "reader reads a comment after a braced expansion inside a subshell" comment 'git push' <<'CMD'
(echo ${x} # git push
ls)
CMD
reads "reader takes a hash in quoted arithmetic for no comment" code 'git push' <<'CMD'
="$(( ##a )) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash past a paren in quoted arithmetic for no comment" code 'git push' <<'CMD'
="$(( (1) + ##a )) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash past alternated groups in quoted arithmetic for no comment" code 'git push' <<'CMD'
="$(( ( ##a ) )) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash in a glob group in a quoted substitution for no comment" code 'git push' <<'CMD'
="$(ls (a|#b)*) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash past a quoted paren in a glob group in a quoted substitution for no comment" code 'git push' <<'CMD'
="$(ls (a|')'|#b)*) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader takes a hash past an ANSI-C quoted paren in a glob group in a quoted substitution for no comment" code 'git push' <<'CMD'
="$(ls (a|$'\')'|#b)*) $(echo 'a"b')"; git push; echo "c"
CMD
reads "reader reads a comment after braces holding an arithmetic command inside a subshell" comment 'git push' <<'CMD'
(echo ${x:-$( ((1)) )} # git push
ls)
CMD
reads "reader reads a comment after braces holding arithmetic inside a subshell" comment 'git push' <<'CMD'
(echo ${x:-$((1))} # git push
ls)
CMD
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from shell_text import blank
print("gh pr create" in blank(sys.stdin.read())[0])' "$ROOT/hooks" <<'CMD'
[[ $l =~ ^(//|#) ]] || gh pr create --title "t" --body-file b.md
CMD
)
if [ "$got" = True ]; then
  echo "PASS: reader leaves a send after a pattern's hash among the words a hook parses"
else
  echo "FAIL: reader leaves a send after a pattern's hash among the words a hook parses (got $got)"
  fails=$((fails+1))
fi
# shellcheck disable=SC2016  # the command under test spells a pattern for the hook to read
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' \
  '[[ $l =~ ^(//|#) ]] || cmux send --surface s1 "claude"' > cmd.json
out=$("$PY" "$MODEL_HOOK" < cmd.json)
contains "model hook reads a start after a pattern's hash" "$out" "named no model"
got=$("$PY" -c 'import os, sys
sys.path.insert(0, sys.argv[1])
from review_findings import shell_writes
print([os.path.basename(os.path.dirname(w[0])) for w in shell_writes(sys.stdin.read(), "/", {})])' "$ROOT/hooks" <<'CMD'
D=/real
[[ $l =~ ^(//|#) ]] || D=/second
echo hi > $D/f.md
CMD
)
if [ "$got" = "[]" ]; then
  echo "PASS: a write's path is left unsettled by an assignment after a pattern's hash"
else
  echo "FAIL: a write's path is left unsettled by an assignment after a pattern's hash (got $got)"
  fails=$((fails+1))
fi
reads "reader reads a comment after a subshell's parenthesis" comment 'git push' <<'CMD'
(# git push
)
CMD
reads "reader reads a comment after a substitution's parenthesis" comment 'git push' <<'CMD'
=$(# git push
)
CMD
reads "reader reads a comment after a tab" comment 'git push' <<'CMD'
ls	# git push
CMD
reads "reader reads a comment after an ampersand" comment 'git push' <<'CMD'
ls &# git push
CMD
reads "reader reads a comment after a pipe" comment 'git push' <<'CMD'
ls |# git push
CMD
reads "reader ends a quoted heredoc tag at its own quote, not at a line holding its start" text 'git push' <<'CMD'
cat <<"EOF"
E
git push
EOF
CMD
reads "reader reads an ANSI-C quote inside quoted backticks as one string" text 'git push' <<'CMD'
echo "`echo $'a\' " b'`"; echo "git push"
CMD
reads "reader reads an ANSI-C quote inside a quoted substitution as one string" text 'git push' <<'CMD'
echo "$(echo $'a\' " b')"; echo "git push"
CMD
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from shell_text import blank
print(blank(sys.stdin.read())[0].split())' "$ROOT/hooks" <<'CMD'
gh api x -f t="# k" # still red; will --watch
CMD
)
if [ "$got" = "['gh', 'api', 'x', '-f', 't=\"#', 'k\"', '#', 'still', 'red;', 'will', '--watch']" ]; then
  echo "PASS: reader leaves a comment among the words a hook parses"
else
  echo "FAIL: reader leaves a comment among the words a hook parses (got $got)"
  fails=$((fails+1))
fi
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cmux send --surface s1 "claude" # start it; don't wait
CMD
out=$("$PY" "$MODEL_HOOK" < cmd.json)
contains "model hook reads a start followed by a comment holding a separator and an apostrophe" "$out" "named no model"
# shellcheck disable=SC2016  # the command under test spells a pattern for the hook to read
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' \
  '[[ $f == !(#*) ]] && cmux send --surface s1 "claude"' > cmd.json
out=$("$PY" "$MODEL_HOOK" < cmd.json)
contains "model hook reads a start after an extglob negation holding a hash" "$out" "named no model"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cmux send --surface s1 "claude" # don't wait
CMD
out=$("$PY" "$MODEL_HOOK" < cmd.json)
contains "model hook reads a start a comment holding an apostrophe follows" "$out" "named no model"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
="$([[ $l =~ ^//|# ]] && echo y)"; cmux send --surface s1 "claude"
case $x in y) echo "yes";; esac
CMD
out=$("$PY" "$MODEL_HOOK" < cmd.json)
empty "model hook misses a start after a quoted substitution whose pattern holds a hash (known limit)" "$out"
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
="$(ls -d !(*.md|#*#))"
cmux send --surface s1 "claude"
case a in a) ;; esac
case a in a) ;; esac
echo "ok"
CMD
out=$("$PY" "$MODEL_HOOK" < cmd.json)
empty "model hook misses a start after a quoted substitution whose negated pattern holds a hash (known limit)" "$out"
got=$("$PY" -c 'import os, sys
sys.path.insert(0, sys.argv[1])
from review_findings import shell_writes
print([os.path.basename(os.path.dirname(w[0])) for w in shell_writes(sys.stdin.read(), "/", {})])' "$ROOT/hooks" <<'CMD'
D=/real
# fallback: x || D=/fromcomment
echo hi > $D/f.md
CMD
)
if [ "$got" = "[]" ]; then
  echo "PASS: a write after an assignment a comment names is unsettled, as at base (known limit)"
else
  echo "FAIL: a write after an assignment a comment names is unsettled, as at base (known limit) (got $got)"
  fails=$((fails+1))
fi

written() { # $1 = description, $2 = the names of the files read as written; the command on stdin
  got=$("$PY" -c 'import os, sys
sys.path.insert(0, sys.argv[1])
from review_findings import shell_writes
print(" ".join(os.path.basename(w[0]) for w in shell_writes(sys.stdin.read(), "/", {})))' "$ROOT/hooks")
  if [ "$got" = "$2" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (got $got)"
    fails=$((fails+1))
  fi
}

written "a write named in a comment after a space is none" yes.md <<'CMD'
ls # cat > /d/no.md
echo y > /d/yes.md
CMD
written "a write named in a comment after a parenthesis is none" yes.md <<'CMD'
(# cat > /d/no.md
)
echo y > /d/yes.md
CMD
written "a write named in a comment after a semicolon is none" yes.md <<'CMD'
ls;# cat > /d/no.md
echo y > /d/yes.md
CMD
written "a write named in a comment after an ampersand is none" yes.md <<'CMD'
ls &# cat > /d/no.md
echo y > /d/yes.md
CMD
written "a write named in a comment after a pipe is none" yes.md <<'CMD'
ls |# cat > /d/no.md
cat > /d/yes.md
CMD
written "a hash inside a word opens no comment over a write" yes.md <<'CMD'
echo a#b > /d/yes.md
CMD
written "a comment after a semicolon leaves the semicolon ending its command" yes.md <<'CMD'
echo y | tee /d/yes.md;# note
CMD
"$PY" -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.stdin.read()}}))' > cmd.json <<'CMD'
cmux send --surface s1 "$(cat <<'EOF'
claude
EOF
)"
CMD
out=$("$PY" "$MODEL_HOOK" < cmd.json)
contains "model hook reads a start a heredoc inside the sent text holds" "$out" "named no model"
reads "reader reads a comment after a heredoc whose body holds an apostrophe" comment 'git push' <<'CMD'
cat <<EOF
it's
EOF
# git push '
CMD

reads "reader ends an empty heredoc at once, not at a later one's tag" code 'git push' <<'CMD'
cat > out <<'EOF'
EOF
git push
cat <<'EOF'

EOF
CMD
reads "reader takes the body of the heredoc after an empty one as text" text 'git push' <<'CMD'
cat > out <<EOF
EOF
cat <<EOF
git push
EOF
CMD
reads "reader takes a body that opens on a blank line as text" text 'git push' <<'CMD'
cat <<EOF

git push
EOF
CMD
got=$("$PY" -c 'import sys
sys.path.insert(0, sys.argv[1])
from shell_text import HEREDOC
print([HEREDOC.search(c).group("body") for c in ("cat <<EOF\none\ntwo\nEOF\n", "cat <<EOF\nEOF\n")])' "$ROOT/hooks")
if [ "$got" = "['one\\ntwo', '']" ]; then
  echo "PASS: a heredoc body ends before its terminator's line break, an empty one is empty"
else
  echo "FAIL: a heredoc body ends before its terminator's line break, an empty one is empty (got $got)"
  fails=$((fails+1))
fi

reads "reader takes a heredoc whose tag a space precedes as text" text 'git push' <<'CMD'
cat << EOF
git push
EOF
CMD
reads "reader takes a heredoc with a double-quoted tag before a quoted redirect as text" text 'git push' <<'CMD'
cat <<"EOF" >"out"
git push
EOF
CMD
reads "reader takes a heredoc with a single-quoted tag before a quoted redirect as text" text 'git push' <<'CMD'
cat <<'EOF' >'out'
git push
EOF
CMD
reads "reader reads a comment after a subshell paren on the line after a heredoc" comment 'git push' <<'CMD'
cat <<EOF

EOF
(# git push
ls)
CMD
reads "reader takes an opener inside a heredoc's body for no heredoc" code 'git push' <<'CMD'
cat <<EOF
use <<END here
EOF
git push
END
CMD
# A hook searches one command for heredocs once per redirect it reads; the
# reader indexes a command's lines once for all of those searches, so a
# command of thousands of redirects stays well inside a hook's ten seconds.
got=$("$PY" -c 'import sys, time
sys.path.insert(0, sys.argv[1])
from review_findings import shell_writes
command = ">a\n" * 6600 + "echo x > out.md\n"
started = time.process_time()
shell_writes(command, "/", {"HOME": "/h"})
print("%.2f" % (time.process_time() - started))' "$ROOT/hooks")
if awk -v t="$got" 'BEGIN { exit !(t < 5) }'; then
  echo "PASS: a write read past 6,600 redirects takes under five seconds"
else
  echo "FAIL: a write read past 6,600 redirects takes under five seconds (took $got s)"
  fails=$((fails+1))
fi
reads "reader takes a here-string for no heredoc" code 'git push' <<'CMD'
read -r x <<<word
git push
word
CMD


echo
UNWATCHED_HOOK="$ROOT/hooks/delegate-unwatched.py"

# 20e. Delegate-unwatched hook: a session that started another and stops with
#      no wait armed on it is told once that nothing will wake it. $1 = the
#      transcript's records, Python source for a list built from S(cmd) a shell
#      call (error=True a refused one, text= its answer), A(input, text) the
#      app's start tool, B(cmd, task) a background shell call, D(task) the
#      notice that it ended, X(cmd) a shell call, T() the end of a turn,
#      side() a subagent's start, H(keys) the hook's own line already injected.
#      $3 = a file of further names those records use.
#      $2 = the payload's own fields, Python source for a dict.
unwatched_run() {
  "$PY" -c 'import json, sys
n = [0]
def call(name, inp, text, error=False, **extra):
    n[0] += 1
    u = "toolu_%03d" % n[0]
    return [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": u, "name": name, "input": inp}]}, **extra},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": u, "content": text, "is_error": error}]}, **extra}]
def S(cmd, text="OK", **kw): return call("Bash", {"command": cmd}, text, **kw)
def X(cmd): return call("Bash", {"command": cmd}, "OK")
def B(cmd, task="bg1"): return call("Bash", {"command": cmd, "run_in_background": True}, "Command running in background with ID: %s. Output is being written" % task)
def D(task): return [{"type": "queue-operation", "operation": "enqueue", "content": "<task-notification>\n<task-id>%s</task-id>\n<status>completed</status>\n</task-notification>" % task}]
def A(inp, text): return call("mcp__ccd_session__start_session", inp, text)
def T(): return [{"type": "system", "subtype": "turn_duration", "durationMs": 5}]
def H(keys): return [{"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["delivery-skills delegate watch: this session started another session (" + keys + ")"]}}]
def side(): return [dict(r, isSidechain=True) for r in S("cmux send --workspace workspace:99 \"claude -n ghost\" && cmux send-key --workspace workspace:99 enter")]
exec(open(sys.argv[4]).read())
records = [r for part in eval(sys.argv[1]) for r in part]
with open(sys.argv[2], "w") as fh:
    for r in records:
        fh.write(json.dumps(r) + "\n")
print(json.dumps({"hook_event_name": "Stop", "transcript_path": sys.argv[2], **eval(sys.argv[3])}))' \
    "$1" "$WORK/unwatched.jsonl" "${2:-dict()}" "${3:-/dev/null}" | "$PY" "$UNWATCHED_HOOK"
}
START_A='S("cmux send --workspace workspace:11 \"claude --model m -n child-a\" && cmux send-key --workspace workspace:11 enter")'
printf '' | "$PY" "$UNWATCHED_HOOK" >/dev/null 2>&1
check "unwatched hook fails open on empty stdin" 0 $?
out=$(printf '{"hook_event_name":"Stop"}' | "$PY" "$UNWATCHED_HOOK")
empty "unwatched hook stays silent where the harness names no transcript" "$out"
out=$(unwatched_run "[$START_A, T()]")
contains "unwatched hook names the child a stop leaves with no wait" "$out" "\`child-a\`"
msg=$(printf '%s' "$out" | "$PY" -c 'import json,sys; o = json.load(sys.stdin)["hookSpecificOutput"]; print(o["hookEventName"], o["additionalContext"])' 2>/dev/null)
check "unwatched hook hands its line as the Stop hook's additional context" 0 $?
contains "unwatched hook's context is a Stop hook's" "$msg" "Stop delivery-skills delegate watch"
contains "unwatched hook says nothing woke the session" "$msg" "nothing wakes this session"
contains "unwatched hook leaves a hand-over a way out" "$msg" "hands the work to a successor"
out=$(unwatched_run "[$START_A, B('while :; do sleep 9; done'), T()]")
empty "unwatched hook stays silent while a background wait is armed" "$out"
out=$(unwatched_run "[$START_A, B('while :; do sleep 9; done'), D('bg1'), T()]")
contains "unwatched hook speaks once the wait has ended" "$out" "\`child-a\`"
out=$(unwatched_run "[$START_A, X('cmux send --workspace workspace:11 \"/exit\" && cmux send-key --workspace workspace:11 enter'), T()]")
empty "unwatched hook stays silent after the child is exited" "$out"
out=$(unwatched_run "[S('B=11111111-2222-4333-8444-555555555555; cmux send --workspace \$B \"claude --model m -n child-b\" && cmux send-key --workspace \$B enter'), T()]")
contains "unwatched hook names a child whose pane is a variable" "$out" "\`child-b\`"
out=$(unwatched_run "[S('B=11111111-2222-4333-8444-555555555555; C=66666666-7777-4888-8999-000000000000; cmux send --workspace \$B \"claude --model m -n child-b\"; cmux send --workspace \$C \"claude --model m -n child-c\"'), X('cmux send --workspace 11111111-2222-4333-8444-555555555555 /exit'), T()]")
contains "unwatched hook keeps a child whose sibling was exited" "$out" "\`child-c\`"
lacks "unwatched hook drops the child that was exited by its id" "$out" "\`child-b\`"
out=$(unwatched_run "[$START_A, X('cmux workspace close workspace:11'), T()]")
empty "unwatched hook stays silent after the child's workspace is closed with the canonical verb" "$out"
out=$(unwatched_run "[$START_A, X('cmux close-workspace --workspace 11'), T()]")
empty "unwatched hook reads a closed workspace given as a bare number" "$out"
out=$(unwatched_run "[$START_A, X('cmux close-workspace --workspace workspace:12'), T()]")
contains "unwatched hook keeps a child when another workspace is closed" "$out" "\`child-a\`"
out=$(unwatched_run "[$START_A, S('cmux workspace close workspace:11', text='Exit code 1: confirmation_required', error=True), T()]")
contains "unwatched hook keeps a child whose close failed" "$out" "\`child-a\`"
out=$(unwatched_run "[$START_A, S('cmux send --workspace workspace:11 \"/exit\" && cmux read-screen --workspace workspace:11 | grep zzz', text='Exit code 1\nOK surface:5 workspace:11', error=True), T()]")
empty "unwatched hook counts a close its answer confirms though a later part of the call failed" "$out"
out=$(unwatched_run "[$START_A, X('cmux read-screen --workspace workspace:11 | grep /exit'), T()]")
contains "unwatched hook does not read a closing word inside a read as a close" "$out" "\`child-a\`"
out=$(unwatched_run "[$START_A, X('cmux send --workspace workspace:12 \"brief: do not type /exit\"'), T()]")
contains "unwatched hook does not read an exit word in another pane's brief as a close" "$out" "\`child-a\`"
out=$(unwatched_run "[B('cmux send --workspace workspace:11 \"claude --model m -n child-a\" && cmux send-key --workspace workspace:11 enter', 'bg9'), D('bg9'), T()]")
contains "unwatched hook counts a start run in a background shell call" "$out" "\`child-a\`"
out=$(unwatched_run "[S('cmux send --workspace workspace:11 \"claude --model m -n lane/c\"'), T(), H('\`lane/c\`'), T()]")
empty "unwatched hook reads back a label that holds a slash" "$out"
# shellcheck disable=SC2016  # the pane variable is spelled for the hook to read
START_Q='S("A=11111111-2222-4333-8444-555555555555; cmux send --workspace $A \"claude --model m --append \\\"x y\\\" -n child-q\" && cmux send-key --workspace $A enter", text="OK workspace:77")'
# shellcheck disable=SC2016  # the pane variable is spelled for the hook to read
CLOSE_Q='X("A=11111111-2222-4333-8444-555555555555; cmux send --workspace $A \"/exit\"")'
out=$(unwatched_run "[$START_Q, $CLOSE_Q, T()]")
empty "unwatched hook reads the pane of a start whose text holds quotes, closed by the id its variable holds" "$out"
out=$(unwatched_run "[$START_Q, T()]")
contains "unwatched hook still names that child while it is open" "$out" "\`child-q\`"
out=$(unwatched_run "[S('cmux send --surface s1 \"claude --model m -n child-a see workspace:50\"', text='OK workspace:11'), X('cmux workspace close workspace:50'), T()]")
contains "unwatched hook takes the pane a start was typed into from its answer, not from its brief" "$out" "\`child-a\`"
out=$(unwatched_run "[S('cmux send --workspace workspace:11 \"claude --model m\"', text='OK workspace:11'), T()]")
contains "unwatched hook names an unnamed start by its workspace" "$out" "\`11\`"
out=$(unwatched_run "[S('cmux send --workspace workspace:11 \"claude --model m -n child-a\"; grep -q nothing /dev/null', text='Exit code 1', error=True), T()]")
contains "unwatched hook counts a start whose shell call ended non-zero" "$out" "\`child-a\`"
out=$(unwatched_run "[S('cmux send --workspace workspace:11 \"claude -n child-a\"', text='Hook denied this call', error=True), T()]")
empty "unwatched hook does not count a start a hook refused" "$out"
out=$(unwatched_run "[S('cmux send --workspace workspace:11 \"claude -p hello\"'), T()]")
empty "unwatched hook does not count a headless run" "$out"
LAUNCH='S("cmux new-workspace --name child-l --command \"launch-claude sonnet high -- \\\"brief\\\"\"", text="OK workspace:11")'
out=$(unwatched_run "[$LAUNCH, T()]")
empty "unwatched hook does not take an unnamed launcher for a session" "$out"
out=$(DELIVERY_SKILLS_SESSION_LAUNCHERS="other-tool launch-claude" unwatched_run "[$LAUNCH, T()]")
contains "unwatched hook counts a start through a launcher the user named" "$out" "\`11\`"
out=$(DELIVERY_SKILLS_SESSION_LAUNCHERS="launch-claude" unwatched_run "[S('cmux send --workspace workspace:11 \"launch-claude-helper x\"'), T()]")
empty "unwatched hook matches a launcher by its whole name" "$out"
out=$(DELIVERY_SKILLS_SESSION_LAUNCHERS="launch-claude" unwatched_run "[$LAUNCH, B('wait-delegate.py --silence 600'), T()]")
empty "unwatched hook stays silent when a launcher's child has a wait armed" "$out"
out=$(unwatched_run "[side(), T()]")
empty "unwatched hook does not count a subagent's start" "$out"
out=$(unwatched_run "[$START_A, T(), H('\`child-a\`'), T()]")
empty "unwatched hook names a child once" "$out"
out=$(unwatched_run "[$START_A, T()]" "{'stop_hook_active': True}")
empty "unwatched hook leaves the stop its own line caused" "$out"
APP='{"initiation":"user_asked","title":"t","prompt":"p","model":"m"}'
out=$(unwatched_run "[A($APP, 'Started session \"t\" (session_id: local_aa-11, name: t). It runs on its own; you get a note here when its turn ends.'), T()]")
empty "unwatched hook leaves a session the app reports on" "$out"
out=$(unwatched_run "[A($APP, 'Started session \"t\" (session_id: local_aa-11, name: t). It runs on its own.'), T()]")
contains "unwatched hook names an app session nothing reports on" "$out" "\`local_aa-11\`"
out=$(unwatched_run "[A({'initiation':'own_initiative','title':'t','prompt':'p'}, 'Proposed \"t\" (task_id: task_1). The user sees a card'), T()]")
empty "unwatched hook does not count a proposal card" "$out"
# The multiplexer's MCP tool and its agent commands. Ids are the shapes its
# results carry: W and X are workspaces, TW and TX their terminals, C and D
# chats. START and TWO are scripts that start a worker and two in a loop, NEW
# starts a chat, SEND and WRITE give work or type to one that runs, CLOSE ends
# one, WATCH and BG arm the multiplexer's own waits, SH is a shell call.
cat > "$WORK/unwatched_calls.py" <<'PY'
W, TW, X, TX = "ws_" + "a1" * 16, "term_" + "a2" * 16, "ws_" + "b1" * 16, "term_" + "b2" * 16
C, D = "0a1b2c3d-0000-7000-8000-00000000000c", "0a1b2c4e-0000-7000-8000-00000000000d"
CREATE = 'const w = await cmux.workspace_create({name: "worker-a", cwd: "/w"}); const v = w.value;'
TYPED = CREATE + ' await cmux.terminal_input_write({terminal: v.terminal_id, text: "launch-claude sonnet high -- \\"go\\"\\n"}); return v;'
LOOP = ('for (const n of ["1", "2"]) { const r = await cmux.workspace_create({name: `worker-${n}`});'
        ' await cmux.terminal_input_write({terminal: r.value.terminal_id, text: `launch-claude sonnet -- "be ${n}"\\n`}); out[n] = r.value; } return out;')
BY_TAB = 'const l = await cmux.tab_list({}); const t = l.items.find(x => x.name === "worker-a"); await cmux.tab_close({tab: t.id});'

def M(script, result=None, log="", **kw):
    ran = [{"name": w.strip("!"), "ok": w[-1] != "!"} for w in log.split()]
    return call("mcp__cmux__cmux_exec", {"script": script}, json.dumps({"call_log": ran, "calls": len(ran), "logs": [], "result": result}), **kw)
def P(text): return [{"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}]
def SH(cmd, text="OK"): return call("Bash", {"command": cmd}, text)
def PANE(ws, term): return {"workspace_id": ws, "terminal_id": term, "tab_id": "tab_" + ws[3:]}
def CHAT(chat, ws): return {"result": {"chat": chat, "workspace": ws, "tab": "tab_" + ws[3:]}}
def START(**kw): return M(TYPED, PANE(W, TW), "workspace_create terminal_input_write", **kw)
def PANE_FIRST(): return M(CREATE + " return v;", PANE(W, TW), "workspace_create")
def NEW(): return M('return await cmux.agents_chat_new({name: "worker-c", model: "opus", prompt: "p"});', CHAT(C, X), "agents_chat_new")
def TWO(log="workspace_create terminal_input_write workspace_create terminal_input_write"):
    return M(LOOP, {"1": PANE(W, TW), "2": PANE(X, TX)}, log)
def SEND(target, verb="agents_chat_send"):
    return M('await cmux.%s({target: "%s", text: "Carry the request to its merge, then report."});' % (verb, target), None, verb)
def WRITE(text, term=TX): return M("await cmux.terminal_input_write({terminal: \"%s\", text: %s});" % (term, json.dumps(text)), None, "terminal_input_write")
def CLOSE(what, verb="workspace_close", key="workspace", log=None): return M('await cmux.%s({%s: "%s"});' % (verb, key, what), None, log or verb)
def WATCH(when='every: "20m"'):
    return M("return await cmux.acpmux_watch_add({%s, prompt: \"look\"});" % when, {"id": D, "active": True}, "acpmux_watch_add")
def BG(): return M('return await cmux.acpmux_bg_start({command: "wait-delegate.py"});', {"id": "bg-0c1d2e3f4a5b", "status": "running"}, "acpmux_bg_start")
def CHAT_NEW(): return SH('cmux agents chat new --model opus --name worker-n -- "p"', json.dumps({"action": "chat.new", **CHAT(C, W)}))
def CHATS(ids, tail, log="agents_chat_new agents_chat_new"):
    return M('const a = await cmux.agents_chat_new({name: "wa", model: "opus", prompt: "p"}); const b = await cmux.agents_chat_new({name: "wb", model: "opus", prompt: "p"}); return ' + tail + ";", ids, log)
def NEXT(tail, result): return M('const r = await cmux.agents_chat_new({name: "next-one", model: "opus", prompt: "p"}); return ' + tail + ";", result, "agents_chat_new")
def ARCHIVE(chat): return CLOSE(chat, "app_agent_archive_chat", "target")
def PAIR(flag="--name"):
    return SH('cmux agents chat new --model m %s wa -- p; cmux agents chat new --model m %s wb -- p' % (flag, flag), json.dumps(CHAT(C, W)) + "\n" + json.dumps(CHAT(D, X)))
def AGENT_NEW(): return SH('cmux agent new --name worker-n --harness-from 0a1b2c3d -d "p"', "created worker-n (0b1c2d3e)")
PY
mcp_run() { # $1 = the records, the names above in scope
  DELIVERY_SKILLS_SESSION_LAUNCHERS=launch-claude unwatched_run "$1" "dict()" "$WORK/unwatched_calls.py"
}
speaks() { contains "unwatched hook $1" "$(mcp_run "$2")" "\`$3\`"; }
quiet() { empty "unwatched hook $1" "$(mcp_run "$2")"; }
speaks "names a launcher's child typed through the MCP tool" "[START(), T()]" worker-a
speaks "names a chat started through the MCP tool" "[NEW(), T()]" worker-c
quiet "stays silent on an MCP start with a background wait armed" "[START(), B('wait-delegate.py'), T()]"
quiet "stays silent on an MCP start with the multiplexer's repeating watch armed" "[START(), WATCH(), T()]"
speaks "speaks once that watch is removed" "[START(), WATCH(), CLOSE(D, 'acpmux_watch_rm', 'id'), T()]" worker-a
speaks "speaks once a watch that wakes once has woken" "[START(), WATCH('at: \"+30m\"'), P('acpmux watch ' + D + ' (time, due now):\nlook'), T()]" worker-a
quiet "keeps a repeating watch armed after it woke" "[START(), WATCH(), P('acpmux watch ' + D + ' (time, due now):\nlook'), T()]"
quiet "stays silent while the multiplexer's background command runs" "[START(), BG(), T()]"
speaks "speaks once that command's notice came" "[START(), BG(), P('[notice from acpmux] Background command finished: x (exit 0)\nTask bg-0c1d2e3f4a5b: x'), T()]" worker-a
speaks "takes a wait inside the call for no wait" "[M(TYPED.replace('return v;', 'await cmux.terminal_wait({terminal: v.terminal_id, pattern: \"x\"}); return v;'), PANE(W, TW), 'workspace_create terminal_input_write terminal_wait'), T()]" worker-a
quiet "takes a workspace that runs a server for no child" "[M('return (await cmux.workspace_create({name: \"server\", shell: \"sh /w/launch-server.sh\"})).value;', PANE(W, TW), 'workspace_create'), T()]"
quiet "takes a server's command typed into a new workspace for no child" "[M(CREATE + ' await cmux.terminal_input_write({terminal: v.terminal_id, text: \"sh /w/launch-server.sh\\\\n\"}); return v;', PANE(W, TW), 'workspace_create terminal_input_write'), T()]"
quiet "takes a script that only reads screens for no child" "[M('return (await cmux.terminal_screen_read({terminal: \"' + TW + '\"})).text;', 'launch-claude', 'terminal_screen_read'), T()]"
out=$(mcp_run "[TWO(), T()]")
contains "unwatched hook counts both workers a loop starts" "$out" "2 sessions (\`worker-1\`, \`worker-2\`)"
out=$(mcp_run "[TWO(), CLOSE(W), T()]")
lacks "unwatched hook drops the loop's worker that was closed" "$out" "\`worker-1\`"
contains "unwatched hook keeps the loop's worker that was not" "$out" "\`worker-2\`"
out=$(mcp_run "[TWO('workspace_create terminal_input_write workspace_create!'), T()]")
lacks "unwatched hook does not count a loop's worker whose start never ran" "$out" "\`worker-2\`"
contains "unwatched hook counts the one whose start ran" "$out" "\`worker-1\`"
quiet "does not count a start behind a create that failed" "[M(TYPED, {'err': 'no argument'}, 'workspace_create!'), T()]"
speaks "counts a start whose script failed after it" "[START(error=True), T()]" worker-a
quiet "does not count a script a hook refused" "[call('mcp__cmux__cmux_exec', {'script': TYPED}, 'Hook denied this call', True), T()]"
speaks "names a start typed into a pane an earlier call made" "[PANE_FIRST(), WRITE('launch-claude sonnet -- \"go\"\n', TW), T()]" worker-a
quiet "drops that start when its workspace is closed" "[PANE_FIRST(), WRITE('launch-claude sonnet -- \"go\"\n', TW), CLOSE(W), T()]"
quiet "drops an MCP child closed by its workspace" "[START(), CLOSE(W), T()]"
quiet "drops an MCP child closed by a short id" "[START(), CLOSE(W[:11]), T()]"
quiet "drops an MCP child closed by its name" "[START(), CLOSE('worker-a'), T()]"
quiet "drops an MCP child whose tab is closed" "[START(), CLOSE('tab_' + W[3:], 'tab_close', 'tab'), T()]"
quiet "drops an MCP child told to exit" "[START(), WRITE('/exit\n', TW), T()]"
quiet "drops a chat that was archived" "[NEW(), CLOSE('agent-chat:' + C, 'app_agent_archive_chat', 'target'), T()]"
quiet "drops an MCP child closed from the shell" "[START(), SH('cmux workspace close ' + W), T()]"
speaks "keeps an MCP child when another workspace is closed" "[START(), CLOSE(X), T()]" worker-a
speaks "keeps an MCP child whose close failed" "[START(), CLOSE(W, log='workspace_close!'), T()]" worker-a
speaks "keeps a child whose name another's begins with" "[START(), CLOSE('worker-a-2'), T()]" worker-a
quiet "drops a child started and closed in one script" "[M(TYPED.replace('return v;', 'await cmux.workspace_close({workspace: v.workspace_id});'), None, 'workspace_create terminal_input_write workspace_close'), T()]"
quiet "drops a child closed by the tab a script finds by its name" "[START(), M(BY_TAB, None, 'tab_list tab_close'), T()]"
out=$(mcp_run "[M(CREATE.replace('worker-a', 'server') + ' return v;', PANE(X, TX), 'workspace_create'), START(), T()]")
contains "unwatched hook names a child by its own pane where an earlier script made another at the same place" "$out" "\`worker-a\`"
lacks "unwatched hook never lends a child the earlier pane's name" "$out" "\`server\`"
speaks "names a start whose terminal is the second name of one declaration" "[M('const c = await cmux.workspace_create({name: \"worker-a\"}); const ws = c.value.workspace_id, term = c.value.terminal_id; await cmux.terminal_input_write({terminal: term, text: \"launch-claude sonnet\\\\n\"}); return {ws, term};', {'ws': W, 'term': TW}, 'workspace_create terminal_input_write'), T()]" worker-a
speaks "counts work sent to a session this one did not start" "[SEND(D), T()]" 0a1b2c4e-0000-7000-8000-00000000000d
speaks "counts work sent to a terminal's agent" "[SEND(TX, 'agents_terminal_send'), T()]" term_b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2
speaks "counts prose typed to a session in a terminal" "[WRITE('You are to carry the request to its merge.'), T()]" term_b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2
quiet "takes a command typed into a terminal for no work sent" "[WRITE('npm run dev -- --port 4000 --host all\n'), T()]"
quiet "takes a key typed into a terminal for no work sent" "[WRITE('\r'), T()]"
quiet "takes a message to the session its prompt names for a report" "[P('You are worker-a. Report to chat ' + D), SEND(D), T()]"
quiet "stays silent on work sent with a wait armed" "[SEND(D), B('wait-delegate.py'), T()]"
quiet "names a child it already named by its chat's id no second time" "[NEW(), T(), H('\`worker-c\`'), SEND(C), T()]"
quiet "takes a report sent from the shell for no child" "[SH('cmux agents chat send ' + D + ' -- \"worker-a: done\"'), T()]"
speaks "names a chat started from the shell" "[CHAT_NEW(), T()]" worker-n
quiet "drops that chat when the MCP tool closes its workspace" "[CHAT_NEW(), CLOSE(W), T()]"
quiet "stays silent on that chat with a wait armed" "[CHAT_NEW(), B('wait-delegate.py'), T()]"
quiet "drops a chat whose script gave its id alone" "[M('const r = await cmux.agents_chat_new({name: \"wa\", model: \"opus\", prompt: \"p\"}); return r.value.chat;', C, 'agents_chat_new'), ARCHIVE(C), T()]"
quiet "drops a child whose script only logged its workspace" "[call('mcp__cmux__cmux_exec', {'script': TYPED.replace('return v;', 'console.log(v.workspace_id);')}, json.dumps({'call_log': [{'name': 'workspace_create', 'ok': True}, {'name': 'terminal_input_write', 'ok': True}], 'logs': [W], 'result': None})), CLOSE(W), T()]"
for shape in '{"a": C, "b": D}|{a: a.value.chat, b: b.value.chat}' '[CHAT(C, W), CHAT(D, X)]|[a.value, b.value]' '{"a": CHAT(C, W), "b": CHAT(D, X)}|{a: a.value, b: b.value}'; do
  out=$(mcp_run "[CHATS(${shape%%|*}, '${shape#*|}'), ARCHIVE(C), T()]")
  contains "unwatched hook keeps the second of two chats a script gave as ${shape#*|}" "$out" "\`wb\`"
  lacks "unwatched hook drops the archived one a script gave as ${shape#*|}" "$out" "\`wa\`"
done
out=$(mcp_run "[CHATS(D, 'b.value.chat', 'agents_chat_new! agents_chat_new'), ARCHIVE(D), T()]")
empty "unwatched hook gives the one id a script returned to the chat that started" "$out"
out=$(mcp_run "[TWO(), M('const ws = {one: \"' + W + '\", two: \"' + X + '\"}; await cmux.workspace_close({workspace: ws.one});', None, 'workspace_close'), T()]")
contains "unwatched hook keeps the child whose id stands beside the closed one's" "$out" "\`worker-2\`"
lacks "unwatched hook drops the one a named field closes" "$out" "\`worker-1\`"
out=$(mcp_run "[M(LOOP.replace('out[n]', 'await cmux.terminal_input_write({terminal: r.value.terminal_id, text: \"\\\\r\"}); out[n]'), {'1': PANE(W, TW)}, 'workspace_create terminal_input_write terminal_input_write workspace_create terminal_input_write!'), T()]")
contains "unwatched hook reads the log of a loop turn by turn" "$out" "\`worker-1\`"
lacks "unwatched hook does not count the turn whose start failed" "$out" "\`worker-2\`"
out=$(mcp_run "[PAIR(), CLOSE(W), T()]")
contains "unwatched hook keeps the second of two chats one shell call started" "$out" "\`wb\`"
lacks "unwatched hook drops the first when its workspace is closed" "$out" "\`wa\`"
contains "unwatched hook counts two chats a shell call started unnamed" "$(mcp_run "[PAIR('--cwd'), T()]")" "2 sessions"
quiet "takes a query typed into a terminal for no work sent" "[WRITE('SELECT * FROM users;\n'), T()]"
quiet "takes a program whose name opens with a capital for no work sent" "[WRITE('Rscript build.R out dir\n'), T()]"
quiet "drops an MCP child told to quit" "[START(), WRITE('/quit\n', TW), T()]"
speaks "names a start whose shell call runs over continued lines" "[SH('cmux agents chat new --model opus \\\\\\n  --name wc -- p', json.dumps(CHAT(C, W))), T()]" wc
speaks "names a start whose prompt holds a semicolon" "[M(TYPED.replace('go', 'read it; then report'), PANE(W, TW), 'workspace_create terminal_input_write'), T()]" worker-a
speaks "counts work typed with no sentence's punctuation" "[WRITE('Continue with the next task in the plan\n'), T()]" term_b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2
speaks "counts work typed that opens with a file" "[WRITE('Read docs/plan.md and start unit 3\n'), T()]" term_b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2
quiet "takes commands typed below a comment for no work sent" "[WRITE('# build, then serve\nnpm run build && npm run serve\n'), T()]"
speaks "keeps a successor when the old chat its script also gave is archived" "[P('You are chat ' + D), NEXT('{next: r.value.chat, old}', {'next': C, 'old': D}), ARCHIVE(D), T()]" next-one
speaks "keeps a successor when an old chat nobody named before is archived" "[NEXT('{next: r.value.chat, old}', {'next': C, 'old': D}), ARCHIVE(D), T()]" next-one
speaks "keeps a successor when its script gave the old chat alone" "[P('You are chat ' + D), NEXT('old', D), ARCHIVE(D), T()]" next-one
quiet "drops a child in a new tab of a workspace an earlier script named" "[PANE_FIRST(), M('const t = await cmux.tab_create_terminal({name: \"wt\"}); await cmux.terminal_input_write({terminal: t.value.terminal_id, text: \"launch-claude sonnet\\\\n\"}); return t.value;', PANE(W, TX) | {'tab_id': 'tab_' + 'c1' * 16}, 'tab_create_terminal terminal_input_write'), CLOSE('tab_' + 'c1' * 16, 'tab_close', 'tab'), T()]"
speaks "names a chat whose name is a key elsewhere in its script" "[M('const name = \"worker-k\"; const r = await cmux.agents_chat_new({name, model: \"opus\", prompt: \"p\"}); out[name] = r.value; return out;', None, 'agents_chat_new'), T()]" worker-k
quiet "drops two shell children whose panes the answer names ahead of the sends" "[SH('A=\$(cmux new-workspace --name a); B=\$(cmux new-workspace --name b); echo \"A=\$A B=\$B\"; cmux send --workspace \$A \"claude --model m -n a\"; cmux send --workspace \$B \"claude --model m -n b\"', 'A=workspace:11 B=workspace:12\nOK\nOK'), SH('cmux close-workspace --workspace workspace:11'), SH('cmux close-workspace --workspace workspace:12'), T()]"
out=$(mcp_run "[SH('cmux agent new wa -m claude/opus -- p & cmux agent new wb -m claude/opus -- p & wait', 'created wb (0b1c2d3e)\ncreated wa (0b1c2d4f)'), SH('cmux agent archive 0b1c2d4f'), T()]")
contains "unwatched hook keeps the agent whose name the other answer holds" "$out" "\`wb\`"
lacks "unwatched hook drops the archived agent by the answer that names it" "$out" "\`wa\`"
speaks "counts work sent to a session only a subagent's prompt named" "[[dict(P('Report to chat ' + D)[0], isSidechain=True)], SEND(D), T()]" 0a1b2c4e-0000-7000-8000-00000000000d
speaks "counts work sent to a session only a compaction's summary named" "[[dict(P('I sent chat ' + D + ' its work')[0], isCompactSummary=True)], SEND(D), T()]" 0a1b2c4e-0000-7000-8000-00000000000d
speaks "counts a short word sent to a chat" "[M('await cmux.agents_chat_send({target: \"' + D + '\", text: \"go\"});', None, 'agents_chat_send'), T()]" 0a1b2c4e-0000-7000-8000-00000000000d
quiet "takes work sent to a name for no child it could watch" "[SEND('worker-z'), T()]"
speaks "reads on past a script it cannot read" "[M('await cmux.x({'), call('mcp__cmux__cmux_exec', {'script': 7}, 'x'), START(), T()]" worker-a
speaks "reads on past a send that names no target" "[M('await cmux.agents_chat_send({text: \"Go on, please.\"});', None, 'agents_chat_send'), START(), T()]" worker-a
quiet "takes a start in another tool's script for no child" "[call('mcp__cmux__cmux_docs', {'script': TYPED}, 'x'), T()]"
speaks "names a start whose answer holds no log" "[call('mcp__cmux__cmux_exec', {'script': TYPED}, 'done'), T()]" worker-a
speaks "keeps a successor when an old chat an earlier script named is archived" "[M('return await cmux.agents_chat_get({});', {'chat': D}, 'agents_chat_get'), NEXT('old', D), ARCHIVE(D), T()]" next-one
quiet "drops a child closed by an id its script puts together" "[START(), M('const kind = \"ws_\"; await cmux.workspace_close({workspace: kind + \"' + W[3:] + '\"});', None, 'workspace_close'), T()]"
quiet "drops a child closed by an id a call was given" "[START(), M('const w = await find(\"' + W + '\"); await cmux.workspace_close({workspace: w});', None, 'workspace_close'), T()]"
quiet "drops a chat its own script archived" "[M('const r = await cmux.agents_chat_new({name: \"wa\", model: \"opus\", prompt: \"p\"}); await cmux.app_agent_archive_chat({target: r.value.chat});', None, 'agents_chat_new app_agent_archive_chat'), T()]"
quiet "stays silent on a background command whose answer names no id" "[START(), M('await cmux.acpmux_bg_start({command: \"x\"});', None, 'acpmux_bg_start'), T()]"
UNNAMED='const r = await cmux.agents_chat_new({name: names[0], model: \"opus\", prompt: \"p\"}); return r.value;'
speaks "names a chat whose name it cannot read by its id" "[M('$UNNAMED', {'chat': C}, 'agents_chat_new'), T()]" 0a1b2c3d-0000-7000-8000-00000000000c
speaks "names a chat it knows nothing of as a script's" "[M('$UNNAMED', None, 'agents_chat_new'), T()]" "a session a script started"
speaks "names a pane whose name it cannot read by its workspace" "[M(TYPED.replace('\"worker-a\"', 'names[0]'), PANE(W, TW), 'workspace_create terminal_input_write'), T()]" ws_a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1
for shape in '[{"name": "wb", **PANE(X, TX), "chat": D}, {"name": "wa", **PANE(W, TW), "chat": C}]' '{"b": CHAT(D, X)["result"] | {"name": "wb"}, "a": CHAT(C, W)["result"] | {"name": "wa"}}'; do
  out=$(mcp_run "[CHATS($shape, 'out'), ARCHIVE(C), T()]")
  contains "unwatched hook keeps the chat a result names, whatever its order: $shape" "$out" "\`wb\`"
  lacks "unwatched hook drops the archived chat a result names: $shape" "$out" "\`wa\`"
done
out=$(mcp_run "[M(LOOP, {'2': PANE(X, TX), '1': PANE(W, TW)}, 'workspace_create terminal_input_write workspace_create terminal_input_write'), CLOSE(W), T()]")
contains "unwatched hook keeps a loop's worker by the part of its name a result holds" "$out" "\`worker-2\`"
lacks "unwatched hook drops a loop's worker by the part of its name a result holds" "$out" "\`worker-1\`"
speaks "names a session cmux agent new started" "[AGENT_NEW(), T()]" worker-n
quiet "drops that session once it is archived" "[AGENT_NEW(), SH('cmux agent archive worker-n'), T()]"
quiet "does not count a start in a command the multiplexer does not know" "[SH('cmux new-workspace --name worker-n --command \"launch-claude sonnet\" 2>&1 | tail -3', 'cmux: unknown resource scope \"new-workspace\". Did you mean something else?'), T()]"
speaks "counts the start that worked beside one that was refused" "[SH('cmux agents chat new --model opus --workspace ws_c1c1c1c1 --name worker-n -- p; cmux agents chat new --model opus --name worker-n -- p', '{\"code\":\"selector.not_found\",\"retryable\":false}' + json.dumps(CHAT(C, W))), T()]" worker-n
quiet "drops a chat started in a workspace it names when its tab is closed" "[SH('cmux agents chat new --model opus --workspace ' + W + ' --name worker-n -- p', json.dumps(CHAT(C, W))), CLOSE('tab_' + W[3:], 'tab_close', 'tab'), T()]"
quiet "does not count a chat the multiplexer refused to start" "[SH('cmux agents chat new --model opus --name worker-n -- p 2>&1 | tail -3', '{\"code\":\"selector.not_found\",\"message\":\"no workspace\",\"retryable\":false}'), T()]"
out=$("$PY" -c 'import json; print(json.dumps({"hook_event_name": "Stop", "transcript_path": "/nonexistent/t.jsonl"}))' | "$PY" "$UNWATCHED_HOOK")
empty "unwatched hook stays silent on a transcript that is not there" "$out"
"$PY" -c 'import json, sys
for matcher in json.load(open(sys.argv[1]))["hooks"]["Stop"]:
    if any("delegate-unwatched.py" in hook["command"] for hook in matcher["hooks"]):
        sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json"
check "registration runs the unwatched hook at the stop" 0 $?

echo
WAIT_HOOK="$ROOT/hooks/wait-pattern.py"

wait_run() { # $1 = tool, $2 = command, $3 = extra tool_input as a JSON object, $4 = session id, $5 = agent id; a command opening with a path is kept as typed
  MSYS_NO_PATHCONV=1 "$PY" -c 'import json, sys
tool, command, extra, sid, agent = sys.argv[1:6]
payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": sid,
           "tool_input": {"command": command, "description": "d", **json.loads(extra)}}
if agent:
    payload["agent_id"] = agent
print(json.dumps(payload))' "$1" "$2" "$3" "$4" "$5" | "$PY" "$WAIT_HOOK"
}

wait_call() { # $1 = bash (foreground) | bg | mon | mon-timed | mon-persistent, $2 = command; the session id is the pair's checksum, so no two rows share one
  sid="w$(printf '%s %s' "$1" "$2" | cksum | cut -d' ' -f1)"
  case "$1" in
    bash) wait_run Bash "$2" '{}' "$sid" "" ;;
    bg) wait_run Bash "$2" '{"run_in_background": true}' "$sid" "" ;;
    bgas) wait_run Bash "$2" '{"run_in_background": true}' ho3 "" ;; # a session whose id hashes odd, so the bound reminder is held out
    mon) wait_run Monitor "$2" '{"persistent": false}' "$sid" "" ;;
    mon-timed) wait_run Monitor "$2" '{"timeout_ms": 60000, "persistent": false}' "$sid" "" ;;
    mon-persistent) wait_run Monitor "$2" '{"persistent": true}' "$sid" "" ;;
  esac
}

# shellcheck disable=SC2016  # the strings hold backticks and the loop's own $n for the hook to emit, never for this shell to expand
wait_expect() { # $1 = hook output, $2 = kind (rewrite | deny | advise | rewrite-advise), $3 = the call's tool_input as JSON, $4 = rewritten command, $5 = the rewritten patterns as the line lists them
  MSYS_NO_PATHCONV=1 "$PY" -c 'import json, sys
out, kind, given, new, items = sys.argv[1:6]
REWRITE = "delivery-skills wait pattern: rewrote this call'"'"'s pgrep/pkill pattern (%s). A plain pattern also matches the command line of the wait that carries it, and of any other wait naming it, so it can answer \"still running\" until the session ends; the bracketed first letter matches the same process and not the text holding the brackets."
DENY = "delivery-skills wait pattern: this monitor'"'"'s pgrep/pkill pattern (%s) also matches the command line of the monitor itself and of any other wait naming it, so it can answer \"still running\" until the session ends; the bracketed first letter matches the same process and not the text holding the brackets. Run it again as: %s"
ADVISE = "delivery-skills wait loop: no deadline was found for this background loop - no `timeout`, no counter it advances and compares, no clock in its condition - so unless something else ends it, it runs until the session ends if what it waits for never happens, and the notice that finally ends it re-reads your whole context. Count in its condition, which works where `timeout` is missing: `n=0; until <check> || [ $n -ge 120 ]; do sleep 5; n=$((n+1)); done` ends after ten minutes."
BOUND = "delivery-skills background command: this command runs in the background with no time bound, so if it hangs nothing ends it and nobody looks until the session does. Bound it and say when it is due: `timeout 600 <cmd>` (stock macOS has none: use the tool'"'"'s own timeout flag or `perl -e '"'"'alarm shift; exec @ARGV'"'"' 600 <cmd>`), then look at its output at its expected duration."
spec = {"hookEventName": "PreToolUse"}
if kind == "bound":
    spec["additionalContext"] = BOUND
if kind in ("rewrite", "rewrite-advise"):
    spec["updatedInput"] = {**json.loads(given), "command": new}
    spec["additionalContext"] = REWRITE % items
if kind == "rewrite-advise":
    spec["additionalContext"] += "\n" + ADVISE
if kind == "deny":
    spec["permissionDecision"] = "deny"
    spec["permissionDecisionReason"] = DENY % (items, new)
if kind == "advise":
    spec["additionalContext"] = ADVISE
try:
    sys.exit(0 if json.loads(out) == {"hookSpecificOutput": spec} else 1)
except Exception:
    sys.exit(1)' "$1" "$2" "$3" "$4" "$5"
}

# shellcheck disable=SC2016  # as above
item() { printf '`%s` to `%s`' "$1" "$2"; }

wait_rewrites() { # $1 = description, $2 = bash | bg, $3 = command, $4 = rewritten command, $5 = the rewritten patterns as listed
  out=$(wait_call "$2" "$3")
  given=$(MSYS_NO_PATHCONV=1 "$PY" -c 'import json, sys; print(json.dumps({"command": sys.argv[2], "description": "d", **json.loads(sys.argv[1])}))' \
    "$([ "$2" = bg ] && echo '{"run_in_background": true}' || echo '{}')" "$3")
  wait_expect "$out" rewrite "$given" "$4" "$5"
  check "$1" 0 $?
}

wait_denies() { # $1 = description, $2 = mon | mon-timed, $3 = command, $4 = the command to run again, $5 = the rewritten patterns as listed
  out=$(wait_call "$2" "$3")
  wait_expect "$out" deny '{}' "$4" "$5"
  check "$1" 0 $?
}

wait_advises() { # $1 = description, $2 = bg | mon, $3 = command
  out=$(wait_call "$2" "$3")
  wait_expect "$out" advise '{}' "" ""
  check "$1" 0 $?
}

wait_quiet() { # $1 = description, $2 = bash | bg | mon | mon-timed, $3 = command
  out=$(wait_call "$2" "$3")
  empty "$1" "$out"
}

# shellcheck disable=SC2016  # the commands under test hold variables, substitutions and backticks for the hook to read, never for this shell to expand
wait_pattern_rows() {
# A. A plain pattern the command carries
wait_rewrites "wait pattern brackets a bare pattern in a one-shot check" bash \
  'pgrep -f scripts/run-suite.sh | head -3' "pgrep -f '[s]cripts/run-suite.sh' | head -3" "$(item scripts/run-suite.sh "'[s]cripts/run-suite.sh'")"
wait_rewrites "wait pattern keeps a double-quoted pattern's quotes" bash \
  'pgrep -f "scripts/run-suite.sh" | head -3' 'pgrep -f "[s]cripts/run-suite.sh" | head -3' "$(item '"scripts/run-suite.sh"' '"[s]cripts/run-suite.sh"')"
wait_rewrites "wait pattern keeps a single-quoted pattern's quotes" bash \
  "pgrep -f 'scripts/run-suite.sh' >/dev/null" "pgrep -f '[s]cripts/run-suite.sh' >/dev/null" "$(item "'scripts/run-suite.sh'" "'[s]cripts/run-suite.sh'")"
wait_rewrites "wait pattern reads a bundled -fl" bash \
  'pgrep -fl ember-worker' "pgrep -fl '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a bundled -lf" bash \
  'pgrep -lf ember-worker' "pgrep -lf '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a bundled -af" bash \
  'pgrep -af ember-worker' "pgrep -af '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a separate -f among other flags" bash \
  'pgrep -l -f ember-worker' "pgrep -l -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of a flag that takes one" bash \
  'pgrep -f -u 501 ember-worker' "pgrep -f -u 501 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument glued to a bundle's last flag" bash \
  'pgrep -fu501 ember-worker' "pgrep -fu501 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument a bundle's last flag takes from the next word" bash \
  'pgrep -fu 501 ember-worker' "pgrep -fu 501 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of -O" bash \
  'pgrep -f -O 60 ember-worker' "pgrep -f -O 60 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of --older" bash \
  'pgrep -f --older 60 ember-worker' "pgrep -f --older 60 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of --env" bash \
  'pgrep -f --env X=1 ember-worker' "pgrep -f --env X=1 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of --cgroup" bash \
  'pgrep -f --cgroup ember ember-worker' "pgrep -f --cgroup ember '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --signal" bash \
  'pkill -e -f --sig TERM other-target' "pkill -e -f --sig TERM '[o]ther-target'" "$(item other-target "'[o]ther-target'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --signal given as a number" bash \
  'pgrep -f --sig 0 ember-worker' "pgrep -f --sig 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --session" bash \
  'pgrep -f --sess 0 ember-worker' "pgrep -f --sess 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --parent" bash \
  'pgrep -f --par 1 ember-worker' "pgrep -f --par 1 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --pgroup" bash \
  'pgrep -f --pg 0 ember-worker' "pgrep -f --pg 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --uid" bash \
  'pgrep -f --ui 0 ember-worker' "pgrep -f --ui 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --euid" bash \
  'pgrep -f --eu 0 ember-worker' "pgrep -f --eu 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --group" bash \
  'pgrep -f --gr 0 ember-worker' "pgrep -f --gr 0 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --nslist" bash \
  'pgrep -f --nsl pid ember-worker' "pgrep -f --nsl pid '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips an abbreviated option's argument beside a full name" bash \
  'pkill -e -f --sig TERM --uid 501 --par 1 ember-worker' "pkill -e -f --sig TERM --uid 501 --par 1 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips an abbreviated option's argument after a bundle" bash \
  'pkill -ef --sig 9 ember-worker' "pkill -ef --sig 9 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern leaves an abbreviated option after the pattern alone" bash \
  'pkill -f ember-worker --sig TERM' "pkill -f '[e]mber-worker' --sig TERM" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a long option that is no prefix of one taking an argument as a flag" bash \
  'pgrep -f --oldest ember-worker' "pgrep -f --oldest '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads --list-name as a flag" bash \
  'pgrep -f --list-name ember-worker' "pgrep -f --list-name '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads an option joined to its argument by = as one word" bash \
  'pkill -f --sig=TERM ember-worker' "pkill -f --sig=TERM '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of pkill's -q" bash \
  'pkill -f -q 5 ember-worker' "pkill -f -q 5 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument a bundle's last -q takes from the next word" bash \
  'pkill -0 -e -fq 5 ember-worker' "pkill -0 -e -fq 5 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of pkill's --queue" bash \
  'pkill -f --queue 5 ember-worker' "pkill -f --queue 5 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of an abbreviated --queue" bash \
  'pkill -f --qu 5 ember-worker' "pkill -f --qu 5 '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads pgrep's -q as a flag" bash \
  'pgrep -f -q ember-worker' "pgrep -f -q '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads --queue as a flag of pgrep, which has none" bash \
  'pgrep -f --queue ember-worker' "pgrep -f --queue '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads the long --full" bash \
  'pgrep --full ember-worker' "pgrep --full '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a pattern after --" bash \
  'pgrep -f -- ember-worker' "pgrep -f -- '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads pkill -f" bash \
  'pkill -f ember-worker' "pkill -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a numeric signal before pkill's -f" bash \
  'pkill -9 -f ember-worker' "pkill -9 -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a named signal before pkill's -f" bash \
  'pkill -TERM -f ember-worker' "pkill -TERM -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a tool given by its path" bash \
  '/usr/bin/pgrep -f ember-worker' "/usr/bin/pgrep -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern brackets a leading digit" bash \
  'pgrep -f 3d-viewer' "pgrep -f '[3]d-viewer'" "$(item 3d-viewer "'[3]d-viewer'")"
wait_rewrites "wait pattern brackets the first letter after an anchor" bash \
  'pgrep -f "^node"' 'pgrep -f "^[n]ode"' "$(item '"^node"' '"^[n]ode"')"
wait_rewrites "wait pattern brackets the first letter after an escaped dot" bash \
  'pgrep -f "\.sh$"' 'pgrep -f "\.[s]h$"' "$(item '"\.sh$"' '"\.[s]h$"')"
wait_rewrites "wait pattern leaves an escaped class letter alone" bash \
  'pgrep -f "\bnode"' 'pgrep -f "\b[n]ode"' "$(item '"\bnode"' '"\b[n]ode"')"
wait_rewrites "wait pattern brackets the first ASCII letter, never half a multibyte one" bash \
  'pgrep -lf "é-worker"' 'pgrep -lf "é-[w]orker"' "$(item '"é-worker"' '"é-[w]orker"')"
wait_rewrites "wait pattern brackets each alternative" bash \
  'pgrep -fl "dev-runner|trial-bed"' 'pgrep -fl "[d]ev-runner|[t]rial-bed"' "$(item '"dev-runner|trial-bed"' '"[d]ev-runner|[t]rial-bed"')"
wait_rewrites "wait pattern brackets an alternative inside a group" bash \
  'pgrep -f "(dev-runner|trial-bed)"' 'pgrep -f "([d]ev-runner|[t]rial-bed)"' "$(item '"(dev-runner|trial-bed)"' '"([d]ev-runner|[t]rial-bed)"')"
wait_rewrites "wait pattern leaves a repeat count alone" bash \
  'pgrep -f ".{3}node"' 'pgrep -f ".{3}[n]ode"' "$(item '".{3}node"' '".{3}[n]ode"')"
wait_rewrites "wait pattern brackets the alternatives of a group after an optional prefix" bash \
  'pgrep -f "v?(runner|worker)"' 'pgrep -f "[v]?([r]unner|[w]orker)"' "$(item '"v?(runner|worker)"' '"[v]?([r]unner|[w]orker)"')"
wait_rewrites "wait pattern reads a signal that ends in a letter taking an argument" bash \
  'pkill -ABRT -f ember-worker' "pkill -ABRT -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a pattern that starts with a dash after --" bash \
  'pgrep -f -- -ember' "pgrep -f -- '-[e]mber'" "$(item -ember "'-[e]mber'")"
wait_rewrites "wait pattern reads a call after a pgrep that names no pattern" bash \
  'pgrep -f; pgrep -f ember-worker' "pgrep -f; pgrep -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call in backticks" bash \
  'echo `pgrep -f ember-worker`' "echo \`pgrep -f '[e]mber-worker'\`" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern skips the argument of a long option" bash \
  'pkill --signal TERM --full ember-worker' "pkill --signal TERM --full '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call in backticks inside double quotes" bash \
  'echo "`pgrep -f ember-worker`"' "echo \"\`pgrep -f '[e]mber-worker'\`\"" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads the call behind a cd" bash \
  'cd /tmp/ember && pgrep -f ember-worker' "cd /tmp/ember && pgrep -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call on a later line" bash \
  "$(printf 'echo start\npgrep -f ember-worker\n')" "$(printf "echo start\npgrep -f '[e]mber-worker'\n")" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call inside a command substitution" bash \
  'for p in $(pgrep -f "ember-worker"); do kill $p; done' 'for p in $(pgrep -f "[e]mber-worker"); do kill $p; done' "$(item '"ember-worker"' '"[e]mber-worker"')"
wait_rewrites "wait pattern reads a call inside a substitution in double quotes" bash \
  '[ -z "$(pgrep -f ember-worker | head -1)" ] && echo idle' "[ -z \"\$(pgrep -f '[e]mber-worker' | head -1)\" ] && echo idle" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call after a negation and a loop keyword" bash \
  "n=0; until ! pgrep -f ember-worker >/dev/null || [ \$n -ge 60 ]; do sleep 5; n=\$((n+1)); done" \
  "n=0; until ! pgrep -f '[e]mber-worker' >/dev/null || [ \$n -ge 60 ]; do sleep 5; n=\$((n+1)); done" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern reads a call behind a wrapper and an assignment" bash \
  'LC_ALL=C timeout 10 pgrep -f ember-worker' "LC_ALL=C timeout 10 pgrep -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"
wait_rewrites "wait pattern rewrites every call of a command" bash \
  'pgrep -f ember-worker; pkill -f "lint-daemon"' "pgrep -f '[e]mber-worker'; pkill -f \"[l]int-daemon\"" "$(item ember-worker "'[e]mber-worker'"), $(item '"lint-daemon"' '"[l]int-daemon"')"
wait_rewrites "wait pattern rewrites a background call and keeps its flag" bg \
  "n=0; until ! pgrep -f ember-worker >/dev/null || [ \$n -ge 60 ]; do sleep 5; n=\$((n+1)); done" \
  "n=0; until ! pgrep -f '[e]mber-worker' >/dev/null || [ \$n -ge 60 ]; do sleep 5; n=\$((n+1)); done" "$(item ember-worker "'[e]mber-worker'")"
wait_denies "wait pattern refuses a monitor and gives the bracketed command to run again" mon-timed \
  "while pgrep -f 'ember-worker' >/dev/null; do sleep 5; done; echo ended" \
  "while pgrep -f '[e]mber-worker' >/dev/null; do sleep 5; done; echo ended" "$(item "'ember-worker'" "'[e]mber-worker'")"
wait_denies "wait pattern refuses a monitor with no timeout the same way" mon \
  "pgrep -f ember-worker" "pgrep -f '[e]mber-worker'" "$(item ember-worker "'[e]mber-worker'")"

# A: what it leaves alone
wait_quiet "wait pattern leaves a pattern held in a variable" bash 'pgrep -f "$PATTERN"'
wait_quiet "wait pattern leaves a bare variable pattern" bash 'pgrep -f $PATTERN'
wait_quiet "wait pattern leaves a pattern built from a variable" bash 'pgrep -f "$WORKDIR/run-suite.sh"'
wait_quiet "wait pattern leaves a pattern built from a braced variable" bash 'pgrep -f "${WORKDIR}/run-suite.sh"'
wait_quiet "wait pattern leaves a pattern built from a substitution" bash 'pgrep -f "$(basename "$PWD")-worker"'
wait_quiet "wait pattern leaves a pattern built from a backtick substitution" bash 'pgrep -f "`hostname`-worker"'
wait_quiet "wait pattern leaves a pgrep that names no pattern" bash 'pgrep -f'
wait_quiet "wait pattern leaves a call whose redirect comes before its flags" bash 'pgrep 2>/dev/null -f ember-worker'
wait_quiet "wait pattern leaves a pattern that already holds a bracket" bash "pgrep -f '[s]cripts/run-suite.sh'"
wait_quiet "wait pattern leaves a pattern holding a bracket class further in" bash 'pgrep -f "tests/[a-z]+\.sh"'
wait_quiet "wait pattern leaves pgrep without -f" bash 'pgrep ember-worker | head -3'
wait_quiet "wait pattern leaves a bundle with no f" bash 'pgrep -lx ember-worker'
wait_quiet "wait pattern leaves a pattern with no letter or digit" bash "pgrep -f '/'"
wait_quiet "wait pattern leaves a call written in a commit message" bash 'git commit -m "avoid pgrep -f ember-worker in a wait"'
wait_quiet "wait pattern leaves a call a double-quoted message ends with a separator" bash 'echo "use pgrep -f ember-worker; done"'
wait_quiet "wait pattern leaves a substitution written in single quotes" bash "echo '\$(pgrep -f ember-worker)'"
wait_quiet "wait pattern leaves a quoted dash word, which pgrep reads as an option" bash 'pgrep -f "-x"'
wait_quiet "wait pattern leaves a call in a heredoc body" bash "$(printf "cat <<'EOF'\npgrep -f ember-worker\nEOF\n")"
wait_quiet "wait pattern leaves a call in a comment" bash "$(printf '# pgrep -f ember-worker\nls\n')"
wait_quiet "wait pattern leaves a call an echo prints" bash 'echo pgrep -f ember-worker'
wait_quiet "wait pattern leaves a call a man page is asked about" bash 'man pgrep -f ember-worker'
wait_quiet "wait pattern leaves a double-quoted pattern holding a doubled backslash before a letter" bash 'pgrep -f "\\dfoo"'
wait_quiet "wait pattern leaves a doubled backslash in a later alternative" bash 'pgrep -f "a|\\sb"'
wait_quiet "wait pattern leaves a call in single quotes" bash "echo 'run pgrep -f ember-worker later'"
wait_quiet "wait pattern leaves a pattern with an unquotable glob" bash 'pgrep -f ember-*'
wait_quiet "wait pattern leaves a pattern with mixed quoting" bash 'pgrep -f ember"-worker"'
wait_quiet "wait pattern leaves a command with no pgrep" bash 'git status --short'
wait_quiet "wait pattern leaves an empty command" bash ''
out=$(wait_run Bash 'pgrep -f ember-worker' '{}' wn1 "")
contains "wait pattern rewrites the foreground call it is asked about" "$out" "updatedInput"
# shellcheck disable=SC2030,SC2031
out=$(export DELIVERY_SKILLS_WAIT_PATTERN=0; wait_run Bash 'pgrep -f ember-worker' '{}' wn3 "")
empty "wait pattern rewrites nothing while its switch is 0" "$out"
# shellcheck disable=SC2030,SC2031
out=$(export DELIVERY_SKILLS_WAIT_PATTERN=0; wait_run Monitor 'pgrep -f ember-worker' '{"persistent": false}' wn4 "")
empty "wait pattern refuses no monitor while its switch is 0" "$out"
# shellcheck disable=SC2030,SC2031
out=$(export DELIVERY_SKILLS_WAIT_PATTERN=0; wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' wn5 "")
empty "wait pattern advises no deadline while its switch is 0" "$out"
# shellcheck disable=SC2030,SC2031
out=$(export DELIVERY_SKILLS_WAIT_PATTERN=1; wait_run Bash 'pgrep -f ember-worker' '{}' wn6 "")
contains "wait pattern stays on while its switch is anything but 0" "$out" "updatedInput"
out=$(wait_run Read 'pgrep -f ember-worker' '{}' wn2 "")
empty "wait pattern leaves a tool it is not registered for" "$out"
out=$(printf '' | "$PY" "$WAIT_HOOK")
check "wait pattern fails open on empty stdin" 0 $?
out=$(printf 'not json' | "$PY" "$WAIT_HOOK")
check "wait pattern fails open on stdin that is not json" 0 $?
empty "wait pattern says nothing on stdin that is not json" "$out"
out=$(printf '{"tool_name":"Bash","tool_input":{"command":7}}' | "$PY" "$WAIT_HOOK")
empty "wait pattern says nothing on a command that is not a string" "$out"
out=$(printf '{"tool_name":"Bash","tool_input":"pgrep -f x"}' | "$PY" "$WAIT_HOOK")
empty "wait pattern says nothing on a tool input that is not an object" "$out"

# B. A background loop with no deadline
wait_advises "wait pattern advises a deadline on a background until loop" bg 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done'
wait_advises "wait pattern advises a deadline on a background while-true loop" bg 'while true; do tail -1 /tmp/ember/log; sleep 30; done'
wait_advises "wait pattern advises a deadline on a loop that already brackets its pattern" bg "until ! pgrep -f '[e]mber-worker' >/dev/null; do sleep 5; done"
wait_quiet "wait pattern leaves a monitor with no timeout, which ends at the tool's own default" mon 'until [ -f /tmp/ember/done.flag ]; do sleep 2; done'
wait_advises "wait pattern advises a deadline on a loop after other commands" bg 'cd /tmp/ember; until grep -q ok log; do sleep 1; done; echo ended'
wait_advises "wait pattern advises a deadline where timeout is only an argument" bg 'echo timeout 5; until [ -f /tmp/ember/done.flag ]; do sleep 5; done'
wait_advises "wait pattern advises a deadline on a loop nothing closes" bg 'until [ -f /tmp/ember/done.flag ]; do sleep 5'
wait_advises "wait pattern advises a deadline where the counter is advanced after a nested loop but never compared" bg 'n=0; until [ -f /tmp/ember/done.flag ]; do for i in 1 2; do sleep 1; done; n=$((n+1)); done'
wait_advises "wait pattern advises a deadline where a loop compares a count of results, not a counter" bg 'until [ $(ls /tmp/ember | wc -l) -ge 2 ]; do sleep 3; done'
wait_advises "wait pattern advises a deadline where the counter is advanced but another count is compared" bg 'n=0; until [ $(ls /tmp/ember | wc -l) -ge 2 ]; do sleep 3; n=$((n+1)); done'
wait_advises "wait pattern advises a deadline where the counter is never advanced" bg 'n=0; until [ -f /tmp/ember/done.flag ] || [ $n -ge 60 ]; do sleep 5; done'
wait_advises "wait pattern advises a deadline where the loop only compares inside its body" bg 'while true; do n=$(wc -l < /tmp/ember/log); if [ "$n" -gt 3 ]; then break; fi; sleep 2; done'
wait_quiet "wait pattern leaves a foreground loop" bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done'
wait_quiet "wait pattern leaves a monitor with a timeout" mon-timed 'until [ -f /tmp/ember/done.flag ]; do sleep 2; done'
wait_quiet "wait pattern leaves a persistent monitor, which is meant to run for the session" mon-persistent 'while true; do tail -1 /tmp/ember/log; sleep 30; done'
wait_quiet "wait pattern leaves a loop whose only until is an argument" bgas 'echo until later; for i in 1 2; do sleep 1; done'
wait_quiet "wait pattern leaves a loop that advances its counter after a nested loop" bg 'n=0; while [ $n -lt 5 ]; do for i in 1 2; do sleep 1; done; n=$((n+1)); done'
wait_quiet "wait pattern leaves a loop that compares a counter written in quotes" bg 'i=0; while [ "$i" -lt 60 ]; do sleep 5; i=$((i+1)); done'
wait_quiet "wait pattern leaves a loop that compares a counter on the right of the test" bg 'i=0; while [ 60 -gt $i ]; do sleep 5; i=$((i+1)); done'
wait_quiet "wait pattern leaves a loop that advances a counter with a pre-increment" bg 'n=0; while (( n < 60 )); do sleep 5; ((++n)); done'
wait_quiet "wait pattern leaves a loop that advances a counter with let" bg 'n=0; while [ $n -lt 60 ]; do sleep 5; let n++; done'
wait_quiet "wait pattern leaves a held-out conversation's background command with no loop" bgas 'sh scripts/run-suite.sh'
wait_quiet "wait pattern leaves a loop with no sleep" bg 'while read line; do echo "$line"; done < /tmp/ember/log'
wait_quiet "wait pattern leaves a for loop" bg 'for i in 1 2 3; do sleep 1; done'
wait_quiet "wait pattern leaves a loop under a timeout" bg 'timeout 600 sh scripts/wait.sh; until [ -f /tmp/ember/done.flag ]; do sleep 5; done'
wait_quiet "wait pattern leaves a loop under gtimeout" bg 'gtimeout 600 sh scripts/wait.sh; until [ -f /tmp/ember/done.flag ]; do sleep 5; done'
wait_quiet "wait pattern leaves a loop whose condition compares an advanced counter" bg 'n=0; until [ -f /tmp/ember/done.flag ] || [ $n -ge 120 ]; do sleep 5; n=$((n+1)); done'
wait_quiet "wait pattern leaves a while loop bounded by a counter" bg 'i=0; while [ $i -lt 60 ]; do sleep 5; i=$((i+1)); done'
wait_quiet "wait pattern leaves an arithmetic condition on an advanced counter" bg 'n=0; while (( n < 60 )); do sleep 5; ((n++)); done'
wait_quiet "wait pattern leaves a condition that reads SECONDS" bg 'while [ $SECONDS -lt 600 ]; do sleep 5; done'
wait_quiet "wait pattern leaves a condition that reads the date against a limit" bg 'end=$(( $(date +%s) + 600 )); while [ $(date +%s) -lt $end ]; do sleep 5; done'
wait_quiet "wait pattern leaves a loop that breaks on a count" bg 'i=0; while true; do sleep 5; i=$((i+1)); [ $i -ge 60 ] && break; done'
wait_quiet "wait pattern leaves a loop whose heredoc names an until loop" bg "$(printf "cat <<'EOF'\nuntil [ -f x ]; do sleep 5; done\nEOF\n")"
wait_quiet "wait pattern leaves a loop written in a quoted message" bg 'echo "until [ -f x ]; do sleep 5; done"'

# B2. A background command with no time bound; ho0 to ho2 hash even (told), ho3 and ho4 odd (held out)
bgcall() { wait_run Bash "$2" '{"run_in_background": true}' "$1" ""; }
out=$(bgcall ho0 'sh scripts/run-suite.sh')
wait_expect "$out" bound '{}' "" ""
check "wait pattern tells a conversation's first unbounded background command" 0 $?
out=$(bgcall ho0 'sh scripts/other-suite.sh')
empty "wait pattern tells an unbounded background command once per conversation" "$out"
out=$(bgcall ho0 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done')
empty "wait pattern leaves a deadline-less loop in a conversation the bound reminder already told" "$out"
out=$(bgcall ho1 'timeout 600 sh scripts/run-suite.sh')
empty "wait pattern leaves a background command under timeout" "$out"
out=$(bgcall ho1 'gtimeout 600 sh scripts/run-suite.sh')
empty "wait pattern leaves a background command under gtimeout" "$out"
out=$(bgcall ho1 'nice -n 5 timeout 600 sh scripts/run-suite.sh')
empty "wait pattern leaves a background command under timeout after a wrapper" "$out"
out=$(bgcall ho1 "perl -e 'alarm shift; exec @ARGV' 600 sh scripts/run-suite.sh")
empty "wait pattern leaves a background command under perl alarm" "$out"
out=$(bgcall ho1 'curl --max-time 600 -o /tmp/ember/out https://example.invalid/big')
empty "wait pattern leaves a background command with a timeout flag of its own" "$out"
out=$(bgcall ho1 'n=0; until [ -f /tmp/ember/done.flag ] || [ $n -ge 120 ]; do sleep 5; n=$((n+1)); done')
empty "wait pattern leaves a background loop with a deadline" "$out"
out=$(bgcall ho1 'sleep 110')
empty "wait pattern leaves a background command that is only a sleep, which ends by itself" "$out"
out=$(bgcall ho1 'sh scripts/run-suite.sh')
wait_expect "$out" bound '{}' "" ""
check "wait pattern still tells a conversation after bounded calls were left alone" 0 $?
out=$(bgcall ho2 'echo timeout later; sh scripts/run-suite.sh')
wait_expect "$out" bound '{}' "" ""
check "wait pattern tells a command where timeout is only an argument" 0 $?
out=$(bgcall ho3 'sh scripts/run-suite.sh')
empty "wait pattern holds out a conversation whose id hashes odd" "$out"
out=$(bgcall ho4 'sh scripts/run-suite.sh')
empty "wait pattern holds out a second odd conversation" "$out"
out=$(bgcall ho3 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done')
contains "wait pattern still advises a held-out conversation on a deadline-less loop" "$out" "no deadline"
out=$(wait_run Bash 'sh scripts/run-suite.sh' '{"run_in_background": true}' ho2 sub1)
wait_expect "$out" bound '{}' "" ""
check "wait pattern tells a subagent apart from its parent, by the pair's own hash" 0 $?
out=$(wait_run Bash 'sh scripts/run-suite.sh' '{"run_in_background": true}' ho0 sub1)
empty "wait pattern holds a subagent out by the pair's hash, not its parent's" "$out"
out=$(wait_run Bash 'sh scripts/run-suite.sh' '{}' ho5 "")
empty "wait pattern leaves a foreground command with no bound" "$out"
out=$(wait_run Monitor 'sh scripts/run-suite.sh' '{"persistent": false}' ho6 "")
empty "wait pattern leaves a monitor with no bound" "$out"
out=$(bgcall ho7 'echo "no bound here"')
wait_expect "$out" bound '{}' "" ""
check "wait pattern tells a short background command too, since no command says its own length" 0 $?
out=$(DELIVERY_SKILLS_WAIT_PATTERN=0 bgcall ho8 'sh scripts/run-suite.sh')
empty "wait pattern leaves an unbounded background command while its switch is 0" "$out"

echo
out=$(wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' wo1 "")
contains "wait pattern advises on a conversation's first deadline-less loop" "$out" "no deadline"
out=$(wait_run Bash 'until [ -f /tmp/ember/other.flag ]; do sleep 5; done' '{"run_in_background": true}' wo1 "")
empty "wait pattern advises a conversation once" "$out"
out=$(wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' wo2 "")
contains "wait pattern advises another conversation again" "$out" "no deadline"
out=$(wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' wo1 sub1)
contains "wait pattern advises a subagent apart from its parent's conversation" "$out" "no deadline"
out=$(wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' wo1 sub1)
empty "wait pattern advises a subagent once" "$out"
out=$(wait_run Bash 'until [ -f /tmp/ember/done.flag ]; do sleep 5; done' '{"run_in_background": true}' "" "")
contains "wait pattern advises where the call names no session" "$out" "no deadline"

# A and B on one call
cmd='until ! pgrep -f ember-worker >/dev/null; do sleep 5; done'
out=$(wait_run Bash "$cmd" '{"run_in_background": true}' wc1 "")
wait_expect "$out" rewrite-advise "$("$PY" -c 'import json, sys; print(json.dumps({"command": sys.argv[1], "description": "d", "run_in_background": True}))' "$cmd")" \
  "until ! pgrep -f '[e]mber-worker' >/dev/null; do sleep 5; done" "$(item ember-worker "'[e]mber-worker'")"
check "wait pattern rewrites a plain pattern and advises the deadline in one answer" 0 $?
out=$(wait_run Monitor "$cmd" '{"persistent": false}' wc2 "")
wait_expect "$out" deny '{}' "until ! pgrep -f '[e]mber-worker' >/dev/null; do sleep 5; done" "$(item ember-worker "'[e]mber-worker'")"
check "wait pattern refuses a monitor on its pattern and leaves the deadline to the retry" 0 $?

"$PY" -c 'import json, re, sys
found = set()
for matcher in json.load(open(sys.argv[1]))["hooks"]["PreToolUse"]:
    if any("wait-pattern.py" in hook["command"] for hook in matcher["hooks"]):
        for tool in ("Bash", "Monitor"):
            if re.fullmatch(matcher["matcher"], tool):
                found.add(tool)
sys.exit(0 if found == {"Bash", "Monitor"} else 1)' "$ROOT/hooks/hooks.json"
check "registration runs wait pattern before a Bash call and a Monitor" 0 $?
}
wait_pattern_rows

# 25. Windows refuses a path of 260 characters and more unless it is given in
#     its extended form, and a hook refused its transcript says nothing. Each
#     row's transcript is that long, or a subagent's is while its parent's is
#     not, and each expects the hook to speak. The last return row's long file is
#     the report its brief names instead. The rows run everywhere under a
#     stand-in that refuses as Windows does, and on Windows as it stands where
#     long paths are off. Where they are on there, the second run is skipped,
#     or fails if LONG_PATHS_OFF says they were turned off.
LP="$WORK/long-paths"
mkdir -p "$LP/in"
startup "$LP/in/startup.jsonl"
sweep_repo "$LP/in/sweep"
add_item "$LP/in/sweep" "$LP/in/sweep.jsonl" p1
cat > "$LP/rows.py" <<'EOF'
import datetime, json, os, shutil, subprocess, sys

mode, root, work = sys.argv[1:]
hooks = os.path.join(root, "hooks")
inputs, base = work + "/in", work + "/" + mode
tmp = base + "/tmp"
os.makedirs(tmp)

STAND_IN = r'''
import builtins, os, runpy, sys, types
hooks, script = sys.argv[1:]
sys.path.insert(0, hooks)
import transcript
transcript.os = types.SimpleNamespace(name="nt", path=os.path)
def as_windows(call, refused):
    def stood_in(path, *args, **kwargs):
        if isinstance(path, str):
            if path.startswith("\\\\?\\"):
                path = path if os.name == "nt" else path[4:]
            elif len(path) >= 260:
                return refused(path)
        return call(path, *args, **kwargs)
    return stood_in
def absent(path):
    raise FileNotFoundError(path)
builtins.open = as_windows(open, absent)
os.path.getsize = as_windows(os.path.getsize, absent)
os.path.isfile = as_windows(os.path.isfile, lambda path: False)
os.path.exists = as_windows(os.path.exists, lambda path: False)
runpy.run_path(script, run_name="__main__")
'''

PROBE = '''import json, os, sys
path = json.load(sys.stdin)["path"]
try:
    open(path).close()
    print("opened")
except OSError:
    print("isfile %s, open refused" % os.path.isfile(path))
'''

FORGE = '''import json, sys, time
given = json.load(sys.stdin)
sys.path.insert(0, given["hooks"])
import forge_lookup
print("records:%d" % len(forge_lookup.read_records(given["path"], time.monotonic() + 30)))
'''

def disk(path):
    return "\\\\?\\" + os.path.abspath(path) if os.name == "nt" else path

def placed(case, length):
    folder = base + "/" + case
    while length - len(folder) > 100:
        folder += "/" + "d" * 50
    os.makedirs(disk(folder), exist_ok=True)
    return folder + "/" + "t" * (length - len(folder) - len("/.jsonl")) + ".jsonl"

def write(path, records):
    os.makedirs(disk(os.path.dirname(path)), exist_ok=True)
    with open(disk(path), "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(record) + "\n" for record in records))
    return path

def long(case, records):
    return write(placed(case, 270), records)

def copied(case, name):
    path = placed(case, 270)
    shutil.copyfile(inputs + "/" + name, disk(path))
    return path

def parent_of(case, agent, records):
    parent = write(placed(case, 250), [])
    write("%s/subagents/agent-%s.jsonl" % (parent[:-len(".jsonl")], agent), records)
    return parent

def script(name, text):
    with open(base + "/" + name, "w", encoding="utf-8") as fh:
        fh.write(text)
    return base + "/" + name

def run(hook, payload, env):
    command = [sys.executable, "-B"] + (["-c", STAND_IN, hooks] if mode == "stand-in" else [])
    done = subprocess.run(command + [os.path.join(hooks, hook)], input=json.dumps(payload), capture_output=True,
                          encoding="utf-8", errors="replace", timeout=180, env=dict(os.environ, TMPDIR=tmp, **(env or {})))
    return done.stdout + done.stderr

def said(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}

def used(uid, name, given, answer):
    return [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": uid, "name": name, "input": given}]}},
            {"type": "user", "promptId": "p", "message": {"content": [
                {"type": "tool_result", "tool_use_id": uid, "content": answer}]}}]

def ago(seconds):
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=seconds)).isoformat()

def usage(read, lifetime):
    return {"input_tokens": 2, "cache_read_input_tokens": read, "cache_creation_input_tokens": 900,
            "cache_creation": {lifetime: 900}}

control = run(script("probe.py", PROBE), {"path": long("control", [])}, None)
if mode == "real" and control.startswith("opened"):
    sys.exit(print("long-paths-enabled"))

def row(name, needle, hook, payload, env=None):
    out = run(hook, payload, env)
    print("%s:%s" % (name, needle in out) + ("" if needle in out else " " + " ".join(out.split())[:200]))

print("control:%s" % ("isfile False, open refused" in control))
row("window", "of its context window", "context-meter.py",
    {"hook_event_name": "UserPromptSubmit", "session_id": mode, "prompt": "go",
     "transcript_path": long("window", [{"type": "assistant", "message": {"usage": usage(150000, "ephemeral_1h_input_tokens")}}])},
    {"DELIVERY_SKILLS_CONTEXT_WINDOW": "200000", "DELIVERY_SKILLS_STARTUP_BUDGET": "0"})
row("startup", "before its first message", "context-meter.py",
    {"hook_event_name": "UserPromptSubmit", "prompt": "go", "transcript_path": copied("startup", "startup.jsonl")},
    {"DELIVERY_SKILLS_CONTEXT_WINDOW": "200000", "CLAUDE_PLUGIN_DATA": base + "/data"})
row("cold", '"block"', "cold-return.py",
    {"hook_event_name": "UserPromptSubmit", "session_id": mode, "prompt": "Proceed", "transcript_path": long("cold", [
        {"type": "assistant", "timestamp": ago(10800), "message": {"usage": usage(200000, "ephemeral_1h_input_tokens")}}])})
polls = [r for uid in ("a", "b", "now") for r in used(uid, "Bash", {"command": "gh pr checks 42"}, "build\tpending\t0")]
row("poll", "each check costs a whole-context turn", "poll-watch.py",
    {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "now", "transcript_path": long("poll", polls),
     "tool_input": {"command": "gh pr checks 42"}, "tool_response": {"stdout": "build\tpending\t0"}})
row("long-wait", "outlasted its prompt cache", "long-wait.py",
    {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "now", "agent_id": "a2",
     "tool_input": {"command": "make check"}, "transcript_path": parent_of("long-wait", "a2", [
         {"type": "assistant", "isSidechain": True, "timestamp": ago(360), "message": {
             "usage": usage(149000, "ephemeral_5m_input_tokens"),
             "content": [{"type": "tool_use", "id": "now", "name": "Bash", "input": {}}]}}])},
    {"DELIVERY_SKILLS_LONG_WAIT": "1"})
row("thread", "delivery-skills thread watch", "thread-unread.py",
    {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "now", "agent_id": "a1",
     "tool_input": {"command": "gh issue view 5"}, "tool_response": {"stdout": ""},
     "transcript_path": parent_of("thread", "a1", [])})
findings = base + "/review-pr/local/shop/pr-7/r1-1234567.md"
text = "---\nreviewed_sha: 1234567abcdef\nfindings: { major: 1, medium: 0, minor: 0 }\n---\n# Review\n"
os.makedirs(os.path.dirname(findings))
with open(findings, "w", encoding="utf-8") as fh:
    fh.write(text)
review = (used("s", "Skill", {"skill": "delivery-skills:review-pr"}, "ok")
          + used("w", "Write", {"file_path": findings, "content": text}, "ok"))
for at, record in enumerate(review):
    record["uuid"], record["parentUuid"] = "u%d" % at, "u%d" % (at - 1) if at else None
row("major", "records 1 major finding", "unverified-major.py",
    {"hook_event_name": "Stop", "session_id": mode, "prompt_id": "p", "transcript_path": long("major", review)})
asks = "| # | Question |\n|---|---|\n| 1 | Push the branch? |\n| 2 | %s |\n"
last = asks % "Rename the config file?"
row("drift", "Number 2 held", "open-asks-drift.py",
    {"hook_event_name": "Stop", "prompt_id": "p", "last_assistant_message": last, "transcript_path": long("drift", [
        said(asks % "Delete the old worktree?"), {"type": "user", "message": {"content": "Carry on."}}, said(last)])})
row("sweep", "README.md", "landing-sweep.py",
    {"hook_event_name": "Stop", "session_id": mode, "prompt_id": "p1", "cwd": inputs + "/sweep",
     "transcript_path": copied("sweep", "sweep.jsonl")}, {"DELIVERY_SKILLS_SWEEP_BUDGET": "120"})
started = 'cmux send --workspace workspace:11 "claude --model m -n child-a" && cmux send-key --workspace workspace:11 enter'
row("unwatched", "child-a", "delegate-unwatched.py",
    {"hook_event_name": "Stop", "transcript_path": long("unwatched",
        used("s", "Bash", {"command": started}, "OK") + [{"type": "system", "subtype": "turn_duration"}])})
def returned(agent, transcript, brief):
    return {"hook_event_name": "SubagentStop", "session_id": mode, "agent_id": agent, "agent_type": "general-purpose",
            "cwd": base, "last_assistant_message": "Done.",
            "agent_transcript_path": write(transcript, [{"type": "user", "message": {"content": brief}}])}

row("return", '"decision": "block"', "report-not-written.py",
    returned("a1", placed("return", 270), "Write your full notes to %s/out/notes-a.md and reply with that path alone." % base),
    {"CLAUDE_PLUGIN_ROOT": root})
written = write(placed("written", 270)[:-len(".jsonl")] + ".md", [])
row("return-written", "review-b.md`, and it is not there", "report-not-written.py",
    returned("a2", base + "/written.jsonl",
             "Write your notes to %s. Write your review to %s/out/review-b.md." % (written, base)),
    {"CLAUDE_PLUGIN_ROOT": root})
row("forge", "records:1", script("forge.py", FORGE),
    {"hooks": hooks, "path": long("forge", used("g", "Bash", {}, "ok")[1:])})
EOF
long_path_rows() { # $1 = what rows.py printed, $2 = what the rows ran under
  contains "a raw path of 260 characters is refused $2" "$1" "control:True"
  contains "the context meter warns from a long transcript $2" "$1" "window:True"
  contains "the context meter's start-up line reads a long transcript $2" "$1" "startup:True"
  contains "the cold-return stop reads a long transcript $2" "$1" "cold:True"
  contains "the poll watch reads a long transcript $2" "$1" "poll:True"
  contains "the long-wait line reads a long subagent transcript $2" "$1" "long-wait:True"
  contains "the thread watch reads a long subagent transcript $2" "$1" "thread:True"
  contains "the unverified-major hook reads a long transcript $2" "$1" "major:True"
  contains "the open-asks-drift hook reads a long transcript $2" "$1" "drift:True"
  contains "the landing sweep reads a long transcript $2" "$1" "sweep:True"
  contains "the delegate-unwatched hook reads a long transcript $2" "$1" "unwatched:True"
  contains "the return hook reads a long agent transcript $2" "$1" "return:True"
  contains "the return hook finds a written report at a long path $2" "$1" "return-written:True"
  contains "the skill gate's forge lookup reads a long transcript $2" "$1" "forge:True"
}
long_path_rows "$("$PY" -B "$LP/rows.py" stand-in "$ROOT" "$LP" 2>&1)" "under a stand-in for Windows"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    out=$("$PY" -B "$LP/rows.py" real "$ROOT" "$LP" 2>&1)
    case "$out" in
      *long-paths-enabled*)
        if [ -n "${LONG_PATHS_OFF:-}" ]; then
          echo "FAIL: long path rows on Windows as it stands (LONG_PATHS_OFF is set, yet long paths are enabled here)"
          fails=$((fails+1))
        else
          echo "SKIP: long path rows on Windows as it stands (long paths are enabled here, so a raw open of a long file is not refused)"
        fi ;;
      *) long_path_rows "$out" "on Windows" ;;
    esac ;;
esac

# shellcheck disable=SC2016  # the scripts and the command written here are for another shell to expand
launcher_rows() {
L="$WORK/launcher"
mkdir -p "$L/root/hooks" "$L/bare/hooks" "$L/stub" "$L/real" "$L/none" "$L/two"
cp "$ROOT/hooks/run-python.sh" "$L/root/hooks/run-python.sh"
printf 'import json, sys\nprint("ran:" + json.load(sys.stdin)["prompt"])\n' > "$L/root/hooks/h.py"
printf 'import sys\nsys.exit(2)\n' > "$L/root/hooks/block.py"
cp "$L/root/hooks/h.py" "$L/bare/hooks/h.py"
placeholder() { # $1 = file; a name on PATH that runs no Python, as the Store's python3 on Windows
  printf '#!/bin/sh\necho "Python was not found" >&2\nexit 49\n' > "$1"; chmod +x "$1"
}
wrapper() { # $1 = file; the real interpreter under another name
  printf '#!/bin/sh\nexec "%s" "$@"\n' "$PY" > "$1"; chmod +x "$1"
}
placeholder "$L/stub/python3"
wrapper "$L/real/python"
placeholder "$L/none/python3"; placeholder "$L/none/python"; placeholder "$L/none/py"
placeholder "$L/two/python3"; wrapper "$L/two/py"
printf '#!/bin/sh\n[ "$1" = "-c" ] && exit 1\necho "ran under the wrong python"\n' > "$L/two/python"; chmod +x "$L/two/python"
command_for() { # $1 = hook file; the command hooks.json registers for the meter, aimed at that file
  "$PY" -c 'import json, sys
for groups in json.load(open(sys.argv[1]))["hooks"].values():
    for group in groups:
        for hook in group["hooks"]:
            if "context-meter.py" in hook["command"]:
                print(hook["command"].replace("context-meter.py", sys.argv[2]))
                sys.exit(0)
sys.exit(1)' "$ROOT/hooks/hooks.json" "$1"
}
launch() { # $1 = plugin root, $2 = hook file, the rest = folders put first on PATH, spelled as the shell does: a drive form's colon would split the entry
  root=$1; hook=$2; shift 2; first=
  for d in "$@"; do first="$first$(cd "$d" && pwd):"; done
  printf '{"prompt":"hello"}' | CLAUDE_PLUGIN_ROOT="$root" PATH="$first$PATH" sh -c "$(command_for "$hook")" 2>&1
}

out=$(launch "$L/root" h.py "$L/stub" "$L/real")
contains "launcher passes a python3 that runs nothing and starts the hook as python, input intact" "$out" "ran:hello"
lacks "launcher keeps the placeholder's error out of the hook's output" "$out" "Python was not found"
launch "$L/root" block.py "$L/stub" "$L/real" >/dev/null
check "launcher hands a blocking hook's exit code through" 2 $?
out=$(launch "$L/root" h.py "$L/two")
contains "launcher passes a python that is not Python 3 and starts the hook as py" "$out" "ran:hello"
lacks "launcher never runs the hook under a python that is not Python 3" "$out" "wrong python"
out=$(launch "$L/root" h.py "$L/none"); rc=$?
check "launcher fails as a bare python3 does where no name runs a Python" 49 $rc
contains "launcher leaves the missing Python's own error for the person to read" "$out" "Python was not found"
out=$(printf '{"prompt":"hello"}' | CLAUDE_PLUGIN_ROOT="$L/root" sh -c "$(command_for h.py)" 2>&1)
contains "launcher starts the hook on a machine whose python3 runs" "$out" "ran:hello"
printf 'import sys\nprint("utf8:%%d" %% sys.flags.utf8_mode)\n' > "$L/root/hooks/mode.py"
out=$(CLAUDE_PLUGIN_ROOT="$L/root" PYTHONUTF8=0 sh -c "$(command_for mode.py)" 2>&1)
contains "launcher starts the hook reading and writing UTF-8 whatever the system's encoding" "$out" "utf8:1"
# The locale is named because Python turns the mode on by itself under C or POSIX, as 3.15 does everywhere.
out=$(unset PYTHONUTF8; LC_ALL=en_US.UTF-8 CLAUDE_PLUGIN_ROOT="$L/root" sh -c "$(command_for mode.py)" 2>&1)
contains "launcher turns UTF-8 mode on where the environment does not name it" "$out" "utf8:1"
reader() { # $1 = file; a name that runs no Python and reads whatever input it is handed
  printf '#!/bin/sh\ncat >/dev/null\nexit 49\n' > "$1"; chmod +x "$1"
}
mkdir -p "$L/reads3" "$L/reads" "$L/both"
reader "$L/reads3/python3"; wrapper "$L/reads3/python"
out=$(launch "$L/root" h.py "$L/reads3")
contains "launcher keeps the hook's input from a python3 that reads its own" "$out" "ran:hello"
placeholder "$L/reads/python3"; reader "$L/reads/python"; wrapper "$L/reads/py"
out=$(launch "$L/root" h.py "$L/reads")
contains "launcher keeps the hook's input from a python that reads its own" "$out" "ran:hello"
wrapper "$L/both/python3"
printf '#!/bin/sh\necho "ran under python"\n' > "$L/both/python"; chmod +x "$L/both/python"
out=$(launch "$L/root" h.py "$L/both")
contains "launcher starts the hook as python3 where python runs too" "$out" "ran:hello"
lacks "launcher never prefers python to a python3 that runs" "$out" "ran under python"
out=$(launch "$L/bare" h.py "$L/stub" "$L/real"); rc=$?
check "a plugin folder without the launcher leaves the command silent, as one without the hook does" 0 $rc
empty "a plugin folder without the launcher prints nothing" "$out"

"$PY" -c 'import json, sys
commands = [hook["command"] for groups in json.load(open(sys.argv[1]))["hooks"].values() for group in groups for hook in group["hooks"]]
tail = "; l=\"${CLAUDE_PLUGIN_ROOT}/hooks/run-python.sh\"; [ -f \"$f\" ] && [ -f \"$l\" ] || exit 0; . \"$l\""
sys.exit(0 if commands and all(c.endswith(tail) and "python3" not in c for c in commands) else 1)' "$ROOT/hooks/hooks.json"
check "every registered command starts its hook through the launcher" 0 $?
}
launcher_rows

if [ $owed -gt 0 ]; then
  echo "$owed row(s) UNMEASURED, the machine too loaded for their time budget; a run on a quiet machine is owed:$unmeasured"
fi
if [ $fails -eq 0 ] && [ $owed -eq 0 ]; then
  echo "ALL PASS"
  exit 0
fi
echo "$fails test(s) failing"
exit 1
