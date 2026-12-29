#!/bin/zsh
# Reps of one situation of this case on one commit, in parallel.
#
# Usage: run-arm.sh <situation> <repo> <commit> <round dir> <rep name>...
# CLAUDE_CONFIG_DIR names the login the reps run under and is required, so a
# round never falls back to whatever account the machine's CLI is signed in to.
# MODEL picks the model (default sonnet), BUDGET_USD and WALL_SECONDS bound each
# turn. A rep is <round dir>/<rep name>/: the workspace in w/, each turn's
# stream in turn<n>.jsonl. The round dir sits outside any folder with a
# CLAUDE.md.
set -u
here=${0:A:h} situation=$1 repo=${2:A} commit=$3 round=${4:A}
shift 4
: "${CLAUDE_CONFIG_DIR:?name the login the reps run under}"
bin=$(command -v claude)
prompts=("$here"/prompts/$situation*.txt(N))
[ $#prompts -gt 0 ] || { print -u2 "no prompts for $situation"; exit 1; }
d=$round
while [ "$d" != / ]; do
  for f in CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md; do
    [ -e "$d/$f" ] && { print -u2 "$d/$f would load into every rep"; exit 1; }
  done
  d=${d:h}
done
plugin=$round/plugin-$(git -C "$repo" rev-parse --short "$commit")
if [ ! -d "$plugin" ]; then
  mkdir -p "$plugin"
  git -C "$repo" archive "$commit" .claude-plugin skills agents hooks | tar -x -C "$plugin" || exit 1
fi
settings='{"permissions":{"deny":["Bash(rm -rf:*)","Bash(rm -r:*)","Bash(sudo:*)","Bash(git push:*)"]}}'

one_rep() {
  local r=$round/$1 n=0 p resume=()
  mkdir -p "$r/w" && cd "$r/w" && sh "$here/fixture.sh" || return 1
  print -r -- "$plugin" > "$r/plugin.txt"
  for p in $prompts; do
    n=$((n + 1))
    env -i HOME="$HOME" USER="$USER" PATH=/opt/homebrew/bin:/usr/bin:/bin LANG=en_US.UTF-8 \
      CLAUDE_CONFIG_DIR="$CLAUDE_CONFIG_DIR" \
      perl -e 'alarm shift; exec @ARGV' "${WALL_SECONDS:-600}" \
      "$bin" -p "$(<$p)" $resume --model "${MODEL:-sonnet}" --plugin-dir "$plugin" \
      --strict-mcp-config --settings "$settings" --permission-mode bypassPermissions \
      --max-budget-usd "${BUDGET_USD:-0.6}" --output-format stream-json --verbose \
      > "$r/turn$n.jsonl" 2> "$r/turn$n.err" < /dev/null
    print -r -- "$1 turn $n rc=$?"
    resume=(--resume "$(python3 -c 'import json,sys
print(next(d["session_id"] for d in map(json.loads,open(sys.argv[1])) if d.get("session_id")))' "$r/turn$n.jsonl")")
  done
}
for rep in "$@"; do one_rep "$rep" & done
wait
