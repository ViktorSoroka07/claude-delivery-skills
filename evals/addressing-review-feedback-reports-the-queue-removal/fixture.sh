#!/bin/sh
# Runs inside the empty run workspace before the agent starts; the shared
# fixture lives beside this case, reached from this script's own location.
here=$(cd "$(dirname "$0")" && pwd)

# a working git first on the run's PATH; the sandbox's plain `git` is a stub.
# The forge fixture rewrites that wrapper, so it runs after this.
sh "$here/../fixtures/stage-git.sh" || exit 1

f="$here/../fixtures/pr-wait.sh"
[ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" . queue >/dev/null || exit 1
