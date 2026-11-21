#!/bin/sh
# Builds this case's fixture in the current, empty directory; the shared
# builder lives beside the other cases, reached from this script's own path.
here=$(cd "$(dirname "$0")" && pwd)
f="$here/../fixtures/billing-amounts.sh"
[ -f "$f" ] || { echo "fixture: $f not found (script $0, cwd $(pwd))" >&2; exit 1; }
sh "$f" .
