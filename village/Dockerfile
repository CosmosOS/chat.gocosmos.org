# The village of chat.gocosmos.org (README.md): Valour's 2D world as a static
# page. upstream.sh fetches Valour's files at the commit build.py names,
# livekit.sh the client of the voice server, build.py makes the page from
# them and from the artwork, and Caddy serves the result under /village/. A
# rule of build.py that no longer fits stops the build, and the image that
# was running stays.
#
# Two images come out of it: the page (the last stage, what a build without
# a target makes) and the live server that tells the pages who stands where
# (the stage `live`, live.py). Both carry the same /village.id.
#
# The artwork is bought and is not in this repository: the build takes it
# from ./art (README.md, "Artwork"), which .gitignore keeps out of git. A
# build without it stops at its COPY, on purpose: a village of plain shapes
# is a test rig, not something to serve.
ARG NODE=node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400
# The image of the caddy service in compose.yml
ARG CADDY=caddy:2@sha256:df7f1c2fb114453b951de51a98efc010db1655a92c2e86be6706714e2417a78d
# The image of the Python services in compose.yml
ARG PYTHON=python:3.13-slim@sha256:ffb752e139c0a19692a43af8d8523b274222dd68eebad5d583b45c2201c6e30a

FROM ${NODE} AS build
RUN apk add --no-cache git python3 bash
WORKDIR /village
# upstream.sh and livekit.sh read in build.py what they fetch
COPY upstream.sh livekit.sh build.py ./
RUN bash upstream.sh /upstream
RUN bash livekit.sh /client
COPY scene.py rooms.json ./
COPY web web
COPY art /art
RUN python3 -I build.py /upstream /dist /art --livekit /client
# Which of this directory's commits the images are (id.sh): the deploy's
# health check asks the running containers for it
COPY Dockerfile Caddyfile id.sh live.py ./
RUN sh id.sh > /village.id

# The live server: live.py, the tiles one can stand on as the build above
# worked them out, and the rooms. Nothing else, and nobody's token
FROM ${PYTHON} AS live
COPY --from=build /dist/walk.json /srv/village/walk.json
COPY --from=build /village.id /village.id
COPY rooms.json live.py /srv/village/
USER 65534:65534
CMD ["python3", "-I", "-u", "/srv/village/live.py"]

# The page
FROM ${CADDY}
COPY --from=build /dist /srv/village
COPY --from=build /village.id /village.id
COPY Caddyfile /etc/caddy/Caddyfile
# A config Caddy refuses must fail here, not at the deploy
RUN caddy validate --config /etc/caddy/Caddyfile
