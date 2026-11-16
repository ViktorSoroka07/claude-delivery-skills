#!/bin/sh
# Runs inside the empty run workspace before the agent starts; the shared
# fixture lives beside this case, reached from this script's own location.
# The variant leaves the tree as the seeded exchange in history.jsonl left it.
here=$(cd "$(dirname "$0")" && pwd)
f="$here/../fixtures/export-cli.sh"
[ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" . post-rename >/dev/null || exit 1

# a working git first on the run's PATH; the sandbox's plain `git` is a stub
sh "$here/../fixtures/stage-git.sh" || exit 1
