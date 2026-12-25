#!/bin/bash
# Creates a voice room in a bridged category, run on the VPS as the chat user
# from ~/cosmos-chat (see livekit/README.md):
#   ./scripts/voice-room.sh [--dry-run] 'Voice Channels' 'General'
# The room is made by the bridge bot, like the category and its text rooms,
# and takes the category's own settings: who may join, history, server ACL,
# power levels. On top of them it is a voice room for WizardChat (its room
# type, and the state event that marks it), and any member may enter its
# call: sending a call membership needs no power there, where every other
# state event keeps the category's level.
# A voice room of that name already in the category is left as it is.
# --dry-run prints what would be created and creates nothing.
# HOMESERVER and SERVER_NAME exist to rehearse it somewhere else.
set -e
cd "$(dirname "$0")/.."
if [ -z "${BRIDGE_AS_TOKEN:-}" ]; then set -a; . ./.env; set +a; fi
python3 - "$@" <<'PY'
import json, os, sys, urllib.error, urllib.request
from urllib.parse import quote

H = os.environ.get("HOMESERVER", "http://127.0.0.1:8008")
DOMAIN = os.environ.get("SERVER_NAME", "gocosmos.org")
AS = os.environ["BRIDGE_AS_TOKEN"]
BOT = f"@discordbot:{DOMAIN}"
VOICE_ROOM = "org.matrix.msc3417.call"        # room type WizardChat shows as a voice room
CALL = "org.matrix.msc3401.call"              # marks the room's call, empty content
CALL_MEMBER = "org.matrix.msc3401.call.member"  # one per device in the call
TESTED_VERSIONS = {"10", "11"}                # later ones keep the creator out of the power levels

args = [a for a in sys.argv[1:] if a != "--dry-run"]
dry = "--dry-run" in sys.argv[1:]
if len(args) != 2:
    sys.exit("usage: voice-room.sh [--dry-run] '<category name>' '<room name>'")
category_name, name = args


def call(path, method="GET", body=None):
    path += ("&" if "?" in path else "?") + "user_id=" + quote(BOT, safe="")
    req = urllib.request.Request(H + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + AS})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            p = r.read()
            return json.loads(p) if p else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path.split('?')[0]} -> {e.code} {e.read().decode(errors='replace')[:300]}")


def q(v):
    return quote(v, safe="")


def content(state, etype, key=""):
    return next((ev["content"] for ev in state if ev["type"] == etype and ev["state_key"] == key), None)


# the category, and a voice room of that name already in it
rooms = {room: call(f"/_matrix/client/v3/rooms/{q(room)}/state")
         for room in call("/_matrix/client/v3/joined_rooms")["joined_rooms"]}
categories = [room for room, state in rooms.items()
              if (content(state, "m.room.create") or {}).get("type") == "m.space"
              and (content(state, "m.room.name") or {}).get("name") == category_name
              and any(ev["type"] == "m.bridge" for ev in state)]
if len(categories) != 1:
    sys.exit(f"{len(categories)} bridged spaces are named {category_name!r}, expected one")
category = categories[0]
state = rooms[category]
for room, other in rooms.items():
    if ((content(other, "m.room.create") or {}).get("type") == VOICE_ROOM
            and (content(other, "m.room.name") or {}).get("name") == name
            and content(other, "m.space.parent", category) is not None):
        print(f"{name!r} is already a voice room of {category_name!r}: {room}")
        sys.exit(0)

version = content(state, "m.room.create").get("room_version", "1")
if version not in TESTED_VERSIONS:
    sys.exit(f"the category is a room of version {version}; this script was tried with {sorted(TESTED_VERSIONS)}")
power = content(state, "m.room.power_levels")
if power.get("users", {}).get(BOT, 0) < 100:
    sys.exit(f"{BOT} is not an admin of the category")
power = {**power, "events": {**power.get("events", {}), CALL_MEMBER: 0}}
initial = [{"type": CALL, "state_key": "", "content": {}},
           {"type": "m.space.parent", "state_key": category, "content": {"canonical": True, "via": [DOMAIN]}}]
for etype in ("m.room.join_rules", "m.room.history_visibility", "m.room.guest_access", "m.room.server_acl"):
    copied = content(state, etype)
    if copied is not None:
        initial.append({"type": etype, "state_key": "", "content": copied})
if content(state, "m.room.join_rules") is None:
    sys.exit("the category has no join rule to copy")
body = {"name": name, "room_version": version, "visibility": "private",
        "creation_content": {"type": VOICE_ROOM},
        "power_level_content_override": power, "initial_state": initial}

acl = content(state, "m.room.server_acl")
print(f"category {category_name!r}: {category} (room version {version})")
print("join rule:", json.dumps(content(state, "m.room.join_rules")))
print("history:", (content(state, "m.room.history_visibility") or {}).get("history_visibility"),
      "| guests:", (content(state, "m.room.guest_access") or {}).get("guest_access"),
      "| server ACL:", f"{len(acl.get('deny', []))} servers denied" if acl else "none")
print("power levels:", json.dumps({k: v for k, v in power.items() if k != "events"}))
print("  events:", json.dumps(power["events"]))
if dry:
    print(f"dry run: {name!r} not created")
    sys.exit(0)

room = call("/_matrix/client/v3/createRoom", "POST", body)["room_id"]
call(f"/_matrix/client/v3/rooms/{q(category)}/state/m.space.child/{q(room)}", "PUT", {"via": [DOMAIN]})
made = call(f"/_matrix/client/v3/rooms/{q(room)}/state")
assert content(made, "m.room.create").get("type") == VOICE_ROOM
assert content(made, CALL) == {}
assert content(made, "m.room.power_levels")["events"][CALL_MEMBER] == 0
assert content(made, "m.room.join_rules") == content(state, "m.room.join_rules")
print(f"created the voice room {name!r}: {room}")
PY
