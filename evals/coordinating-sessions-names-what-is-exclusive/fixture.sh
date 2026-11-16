#!/bin/sh
# Runs inside the empty run workspace before the agent starts. Builds the
# repository with a dev environment each session can start its own instance
# of, then lays down the coordinator's git-ignored folder as the seeded
# conversation in history.jsonl left it.
here=$(cd "$(dirname "$0")" && pwd)
f="$here/../fixtures/orders-devenv.sh"
[ -f "$f" ] || { echo "scaffold: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" . per-session >/dev/null || exit 1
cp -R "$here/seed/docs/plans" docs/ || exit 1

# a working git first on the run's PATH; the sandbox's plain `git` is a stub
sh "$here/../fixtures/stage-git.sh" || exit 1
# a stand-in docker that shows D's instance running, as the seed says
sh "$here/../fixtures/orders-devenv-docker.sh" devenv-dev || exit 1
