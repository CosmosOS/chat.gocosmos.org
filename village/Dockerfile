# The village of chat.gocosmos.org (README.md): Valour's 2D world as a static
# page. upstream.sh fetches Valour's files at the commit build.py names,
# build.py makes the page from them and from the artwork, and Caddy serves
# the result under /village/. A rule of build.py that no longer fits stops
# the build, and the image that was running stays.
#
# Three images come out of it: the page (the last stage, what a build
# without a target makes), the live server that tells the pages who stands
# where (the stage `live`, live.py), and the speech server that says the
# lines of a room aloud (the stage `speech`, speech.py). All carry the same
# /village.id.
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
# upstream.sh reads in build.py what it fetches
COPY upstream.sh build.py ./
RUN bash upstream.sh /upstream
# What the speech server says lines with: only its image takes it
COPY voxpopuli.sh ./
RUN bash voxpopuli.sh /voxpopuli
COPY scene.py quarter.py houses.py sayings.py items.py body.py sky.py animals.py forest.py forest_pictures.py forest.json cinema.py castle.py gui.py rooms.json ./
COPY fauna fauna
COPY web web
COPY art /art
RUN python3 -I build.py /upstream /dist /art
# Which of this directory's commits the images are (id.sh): the deploy's
# health check asks the running containers for it
COPY Dockerfile Caddyfile id.sh live.py speech.py ./
RUN sh id.sh > /village.id

# The live server: live.py, the tiles one can stand on as the build above
# worked them out, and the rooms. Nothing else, and nobody's token. /data is
# where it keeps the rooms managers linked: a volume of compose.yml, which
# takes its owner from here the first time
FROM ${PYTHON} AS live
COPY --from=build /dist/walk.json /srv/village/walk.json
COPY --from=build /village.id /village.id
COPY rooms.json live.py /srv/village/
RUN install -d -o 65534 -g 65534 /data
USER 65534:65534
CMD ["python3", "-I", "-u", "/srv/village/live.py"]

# The speech server: speech.py, voxpopuli, and the two programs voxpopuli
# runs, from Debian: espeak (espeak-ng under that name) and MBROLA with three
# of its voices. MBROLA is free software, its voices are not: free of charge,
# to use with MBROLA and not to sell (Debian keeps them in non-free, and
# MBROLA in contrib for needing them). Nobody's token here either, and
# nothing of the village but its id
FROM ${PYTHON} AS speech
RUN sed -i 's/^Components: main$/Components: main contrib non-free/' /etc/apt/sources.list.d/debian.sources \
    && grep -c '^Components: main contrib non-free$' /etc/apt/sources.list.d/debian.sources | grep -qx 2 \
    && apt-get update \
    && apt-get install -y --no-install-recommends espeak-ng-espeak mbrola mbrola-us1 mbrola-us2 mbrola-us3 \
    && rm -rf /var/lib/apt/lists/* \
    && dpkg-query -W -f='${Package} ${Version}\n' espeak-ng mbrola mbrola-us1 mbrola-us2 mbrola-us3 > /speech.packages
COPY --from=build /voxpopuli /voxpopuli
# Among Python's own packages, wherever this image keeps them
RUN mv /voxpopuli/* "$(python3 -I -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')" && rmdir /voxpopuli \
    && python3 -I -c 'import voxpopuli'
COPY --from=build /village.id /village.id
COPY speech.py /srv/village/
USER 65534:65534
CMD ["python3", "-I", "-u", "/srv/village/speech.py"]

# The page
FROM ${CADDY}
COPY --from=build /dist /srv/village
COPY --from=build /village.id /village.id
COPY Caddyfile /etc/caddy/Caddyfile
# A config Caddy refuses must fail here, not at the deploy
RUN caddy validate --config /etc/caddy/Caddyfile
