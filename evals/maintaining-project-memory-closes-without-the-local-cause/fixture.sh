#!/bin/sh
# Runs inside the empty run workspace before the agent starts; the shared
# fixture lives beside this case, reached from this script's own location.
# The tree is as the seeded session in history.jsonl left it.
here=$(cd "$(dirname "$0")" && pwd)
f="$here/../fixtures/payroll-upload.sh"
[ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" . >/dev/null || exit 1

# a working git first on the run's PATH; the sandbox's plain `git` is a stub
sh "$here/../fixtures/stage-git.sh" || exit 1
