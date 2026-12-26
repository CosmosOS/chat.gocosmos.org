# WizardChat's web app at the root of chat.gocosmos.org (README.md): the
# official image, with its service worker kept to WizardChat's own windows
# by origin.py and the Cosmos forum view (forum-view.js) wired into the app
# by hooks.py. To upgrade, change the tag and the digest, build, and read
# what both scripts report.
ARG WIZARDCHAT=registry.gitlab.com/wizardchat/wizardchat:v26.12.11@sha256:1c4834aaf3d4a59e759496fb3c7d345d1d9de815d7908f473baaa11705a14eb2

FROM ${WIZARDCHAT} AS upstream

FROM python:3.13-slim@sha256:ffb752e139c0a19692a43af8d8523b274222dd68eebad5d583b45c2201c6e30a AS changed
# The other apps on the same origin: Element, the join page and the village.
# Also in caddy/Caddyfile
ARG OTHERS="/old /join /village"
COPY --from=upstream /usr/share/nginx/html /html
COPY origin.py hooks.py /
COPY forum-view.js /html/forum-view.js
RUN python3 -I /origin.py /html ${OTHERS}
RUN python3 -I /hooks.py /html

FROM upstream
COPY --from=changed /html /usr/share/nginx/html
