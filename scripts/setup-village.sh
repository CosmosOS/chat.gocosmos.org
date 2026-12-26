#!/bin/bash
# One-time setup of the account the village reads the community's space with,
# run on the VPS as the chat user from ~/cosmos-chat (see village/README.md,
# "Links"):
#   ./scripts/setup-village.sh
# 1. registers @village, not a server admin, and adds its access token to
#    .env (VILLAGE_TOKEN),
# 2. joins it to the space #cosmos:gocosmos.org, as anybody may: a plain
#    member, which reads the space's power levels and can change nothing,
# 3. reads them as that account, and says who may link a room.
# Each step is skipped when already done. Nothing is started or restarted,
# and no secret is printed. The live server takes the token once it is made
# again: `docker compose up -d village-live`, or the next deploy.
# ENV_FILE, SYNAPSE and SPACE exist to rehearse it somewhere else.
set -euo pipefail
cd "$(dirname "$0")/.."
export ENV_FILE=${ENV_FILE:-.env} SYNAPSE=${SYNAPSE:-http://127.0.0.1:8008} SPACE=${SPACE:-#cosmos:gocosmos.org}
[ -f "$ENV_FILE" ] || { echo "ERROR: $ENV_FILE does not exist (scripts/gen-secrets.sh makes it)" >&2; exit 1; }
python3 - <<'PY'
import hashlib, hmac, json, os, secrets, shutil, sys, time, urllib.error, urllib.request
from urllib.parse import quote

ENV, H, SPACE = os.environ["ENV_FILE"], os.environ["SYNAPSE"], os.environ["SPACE"]
MXID = "@village:" + SPACE.partition(":")[2]


def q(v):
    return quote(v, safe="")


def call(path, method="GET", body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(H + path, method=method, headers=headers,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            said = json.loads(e.read())
        except ValueError:
            said = {}
        sys.exit(f"ERROR: {method} {path.split('?')[0]}: {e.code} {said.get('errcode', '')} {said.get('error', '')}")


def setting(name):
    with open(ENV) as f:
        for line in f:
            key, _, value = line.rstrip("\n").partition("=")
            if key == name:
                return value.strip().strip("\"'")
    return ""


# 1. account and token
token = setting("VILLAGE_TOKEN")
if token:
    print(ENV, "already has VILLAGE_TOKEN")
else:
    shared = setting("REGISTRATION_SHARED_SECRET")
    if not shared:
        sys.exit(f"ERROR: {ENV} has no REGISTRATION_SHARED_SECRET")
    # Before the account is made: without a place for its token it would be lost
    backup = f"{ENV}.bak-{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}"
    shutil.copy2(ENV, backup)
    os.chmod(backup, 0o600)
    nonce = call("/_synapse/admin/v1/register")["nonce"]
    password = secrets.token_urlsafe(32)  # never used: the token is enough
    mac = hmac.new(shared.encode(), b"\x00".join([nonce.encode(), b"village", password.encode(), b"notadmin"]),
                   hashlib.sha1).hexdigest()
    token = call("/_synapse/admin/v1/register", "POST",
                 {"nonce": nonce, "username": "village", "password": password,
                  "displayname": "Village", "admin": False, "mac": mac})["access_token"]
    with open(ENV) as f:
        lines = [line for line in f.read().splitlines() if not line.startswith("VILLAGE_TOKEN=")]
    with open(ENV, "w") as f:
        f.write("\n".join(lines + ["VILLAGE_TOKEN=" + token]) + "\n")
    print("registered", MXID, "and added VILLAGE_TOKEN to", ENV)
    print(f"(the file as it was: {backup})")
who = call("/_matrix/client/v3/account/whoami", token=token)["user_id"]
if who != MXID:
    sys.exit(f"ERROR: VILLAGE_TOKEN is of {who}, not of {MXID}")

# 2. the space
space = call(f"/_matrix/client/v3/directory/room/{q(SPACE)}")["room_id"]
if space in call("/_matrix/client/v3/joined_rooms", token=token)["joined_rooms"]:
    print(MXID, "is in", SPACE)
else:
    call(f"/_matrix/client/v3/join/{q(space)}", "POST", {}, token=token)
    print(MXID, "joined", SPACE)
with open("village/live.py") as f:
    if space not in f.read():
        print(f"NOTE: {SPACE} is {space}, which is not the VILLAGE_SPACE village/live.py names")

# 3. who may link a room, by the rule of live.py (Space.may)
levels = call(f"/_matrix/client/v3/rooms/{q(space)}/state/m.room.power_levels", token=token)
needed = max(1, levels.get("events", {}).get("m.space.child", levels.get("state_default", 50)))
print(f"may link a room (level {needed} in {SPACE}):",
      ", ".join(sorted(user for user, level in levels.get("users", {}).items() if level >= needed)) or "nobody")
PY
