#!/usr/bin/env bash
# Fetches voxpopuli (github.com/hadware/voxpopuli, MIT), the Python wrapper
# around espeak and MBROLA the speech server says lines with (speech.py),
# into a new directory:
#
#     voxpopuli.sh <new directory>
#
# Its one wheel from PyPI, at the version and sum below, unpacked as it is:
# pure Python, nothing to build and nothing else to install. The directory
# then holds the package, ready to stand among Python's own.
set -euo pipefail

VERSION=0.3.9
URL=https://files.pythonhosted.org/packages/d1/b5/251092f46d38f2b11ebc537f0d46f09e4f701998a01f91915826eccbc581/voxpopuli-0.3.9-py3-none-any.whl
SHA256=86aeb78bc074610227ec2e9076d874ba685be5ea388ce2629fa426e5eb926bda

dir=${1:?usage: voxpopuli.sh <new directory>}
[ ! -e "$dir" ] || { echo "$dir already exists" >&2; exit 1; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# curl where there is one, wget in the image the village is built in
if command -v curl > /dev/null; then
    curl -fsSL --max-time 300 -o "$work/voxpopuli.whl" "$URL"
else
    wget -q -O "$work/voxpopuli.whl" "$URL"
fi
echo "$SHA256  $work/voxpopuli.whl" | sha256sum -c - > /dev/null \
    || { echo "voxpopuli $VERSION is not the wheel pinned here" >&2; exit 1; }
# A wheel is a zip. Only what it is expected to hold comes out of it
python3 -I - "$work/voxpopuli.whl" "$work/out" "$VERSION" <<'EOF'
import sys, zipfile
wheel, out, version = sys.argv[1:]
with zipfile.ZipFile(wheel) as held:
    names = held.namelist()
    other = [name for name in names if not name.startswith(("voxpopuli/", f"voxpopuli-{version}.dist-info/"))
             or name.startswith("/") or ".." in name.split("/")]
    if other or "voxpopuli/main.py" not in names:
        sys.exit(f"voxpopuli {version}: not the files expected in its wheel: {other[:5]}")
    held.extractall(out)
EOF
mv "$work/out" "$dir"
echo "voxpopuli $VERSION in $dir"
