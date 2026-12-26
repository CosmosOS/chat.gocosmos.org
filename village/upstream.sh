#!/usr/bin/env bash
# Fetches what build.py and art.py read from Valour's repository, at the
# commit build.py names, into a new directory:
#
#     upstream.sh <new directory>
#
# Only those files: the whole checkout is 250 MB, these are 1.5 MB.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
dir=${1:?usage: upstream.sh <new directory>}
commit=$(sed -n 's/^COMMIT = "\([0-9a-f]\{40\}\)".*/\1/p' "$here/build.py")
[ -n "$commit" ] || { echo "build.py names no commit" >&2; exit 1; }
[ ! -e "$dir" ] || { echo "$dir already exists" >&2; exit 1; }

git init -q "$dir"
git -C "$dir" remote add origin https://github.com/Valour-Software/Valour.git
# The engine, its modules, the tileset and the world for build.py; the packer,
# its recipes and the pixels Valour reviewed for art.py
git -C "$dir" sparse-checkout set --no-cone \
    /LICENSE \
    /Valour/Client/Components/Windows/Villages/VillageWindowComponent.razor.js \
    '/Valour/Client/wwwroot/ts/Village*.ts' \
    /Valour/Client/wwwroot/tilesets/exterior-tileset-0.json \
    /Valour/Database/Seeds/Villages/default-world-v1.json \
    /Tools/Villages/pack-library.py \
    /Tools/Villages/library_art.py \
    /Tools/Villages/curation.json \
    /Tools/Villages/curation.lock.json
git -C "$dir" fetch -q --depth 1 --filter=blob:none origin "$commit"
git -C "$dir" -c advice.detachedHead=false checkout -q FETCH_HEAD
echo "Valour at $(git -C "$dir" rev-parse HEAD) in $dir"
