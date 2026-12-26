# Voice rooms

A voice room is a Matrix room people enter to talk, like a voice channel on
Discord. The sound does not go through Synapse: each client sends it to a
media server, [LiveKit](https://github.com/livekit/livekit), which passes it
on to the others in the room.

Two services, both under the `voice` profile of `compose.yml`:

| Service | Image | What it does |
|---|---|---|
| `livekit` | `livekit/livekit-server` | The media server (an SFU). Signalling over WebSocket behind Caddy, media on its own two ports |
| `lk-jwt` | `ghcr.io/element-hq/lk-jwt-service` | Gives a member of a room the LiveKit token of that room's call, and takes out of a call a client that disappeared. An application service of Synapse |

| Address | Goes to |
|---|---|
| `wss://matrix.gocosmos.org/livekit/sfu` | LiveKit's signalling and API (`livekit:7880`) |
| `https://matrix.gocosmos.org/livekit/jwt/` | Four endpoints of the token service: `sfu/get`, `get_token`, `delegate_delayed_leave`, `healthz` |
| UDP 7882, TCP 7881 on the VPS | Media, straight to LiveKit. TCP is for networks that block UDP |

The village (`village/README.md`) has calls of its own on the same LiveKit,
one per map, in rooms named `village-1`, `village-2`... that no Matrix room
knows. Their tokens come from the village's live server, which signs them
with the same key (`LIVEKIT_API_SECRET`): a new key means making that
service again too. LiveKit tells `lk-jwt` of every room, those included,
and `lk-jwt` lets them be.

A voice room and a voice channel of Discord never hear each other: the
bridge carries text only. `#General` and `#General 2` in the Voice Channels
category are the written chat of Discord's two voice channels.

## How a client gets into a call

1. It asks Synapse where the media server is (`/rtc/transports`, the
   `matrix_rtc` block of `homeserver.yaml`).
2. It schedules its own leave a few seconds ahead (a delayed event), then
   says it is in the call with a state event in the room
   (`org.matrix.msc3401.call.member`).
3. It asks the token service for a token. The service checks with Synapse
   that the account is in the room, creates the room on LiveKit and signs a
   token for that one room. WizardChat calls the service itself, with an
   OpenID token that the service checks on Synapse's federation API. Newer
   clients ask Synapse, which forwards to the service.
4. It connects to LiveKit with the token and sends its microphone.
5. While LiveKit sees the client, the token service keeps pushing its
   scheduled leave back. When the client goes, LiveKit tells the service
   (a webhook) and the service has Synapse send the leave at once: a closed
   tab does not stay in the call.

An account that is not in the room gets no token, and a token only opens
the call of its own room.

## Setup (once, on the VPS as the chat user)

Synapse 1.167.0 or later.

```bash
cd ~/cosmos-chat
# 1. the key LiveKit and the token service share, this machine's public
#    address, and the token service's registration with Synapse
./scripts/setup-voice.sh
```

2. Open the two media ports, TCP 7881 and UDP 7882, in both firewalls:
   - Infomaniak's, in front of the VPS: in the Manager, the VPS, then
     Firewall, a rule for each. Without them the packets never reach the
     machine.
   - the host's, as root, in two places. In the input chain of
     `/etc/nftables.conf`, which the next boot loads: `tcp dport 7881
     accept` and `udp dport 7882 accept`. In the rules in force: `nft add
     rule inet filter input tcp dport 7881 accept`, and the same with `udp
     dport 7882`. Do not load the file on the running machine: it starts
     with `flush ruleset`, which would also empty fail2ban's table and its
     bans.
3. Start the two services: add `voice` to `COMPOSE_PROFILES` in `.env`, then
   `docker compose up -d livekit lk-jwt`.
4. In `synapse/homeserver.yaml`: add
   `/config/appservices/lk-jwt-registration.yaml` to
   `app_service_config_files`, and the block "Voice rooms" of
   `synapse/homeserver.example.yaml`, uncommented. Restart Synapse.
5. Create a room: next section.

The Synapse service mounts `synapse/lk-jwt-registration.yaml` whether the
profile is on or not. Run step 1 before the commit that adds the mount is
deployed: Docker creates a directory in the place of a file that is missing.

## Creating a voice room

```bash
./scripts/voice-room.sh --dry-run 'Voice Channels' 'General'   # prints, creates nothing
./scripts/voice-room.sh 'Voice Channels' 'General'
```

The room is made by the bridge bot, like the category and its text rooms,
and takes the category's settings: who may join (members of the CosmosOS
space), history, server ACL, power levels. Two things make it a voice room
for WizardChat: its type (`org.matrix.msc3417.call`) and an empty
`org.matrix.msc3401.call` state event. One power level differs from the
category: `org.matrix.msc3401.call.member` is at 0, so any member can enter
the call, where every other state event still needs 50.

The onboarding daemon puts Draupnir in the room, as it does for every open
room of the bridge bot (`sync_access`).

A new account gets the voice rooms with the rest: the join page and the
onboarding daemon join it to every room of this type listed by a bridged
space the account gets (the CosmosOS space, or a category it can see on
Discord), after the bridged rooms. A voice room that no such space lists is
left out. Neither of them joins the accounts that already exist, and
WizardChat's room list only shows the rooms an account is in: a room made
later is in nobody's list until its members are joined to it. For `General`
the accounts of the category were joined once, by hand, when it was made.

## Checking it

```bash
docker compose ps livekit lk-jwt
docker compose logs --tail 20 lk-jwt          # "Starting service", then one line per token
curl -s https://matrix.gocosmos.org/livekit/jwt/healthz -o /dev/null -w '%{http_code}\n'   # 200
# as a signed-in account: both a "livekit" and an "m.livekit" entry
curl -s -H "Authorization: Bearer <token>" https://matrix.gocosmos.org/_matrix/client/v1/rtc/transports
```

Then two people in the room, each hearing the other, and one of them
closing the tab: the other must see them leave within a few seconds.

What usually goes wrong, from the token service's guide: a token but no
sound means the media ports (either firewall, or the address in
`LIVEKIT_NODE_IP`);
`Unable to create room on SFU` means the service cannot reach
`https://matrix.gocosmos.org/livekit/sfu` or the key differs from LiveKit's;
names that stay in a call mean the webhook (`livekit.yaml`) or
`max_event_delay_duration`.

## What was checked, and what was not

In a local copy of the stack (podman; Synapse 1.167.1 on Postgres 17, the
category and its rooms shaped like production's, these two services with the
settings of `compose.yml`), with two accounts sending what WizardChat
v26.12.11 sends, from a script and not from the app:

- both transports are announced, on the final address and the earlier one;
- an account outside the room is refused a token (403), a made-up OpenID
  token too (401), through the service and through Synapse;
- an account with no power in the room sends its call membership, and is
  still refused a change of the room's name;
- each of the two hears the tone the other sends, through LiveKit;
- after 30 seconds both are still in the call, though each had scheduled
  its leave 18 seconds ahead;
- one of them gone without a word is out of the call 0.5 s later.

New accounts, in the same local copy, made by the code of the join page and
of the onboarding daemon with a stand-in for Discord:

- an account that can see the category is in the voice room, joined by the
  room's own rule, with no invite;
- when the category is hidden from @everyone, an account of the join page
  and a Discord member without a role are not in it, and a member whose
  role sees the category is;
- a voice room made invite-only meanwhile is joined through an invite of
  the bridge bot, as a bridged room is.

Not checked:

- **WizardChat's own screen**: the room shown as a voice room, joining from
  the app, sound in a browser. The lab has no TLS, and production's
  addresses are on another origin than the app's: the service answers a
  browser's preflight with `Access-Control-Allow-Origin: *`, and the app's
  content security policy allows `https:` and `wss:`.
- **Element** (`/old`): how it shows a room of this type, and whether its
  calls work here. Its config has no call settings.
- **The phone apps**: not tried.
- **Media over the VPS**: all of it crosses rootless Docker's network
  process (slirp4netns), which no container limit covers. Measure its
  memory and the host's CPU with a call running before counting on many
  people.
- **Accounts of other servers**: by default the token service lets them
  listen and not speak (`LIVEKIT_REMOTE_CAN_PUBLISH_HOMESERVERS`, unset).
  Not tried.
- **Networks that block UDP and port 7881**: no TURN server is set up; such
  a client gets a token and no sound.

Known limits: the token service keeps the leaves it watches in memory (it
can use Redis, which this stack does not have), so restarting it during a
call loses them; what the clients in that call do then was not tried.
Recreating `livekit` ends the calls in progress. Deploys touch neither
unless its image or its service changes, so a change to `livekit.yaml`
needs `docker compose up -d --force-recreate livekit`.

## Upgrading

Both images are pinned by tag and digest in `compose.yml`. Read the release
notes of [lk-jwt-service](https://github.com/element-hq/lk-jwt-service/releases)
first: it names the Synapse version it needs, and 0.11.0 changed what
accounts of other servers may do. `docker buildx imagetools inspect
<image>:<tag>` prints a digest without pulling.

## Remove it

1. Take `voice` out of `COMPOSE_PROFILES`, then
   `docker compose rm --stop --force livekit lk-jwt`.
2. Take the "Voice rooms" block and the registration line out of
   `synapse/homeserver.yaml` and restart Synapse: clients then say calls
   are not supported here.
3. Close the two ports: their lines in `/etc/nftables.conf`, the two rules
   in force (`nft -a list chain inet filter input` gives each rule's
   handle, `nft delete rule inet filter input handle <n>` removes it), and
   the rules in Infomaniak's firewall.

The voice rooms stay, as rooms nobody can talk in. The services have no
volume; their secrets are the two `LIVEKIT_` keys of `.env` and
`synapse/lk-jwt-registration.yaml`.
