#!/bin/sh
# Names the files the bridge's image is built from: the first 12 digits of a
# sha256 over them, in a fixed order.
#
#     sh id.sh
#
# The Dockerfile puts it into the version the bridge reports
# (`mautrix-discord --version` says "Cosmos build <id>"), and the deploy's
# health check compares that with the checkout's. A build that fails leaves
# the image that was running, and that one is then not the build of the
# commit deployed. Every .go and .patch file of this directory counts, so a
# file added here needs no line anywhere else.
set -eu
cd "$(dirname "$0")"
{
    cat Dockerfile id.sh
    ls *.patch *.go | LC_ALL=C sort | xargs cat
} | sha256sum | cut -c1-12
