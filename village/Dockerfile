# The village of chat.gocosmos.org (README.md): Valour's 2D world as a static
# page. upstream.sh fetches Valour's files at the commit build.py names,
# build.py makes the page from them and from the artwork, and Caddy serves
# the result under /village/. A rule of build.py that no longer fits stops
# the build, and the image that was running stays.
#
# The artwork is bought and is not in this repository: the build takes it
# from ./art (README.md, "Artwork"), which .gitignore keeps out of git. A
# build without it stops at its COPY, on purpose: a village of plain shapes
# is a test rig, not something to serve.
ARG NODE=node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400
# The image of the caddy service in compose.yml
ARG CADDY=caddy:2@sha256:df7f1c2fb114453b951de51a98efc010db1655a92c2e86be6706714e2417a78d

FROM ${NODE} AS build
RUN apk add --no-cache git python3 bash
WORKDIR /village
# upstream.sh reads the commit in build.py
COPY upstream.sh build.py ./
RUN bash upstream.sh /upstream
COPY scene.py ./
COPY web web
COPY art /art
RUN python3 -I build.py /upstream /dist /art
# Which of this directory's commits the image is (id.sh): the deploy's
# health check asks a running container for it
COPY Dockerfile Caddyfile id.sh ./
RUN sh id.sh > /village.id

FROM ${CADDY}
COPY --from=build /dist /srv/village
COPY --from=build /village.id /village.id
COPY Caddyfile /etc/caddy/Caddyfile
# A config Caddy refuses must fail here, not at the deploy
RUN caddy validate --config /etc/caddy/Caddyfile
