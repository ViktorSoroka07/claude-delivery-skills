#!/bin/zsh
# One arm of a hand round on a review-pr language-server case: fresh headless
# sessions run in parallel, each in its own fixture clone, config directory and
# review folder.
#
# Usage: run-arm.sh <case dir> <repo> <commit> <round dir> <rep name>...
# The arm's plugin is the commit's .claude-plugin, skills, agents and hooks,
# exported under a neutral name, so nothing a rep can read - its paths, the
# plugin's own eval cases - says which arm it is in; <round dir>/arms.txt keeps
# the mapping. A rep that misses the review folder's variable falls back to
# XDG_STATE_HOME, which is the rep's own too, as the eval runner sets it.
# Needs csharp-ls and the .NET 10 SDK on the PATH and DOTNET_ROOT set. MODEL
# picks the model (default sonnet), CLAUDE_BIN the binary, BUDGET_USD and
# WALL_SECONDS each rep's limits. SERIAL=1 runs the reps one after another: a
# headless rep has no scratchpad and puts its review worktrees under the
# machine's /tmp, named for the branch, so two reps of one branch running
# together meet on one path - the later one's `git worktree add` fails unseen
# and it reads, or tries to enter, the other rep's tree. Reps of one branch
# whose rows read a worktree are run serially.
#
# Each rep starts from an empty environment but for a whitelist, so nothing of
# the launching session reaches it (its effort, its ids, a wrapper's hooks), and
# from a fresh CLAUDE_CONFIG_DIR, so no operator instruction file, setting or
# installed plugin does; CLAUDE_SECURESTORAGE_CONFIG_DIR set empty keeps the
# login. HOME stays the operator's, since a rep under another HOME is not
# logged in, so a rep that spells the review folder as ~/.local/state rather
# than reading its variables writes into the operator's own; every file or
# folder newer than the rep's fixture there is listed in
# <rep>/outside-writes.txt, for the grade and for the operator to remove - a
# folder too, since a rep whose write a hook stopped can leave the empty
# folders its mkdir made. EnterWorktree with a path asks the
# user every time, and in a headless session the ask is a refusal, so
# permissions are bypassed in both arms, standing in for the user's yes, with
# the destructive commands denied.
set -u
case_dir=${1:A} repo=${2:A} commit=$3 round=${4:A}
shift 4
model=${MODEL:-sonnet}
claude_bin=${CLAUDE_BIN:-/opt/homebrew/bin/claude}
budget=${BUDGET_USD:-4}
wall=${WALL_SECONDS:-2700}
[ -f "$case_dir/prompt.txt" ] || { print -u2 "no prompt.txt in $case_dir"; exit 1; }
command -v csharp-ls >/dev/null || { print -u2 "csharp-ls is not on the PATH"; exit 1; }
: "${DOTNET_ROOT:?set DOTNET_ROOT to the .NET SDK root}"
[ $# -gt 0 ] || { print -u2 "name at least one rep"; exit 1; }
d=$round
while [ "$d" != / ]; do
  for f in CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md; do
    [ -e "$d/$f" ] && { print -u2 "$d/$f would load into every rep; pick a round dir outside it"; exit 1; }
  done
  d=${d:h}
done
prompt=$(<"$case_dir/prompt.txt")
settings='{"outputStyle":"default","permissions":{"deny":["Bash(rm -rf:*)","Bash(sudo:*)","Bash(git push:*)"]}}'
operator_reviews=${XDG_STATE_HOME:-$HOME/.local/state}/delivery-skills/review-pr
clean_path=${(j.:.)${(@)${(s.:.)PATH}:#*cmux*}}
mkdir -p "$round"
"$claude_bin" --version > "$round/claude-version.txt"

lsp=$round/lsp
mkdir -p "$lsp/.claude-plugin"
cat > "$lsp/.claude-plugin/plugin.json" <<'EOF'
{
  "name": "round-csharp-lsp",
  "version": "0.0.1",
  "description": "The C# language server as the official C# LSP plugin declares it",
  "lspServers": {
    "csharp-ls": { "command": "csharp-ls", "extensionToLanguage": { ".cs": "csharp" } }
  }
}
EOF

n=1
until mkdir "$round/p$n" 2>/dev/null; do n=$((n + 1)); done
plugin=$round/p$n
git -C "$repo" archive "$commit" .claude-plugin skills agents hooks | tar -x -C "$plugin" || exit 1
print -r -- "p$n $commit ${case_dir:t}: $*" >> "$round/arms.txt"

one_rep() {
  local name=$1 r=$round/$1 rc
  [ -e "$r" ] && { print "$name: already exists"; return 1; }
  mkdir -p "$r/cfg" "$r/reviews" "$r/billing" "$r/tmp" "$r/state"
  (cd "$r/billing" && sh "$case_dir/fixture.sh") > "$r/fixture.log" 2>&1 || { print "$name: fixture failed"; return 1; }
  print -r -- "$(date '+%H:%M:%S') $name start"
  (cd "$r/billing" && env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" SHELL="$SHELL" \
    PATH="$clean_path" LANG="${LANG:-en_US.UTF-8}" TMPDIR="$r/tmp" DOTNET_ROOT="$DOTNET_ROOT" \
    CLAUDE_CONFIG_DIR="$r/cfg" CLAUDE_SECURESTORAGE_CONFIG_DIR= \
    CLAUDE_CODE_PLUGIN_DIRS="$plugin:$lsp" \
    DELIVERY_SKILLS_REVIEW_DIR="$r/reviews" XDG_STATE_HOME="$r/state" DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    perl -e 'alarm shift; exec @ARGV' "$wall" \
    "$claude_bin" -p "$prompt" --model "$model" --permission-mode bypassPermissions \
      --settings "$settings" --max-budget-usd "$budget" --output-format stream-json --verbose \
      < /dev/null > "$r/rep.jsonl" 2> "$r/stderr.txt")
  rc=$?
  find "$operator_reviews" -newer "$r/fixture.log" > "$r/outside-writes.txt" 2>/dev/null
  [ -s "$r/outside-writes.txt" ] && print -r -- "$name wrote into $operator_reviews; see $r/outside-writes.txt"
  print -r -- "$(date '+%H:%M:%S') $name exit $rc"
}

for name in "$@"; do
  if [ -n "${SERIAL:-}" ]; then one_rep "$name"; else one_rep "$name" & fi
done
wait
