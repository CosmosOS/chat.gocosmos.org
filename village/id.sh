#!/bin/sh
# Names the files the village's images are built from, the page's, the live
# server's and the speech server's: the first 12 digits of a sha256 over
# them, in a fixed order.
#
#     sh id.sh
#
# The Dockerfile keeps it in each image (/village.id), and the deploy's
# health check compares it with the checkout's. A build that fails leaves the
# image that was running, and that one is then not the build of the commit
# deployed. The artwork is not counted: git does not carry it.
set -eu
cd "$(dirname "$0")"
{
    cat Dockerfile Caddyfile upstream.sh voxpopuli.sh build.py scene.py quarter.py houses.py sayings.py items.py body.py sky.py animals.py forest.py forest_pictures.py forest.json cinema.py castle.py gui.py live.py speech.py rooms.json id.sh
    find web -type f | LC_ALL=C sort | xargs cat
    # Not what Python leaves beside them
    find fauna -name '*.py' | LC_ALL=C sort | xargs cat /dev/null
} | sha256sum | cut -c1-12
