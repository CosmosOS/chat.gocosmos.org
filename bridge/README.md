# The Discord bridge (mautrix-discord)

The bridge is [mautrix-discord](https://github.com/mautrix/discord), built
from upstream's source at a pinned commit with two things added: a link to a
channel or to a message points to the other side once it has crossed the
bridge, and a mention reaches someone on both sides when they have an account
on each under the same name. `Dockerfile` does the build, on the VPS, at each
deploy.

## Links across the bridge

| Written on | What | Arrives as |
|---|---|---|
| Discord | `#channel`, a text or announcement channel | a link to the room (upstream does this one) |
| Discord | `#thread`, `#forum`, `#post-of-a-forum` | a link to the thread's first message, to the forum's room, to the post's room |
| Discord | a `https://discord.com/channels/...` address of a channel, a thread, a forum post or a message | a link to the room or to the message |
| Matrix | a room picked with `#` in a client | `#channel` (upstream), and now the room of a forum post too |
| Matrix | a `matrix.to` address pasted into a message, which is what "Copy link" and "Copy message link" give in WizardChat | `#channel`, or the Discord address of the message |

What cannot be resolved stays as it was written: a link to a message the
bridge never carried (older than the bridge, or in a post the forum mirror
has not brought over), to another Discord server, to a direct message, and
anything inside code. Also left alone:

- on both sides, an address glued to a word or sitting inside another
  address, and the address behind a masked link, `[text](address)`;
- on Discord, an address written between `<` and `>` (the way to post a link
  without its preview), and an address in the title or in a field name of an
  embed, which upstream may already wrap in a link;
- on Matrix, a pasted address of a user, so that a link never pings anyone,
  and a pasted address with a room alias instead of a room id (the bridged
  rooms have no alias). An alias picked with `#` in a client is still
  converted, by upstream.

Only the address is replaced, and only once it has been looked up: the text
around it, on the same line and on the next ones, reaches the other side as
upstream sends it.

One thing to know: a link names its target. A Discord link to a channel that
not everyone sees (the staff channels are bridged), or to one of its
messages, shows on Matrix with that channel's name and the address of its
room. Upstream already does this for a `#channel` mention.

How it is built:

- `links.go` is the whole feature, and `links_test.go` its tests. Both are
  copied into upstream's source.
- `upstream.patch` adds the calls upstream's own files need, four for the
  links (one in `main.go`, two in `formatter.go`, one in `formatter_tag.go`).
  When upstream changes one of those places the patch stops applying and the
  build fails: nothing is deployed and the image that was running stays.
- Channels, threads and messages are looked up in the bridge's own database.
  Forum posts are not this bridge's (`forum/forum.py` mirrors them), so for
  those it asks the forum mirror: `GET /link` on the address in
  `COSMOS_FORUM_LINKS_URL` (`compose.yml`), with the bridge's appservice
  token, which the mirror holds as well. The mirror answers that route
  inside the stack only: through Caddy (`/forum-api/`) it does not exist.
  Without the variable only what the bridge carries itself is converted.
- A lookup never costs a message. One that fails leaves the text as written
  and logs a line under the component `cosmos links`.
- A channel's messages, in both directions, wait for each lookup, so what
  the mirror can cost is bounded. An answer is remembered for 30 seconds. A
  lookup waits 2 seconds at most. Once a lookup has failed, or the lookups
  of 30 seconds have waited more than 2 seconds together, the mirror is left
  alone for 30 seconds and links to forum posts stay as written meanwhile.
- On the Discord side the addresses are found after upstream's markdown
  parser has run, in its finished text. Finding them from inside the parser
  changes how goldmark cuts every text, with or without a link in it: an
  HTML entity then stays undecoded now and then.

## Mentions across the bridge

Many members have an account on each side under the same name: the
onboarding daemon names a Matrix account after its owner's Discord username
(`onboarding/onboard.py`), and other accounts carry the username of a
Discord member as well. Upstream only knows that two accounts are one person when that
person has logged in to the bridge, which nobody does here: Matrix messages
go out through a webhook. A mention therefore reached the side it was
written on and not the other.

This build takes an account of this homeserver and a Discord user for the
same person when the account's name is the Discord username, character for
character: `@zarlo:gocosmos.org` and the Discord user `zarlo`.

| Written on | What | Arrives as |
|---|---|---|
| Discord | a mention of a user | the pill of the user's ghost, as before. The Matrix account of that name is notified too, when it is in the room |
| Matrix | a mention of an account whose name a member of the Discord server has | a Discord mention of that member, who is notified. It was the account's display name, as text |

What stays as it was:

- A mention of someone who has no account of that name on the other side, of
  a bot, or of an account of another homeserver.
- Matrix to Discord, the member has to be in the Discord server now, under
  that username now: Discord is asked. Someone who left, or who changed their
  Discord username, is written by display name again.
- A pill that the message's `m.mentions` does not name is text, not a
  mention. So is every pill of a message whose `m.mentions` has no list of
  users, which is what clients send with a message that mentions nobody
  (upstream reads that as a message without `m.mentions` and makes a mention
  of a ghost's pill there; a namesake's stays text). A message without any
  `m.mentions`, from a client that does not know the field, mentions who its
  pills name, as upstream has it for ghosts.
- The quote some clients repeat above a reply, and a pill inside code, where
  Discord reads no mention and would show the member's number.
- A message that would pass 2000 characters with its mentions put in. Discord
  refuses a longer one, whole, and a mention is 22 characters where the
  display name is often shorter: such a message goes as upstream writes it.
- A reply notifies as it did. Only a mention is matched.
- Forum posts: the forum mirror writes mentions as text in both directions
  and notifies nobody (`forum/forum.py`).

Two things to know:

- The same name is not proof of the same person, and `onboard.py` says so
  too: a name that is free can be taken at `/join` by anyone, and a Discord
  username can be changed to the name of an account. What that costs is a
  notification, for a message of a room the account is in. Matrix to
  Discord it gives nobody a new power: whoever writes on Matrix could
  already notify any Discord user through their ghost. Discord to Matrix it
  does: nobody writing on Discord could notify a Matrix account before, and
  a mention of a Discord user now notifies the account that carries their
  username, whoever owns it. An account named like someone else on Discord
  gets the notifications meant for them.
- Someone on both sides is now notified on both for one mention. Each side's
  own notification settings decide what that means for them.

How it is built:

- `mentions.go` is the whole feature, and `mentions_test.go` its tests.
  `upstream.patch` adds its three calls: one in `main.go`, one in
  `portal_convert.go`, where upstream lists who a Discord message mentions,
  and one in `formatter.go`, around the conversion of a formatted Matrix
  message.
- `COSMOS_NAMESAKE_MENTIONS: "on"` in `compose.yml` turns it on. Any other
  value leaves mentions as upstream handles them, and the bridge's log says
  which at each start, under the component `cosmos mentions`.
- Discord to Matrix, nothing is asked of anyone. The username comes with the
  mention, in Discord's own message, and whether the account is in the room
  is read in the bridge's record of the rooms' members, the one upstream
  already uses to name the sender of a relayed message. The text of the
  message is upstream's: only `m.mentions` grows.
- Matrix to Discord, the bridge asks Discord for the member with that
  username (`GET /guilds/{id}/members/search`, as the bot) and takes an exact
  match only, never a bot. The account has to be in the room as well.
- A channel's messages, in both directions, wait for that question, so what
  it can cost is bounded. An answer is remembered for 5 minutes. One message
  waits 2 seconds at most for all its mentions together, whatever keeps
  Discord's client. In a window of 30 seconds Discord is asked 5 times at
  most, and its answers are waited for 2 seconds at most together. Once
  either is used up, or a question has failed, Discord is not asked for 30
  seconds and mentions are upstream's meanwhile. Two windows in a row make
  10 questions at most, which is Discord's limit for this search in 10
  seconds.
- A lookup never costs a message. One that fails leaves the mention as
  upstream writes it and logs a line.

mautrix-discord is under the AGPL. The source of what runs here is upstream's
commit named in `Dockerfile` plus the `.go` files and `upstream.patch` of
this directory.

### Tests

- The build runs upstream's tests, `links_test.go` and `mentions_test.go`
  before it compiles (`go test` in `Dockerfile`), then starts the binary
  once in the final image. A failure stops the build. Two of the link tests
  build texts by the thousand around addresses, 20,000 on their way to
  Discord and 30,000 on their way to Matrix, and check that the result is
  upstream's own with the addresses replaced and nothing else. The first
  guards the text after a pasted address (upstream's link pattern runs
  through line breaks, so what it takes for one link can hold the next
  line), the second the rendering of text that has no link in it.
- The mention tests go through upstream's own functions on a bridge that has
  a database, a config and a state store and nothing else. One builds 4,000
  messages of pills and text and checks that each is upstream's own with the
  mentions of namesakes put in, the list of who is notified included. Another
  asks a server that answers like Discord's member search.
- `python3 -I bridge/forum-link-test.py forum/forum.py`, from the root of the
  repository, checks the mirror's side of `GET /link` on a made-up forum.
- Both sides together: add `--serve` to that command, then run
  `COSMOS_FORUM_TEST_URL=<the address it prints> go test -run ForumMirrorContract .`
  in a checkout of upstream with the patch and both Go files in place. The
  bridge's code then asks the mirror's real handler.
- No test sends a real Discord message. After a deploy that changes this
  directory, read one converted link in a bridged room, in each direction,
  and have someone who is on both sides mentioned on each.

### Upgrading

1. Pick a release of upstream and set the three pinned values of `Dockerfile`
   together: `UPSTREAM` (the tag and its digest, printed by
   `docker buildx imagetools inspect dock.mau.dev/mautrix/discord:<tag>`),
   `COMMIT` (`git ls-remote https://github.com/mautrix/discord 'refs/tags/<tag>*'`,
   the line ending in `^{}` when there is one) and `GOLANG` (the Go and
   Alpine versions of upstream's `Dockerfile` at that commit).
2. Read what changed upstream since the commit that runs, above all
   `database/upgrades/` and `example-config.yaml`. An upgrade that changes
   the database schema cannot be undone by putting the old image back: dump
   the `mautrix_discord` database first.
3. `docker build bridge` (or `podman build`) on your machine. If
   `upstream.patch` no longer applies, make its calls again in upstream's
   new files and write the patch again with `git diff`.
4. Push. The deploy builds the image on the VPS (about a minute and a half
   when nothing is cached, most of it the tests) and restarts the bridge,
   which takes a few seconds. Each start uses one of the bot's 1000 gateway
   session starts a day.
5. `docker compose exec bridge /usr/bin/mautrix-discord --version` names the
   version, upstream's commit and, after `Cosmos build`, what `sh
   bridge/id.sh` prints: 12 digits that name the files of this directory the
   image was built from. The deploy's health check compares the two and
   fails when they differ or when the bridge is not running: a build that
   fails is only a warning of the deploy step, and the container that was
   running stays. The bridge's log has `Channel and message links are
   converted` once per start, and a line of the component `cosmos mentions`.

Upstream is rewriting the bridge (their `megadiscord` branch), with the
message formatter moved to `pkg/msgconv`. When that is released, `links.go`
and `mentions.go` have to be ported rather than patched in.

## Setup

The bridge generates its own default config on first run; we then edit a few
fields and let it generate the appservice registration for Synapse.
All commands run on the VPS as the `chat` user, from the repo directory.

### 1. Generate the default config

```bash
docker compose run --rm bridge
# exits after writing /data/config.yaml (inside the cosmos-chat_bridge-data volume)
```

### 2. Copy it out, edit, copy it back

```bash
docker run --rm -v cosmos-chat_bridge-data:/data -v "$PWD/bridge":/out alpine \
    cp /data/config.yaml /out/config.yaml
# … edit bridge/config.yaml (see checklist below) …
docker run --rm -v cosmos-chat_bridge-data:/data -v "$PWD/bridge":/out alpine \
    cp /out/config.yaml /data/config.yaml
```

#### Config checklist

- `homeserver.address`: `http://synapse:8008`
- `homeserver.domain`: `gocosmos.org`
- `appservice.address`: `http://bridge:<port>` (keep the default `port` from
  the generated file and make the hostname `bridge`)
- `appservice.database`: (in `database.uri` on newer versions)
  `postgres://mautrix_discord:<POSTGRES_BRIDGE_PASSWORD from .env>@postgres/mautrix_discord?sslmode=disable`
- `bridge.permissions`:
  ```yaml
  permissions:
      "*": relay
      "gocosmos.org": user
      "@<your-admin-user>:gocosmos.org": admin
  ```
- Enable the relay/webhook section so Matrix users appear natively on Discord.

### 3. Generate the registration and give it to Synapse

```bash
docker compose run --rm bridge   # now generates /data/registration.yaml
docker run --rm -v cosmos-chat_bridge-data:/data -v "$PWD/synapse":/out alpine \
    cp /data/registration.yaml /out/discord-registration.yaml
```

Then:
1. In `compose.yml`, uncomment the `discord-registration.yaml` mount under `synapse`.
2. In `synapse/homeserver.yaml`, uncomment `app_service_config_files`.
3. `docker compose up -d` (restarts Synapse, starts the bridge).

### 4. Connect to Discord and bridge the guild

Create a bot in the [Discord developer portal](https://discord.com/developers/applications)
(scopes: `bot`; permissions: read messages/history, send messages, manage webhooks;
enable the *Message Content* and *Server Members* intents). Invite it to the
CosmosOS guild.

In Matrix, DM `@discordbot:gocosmos.org`:

```
login-token bot <BOT_TOKEN>
guilds status            # list guilds the bot sees
guilds bridge <guild-id> --entire   # or bridge selected channels only
```

Registration/config contain secrets (`as_token`, `hs_token`, bot token);
they are gitignored, never commit them.
