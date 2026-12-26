#!/usr/bin/env bash
# Fetches LiveKit's client for browsers (github.com/livekit/client-sdk-js,
# Apache-2.0), the version build.py names, into a new directory:
#
#     livekit.sh <new directory>
#
# One file of its npm package: the whole client as a single module, which the
# page loads when a member joins a call (web/voice.js). The package is checked
# against the sha512 build.py pins before anything is taken out of it.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
dir=${1:?usage: livekit.sh <new directory>}
version=$(sed -n 's/^LIVEKIT = "\([0-9][0-9a-z.-]*\)".*/\1/p' "$here/build.py")
sha512=$(sed -n 's/^LIVEKIT_SHA512 = "\([0-9a-f]\{128\}\)".*/\1/p' "$here/build.py")
[ -n "$version" ] && [ -n "$sha512" ] || { echo "build.py names no LiveKit client" >&2; exit 1; }
[ ! -e "$dir" ] || { echo "$dir already exists" >&2; exit 1; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
url="https://registry.npmjs.org/livekit-client/-/livekit-client-$version.tgz"
# curl where there is one, wget in the image the village is built in
if command -v curl > /dev/null; then
    curl -fsSL --max-time 300 -o "$work/client.tgz" "$url"
else
    wget -q -O "$work/client.tgz" "$url"
fi
echo "$sha512  $work/client.tgz" | sha512sum -c - > /dev/null \
    || { echo "livekit-client $version is not the package build.py pins" >&2; exit 1; }
tar -xzf "$work/client.tgz" -C "$work" package/dist/livekit-client.esm.mjs package/LICENSE
mkdir "$dir"
cp "$work/package/dist/livekit-client.esm.mjs" "$dir/livekit-client.mjs"
cp "$work/package/LICENSE" "$dir/LICENSE"
echo "$version" > "$dir/VERSION"
echo "livekit-client $version in $dir"
