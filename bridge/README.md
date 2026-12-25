# The Discord bridge (mautrix-discord)

The bridge is [mautrix-discord](https://github.com/mautrix/discord), built
from upstream's source at a pinned commit with one thing added: a link to a
channel or to a message points to the other side once it has crossed the
bridge. `Dockerfile` does the build, on the VPS, at each deploy.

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
- `links.patch` adds the four calls upstream's own files need (one in
  `main.go`, two in `formatter.go`, one in `formatter_tag.go`). When
  upstream changes one of those places the patch stops applying and the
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

mautrix-discord is under the AGPL. The source of what runs here is upstream's
commit named in `Dockerfile` plus `links.go` and `links.patch`.

### Tests

- The build runs upstream's tests and `links_test.go` before it compiles
  (`go test` in `Dockerfile`), then starts the binary once in the final
  image. A failure stops the build. Two of the tests build texts by the
  thousand around addresses, 20,000 on their way to Discord and 30,000 on
  their way to Matrix, and check that the result is upstream's own with the
  addresses replaced and nothing else. The first guards the text after a
  pasted address (upstream's link pattern runs through line breaks, so what
  it takes for one link can hold the next line), the second the rendering
  of text that has no link in it.
- `python3 -I bridge/forum-link-test.py forum/forum.py`, from the root of the
  repository, checks the mirror's side of `GET /link` on a made-up forum.
- Both sides together: add `--serve` to that command, then run
  `COSMOS_FORUM_TEST_URL=<the address it prints> go test -run ForumMirrorContract .`
  in a checkout of upstream with the patch and both Go files in place. The
  bridge's code then asks the mirror's real handler.
- No test sends a real Discord message. After a deploy that changes this
  directory, read one converted link in a bridged room, in each direction.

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
   `links.patch` no longer applies, make the four calls again in upstream's
   new files and write the patch again with `git diff`.
4. Push. The deploy builds the image on the VPS (about a minute and a half
   when nothing is cached, most of it the tests) and restarts the bridge,
   which takes a few seconds. Each start uses one of the bot's 1000 gateway
   session starts a day.
5. `docker compose exec bridge /usr/bin/mautrix-discord --version` names the
   version, upstream's commit and, after `links`, the first 12 digits of
   `cat bridge/links.go bridge/links.patch | sha256sum`. The deploy's health
   check compares it with the repository and fails when they differ or when
   the bridge is not running: a build that fails is only a warning of the
   deploy step, and the container that was running stays. The bridge's log
   has `Channel and message links are converted` once per start.

Upstream is rewriting the bridge (their `megadiscord` branch), with the
message formatter moved to `pkg/msgconv`. When that is released, `links.go`
has to be ported rather than patched in.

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
