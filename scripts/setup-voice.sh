#!/bin/bash
# One-time setup of the voice rooms, run on the VPS as the chat user from
# ~/cosmos-chat (see livekit/README.md):
#   ./scripts/setup-voice.sh [public IPv4 address]
# 1. adds to .env the key LiveKit and its token service share
#    (LIVEKIT_API_SECRET) and the address LiveKit gives clients for their
#    media (LIVEKIT_NODE_IP, this machine's own unless one is given),
# 2. writes synapse/lk-jwt-registration.yaml, which makes the token service
#    an application service of Synapse.
# Each step is skipped when already done. Nothing is started or restarted,
# and no secret is printed.
# ENV_FILE and REGISTRATION exist to rehearse it somewhere else.
set -euo pipefail
cd "$(dirname "$0")/.."
env_file=${ENV_FILE:-.env}
registration=${REGISTRATION:-synapse/lk-jwt-registration.yaml}

rand() { openssl rand -hex 32; }
has() { grep -q "^$1=." "$env_file"; }

[ -f "$env_file" ] || { echo "ERROR: $env_file does not exist (scripts/gen-secrets.sh makes it)" >&2; exit 1; }

# 1. .env
if has LIVEKIT_API_SECRET && has LIVEKIT_NODE_IP; then
  echo "$env_file already has LIVEKIT_API_SECRET and LIVEKIT_NODE_IP"
else
  backup="$env_file.bak-$(date -u +%Y%m%d-%H%M%S)"
  cp -p "$env_file" "$backup"; chmod 600 "$backup"
  [ -z "$(tail -c1 "$env_file")" ] || echo >> "$env_file"
  if ! has LIVEKIT_API_SECRET; then
    sed -i '/^LIVEKIT_API_SECRET=/d' "$env_file"
    echo "LIVEKIT_API_SECRET=$(rand)" >> "$env_file"
    echo "added LIVEKIT_API_SECRET"
  fi
  if ! has LIVEKIT_NODE_IP; then
    ip=${1:-$(ip -4 -o route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')}
    [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "ERROR: no public IPv4 address found, give one as argument" >&2; exit 1; }
    sed -i '/^LIVEKIT_NODE_IP=/d' "$env_file"
    echo "LIVEKIT_NODE_IP=$ip" >> "$env_file"
    echo "added LIVEKIT_NODE_IP=$ip"
  fi
  echo "(the file as it was: $backup)"
fi

# 2. the registration file. Synapse and the token service both read it, each
# as its own user, hence the mode: like synapse/discord-registration.yaml
if [ -f "$registration" ]; then
  echo "$registration exists"
elif [ -e "$registration" ]; then
  echo "ERROR: $registration exists and is not a file (a directory Docker made for a missing mount?): remove it first" >&2
  exit 1
else
  umask 022
  cat > "$registration" <<EOF
# Application service registration of lk-jwt-service, the token service of
# the voice rooms (livekit/README.md). Written by scripts/setup-voice.sh.
# Synapse and the service both read it; its two tokens are secrets.
id: lk-jwt-service
as_token: "$(rand)"
hs_token: "$(rand)"
# The service joins no room and sends no event itself
sender_localpart: _lk_jwt_service
# Any local account, to check who is in a room and to end the call
# membership of a client that disappeared. It claims and creates none
namespaces:
  users:
    - exclusive: false
      regex: ".*"
# No room events are sent to the service
url: null
# Lets it ask whether an account is in a room (msc4502_enabled)
io.element.msc4502.scopes: ["urn:matrix:client:io.element.msc4502:rooms:is_joined"]
# Synapse forwards /_matrix/.../rtc/livekit/ to it (msc4512_enabled)
io.element.msc4512.proxy_prefix: "rtc/livekit"
io.element.msc4512.proxy_url: "http://lk-jwt:8080"
EOF
  echo "wrote $registration"
fi
