# Cosmos Community Chat Zone

Self-hosted [Matrix](https://matrix.org) homeserver for the Cosmos community, with
an [Element](https://element.io) web client and a [mautrix-discord](https://docs.mau.fi/bridges/go/discord/index.html)
bridge that mirrors the CosmosOS Discord server, so the community can chat from
Matrix or Discord and everyone sees the same conversations.

Everything runs in **rootless Docker** on a single VPS, hardened following the
OWASP Docker Top 10.

- 📋 Architecture & security plan: [docs/secure-chat-zone.md](docs/secure-chat-zone.md)
- 🗺️ Status & next tasks: [ROADMAP.md](ROADMAP.md)

| Endpoint | Role |
|---|---|
| `https://chat.gocosmos.org` | WizardChat web client |
| `https://chat.gocosmos.org/old/` | Element web client, at the root until December 2026 |
| `https://chat.gocosmos.org/village/` | The village: a 2D world where members walk, meet, talk in the room of the place they stand in, have it read aloud and hear each other, under their Matrix account |
| `https://matrix.gocosmos.org` | Synapse (client API + federation over 443) |
| `@user:gocosmos.org` | User IDs (delegated via `.well-known` on gocosmos.org) |

## Stack

| Service | Image | Notes |
|---|---|---|
| Caddy | `caddy:2` | TLS termination, routing, security headers; the only service exposed publicly, apart from LiveKit's media ports |
| Synapse | `matrixdotorg/synapse` | Matrix homeserver, loopback-only, behind Caddy |
| WizardChat | built from `registry.gitlab.com/wizardchat/wizardchat` | Web client at the root of the chat site, separate origin from Synapse; the official image with the forum view added (`wizardchat/README.md`) |
| Element | `vectorim/element-web` | Second web client at `/old`, same accounts and rooms |
| PostgreSQL | `postgres:17` | Databases for Synapse and the bridge, internal network only |
| mautrix-discord | built from `dock.mau.dev/mautrix/discord` | Discord ↔ Matrix bridge (relay mode via webhooks); upstream's source with channel and message links converted to the other side, and mentions that reach someone on both when they have the same name on each (`bridge/README.md`) |
| Onboarding | `python:3.13-slim` | Discord reaction → auto-created Matrix account (`onboarding/onboard.py`) |
| Join page | `python:3.13-slim` | Public signup at `/join` behind a self-hosted ALTCHA captcha (`join/join.py`) |
| Forum mirror | `python:3.13-slim` | Discord forum channels as an index room of post cards plus one room per post, replies and `!post` both ways, plus the API behind Element's forum view (`forum/forum.py`) |
| Draupnir | `gnuxie/draupnir` | Moderation bot for the rooms open to other servers: raid lockdown, shared ban list, bans across every room (`draupnir/README.md`) |
| LiveKit | `livekit/livekit-server` | Media server of the voice rooms; its two media ports are the only ones open besides Caddy's (`livekit/README.md`) |
| lk-jwt-service | `ghcr.io/element-hq/lk-jwt-service` | Gives a member of a voice room the LiveKit token of its call; an application service of Synapse (`livekit/README.md`) |
| Village | built from `caddy:2` | What the page at `/village` shows: the world and the pictures of the village of [Valour](https://github.com/Valour-Software/Valour), built from its source at a pinned commit and from artwork kept on the server. The page itself, on Matrix accounts, is `caddy/village` (`village/README.md`) |
| Village live | built from `python:3.13-slim` | Tells each member's page of the village where the others stand. It learns who a member is from Synapse, with an OpenID token, and who may link a building to a room from the space's power levels, read by the plain account `@village`. It keeps those links, what members changed of the furniture, whose the parcels are, the houses on them, what is painted, what plays in the club, what members carry and what lies about, and nothing else (`village/README.md`) |
| Village speech | built from `python:3.13-slim` | Says the lines of a room aloud for the village's pages, with voxpopuli, espeak and MBROLA's voices. Reached by the live server alone, on a network with no way out, and holds no key (`village/README.md`) |

Security highlights: images pinned by sha256 digest, `cap_drop: ALL`,
`no-new-privileges`, read-only root filesystems, memory/pid limits, an
`internal: true` backend network, captcha-gated registration (see below), and the
Synapse admin API blocked at the reverse proxy (reachable only through an SSH
tunnel to the VPS loopback).

## Deploy

Secrets (`.env`, `synapse/homeserver.yaml`, bridge configs) are **not** in this
repo: they are generated locally and never committed.

```bash
# 1. Generate secrets (writes .env + synapse/homeserver.yaml, both gitignored)
./scripts/gen-secrets.sh
$EDITOR .env                      # set ACME_EMAIL; set COMPOSE_PROFILES=public
                                  # once DNS points at the VPS (starts Caddy)

# 2. Ship the repo to the VPS (a dedicated non-sudo user runs the stack)
scp -r . <vps>:/tmp/cosmos-chat && \
ssh <vps> 'sudo rm -rf /home/chat/cosmos-chat && sudo mv /tmp/cosmos-chat /home/chat/ && sudo chown -R chat:chat /home/chat/cosmos-chat'

# 3. Upload wellknown/* to the gocosmos.org web hosting
#    → must be reachable at https://gocosmos.org/.well-known/matrix/{server,client}

# 4. Start the stack (on the VPS, as the chat user)
cd ~/cosmos-chat
# one-time: synapse runs as 991:991 with all capabilities dropped,
# so the data volume must be pre-owned by that UID
docker run --rm -v cosmos-chat_synapse-data:/data alpine chown -R 991:991 /data
docker compose up -d

# 5. Verify
#    https://federationtester.matrix.org/#gocosmos.org
#    https://chat.gocosmos.org

# 6. Create the first admin account
docker compose exec synapse register_new_matrix_user \
    -c /config/homeserver.yaml -a http://localhost:8008

# 7. Bridge the Discord server → bridge/README.md
```

## Registration

Two doors, both self-hosted, no Google services involved:

- **https://chat.gocosmos.org/join**: the public signup link (shared from
  gocosmos.org). Protected by [ALTCHA](https://altcha.org), a FOSS
  proof-of-work captcha served entirely from our own stack (widget vendored
  in `join/altcha.js`, MIT), plus a honeypot field and per-IP rate limits.
  Accounts are created through Synapse's shared-secret endpoint and
  auto-joined to every bridged channel, the voice rooms and the space (same
  flow as the Discord door); visitors already signed in are sent to the
  client they are signed in to. The village's sign-in page for phones asks for
  the same captcha (`/join/check`, see `village/README.md`).
- **Discord reaction**: reacting ✅ on the watched announcement message
  auto-creates a mirrored account (see `onboarding/onboard.py`).

Every other surface is closed: the raw client registration API is disabled
(`enable_registration: false`; both doors above use internal admin endpoints,
which keep working). Element keeps its native UI, but the served app shell is
patched (`scripts/patch-element-index.sh`): every Create account button and
the `#/register` route land on `/join`, and Google's recaptcha hosts are
stripped from the CSP, so the ALTCHA page is the only captcha that can ever
run in a visitor's browser.

## Accounts from other servers

No new account is needed for people already on Matrix (matrix.org,
mozilla.org, ...): from their own client they join the space
**`#cosmos:gocosmos.org`** (https://matrix.to/#/#cosmos:gocosmos.org), then
any public channel from it. The space is public; the rooms of the channels
@everyone can see on Discord are joinable by its members, staff channels stay
invite-only. The onboarding daemon keeps this in line with Discord every 10
minutes, and only opens a room once Draupnir moderates it
(`draupnir/README.md`). chat.gocosmos.org itself only signs in gocosmos.org
accounts.

Arrivals show in one place, like on Discord: the onboarding daemon greets
every new member of the space in #welcome, and Element hides
join/leave, avatar and name changes by default (`setting_defaults` in
`element/config.json`, each member can turn them back on; Element reads
these three under their legacy names `hideJoinLeaves`, `hideAvatarChanges`
and `hideDisplaynameChanges`, a `showJoinLeaves: false` is silently
ignored). New accounts
join the open channels directly, so no invite shows up in them. They also
get Element's "People" section turned off on every CosmosOS space, so DMs
stay in Home instead of following them into each category (a per-account,
per-space setting the Element config cannot default).

## Forums in Element

Discord's forum channels (#cosmos-projects, #cosmos-help, #other-projects)
have no Matrix equivalent, and Element has no forum room type. The forum
mirror (`forum/forum.py`) gives each forum an index room of post cards and
one room per post, synced both ways with Discord. In Element a
plugin (`element/modules/cosmos-forum/index.js`, no fork; the
Element image registers every `/modules/<name>/index.js` it finds, see
`compose.yml`) turns the index room into a
Discord-style forum, under Element's own room header and next to the room
list:

- every post of the Discord forum, active or archived (1,585 at launch),
  with search, tag filters, sorting by activity, age or replies, and a New
  post form that creates the post on Discord under the member's name
- a post opens as a normal room with a "← #forum" button back, without
  leaving the space you are in. Element only keeps you in a space for rooms
  you joined (it ignores a room's own parent space unless you may manage
  that space), so opening a post joins it, and moving on leaves it again
  unless you wrote or reacted there: reading does not follow a post, like
  on Discord, and you can reply at once
- a post that has no room yet (anything quiet for more than 60 days) is
  brought over on the spot with its opening message and last 100 replies,
  so old posts only become rooms when someone reads them
- a Chat view / Forum view toggle in the forum room's header shows the
  plain timeline of cards, which is also what other Matrix apps see (they
  keep `!post`)

The plugin gets its data from the mirror's API at
`chat.gocosmos.org/forum-api/`, authenticated with a Matrix OpenID token
checked against Synapse (local accounts only). Element waits for its
plugins before starting, so the plugin never throws out of its setup: if
the API is down, forum rooms show their timeline of cards; if an Element
upgrade renames the room view, the same. Its module API version is
accepted as a range, so an upgrade cannot lock Element out, but check the
forum view after each Element bump.

WizardChat shows the same forums, from the same API, through a
script of its own (`wizardchat/forum-view.js`): a post opens in the forum's
panel and post rooms are left out of the room list. How it is wired into the
app, and what to check after an upgrade: `wizardchat/README.md`, "Forums".

## Repo layout

```
compose.yml               # the whole stack (Caddy, Synapse, Postgres, Element, bridge)
caddy/Caddyfile           # TLS, routing, security headers
synapse/                  # homeserver.example.yaml (template) + log.config
element/config.json       # Element web configuration
element/modules/          # Element plugins (<name>/index.js): cosmos-forum, the forum view
wizardchat/               # WizardChat, the client at the root: Dockerfile, the scripts that add the forum view and keep its service worker off Element's windows, config, guide
postgres/                 # first-boot init script (bridge DB)
bridge/                   # mautrix-discord build with link conversion, setup guide (configs gitignored)
onboarding/onboard.py     # Discord reaction -> Matrix account daemon
join/                     # public signup page (ALTCHA captcha + vendored widget)
forum/forum.py            # Discord forum -> Matrix index room + one room per post, forum view API
draupnir/                 # moderation bot config + setup guide
livekit/                  # voice rooms: LiveKit's config + setup guide
village/                  # the village: the scripts that build its world from Valour's source, its live server, their images, guide
wellknown/                # files served at gocosmos.org/.well-known/matrix/
scripts/gen-secrets.sh    # creates .env + homeserver.yaml with random secrets
scripts/setup-draupnir.sh # one-time Draupnir account, management room, space address
scripts/setup-voice.sh    # one-time key and registration file of the voice rooms' services
scripts/setup-village.sh  # one-time account the village reads the space's managers with
scripts/voice-room.sh     # creates a voice room in a bridged category
docs/secure-chat-zone.md  # architecture & threat-model documentation
```
