#!/bin/sh
# sh run.sh <film|check|scan|voice|sound|animatic|act> [arguments]: runs one engine script with the right Python. See the top of each file in engine/.
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
what=$1; shift
app=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
case $what in
  film|check) "$app" -b --factory-startup --python-exit-code 1 -P "$here/engine/$what.py" -- "$@" </dev/null 2>&1 | { grep -vE 'Saved: |^(Fra:|Time:|$)' || true; } ;;   # a failed run must fail, also behind grep
  act) PYTHONPATH="$here/engine" exec "$app" -b --factory-startup --python-use-system-env --python-exit-code 1 -P "$here/engine/act.py" </dev/null ;;
  voice|sound|scan) py=$(ls "$(dirname "$app")"/../Resources/*/python/bin/python3.* | grep -v config | head -1); exec "$py" "$here/engine/$what.py" "$@" ;;   # Blender's Python has numpy
  animatic) exec python3 "$here/engine/animatic.py" "$@" ;;
  *) echo "unknown: $what"; exit 1 ;;
esac
