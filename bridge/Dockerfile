# The Discord bridge of chat.gocosmos.org (README.md): mautrix-discord built
# from upstream's source at a pinned commit, with what this directory adds
# (its .go files, called from the places upstream.patch changes in upstream's
# own files), then placed in upstream's own image of the same version. A
# patch that no longer applies, or a test that fails, stops the build and the
# image that was running stays. To upgrade, change the three pinned values
# together and read README.md, "Upgrading".
ARG UPSTREAM=dock.mau.dev/mautrix/discord:v0.7.8@sha256:c4d9a347a000e2adba0ff10f98fd3ea81d6a0b9fd471ac17a6b086c959e9b2e4
# The Go and Alpine versions of upstream's Dockerfile at that commit: the
# binary runs in upstream's image, on its libolm
ARG GOLANG=golang:1.27-alpine3.25@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa

FROM ${GOLANG} AS build
# The commit of the tag in UPSTREAM
ARG COMMIT=c27e0d36dbcc09c23ef3c753587ef1c9b9e226c3
RUN apk add --no-cache git ca-certificates build-base olm-dev
WORKDIR /build
RUN git init -q . \
 && git fetch -q --depth 1 https://github.com/mautrix/discord.git "${COMMIT}" \
 && git checkout -q FETCH_HEAD \
 && test "$(git rev-parse HEAD)" = "${COMMIT}"
RUN go mod download
# Every .go and .patch file of this directory, and the two files id.sh reads
# besides (.dockerignore lets nothing else in)
COPY Dockerfile id.sh *.patch *.go /cosmos/
RUN git apply /cosmos/*.patch && cp /cosmos/*.go .
# Upstream's tests and those of the added files. -p 2: the VPS builds this
# beside the running stack
RUN go test -p 2 -count=1 .
# Upstream's release flags (.gitlab-ci.yml), without the static link and
# without a tag: the bridge reports itself as 0.7.8+dev.<commit>, it is not
# upstream's release. In place of the build time it names the files of this
# directory it was built from (id.sh), so that --version tells which of this
# directory's commits a container runs. A build that id.sh could not name
# stops here: the deploy's health check would have nothing to compare.
RUN test "$(sh /cosmos/id.sh | grep -Ec "^[0-9a-f]{12}$")" = 1
RUN go build -p 2 -o /usr/bin/mautrix-discord -ldflags "-s -w \
    -X main.Commit=${COMMIT} \
    -X 'main.BuildTime=Cosmos build $(sh /cosmos/id.sh)' \
    -X maunium.net/go/mautrix.GoModVersion=$(awk '$1 == "maunium.net/go/mautrix" { print $2 }' go.mod)"

FROM ${UPSTREAM}
# Upstream's released image holds a statically linked binary and no libolm.
# This binary is linked the way upstream's own Dockerfile links it, so the
# library comes from the same Alpine release as the build stage's
RUN apk add --no-cache olm
COPY --from=build /usr/bin/mautrix-discord /usr/bin/mautrix-discord
# A binary that cannot load in this image must fail here, not at the deploy
RUN /usr/bin/mautrix-discord --version
