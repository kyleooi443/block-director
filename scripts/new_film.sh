#!/bin/sh
# Starts a new film: sh new_film.sh <new folder> "<Title>" [brand.py]. With a brand file it is copied into the film. Downloads and installs nothing.
set -e
skill=$(cd "$(dirname "$0")/.." && pwd)
[ -n "$2" ] || { sed -n 2p "$0"; exit 1; }
[ -z "$3" ] || [ -f "$3" ] || { echo "No brand file at $3. Nothing was changed."; exit 1; }
[ ! -e "$1" ] || { echo "$1 already exists. Nothing was changed."; exit 1; }
[ -d "$skill/library/polyhaven" ] || { echo "library/polyhaven is missing: run python3 $skill/scripts/get_textures.py first (81 MB, ask the user)."; exit 1; }
[ -d "$skill/library/sfx" ] || { echo "library/sfx is missing: copy the recordings back first."; exit 1; }
mkdir -p "$(dirname "$1")"
cp -R "$skill/template" "$1"
[ -z "$3" ] || cp "$3" "$1/brand.py"
cd "$1"
mv gitignore .gitignore
mkdir -p audio/vo
# -c makes copies that share their space on a Mac's disk
cp -c -R "$skill/library/polyhaven" assets/ 2>/dev/null || cp -R "$skill/library/polyhaven" assets/
cp -c -R "$skill/library/sfx" audio/ 2>/dev/null || cp -R "$skill/library/sfx" audio/
TITLE=$2 python3 - <<'PY'
import os
for f in ("shots.py", "PROGRESS.md"):
    s = open(f).read()
    open(f, "w").write(s.replace("000 · The Beard Token", os.environ["TITLE"].replace("\\", "").replace('"', "'")))
PY
python3 shots.py >/dev/null
python3 engine/captions.py >/dev/null   # fails here, not later, when the brand file lacks a field
echo "Created $PWD"
echo "Next: cd there, then: sh run.sh voice scratch && sh run.sh animatic timing && sh run.sh film set yard && sh run.sh film sheet yard"
