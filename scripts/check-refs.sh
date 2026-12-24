#!/bin/sh
# Read-only reference-integrity gate. Verifies that the tree's internal
# references resolve: references/*.md named by skills (their own or another
# skill's, as ../<skill>/references/*.md), delivery-skills:<name>
# mentions, hooks.json command paths, relative markdown links, each replay
# case's history.jsonl against what its generator builds from the tree, skill
# bodies free of positional arguments, and SKILL.md sizes. Exit 0
# clean; exit 1 with one BROKEN line per failure. Optional $1 = tree root.
# shellcheck disable=SC2013  # word-splitting the $(grep) and $(git ls-files)
# loops is intended: grep tokens are spaceless by their charsets, and tracked
# paths in this repo contain no whitespace.
set -u
ROOT=${1:-$(cd "$(dirname "$0")/.." && pwd)}
fails=0

broken() {
  echo "BROKEN: $1"
  fails=$((fails+1))
}

# 1. references/*.md named by each SKILL.md exist beside it, or, named as
#    ../<skill>/references/*.md, beside that other skill.
for f in "$ROOT"/skills/*/SKILL.md; do
  [ -f "$f" ] || continue
  d=$(dirname "$f")
  for r in $(grep -oE '(\.\./[A-Za-z0-9._-]+/)?references/[A-Za-z0-9._-]+\.md' "$f" | sort -u); do
    [ -f "$d/$r" ] || broken "$f names $r"
  done
done

# 2. delivery-skills:<name> mentions resolve to a skill dir or an agent file.
for n in $(grep -rhoI 'delivery-skills:[a-z][a-z-]*' "$ROOT/skills" "$ROOT/agents" "$ROOT/hooks" "$ROOT/README.md" 2>/dev/null | sed 's/^delivery-skills://' | sort -u); do
  [ -d "$ROOT/skills/$n" ] || [ -f "$ROOT/agents/$n.md" ] || broken "delivery-skills:$n resolves to nothing"
done

# 3. hooks.json command paths exist.
for c in $(grep -o '{CLAUDE_PLUGIN_ROOT}[^"\\ ]*' "$ROOT/hooks/hooks.json" | sed 's|^{CLAUDE_PLUGIN_ROOT}/||'); do
  [ -f "$ROOT/$c" ] || broken "hooks.json command $c"
done

# 4. Relative links in tracked markdown resolve. docs/ is excluded (plan
#    documents carry fenced example links that resolve nowhere), and so is
#    each eval case's prompt.md, whose links name files in the fixture the
#    run is handed rather than in this tree. The target charset admits only
#    path-like tokens, so prose and inline code around a "](" never produce
#    a match.
for m in $(cd "$ROOT" && git ls-files '*.md' ':!docs/*' ':!evals/*/prompt.md'); do
  dir=$(dirname "$ROOT/$m")
  for t in $(grep -o ']([A-Za-z0-9._/#:-]*)' "$ROOT/$m" | sed 's/^](//;s/)$//'); do
    case "$t" in
      http:*|https:*|"#"*|mailto:*|"") continue ;;
    esac
    t=${t%%#*}
    [ -n "$t" ] || continue
    [ -e "$dir/$t" ] || broken "$m links $t"
  done
done

# 5. Each replay case's history.jsonl is byte-identical to what its
#    make-history.py builds from the tree now, the brief and the skill it
#    seeds included.
BUILT=$(mktemp)
trap 'rm -f "$BUILT"' EXIT
for g in "$ROOT"/evals/*/make-history.py; do
  [ -f "$g" ] || continue
  h=$(dirname "$g")/history.jsonl
  if ! python3 "$g" "$BUILT" >/dev/null 2>&1; then
    broken "${g#"$ROOT"/} fails to build"
  elif ! cmp -s "$BUILT" "$h"; then
    broken "${h#"$ROOT"/} is stale - run: python3 ${g#"$ROOT"/}"
  fi
done

# 6. No skill body names a positional argument. The loader replaces $0
#    through $9 with the invocation's arguments whenever the skill is called
#    with any, so an awk or shell snippet naming a field reaches the session
#    rewritten and prints nothing. A referenced file is read, not loaded, so
#    a snippet that needs a field lives there.
for f in "$ROOT"/skills/*/SKILL.md; do
  [ -f "$f" ] || continue
  for n in $(grep -nE '\$[0-9]' "$f" | cut -d: -f1); do
    broken "${f#"$ROOT"/}:$n names a positional argument the loader rewrites"
  done
done

# 7. Every SKILL.md is at most 18,000 bytes. After a compaction the harness
#    gives a loaded skill back from its start and cuts the rest, near 18,000
#    characters at the lowest seen, so a rule past that is lost with nothing
#    said. Bytes are never fewer than characters, so the count errs early.
#    review-pr is over the limit and is the one exception.
SKILL_BYTES=18000
for f in "$ROOT"/skills/*/SKILL.md; do
  [ -f "$f" ] || continue
  [ "$(basename "$(dirname "$f")")" = review-pr ] && continue
  size=$(($(wc -c < "$f")))
  [ "$size" -le "$SKILL_BYTES" ] || broken "${f#"$ROOT"/} is $size bytes, over the $SKILL_BYTES a compaction gives back - shorten it, or move text only some sessions need to references/"
done

if [ "$fails" -gt 0 ]; then
  echo "$fails broken reference(s)"
  exit 1
fi
echo "references OK"
