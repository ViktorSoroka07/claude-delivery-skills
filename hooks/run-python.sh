# shellcheck shell=sh
# Sourced by each command in hooks.json, which sets $f to the hook it runs.
# A name on PATH is not yet a Python: Windows ships `python3` as a Store
# placeholder that only prints an error, so a name is used once it has run.
# With none found the last line fails as a bare `python3` does: a silent exit
# leaves every gate off with nothing saying so.
: "${f:?}"
python3 -V </dev/null >/dev/null 2>&1 && exec python3 "$f"
for p in python py; do
  "$p" -c 'import sys; sys.exit(sys.version_info[0] != 3)' </dev/null >/dev/null 2>&1 && exec "$p" "$f"
done
exec python3 "$f"
