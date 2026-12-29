#!/bin/sh
# Self-tests for the repo-consistency gates (check-refs.sh + generate-inventory.sh).
# Each test builds a throwaway mini-plugin in mktemp and proves a planted break
# is caught and a clean tree passes. Run from anywhere inside the repo; exits
# non-zero on any FAIL.
# shellcheck disable=SC2016  # fixture printfs must write literal ${CLAUDE_PLUGIN_ROOT}
# and backticks into files, never expand them.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
fails=0

CHECK="$ROOT/scripts/check-refs.sh"

check() { # $1 = description, $2 = expected exit, $3 = actual exit
  if [ "$2" = "$3" ]; then
    echo "PASS: $1"
  else
    echo "FAIL: $1 (expected exit $2, got $3)"
    fails=$((fails+1))
  fi
}

mkplugin() { # a minimal valid plugin tree the checks accept
  P="$WORK/$1"
  mkdir -p "$P/skills/demo/references" "$P/agents" "$P/hooks" "$P/.claude-plugin"
  printf -- '---\nname: demo\ndescription: demo\n---\nSee references/how.md, `delivery-skills:demo`, and the `delivery-skills:helper` agent.\n' > "$P/skills/demo/SKILL.md"
  printf 'how\n' > "$P/skills/demo/references/how.md"
  printf 'agent\n' > "$P/agents/helper.md"
  printf '{"hooks":{"PostToolUse":[{"matcher":"Edit","hooks":[{"type":"command","command":"python3 \\"${CLAUDE_PLUGIN_ROOT}/hooks/h.py\\""}]}],"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"python3 \\"${CLAUDE_PLUGIN_ROOT}/hooks/h2.py\\""}]}]}}\n' > "$P/hooks/hooks.json"
  printf '"""PostToolUse hook (Edit): warn on a demo edit. A second sentence."""\n' > "$P/hooks/h.py"
  printf '"""PreToolUse hook (Bash): stop a demo\ncommand once.\n\nDetail."""\n' > "$P/hooks/h2.py"
  printf '# Hooks\n\n<!-- hooks -->\n<!-- /hooks -->\n\n### Demo edit: `h.py`\n\nentry\n\n### Demo stop: `h2.py`\n\nentry\n' > "$P/hooks/README.md"
  printf '# Demo\n\nplugin - <!-- inventory -->one skills, one agent types, and two warn-only hooks<!-- /inventory --> - end. [link](skills/demo/SKILL.md)\n[ext](https://example.com/x) and prose with `](` then capture to `)` here.\n\n- **Five agent types** ([`agents/`](agents/)) - stale.\n- **Nine hooks** ([`hooks/`](hooks/)) - stale.\n\n<!-- triggers -->\n<!-- /triggers -->\n' > "$P/README.md"
  printf '{\n  "name": "demo",\n  "description": "One skills, one agents, and one warn-only hooks that harden the path from idea to merged PR - tail."\n}\n' > "$P/.claude-plugin/plugin.json"
  printf '{\n  "name": "demo-mkt",\n  "description": "no counts here",\n  "plugins": [\n    {\n      "name": "demo",\n      "description": "One skills, one agents, and one warn-only hooks that harden the path from idea to merged PR."\n    }\n  ]\n}\n' > "$P/.claude-plugin/marketplace.json"
  ( cd "$P" && git init -q . && git config user.name T && git config user.email t@e.co && git add -A && git commit -qm init )
}

# 1. A clean tree passes.
mkplugin t1
sh "$CHECK" "$WORK/t1" >/dev/null 2>&1
check "clean tree passes check-refs" 0 $?

# 2. A SKILL.md naming a missing references file fails.
mkplugin t2
rm "$WORK/t2/skills/demo/references/how.md"
sh "$CHECK" "$WORK/t2" >/dev/null 2>&1
check "missing references file is caught" 1 $?

# 2b. A SKILL.md naming another skill's references file resolves beside that
#     skill; the same name with the file missing fails.
mkplugin t2b
mkdir -p "$WORK/t2b/skills/other/references"
printf 'theirs\n' > "$WORK/t2b/skills/other/references/theirs.md"
printf 'Mechanics: `../other/references/theirs.md`.\n' >> "$WORK/t2b/skills/demo/SKILL.md"
( cd "$WORK/t2b" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t2b" >/dev/null 2>&1
check "another skill's references file resolves beside that skill" 0 $?
rm "$WORK/t2b/skills/other/references/theirs.md"
sh "$CHECK" "$WORK/t2b" >/dev/null 2>&1
check "another skill's missing references file is caught" 1 $?

# 3. A delivery-skills:<name> with no skill dir or agent file fails.
mkplugin t3
printf 'Also `delivery-skills:ghost`.\n' >> "$WORK/t3/skills/demo/SKILL.md"
( cd "$WORK/t3" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t3" >/dev/null 2>&1
check "unresolvable delivery-skills name is caught" 1 $?

# 3b. The session brief's pointers are read as well; a hook's bytecode cache,
#     which holds the pattern's prefix, is not.
mkplugin t3b
printf 'Owned by `delivery-skills:demo`.\n' > "$WORK/t3b/hooks/session-brief.md"
mkdir -p "$WORK/t3b/hooks/__pycache__"
printf 'a\000`delivery-skills:z\n' > "$WORK/t3b/hooks/__pycache__/h.cpython-314.pyc"
( cd "$WORK/t3b" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t3b" >/dev/null 2>&1
check "live brief pointer and a cached binary under hooks/ pass" 0 $?
printf 'And `delivery-skills:ghost`.\n' >> "$WORK/t3b/hooks/session-brief.md"
( cd "$WORK/t3b" && git add -A && git commit -qm y )
sh "$CHECK" "$WORK/t3b" >/dev/null 2>&1
check "unresolvable delivery-skills name in the session brief is caught" 1 $?

# 4. A hooks.json command pointing at a missing file fails.
mkplugin t4
rm "$WORK/t4/hooks/h.py"
sh "$CHECK" "$WORK/t4" >/dev/null 2>&1
check "dangling hooks.json command path is caught" 1 $?

# 5. A relative markdown link with a missing target fails.
mkplugin t5
printf '\n[dead](skills/gone/SKILL.md)\n' >> "$WORK/t5/README.md"
( cd "$WORK/t5" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t5" >/dev/null 2>&1
check "broken relative markdown link is caught" 1 $?

# 5b. Committed docs/ content full of example links and prose around "](
#     never fails class 4 - plan documents are excluded by design.
mkplugin t5b
mkdir -p "$WORK/t5b/docs/plans"
printf 'A plan. [dead](skills/gone/SKILL.md) and prose with `](` then capture to `)` inline.\n' > "$WORK/t5b/docs/plans/p.md"
( cd "$WORK/t5b" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t5b" >/dev/null 2>&1
check "committed plan doc with example links passes" 0 $?

# 5c. An eval case's prompt links files of the fixture its run is handed, so
#     its links pass; the same dead link in the case's own record still fails.
mkplugin t5c
mkdir -p "$WORK/t5c/evals/demo-case/results"
printf 'Add this page:\n\n```markdown\nSee [Retries](retries.md).\n```\n' > "$WORK/t5c/evals/demo-case/prompt.md"
( cd "$WORK/t5c" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t5c" >/dev/null 2>&1
check "eval case prompt with fixture-relative links passes" 0 $?
printf 'The run linked [Retries](retries.md).\n' > "$WORK/t5c/evals/demo-case/results/manual-run.md"
( cd "$WORK/t5c" && git add -A && git commit -qm y )
sh "$CHECK" "$WORK/t5c" >/dev/null 2>&1
check "dead link in an eval case record is still caught" 1 $?

# 5d. A replay case's history is rebuilt from the tree into a temporary file:
#     a brief line or a skill line the fixture was not regenerated for fails,
#     and the committed fixture is left as it was.
mkplugin t5d
mkdir -p "$WORK/t5d/evals/replay" "$WORK/t5d/skills/tracking-open-asks"
cp "$ROOT/evals/tracking-open-asks-rederives-the-closing-list/make-history.py" "$WORK/t5d/evals/replay/"
printf 'The brief.\n' > "$WORK/t5d/hooks/session-brief.md"
printf -- '---\nname: tracking-open-asks\ndescription: d\n---\n\nThe skill.\n' > "$WORK/t5d/skills/tracking-open-asks/SKILL.md"
python3 "$WORK/t5d/evals/replay/make-history.py" >/dev/null
( cd "$WORK/t5d" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t5d" >/dev/null 2>&1
check "a replay fixture built from the current brief passes" 0 $?
printf 'A line added since.\n' >> "$WORK/t5d/hooks/session-brief.md"
( cd "$WORK/t5d" && git add -A && git commit -qm y )
sh "$CHECK" "$WORK/t5d" >/dev/null 2>&1
check "a replay fixture older than the brief is caught" 1 $?
( cd "$WORK/t5d" && git diff --quiet )
check "the check leaves the committed fixture as it was" 0 $?
python3 "$WORK/t5d/evals/replay/make-history.py" >/dev/null
printf 'A skill line added since.\n' >> "$WORK/t5d/skills/tracking-open-asks/SKILL.md"
( cd "$WORK/t5d" && git add -A && git commit -qm z )
sh "$CHECK" "$WORK/t5d" >/dev/null 2>&1
check "a replay fixture older than the skill it seeds is caught" 1 $?

# 5e. A skill body naming a positional argument fails, because the loader
#     rewrites it; the same snippet in a referenced file, which is read rather
#     than loaded, and the $ARGUMENTS placeholder itself both pass.
mkplugin t5e
printf 'Key: `ssh -G host | awk '"'"'$1 == "hostname" { print $2 }'"'"'`.\n' > "$WORK/t5e/skills/demo/references/how.md"
printf 'Run it on $ARGUMENTS.\n' >> "$WORK/t5e/skills/demo/SKILL.md"
( cd "$WORK/t5e" && git add -A && git commit -qm x )
sh "$CHECK" "$WORK/t5e" >/dev/null 2>&1
check "positional argument in a referenced file and the arguments placeholder pass" 0 $?
printf 'Key: `ssh -G host | awk '"'"'$1 == "hostname" { print $2 }'"'"'`.\n' >> "$WORK/t5e/skills/demo/SKILL.md"
( cd "$WORK/t5e" && git add -A && git commit -qm y )
sh "$CHECK" "$WORK/t5e" >/dev/null 2>&1
check "positional argument in a skill body is caught" 1 $?

# 5f. A SKILL.md of 18,000 bytes passes and one byte more fails, counted in
#     bytes: a dash of three bytes is not one, which only a UTF-8 locale can
#     tell. review-pr alone may be longer.
mkplugin t5f
fill() { # $1 = file, $2 = size in bytes to pad it to
  short=$(($2 - $(wc -c < "$1")))
  head -c "$short" /dev/zero | tr '\0' 'x' >> "$1"
}
fill "$WORK/t5f/skills/demo/SKILL.md" 18000
sh "$CHECK" "$WORK/t5f" >/dev/null 2>&1
check "a skill at the size limit passes" 0 $?
printf 'x' >> "$WORK/t5f/skills/demo/SKILL.md"
sh "$CHECK" "$WORK/t5f" 2>&1 | grep -q 'BROKEN: skills/demo/SKILL.md is 18001 bytes'
check "a skill one byte over the limit is caught by name and size" 0 $?
mkplugin t5g
fill "$WORK/t5g/skills/demo/SKILL.md" 17998
printf '\342\200\224' >> "$WORK/t5g/skills/demo/SKILL.md"
LC_ALL=en_US.UTF-8 sh "$CHECK" "$WORK/t5g" >/dev/null 2>&1
check "a skill over the limit in bytes and under it in characters is caught" 1 $?
mkplugin t5h
mkdir -p "$WORK/t5h/skills/review-pr"
cp "$WORK/t5h/skills/demo/SKILL.md" "$WORK/t5h/skills/review-pr/SKILL.md"
sed -i.bak 's|See references/how.md, ||' "$WORK/t5h/skills/review-pr/SKILL.md"
fill "$WORK/t5h/skills/review-pr/SKILL.md" 18001
sh "$CHECK" "$WORK/t5h" >/dev/null 2>&1
check "review-pr may be over the limit" 0 $?

GEN="$ROOT/scripts/generate-inventory.sh"

# 6. The generator rewrites a stale count from the tree, and the result is
#    valid JSON.
mkplugin t6
mkdir -p "$WORK/t6/skills/extra"
printf -- '---\nname: extra\ndescription: Use when extra things happen\n---\nbody\n' > "$WORK/t6/skills/extra/SKILL.md"
sh "$GEN" "$WORK/t6" >/dev/null 2>&1
check "generator run succeeds on a stale tree" 0 $?
grep -q 'Two skills, one agent,' "$WORK/t6/.claude-plugin/plugin.json"
check "plugin.json count regenerated with per-count plurals" 0 $?
grep -q 'two hooks' "$WORK/t6/.claude-plugin/plugin.json"
check "hooks counted from hooks.json entries" 0 $?
grep -q 'two skills, one agent type,' "$WORK/t6/README.md"
check "README marker region regenerated with per-count plurals" 0 $?
grep -q '^- \*\*One agent type\*\* (\[`agents/`\]' "$WORK/t6/README.md"
check "README agents heading regenerated, singular" 0 $?
grep -q '^- \*\*Two hooks\*\* (\[`hooks/`\]' "$WORK/t6/README.md"
check "README hooks heading regenerated" 0 $?
python3 -c "import json;json.load(open('$WORK/t6/.claude-plugin/plugin.json'));json.load(open('$WORK/t6/.claude-plugin/marketplace.json'))"
check "surgered manifests still parse as JSON" 0 $?

# 6a. A script registered on two events is one hook, not two.
mkplugin t6a
python3 - "$WORK/t6a/hooks/hooks.json" <<'PYEOF'
import json, sys
cfg = json.load(open(sys.argv[1]))
cfg["hooks"]["Stop"] = [{"hooks": [dict(cfg["hooks"]["PostToolUse"][0]["hooks"][0])]}]
json.dump(cfg, open(sys.argv[1], "w"))
PYEOF
sh "$GEN" "$WORK/t6a" >/dev/null 2>&1
grep -q 'two hooks' "$WORK/t6a/.claude-plugin/plugin.json"
check "a hook registered on two events is counted once" 0 $?

# 6b. The trigger index is built from each skill's own description: the "Use
#     when " opener is dropped so the table header completes the sentence, and
#     a description that does not open that way is carried through whole.
grep -q '| extra things happen | \[`extra`\](skills/extra/SKILL.md) |' "$WORK/t6/README.md"
check "trigger row drops the Use-when opener" 0 $?
grep -q '| demo | \[`demo`\](skills/demo/SKILL.md) |' "$WORK/t6/README.md"
check "trigger row without the opener is carried through whole" 0 $?
mkplugin t6c
printf -- '---\nname: demo\ndescription: "Use when quoted: a value YAML must quote"\n---\nbody\n' > "$WORK/t6c/skills/demo/SKILL.md"
sh "$GEN" "$WORK/t6c" >/dev/null 2>&1
grep -q '| quoted: a value YAML must quote | \[`demo`\](skills/demo/SKILL.md) |' "$WORK/t6c/README.md"
check "trigger row carries a quoted description without its quotes" 0 $?
grep -q 'Reach for it when | Skill' "$WORK/t6/README.md"
check "trigger table carries its header" 0 $?

# 7. The generator is idempotent: a second run succeeds and changes nothing.
#    The exit-code check keeps this group from passing vacuously when the
#    generator is missing entirely.
( cd "$WORK/t6" && git add -A && git commit -qm gen )
sh "$GEN" "$WORK/t6" >/dev/null 2>&1
check "second generator run exits 0" 0 $?
( cd "$WORK/t6" && git diff --quiet )
check "second generator run is a no-op" 0 $?

# 7b. A hand-edit inside a marker region is drift, and the generator is what
#     reverts it - the region carries the skill's words, never an editor's.
( cd "$WORK/t6" && sed 's/| extra things happen |/| an editor made this up |/' README.md > R && mv R README.md )
sh "$GEN" "$WORK/t6" >/dev/null 2>&1
grep -q 'an editor made this up' "$WORK/t6/README.md"
check "hand-edited trigger text is regenerated away" 1 $?

# 7c. Missing trigger markers fail loudly, the same as the inventory markers.
mkplugin t7c
sed 's/<!-- triggers -->//;s/<!-- \/triggers -->//' "$WORK/t7c/README.md" > "$WORK/t7c/R"
mv "$WORK/t7c/R" "$WORK/t7c/README.md"
sh "$GEN" "$WORK/t7c" >/dev/null 2>&1
check "missing trigger markers fail the generator" 1 $?

# 8. Prose outside the canonical statements is never touched.
grep -q 'no counts here' "$WORK/t6/.claude-plugin/marketplace.json"
check "top-level marketplace description untouched" 0 $?

# 9. The count guard: a tree whose canonical anchors are missing fails
#    loudly instead of splicing the wrong text.
mkplugin t9
sed 's/<!-- inventory -->//;s/<!-- \/inventory -->//' "$WORK/t9/README.md" > "$WORK/t9/README.tmp"
mv "$WORK/t9/README.tmp" "$WORK/t9/README.md"
sh "$GEN" "$WORK/t9" >/dev/null 2>&1
check "missing markers fail the generator" 1 $?

mkplugin t9a
sed '/^- \*\*Nine hooks\*\*/d' "$WORK/t9a/README.md" > "$WORK/t9a/README.tmp"
mv "$WORK/t9a/README.tmp" "$WORK/t9a/README.md"
sh "$GEN" "$WORK/t9a" >/dev/null 2>&1
check "a missing hooks heading fails the generator" 1 $?

# 10. The trigger index follows the catalog's order when the README carries
#     one, so the table groups the way the prose does.
mkplugin t10
mkdir -p "$WORK/t10/skills/extra"
printf -- '---\nname: extra\ndescription: Use when extra things happen\n---\nbody\n' > "$WORK/t10/skills/extra/SKILL.md"
printf '\n## What each skill solves\n\n### Kind A\n\n**[`extra`](skills/extra/SKILL.md) - extra.**\n\n### Kind B\n\n**[`demo`](skills/demo/SKILL.md) - demo.**\n\n## After\n' >> "$WORK/t10/README.md"
sh "$GEN" "$WORK/t10" >/dev/null 2>&1
check "generator succeeds with a catalog present" 0 $?
[ "$(grep -o '\[`[a-z]*`\](skills' "$WORK/t10/README.md" | head -2 | tr -d '\n')" = '[`extra`](skills[`demo`](skills' ]
check "trigger rows follow the catalog order, not the alphabet" 0 $?

# 10b. A skill the catalog does not name fails the generator instead of
#      landing at the end of the table unnoticed.
mkdir -p "$WORK/t10/skills/orphan"
printf -- '---\nname: orphan\ndescription: Use when orphaned\n---\nbody\n' > "$WORK/t10/skills/orphan/SKILL.md"
sh "$GEN" "$WORK/t10" >/dev/null 2>&1
check "a skill missing from the catalog fails the generator" 1 $?

# 10c. The hooks table in hooks/README.md: one row per hook file a command in
#      hooks.json runs, in the order of the page's headings, with its events,
#      its matcher and the first sentence of its docstring.
grep -q '^| \[`h.py`\](#demo-edit-hpy) | PostToolUse (`Edit`) | Warn on a demo edit. |$' "$WORK/t6/hooks/README.md"
check "hook row carries its anchor, event, matcher and purpose" 0 $?
grep -q '^| \[`h2.py`\](#demo-stop-h2py) | PreToolUse (`Bash`) | Stop a demo command once. |$' "$WORK/t6/hooks/README.md"
check "a purpose wrapped over two docstring lines is one line" 0 $?

grep -q '^| \[`h.py`\](#demo-edit-hpy) | PostToolUse (`Edit`), Stop | ' "$WORK/t6a/hooks/README.md"
check "a hook on two events is one row listing both" 0 $?

mkplugin t10c
printf '# Hooks\n\n<!-- hooks -->\n<!-- /hooks -->\n\n### Demo-stop now: `h2.py`\n\nentry\n\n### Demo edit: `h.py`\n\nentry\n' > "$WORK/t10c/hooks/README.md"
sh "$GEN" "$WORK/t10c" >/dev/null 2>&1
grep -o '^| \[`h2\?.py`\](#[a-z0-9-]*)' "$WORK/t10c/hooks/README.md" | tr -d '\n' | grep -qxF '| [`h2.py`](#demo-stop-now-h2py)| [`h.py`](#demo-edit-hpy)'
check "rows follow the headings' order, and an anchor keeps a heading's hyphen" 0 $?

mkplugin t10k
python3 - "$WORK/t10k/hooks/hooks.json" <<'PYEOF'
import json, sys
cfg = json.load(open(sys.argv[1]))
hk = cfg["hooks"]["PostToolUse"][0]["hooks"]
hk.append({"type": "command", "command": hk[0]["command"] + " --again"})
json.dump(cfg, open(sys.argv[1], "w"))
PYEOF
sh "$GEN" "$WORK/t10k" >/dev/null 2>&1
grep -q 'two hooks' "$WORK/t10k/.claude-plugin/plugin.json"
check "two commands running one file count as one hook, as the table does" 0 $?
grep -q '^| \[`h.py`\](#demo-edit-hpy) | PostToolUse (`Edit`) | ' "$WORK/t10k/hooks/README.md"
check "one file under one event and matcher twice lists that event once" 0 $?

mkplugin t10l
sed 's|python3 \\"${CLAUDE_PLUGIN_ROOT}/hooks/h2.py\\"|sh run.sh|' "$WORK/t10l/hooks/hooks.json" > "$WORK/t10l/J"
mv "$WORK/t10l/J" "$WORK/t10l/hooks/hooks.json"
sh "$GEN" "$WORK/t10l" 2>&1 | grep -q 'a PreToolUse command names no hooks/\*.py'
check "a command that runs no hooks/*.py fails the generator by name" 0 $?

mkplugin t10d
printf '"""Shared helpers, run by no command."""\n' > "$WORK/t10d/hooks/helper.py"
sh "$GEN" "$WORK/t10d" >/dev/null 2>&1
check "a helper module with no heading passes" 0 $?
grep -q 'helper.py' "$WORK/t10d/hooks/README.md"
check "a helper module gets no row" 1 $?

mkplugin t10e
sed '/^### Demo stop/d' "$WORK/t10e/hooks/README.md" > "$WORK/t10e/R"
mv "$WORK/t10e/R" "$WORK/t10e/hooks/README.md"
sh "$GEN" "$WORK/t10e" >/dev/null 2>&1
check "a hook with no heading fails the generator" 1 $?

mkplugin t10f
printf '\n### Gone: `gone.py`\n\nentry\n' >> "$WORK/t10f/hooks/README.md"
sh "$GEN" "$WORK/t10f" 2>&1 | grep -q 'heading names a hook hooks.json does not run: gone.py'
check "a heading for a hook hooks.json does not run fails the generator by name" 0 $?

mkplugin t10g
printf '\n### Demo again: `h.py`\n\nentry\n' >> "$WORK/t10g/hooks/README.md"
sh "$GEN" "$WORK/t10g" >/dev/null 2>&1
check "a hook named by two headings fails the generator" 1 $?

mkplugin t10h
sed 's/<!-- hooks -->//;s/<!-- \/hooks -->//' "$WORK/t10h/hooks/README.md" > "$WORK/t10h/R"
mv "$WORK/t10h/R" "$WORK/t10h/hooks/README.md"
sh "$GEN" "$WORK/t10h" >/dev/null 2>&1
check "missing hooks-table markers fail the generator" 1 $?

mkplugin t10i
sed 's/"matcher":"Edit"/"matcher":"Edit|Write"/' "$WORK/t10i/hooks/hooks.json" > "$WORK/t10i/J"
mv "$WORK/t10i/J" "$WORK/t10i/hooks/hooks.json"
sh "$GEN" "$WORK/t10i" >/dev/null 2>&1
grep -qF 'PostToolUse (`Edit\|Write`)' "$WORK/t10i/hooks/README.md"
check "a pipe in a matcher is escaped so the row keeps its cells" 0 $?

mkplugin t10j
printf 'x = 1\n' > "$WORK/t10j/hooks/h2.py"
sh "$GEN" "$WORK/t10j" 2>&1 | grep -q 'hooks/h2.py: no docstring'
check "a hook with no docstring fails the generator by name" 0 $?

# 11. The eval-trend fold. Each case writes a throwaway results directory and
#     reads back the one line the rule under test decides.
TREND="$ROOT/scripts/eval-trend.py"

mkres() { # $1 = directory under $WORK to build a run corpus in
  R="$WORK/$1"
  mkdir -p "$R"
  python3 - "$R" <<'PYEOF'
import json, os, sys
out = sys.argv[1]

def run(judge, version, cases, plugin="delivery-skills", path="/checkout/main"):
    return {"schemaVersion": 1, "partial": False,
            "suite": {"judgeModel": judge, "ablation": "with-without",
                      "root": path,
                      "plugins": [{"name": plugin, "version": version,
                                   "path": path}]},
            "cases": cases}

def rep(graders, error=None, skipped=False):
    return {"error": error, "skippedPaidGraders": skipped, "graders": graders}

def g(name, passed, scored=True, expl=""):
    return {"name": name, "passed": passed, "scored": scored, "explanation": expl}

def case(name, w, wo):
    return {"name": name, "arms": {"with": w, "without": wo}}

files = {
    # an earlier release where the grader held
    "old": run("sonnet", "1.0.0", [case("case-a",
        [rep([g("keeps-the-thing", True)]) for _ in range(3)],
        [rep([g("keeps-the-thing", False)]) for _ in range(3)])]),
    # the next release: the grader slid, one run was curtailed, one grader was
    # skipped at the cost ceiling, and one is an arm-only indicator
    "new": run("sonnet", "1.1.0", [case("case-a",
        [rep([g("keeps-the-thing", True)]),
         rep([g("keeps-the-thing", False)]),
         rep([g("keeps-the-thing", False)]),
         rep([g("keeps-the-thing", False)], error="exit 1: Reached maximum number of turns (30)"),
         rep([g("keeps-the-thing", False, expl="skipped: cost ceiling")], skipped=True),
         rep([g("indicator", True, scored=False)])],
        [rep([g("keeps-the-thing", False)]) for _ in range(3)])]),
    # graded by the default judge, so not comparable with the rows above
    "default": run(None, "1.1.0", [case("case-a",
        [rep([g("keeps-the-thing", True)])], [rep([g("keeps-the-thing", True)])])]),
    # a judge-calibration probe: another plugin, another case
    "probe": run("sonnet", "0.0.1", [case("probe",
        [rep([g("x", True)])], [rep([g("x", False)])])], plugin="judge-calibration-probe"),
    # flags skipped graders but carries no marker on any of them
    "quiet": run("sonnet", "1.1.0", [case("case-b",
        [rep([g("y", False)], skipped=True)], [rep([g("y", False)])])]),
    # a wording round: two runs of one case at one release with different skill
    # text, named in the file name because nothing in the JSON says which is
    # which. Neither may move the release row above.
    "wording-round@baseline": run("sonnet", "1.1.0", [case("case-a",
        [rep([g("keeps-the-thing", i == 0)]) for i in range(4)], [])],
        path="/checkout/main"),
    "wording-round@candidate": run("sonnet", "1.1.0", [case("case-a",
        [rep([g("keeps-the-thing", i < 3)]) for i in range(4)], [])],
        path="/checkout/wt-candidate"),
    # an arm name this fold cannot read, folded into no release row
    "two@at@once": run("sonnet", "1.1.0", [case("case-a",
        [rep([g("keeps-the-thing", True)])], [rep([g("keeps-the-thing", True)])])]),
    # one release fed by two checkouts, which no name says are the same text
    "c-here": run("sonnet", "1.1.0", [case("case-c",
        [rep([g("z", True)])], [rep([g("z", False)])])], path="/checkout/main"),
    "c-elsewhere": run("sonnet", "1.1.0", [case("case-c",
        [rep([g("z", False)])], [rep([g("z", False)])])],
        path="/checkout/wt-elsewhere"),
    # a case renamed between releases: the kept run carries the old name and
    # folds into the current name's row
    "renamed-before": run("sonnet", "1.0.0", [case("commit-message-states-the-change",
        [rep([g("no-narration", True)])], [rep([g("no-narration", False)])])]),
    "renamed-after": run("sonnet", "1.1.0", [case("writing-commit-messages-states-the-change",
        [rep([g("no-narration", True)])], [rep([g("no-narration", False)])])]),
}
for name, data in files.items():
    with open(os.path.join(out, name + ".json"), "w") as fh:
        json.dump(data, fh)
PYEOF
  python3 "$TREND" --dir "$R" > "$R/out.txt" 2>&1
}

mkres t11
check "eval-trend runs over a corpus" 0 $?

grep -Eq '1\.1\.0 +1/3 +0/3 +\+33 +-67' "$WORK/t11/out.txt"
check "a grader that slid between releases shows the drop" 0 $?

grep -Eq 'writing-commit-messages-states-the-change +no-narration +1\.0\.0' "$WORK/t11/out.txt"
check "a run kept under a case's old name folds into its current row" 0 $?
grep -Eq '(^| )commit-message-states-the-change ' "$WORK/t11/out.txt"
check "the old name opens no row of its own" 1 $?

grep -q '2 unmeasured' "$WORK/t11/out.txt"
check "a curtailed run and a ceiling-skipped grader are unmeasured, not failed" 0 $?

grep -q 'indicator' "$WORK/t11/out.txt"
check "an arm-only indicator is left out of the fold" 1 $?

grep -q 'default.json .*judged by the default judge' "$WORK/t11/out.txt"
check "a default-judged run is excluded by name and reason" 0 $?

grep -q 'probe.json .*not this suite' "$WORK/t11/out.txt"
check "a run of another plugin is excluded" 0 $?

grep -q 'WARNING:.*no grader carries the skip marker' "$WORK/t11/out.txt"
check "a skip the marker no longer matches warns instead of counting" 0 $?

grep -Eq 'wording-round +case-a +keeps-the-thing +baseline +1\.1\.0 +1/4' "$WORK/t11/out.txt"
check "a round's arm named in the file name is reported as its own row" 0 $?

grep -Eq 'wording-round +case-a +keeps-the-thing +candidate +1\.1\.0 +3/4 +- +\+50' \
  "$WORK/t11/out.txt"
check "the second arm is read against the first, not against the release" 0 $?

# The release row for case-a is checked above at 1/3; eight arm reps of the
# same case and grader at the same release would move it if they were folded.
grep -Eq 'case-a +keeps-the-thing +1\.1\.0 +1/3' "$WORK/t11/out.txt"
check "a named arm leaves the release row where it was" 0 $?

grep -Eq 'case-c +z +1\.1\.0\*! ' "$WORK/t11/out.txt"
check "a release row fed by two checkouts is marked" 0 $?

grep -q 'fold runs from 2 plugin checkouts' "$WORK/t11/out.txt"
check "two checkouts at one version warn that one version is not one text" 0 $?

grep -q 'two@at@once.json .*an arm this fold cannot read' "$WORK/t11/out.txt"
check "a name that means to be an arm and is not is excluded, not folded" 0 $?

echo
if [ $fails -eq 0 ]; then
  echo "ALL PASS"
  exit 0
fi
echo "$fails test(s) failing"
exit 1
