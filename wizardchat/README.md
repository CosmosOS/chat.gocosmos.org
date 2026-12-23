# WizardChat

[WizardChat](https://wizardchat.org/) is a Matrix web client with voice rooms,
in the style of Discord. It is the client at `https://chat.gocosmos.org/`.
Element, which was there until 23 December 2026, is at
`https://chat.gocosmos.org/old/`. Both talk to the same Synapse: same
accounts, same rooms, same password, and a member can use either.

- Sign-in is limited to `gocosmos.org`, like Element (`config.json`).
- Explore shows the Cosmos space and the server's public rooms.
- New accounts are still made at `/join`: Synapse refuses registration from a
  client, and WizardChat says so on its Register page.
- The forum channels (#cosmos-projects, #cosmos-help, #other-projects) show
  as forums, as they do in Element: see [Forums](#forums).

## What is changed in the official image

WizardChat's web app is made to sit at the root of a domain, which is where
it is. The official image (pinned by digest in `Dockerfile`) is used with
three changes, all made when the image is built:

- `hooks.py` adds the forum view (next section).
- `hooks.py` also takes an empty header out of a space's room list. The app
  puts the rooms that sit directly in a space under a header named "Rooms",
  and adds that header, empty, when the space has none. The CosmosOS space
  only holds its categories, so every member had an empty "Rooms" above
  them. The header is left out when the list shows a sub-space. A space
  with nothing in it keeps it, with its button to create a room. According
  to the app's source, a room can still be created at the root of a space
  from the space's menu and from its overview page; not tried.
- `origin.py` changes one place of the service worker. WizardChat expects a
  domain to itself, and here it shares one with Element at `/old` and the
  join page at `/join`. On a click on a notification, the worker hands the
  room to the first window of the site, which can be Element's: it now skips
  the windows under those two paths. Its scope still covers them. That costs
  nothing while it only shows notifications, and `origin.py` refuses a
  version whose worker answers requests or keeps copies of files.

Each rule of the two scripts checks how many places it changed. When
something does not match, the build fails and writes nothing. A deploy then
keeps the image that was running (`.github/workflows/deploy.yml`).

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

## After the move of 23 December 2026

Until that day Element was at the root and WizardChat at `/v2`, moved there
by a script that rewrote the paths of its built files (`subpath.py`, last in
commit `7cad466`). What `caddy/Caddyfile` still does for browsers that knew
the old addresses:

- **`/v2` addresses** redirect to the same page at the root. A browser that
  used WizardChat there keeps a service worker for `/v2/`; `/v2/sw.js` now
  answers with one that removes itself.
- **Element pages kept by a browser.** Element's page at the root was served
  without a cache header, so a browser may show the copy it kept, for about
  a week, without asking the server. That copy starts Element at the root.
  It still finds two things there, its scripts (`/bundles/`) and its config
  (asked with `?cachebuster=`, which only Element does), and its forum
  plugin reloads the page as soon as it runs outside `/old/`: the reload
  asks the server, which answers with WizardChat. Element's page is served
  with `no-cache` now. Remove the two routes and the top of
  `element/modules/cosmos-forum/index.js` after January 2027.

Element links of the form `chat.gocosmos.org/#/room/...` open WizardChat,
not the room: the part after `#` never reaches the server, and WizardChat
does not read it. `matrix.to` links are not affected (what the forum mirror
writes, and what Element's "share" gives when no `permalink_prefix` is set).

## Upgrading

1. Pick a release on
   <https://gitlab.com/wizardchat/wizardchat/-/releases> and put its tag and
   digest in `Dockerfile` (`docker pull
   registry.gitlab.com/wizardchat/wizardchat:<tag>` prints the digest).
2. `docker compose build wizardchat` and read what `origin.py` and
   `hooks.py` print.
   - `origin.py` refuses: read `sw.js` in the new build. A rule that no
     longer changes one place needs fixing. A worker that now answers
     requests or keeps files would do so for Element and the join page too:
     that needs a decision, not a looser check.
   - A rule of `hooks.py` that no longer changes one place: the app builds
     that part another way now. Read it in the new version's source
     (the comment above each rule names the function), then fix the rule.
     `forum-view.js` reads three things of the app that no rule checks: the
     session in `localStorage` (`wizardchat.accounts`), the `<main>` element
     it is shown in, and the fields `id`, `name`, `isInvite`, `isKnocked`,
     `unreadMessages`, `unreadMentions` and `markedUnread` of a room.
3. `docker compose up -d wizardchat`, then in a browser: sign in, open a
   room, reload the page there, sign out. Then a forum: its posts, a post
   and back, a new post, and no `📌` room in the room list, nor an empty
   "Rooms" header above the categories of the CosmosOS space. Then Element at
   `/old/`: it still loads, and none of its files is asked from the root
   except its plugins (`/modules/`), its branding and the icons of its
   manifest.

The app's scripts are served with `Cache-Control: no-cache` (Caddyfile):
`hooks.py` changes the main one without renaming it, and its name carries
upstream's content hash.

## Limits

Checked in a local copy of the stack (Caddy with this site block, Element,
a throwaway Synapse) with v26.12.10, when WizardChat was at `/v2`. An upgrade
reruns the checks of the build, not this list:

- **Signing in to Element, or out of it, signs this browser out of
  WizardChat.** Both apps share the storage of `chat.gocosmos.org`, and
  Element empties all of it at each sign-in and sign-out. WizardChat keeps
  its session there, with the key of its local message store, so the next
  visit starts with a new sign-in and a new device. The other way round is
  safe: WizardChat only removes what it created, and Element's session and
  keys were untouched by its sign-in and sign-out. A host name of its own
  for Element (for example `old.gocosmos.org`) would end this.
- **A first sign-in stops at encryption.** An account that already has an
  encryption identity is asked to verify the session, from another device or
  with the recovery key; this can be skipped, and encrypted rooms then stay
  unreadable there. An account that has none must create it, with its
  recovery key, before the app opens: there is no way around that screen but
  signing out. Element then asks for the same verification at its next
  sign-in.
- **Phone browsers get a page that points to WizardChat's apps.** Its web
  app does not run on phones: at the root a phone sees "Get the WizardChat
  app" (Google Play, F-Droid or Obtainium, all downloads), with no word
  about `gocosmos.org`. According to its documentation, the Android and iOS
  apps take another server under "Custom server"; not tried with
  `gocosmos.org`. Element at `/old/` still works in a phone browser, behind
  our own page of app suggestions (`caddy/assets/mobile.html`).
- **Voice rooms and calls are not set up.** They need a LiveKit server and
  its token service next to Synapse, which this stack does not have. Not
  tried here.
- **Sign-in through a server's own page (OAuth, SSO)** is not tried: Synapse
  here signs in with passwords.
- **GIF search is off until a user turns it on** in the picker, which says
  the search text then goes to Giphy. The service it calls is WizardChat's
  own, `gifs.wizardchat.org` (`gifApiUrl` in `config.json` names another one).

## Remove it

The move of 23 December 2026 is one commit: reverting it puts Element back
at the root and WizardChat at `/v2`. To take WizardChat out altogether after
that, remove the `/v2` lines from `caddy/Caddyfile` and reload Caddy, then:

```bash
docker compose rm --stop --force wizardchat
docker rmi cosmos-chat-wizardchat
```

and delete the service from `compose.yml`, its lines in the deploy workflow
and this directory. It has no volume and no secret.
