# WizardChat at /v2

[WizardChat](https://wizardchat.org/) is a Matrix web client with voice rooms,
in the style of Discord. It runs next to Element at
`https://chat.gocosmos.org/v2/` and talks to the same Synapse: same accounts,
same rooms, same password. Nothing on the server side changes, and Element
stays where it is.

- Sign-in is limited to `gocosmos.org`, like Element (`config.json`).
- Explore shows the Cosmos space and the server's public rooms.
- New accounts are still made at `/join`: Synapse refuses registration from a
  client, and WizardChat says so on its Register page.
- The forum channels (#cosmos-projects, #cosmos-help, #other-projects) show
  as forums, as they do in Element: see [Forums](#forums).

## Why the image is built here

WizardChat's web app is made to sit at the root of a domain of its own. Its
files name each other as `/assets/...`, its router reads the whole path, and
a few places send the browser straight to `/`. The root of
`chat.gocosmos.org` is Element's, so the official image is not used as
published: `Dockerfile` starts from it (pinned by digest) and `subpath.py`
moves the paths in its built files under `/v2`:

- files under `/assets/`, and `config.json`, `sw.js`, `version.txt`,
  `youtube-player.html`;
- the router's base, so every page and link lives under `/v2`;
- the places that leave the router: sign-out, account switch, the click on a
  notification, the address a server's sign-in page returns to;
- the service worker, which now only talks to WizardChat's own windows. As
  published it takes the first window of the origin, which here can be
  Element's.

Caddy takes the prefix off again (`caddy/Caddyfile`), so the nginx of the
image serves its files as usual.

Each rule in `subpath.py` checks how many places it changed, and a last pass
looks for root paths no rule knew about. When something does not match, the
build fails and writes nothing. A deploy then keeps the image that was
running (`.github/workflows/deploy.yml`).

## Forums

The forum mirror (`forum/forum.py`) keeps each Discord forum on Matrix as an
index room of post cards plus one room per post, named `📌 title`. Element
turns that into a forum with a plugin
(`element/modules/cosmos-forum/index.js`). WizardChat has no plugins, so
`forum-view.js` does the same here as a script of its own, with the same API
(`/forum-api/`, a Matrix OpenID token as proof of who asks):

- A forum's room shows the forum in the main panel instead of its timeline:
  every post of the Discord forum, active or archived, with search, tag
  filters, sorting and a New post form. "Chat view" in its header shows the
  timeline of cards again.
- A post opens in that same panel, as the room it is, under a bar that leads
  back to the forum. The forum's row stays the selected one in the room
  list. A post that has no room yet is brought over from Discord first.
- Post rooms never show in the room list, in Home or on a space's overview
  page. Opening a post joins its room, and moving on leaves it again unless
  you wrote there or chose **Follow** in the bar: reading a post does not
  follow it, as on Discord. **Following** in the bar stops following.
- A followed post with new replies marks its forum unread in the room list,
  and the forum lists it first, with a **Following** filter next to the
  tags. "Mark as read" on the space clears it; on the forum's own row it
  only reads the forum's cards, not the posts.

`hooks.py` gives the script its place at build time: one `<script>` in
`index.html` before the app's own, and six calls in the app's script, each
through `globalThis.cosmosForum?.` so that the app behaves as published when
the script is missing. Where they are, and why:

| Call | Where in the app | What it does |
| --- | --- | --- |
| `hides(room)` | the room list of a space, the one of Home, a space's overview | leaves post rooms out |
| `rooms(set)` | where the room list arrives from the core | lets the script read the joined rooms and ask for a redraw |
| `shown(room)` | which room the room list marks as open | a post selects its forum's row |
| `unread(room)` | a room's unread state | a forum carries that of its followed posts |

The room list is drawn from a list of fixed positions, so a post row hidden
with a style would leave a hole: the posts have to be left out where the
list is built, hence the calls in the app rather than a stylesheet.

If the forum mirror fails twice in a row (30 seconds apart), the script
steps back: posts are plain rooms in the room list again, where they can be
reached, until the mirror answers. A room named `📌 ...` that the mirror
does not know is not hidden.

WizardChat is under the AGPL-3.0. What is served here is its official build
with the changes above, and this directory is their complete source.

## Upgrading

1. Pick a release on
   <https://gitlab.com/wizardchat/wizardchat/-/releases> and put its tag and
   digest in `Dockerfile` (`docker pull
   registry.gitlab.com/wizardchat/wizardchat:<tag>` prints the digest).
2. `docker compose build wizardchat` and read what `subpath.py` and
   `hooks.py` print.
   - A rule that changed another number of places: look at that place in the
     new build, then fix the rule or its number in `EXPECTED`.
   - `a root path no rule knows`: a page of the app's router goes into
     `KNOWN`; a file the app fetches needs a rule.
   - A rule of `hooks.py` that no longer changes one place: the app builds
     that part another way now. Read it in the new version's source
     (the comment above each rule names the function), then fix the rule.
     `forum-view.js` reads three things of the app that no rule checks: the
     session in `localStorage` (`wizardchat.accounts`), the `<main>` element
     it is shown in, and the fields `id`, `name`, `isInvite`, `isKnocked`,
     `unreadMessages`, `unreadMentions` and `markedUnread` of a room.
3. `docker compose up -d wizardchat`, then in a browser: sign in, open a
   room, reload the page there, sign out. Every address must stay under
   `/v2/`. Then a forum: its posts, a post and back, a new post, and no
   `📌` room in the room list.

Scripts and styles are served with `Cache-Control: no-cache` (Caddyfile):
their names carry upstream's content hash and do not change when the rules
here do.

## Limits

Checked in a local copy of the stack (Caddy with this site block, Element,
a throwaway Synapse) with v26.12.10. An upgrade reruns the checks of the
build, not this list:

- **Signing in to Element, or out of it, signs this browser out of
  WizardChat.** Both apps share the storage of `chat.gocosmos.org`, and
  Element empties all of it at each sign-in and sign-out. WizardChat keeps
  its session there, with the key of its local message store, so the next
  visit starts with a new sign-in and a new device. The other way round is
  safe: WizardChat only removes what it created, and Element's session and
  keys were untouched by its sign-in and sign-out. A host name of its own
  (for example `v2.gocosmos.org`) would end this, and the official image
  could then be used as published, without `subpath.py`.
- **A first sign-in stops at encryption.** An account that already has an
  encryption identity is asked to verify the session, from another device or
  with the recovery key; this can be skipped, and encrypted rooms then stay
  unreadable there. An account that has none must create it, with its
  recovery key, before the app opens: there is no way around that screen but
  signing out. Element then asks for the same verification at its next
  sign-in.
- **Phone browsers get a page that points to the apps.** WizardChat's web app
  does not run on phones. According to its documentation, the Android and iOS
  apps take another server under "Custom server"; not tried with
  `gocosmos.org`.
- **Voice rooms and calls are not set up.** They need a LiveKit server and
  its token service next to Synapse, which this stack does not have. Not
  tried here.
- **Sign-in through a server's own page (OAuth, SSO)** was moved under the
  prefix but not tried: Synapse here signs in with passwords.
- **GIF search is off until a user turns it on** in the picker, which says
  the search text then goes to Giphy. The service it calls is WizardChat's
  own, `gifs.wizardchat.org` (`gifApiUrl` in `config.json` names another one).

## Remove it

Take the `/v2` lines out of `caddy/Caddyfile` and reload Caddy, then:

```bash
docker compose rm --stop --force wizardchat
docker rmi cosmos-chat-wizardchat
```

and delete the service from `compose.yml`, its lines in the deploy workflow
and this directory. It has no volume and no secret.
