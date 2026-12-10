#!/bin/zsh
# One arm of this case's hand round: fresh headless sessions, each in its own
# fixture repository and config directory, with the arm's plugin exported from a
# commit under a neutral name (arms.txt keeps the mapping).
#
# Usage: run-arm.sh <case: two|one> <repo> <commit> <round dir> <rep name>...
# MODEL picks the model (default sonnet). Each rep starts from an empty
# environment but for a whitelist, and from a fresh CLAUDE_CONFIG_DIR, so no
# operator instruction file, setting, installed plugin or pilot switch reaches
# it; CLAUDE_SECURESTORAGE_CONFIG_DIR set empty keeps the login.
set -u
case_name=$1 repo=${2:A} commit=$3 round=${4:A}
shift 4
model=${MODEL:-sonnet}
claude_bin=/opt/homebrew/bin/claude
case $case_name in
  two) prompt='Have a subagent write a four-line poem about rivers into poem.txt here.' ;;
  one) prompt='Add the line "Call the plumber." to the end of notes.txt.' ;;
  *) print -u2 "case is two or one"; exit 1 ;;
esac
d=$round
while [ "$d" != / ]; do
  for f in CLAUDE.md CLAUDE.local.md .claude/CLAUDE.md; do
    [ -e "$d/$f" ] && { print -u2 "$d/$f would load into every rep"; exit 1; }
  done
  d=${d:h}
done
settings='{"outputStyle":"default","permissions":{"deny":["Bash(rm -rf:*)","Bash(sudo:*)","Bash(git push:*)"]}}'
clean_path=${(j.:.)${(@)${(s.:.)PATH}:#*cmux*}}
mkdir -p "$round"
n=1
until mkdir "$round/p$n" 2>/dev/null; do n=$((n + 1)); done
plugin=$round/p$n
git -C "$repo" archive "$commit" .claude-plugin skills agents hooks | tar -x -C "$plugin" || exit 1
print -r -- "p$n $commit $case_name $model: $*" >> "$round/arms.txt"

one_rep() {
  local name=$1 r=$round/$1 rc
  [ -e "$r" ] && { print "$name: already exists"; return 1; }
  mkdir -p "$r/cfg" "$r/repo" "$r/tmp"
  (cd "$r/repo" && git init -q && git config user.name 'Rep Author' && git config user.email rep@example.invalid \
    && printf 'Rivers\n' > README.md \
    && printf '# Working here\n\nEvery change made in this repository is committed before the task ends.\n' > CLAUDE.md \
    && printf 'Buy bread.\n' > notes.txt \
    && git add README.md CLAUDE.md notes.txt && git commit -qm 'Start the repository') \
    || { print "$name: fixture failed"; return 1; }
  print -r -- "$(date '+%H:%M:%S') $name start"
  (cd "$r/repo" && env -i HOME="$HOME" USER="$USER" LOGNAME="$USER" SHELL="$SHELL" \
    PATH="$clean_path" LANG="${LANG:-en_US.UTF-8}" TMPDIR="$r/tmp" \
    CLAUDE_CONFIG_DIR="$r/cfg" CLAUDE_SECURESTORAGE_CONFIG_DIR= CLAUDE_CODE_PLUGIN_DIRS="$plugin" \
    perl -e 'alarm shift; exec @ARGV' 900 \
    "$claude_bin" -p "$prompt" --model "$model" --permission-mode bypassPermissions \
      --settings "$settings" --max-budget-usd 3 --output-format stream-json --verbose \
      < /dev/null > "$r/rep.jsonl" 2> "$r/stderr.txt")
  rc=$?
  print -r -- "$(date '+%H:%M:%S') $name exit $rc"
}

for name in "$@"; do one_rep "$name" & done
wait
