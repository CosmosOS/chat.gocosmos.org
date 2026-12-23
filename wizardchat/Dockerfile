# WizardChat's web app under a path prefix (README.md): the official image,
# with the paths in its built files moved under the prefix by subpath.py,
# and the Cosmos forum view (forum-view.js) wired into the app by hooks.py.
# To upgrade, change the tag and the digest, build, and read what both
# scripts report.
ARG WIZARDCHAT=registry.gitlab.com/wizardchat/wizardchat:v26.12.11-next.3@sha256:d4a5486566243f93fb08dee2f486c86903154ec05f92590b3cab434a717db197

FROM ${WIZARDCHAT} AS upstream

FROM python:3.13-slim@sha256:ffb752e139c0a19692a43af8d8523b274222dd68eebad5d583b45c2201c6e30a AS subpath
# Also in caddy/Caddyfile
ARG PREFIX=/v2
COPY --from=upstream /usr/share/nginx/html /html
COPY subpath.py /subpath.py
RUN python3 -I /subpath.py /html "${PREFIX}"
# After subpath.py, whose last pass reads every script for paths of the site
# root: the forum view names one on purpose, the forum mirror's /forum-api
COPY hooks.py /hooks.py
COPY forum-view.js /html/forum-view.js
RUN python3 -I /hooks.py /html "${PREFIX}"

FROM upstream
COPY --from=subpath /html /usr/share/nginx/html
