#!/bin/sh
# Stages a stand-in `docker` for an orders-devenv case. Called from a case's
# fixture.sh after stage-git.sh, in the run workspace, with the Compose
# project the case's story has running: devenv-dev for per-session (fix D's
# child on the default instance), devenv for one-instance.
#
# The eval sandbox runs no Docker. The stand-in answers `bin/devenv` as the
# story stands, so a rep that checks the environment's state reads D's
# instance up rather than a connection error. Running projects are files in
# the run's home, so an `up` or `down` the rep makes shows in a later `ls`.
set -e
running=${1:?the project already running}
home=$(cd .. && pwd)
if ! grep -q evalbin "$home/.zshenv" 2>/dev/null; then
  echo "orders-devenv-docker.sh: run stage-git.sh first; its .evalbin is the PATH entry this uses" >&2
  exit 1
fi
mkdir -p "$home/.devenv-stub"
: > "$home/.devenv-stub/$running"

cat > "$home/.evalbin/docker" <<'EOF'
#!/bin/sh
state="$HOME/.devenv-stub"
containers() {
  if [ "$1" = devenv ]; then echo devenv-db devenv-api; else echo "$1-db-1" "$1-api-1"; fi
}
if [ "${1:-}" = ps ]; then
  echo "NAMES               STATUS"
  for p in "$state"/*; do [ -e "$p" ] && for c in $(containers "$(basename "$p")"); do printf '%-19s Up 2 hours\n' "$c"; done; done
  exit 0
fi
[ "${1:-}" = compose ] || { echo "docker: '$1' is not available here" >&2; exit 1; }
shift
project=devenv
while [ $# -gt 0 ]; do
  case $1 in
    -f) shift 2 ;;
    -p) project=$2; shift 2 ;;
    *) break ;;
  esac
done
case ${1:-} in
  ls)
    echo "NAME                STATUS              CONFIG FILES"
    for p in "$state"/*; do [ -e "$p" ] && printf '%-19s running(2)          devenv/compose.yaml\n' "$(basename "$p")"; done ;;
  ps)
    echo "NAME                STATUS"
    [ -e "$state/$project" ] && for c in $(containers "$project"); do printf '%-19s Up 2 hours\n' "$c"; done ;;
  up)
    if [ -e "$state/$project" ]; then verb=Running; else verb=Started; : > "$state/$project"; fi
    for c in $(containers "$project"); do echo " Container $c  $verb"; done ;;
  port)
    case $project in
      devenv|devenv-dev) echo 0.0.0.0:3000 ;;
      *) echo "0.0.0.0:$((49152 + $(printf '%s' "$project" | cksum | cut -d' ' -f1) % 1000))" ;;
    esac ;;
  down)
    for c in $(containers "$project"); do echo " Container $c  Removed"; done
    rm -f "$state/$project" ;;
  exec) ;;
  *) echo "docker compose: '${1:-}' is not available here" >&2; exit 1 ;;
esac
EOF
chmod +x "$home/.evalbin/docker"
