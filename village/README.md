# Village

A small 2D world for the chat: members walk around a village with their
avatar, and its buildings are meant to open rooms. It is the village of
[Valour](https://github.com/Valour-Software/Valour), taken out of Valour and,
step by step, put on Matrix.

It is served at <https://chat.gocosmos.org/village/>, beside the chat
(see [On the server](#on-the-server)).

## Where it stands

Two steps are done: Valour's engine runs outside Valour, and the player is
whoever the chat is signed in to.

- One player, alone, in the world Valour bundles: a commons of 52 by 40
  tiles with four buildings (Town Hall, Voice Lounge, Maker House, Studio),
  a room inside each, and five parcels.
- Walking with the keys or with a finger, collisions, doors in and out, a
  card for the building or parcel that was clicked, zoom.
- The player has the name and the picture of their Matrix account, when the
  chat is signed in to in the same browser, and is a guest otherwise (see
  [Who the player is](#who-the-player-is)).
- No server of its own. Nobody else is there and nothing is saved. Who the
  player is, is all that is asked of Matrix.
- Drawn with LimeZu's artwork when the build is given an atlas, and as plain
  shapes without one (see [Artwork](#artwork)).

Not there yet, and not written: seeing each other, buildings that open
rooms, chat bubbles, voice, owning a parcel, building and furnishing.

## How it is made

Valour's village is one script that draws on a canvas. It knows nothing of
Valour's servers: it is given a canvas, a *scene* (every map with its ground,
objects, buildings and doors, and the player) and an object it calls back
(`OnLocalMoved`, `OnMapChanged`, `OnBuildingSelected`...). In Valour that
object is a Blazor component of 3,350 lines that talks to Valour's API. It is
the only part replaced here.

| File | What it is |
| --- | --- |
| `upstream.sh` | Fetches the fifteen files used from Valour's repository, at the commit `build.py` names |
| `build.py` | Makes the page from them, with or without an atlas: see the next two sections |
| `art.py` | Packs the atlas from LimeZu's two packs, with Valour's own packer: see [Artwork](#artwork) |
| `scene.py` | Builds the scene from a world and its tileset, and knows where one can walk. Valour's `VillageWorldService.BuildSceneAsync` and the parts of `VillageCollisionService` it needs, in Python |
| `web/` | The page, `host.js`, the object the engine calls back, and `account.js`, which says who the player is |
| `Dockerfile`, `Caddyfile`, `id.sh` | The image that serves the page: see [On the server](#on-the-server) |

## What is changed in Valour's files

- **The engine** (`VillageWindowComponent.razor.js`, 3,450 lines): twelve
  lines, by five rules of `build.py`. Seven name its helper modules, which
  sit elsewhere in Valour's tree. Two are addresses on Valour's site, the
  tileset's definitions and its picture: both are worked out from the
  engine's own address instead, so the village works under any path and in
  any page. Three change what it does: see
  [Where it differs from Valour](#where-it-differs-from-valour).
- **Its seven helper modules** are TypeScript. Their types are taken out with
  Node's own stripper, which blanks them and leaves the code and its line
  numbers as they are. Valour compiles them with `tsc`.
- **The tileset's manifest** names our atlas in place of Valour's, or no
  picture when there is none.

Each rule states how many places it must change, and the build ends with a
pass that refuses any path of Valour's site left in a script. When a newer
commit does not fit, the build stops and writes nothing. To move to a newer
commit: change `COMMIT` in `build.py`, fetch, build, read what it reports.

Valour is under the AGPL-3.0. The build puts its licence and a note naming
the commit beside the scripts (`engine/LICENSE`, `engine/SOURCE`), and the
page links to that note. This directory is the complete source of what is
changed and added.

## Artwork

Valour draws its village with two packs bought from
[LimeZu](https://limezu.itch.io/), *Modern Interiors* and *Modern Exteriors*.
Their licence allows using them in a project, asks for a credit, and forbids
handing them on. So Valour's repository does not hold them, neither does this
one, and the village needs packs bought for this site. Valour's own copy of
the atlas, which its CDN serves to its app, is Valour's.

The packs for this site were bought in December 2026. Without an art dir the
engine draws each object as a plain shape in its place, as it does while a
picture loads: the world can be walked and tested, and looks like a floor
plan.

With the two packs unzipped, each in a folder of its own:

```bash
python3 -I art.py upstream <Modern Interiors> <Modern Exteriors> art
python3 -I build.py upstream dist art
```

`art.py` runs Valour's own packer (`Tools/Villages/pack-library.py`) on a
copy, so nothing is written into the checkout. The packer takes one sheet of
*Modern Exteriors* and, of *Modern Interiors*, seven sheets and 167 single
pictures, all from their 16x16 files. It checks each of its 170 objects
against the pixels Valour reviewed (`curation.lock.json`) and refuses a pack
where one differs. Around it, `art.py` checks two things the packer does not:

- **Before**, the eight sheets against the ones Valour packed, whose sha256
  the manifest keeps. The ground, the walls and everything outdoors are read
  from a sheet by their position, which no lock covers: only the same sheet
  proves the same pictures. A pack of another version is refused, unless
  `--other-sheets`, and the village then has to be looked at.
- **After**, the layout the packer arrived at against the manifest of the
  checkout, which is the one `build.py` serves.

It writes an art dir: `library-atlas.png` and `library-atlas.json`, a note
with the commit it was packed for, the sha256 of the picture and the sheets
it came from. `build.py` refuses a picture that is not the one of its note,
was packed for another commit or another manifest, or has another size. It
then serves the atlas the way Valour does, as `media/library-atlas.vtex.bin`,
which the engine decodes in the browser: the readable picture is not a file
of the site. That keeps it from being saved with a click; it is not
encryption. The page names the artist, with a link, whenever it shows the
artwork.

The art dir, the packs and anything made of them stay out of this repository,
which is public (`.gitignore` refuses `art/`, `*.png` and `*.vtex.bin` here).
`art.py` needs Pillow.

**Run on the packs as sold on 26 December 2026.** Their eight sheets are the
ones Valour packed (same sha256), the lock accepted every object, and the
manifest the packer wrote is the one of the checkout. The PNG is not byte for
byte Valour's, which another version of the encoder explains; its pixels were
not compared with Valour's atlas, which is not ours to fetch.

## Where it differs from Valour

Two things this village does not do as Valour's does. Both are to be looked
at again with each newer commit: once Valour changes them, ours go.

- **The porch of a house.** Valour's engine draws a building at the depth of
  the bottom of its ground, so a member on the porch, in front of the door,
  is drawn first and the house covers them. And the mask of the medium house
  leaves ten cells free around its door and under its windows, inside the
  front wall: a member can walk in there, unseen. Here the cells of a
  building's ground on the rows of its doors, and above, block (`scene.py`,
  `facade_cells`; the scene lists them as the map's `blockedTiles`). And the
  scene tells the engine from which row a building's ground is stood on
  (`frontY`), which one rule makes it use as the building's depth. The build
  refuses a world where a member could stand on a building's ground unseen.
- **The joystick.** The engine draws a resting joystick, a ring in the lower
  left corner, on a phone or when the browser says it has touch points.
  LibreWolf says five on a desktop, against fingerprinting, and got the ring.
  One rule takes that test out, and the page says instead whether it is on a
  touch screen (`host.js`): a phone by its name, or a finger for main
  pointer, the test its own hint uses. A real touch turns the joystick on in
  any case, as in Valour.

## Who the player is

The village has no sign-in of its own. Served on the chat's site, it shares
the browser's origin with WizardChat, which keeps its session in
`localStorage` under `wizardchat.accounts`. `web/account.js` reads that text,
as `wizardchat/forum-view.js` does, and never writes it. It takes three
things from the active account: the Matrix user id, the homeserver and the
access token. Then it asks the homeserver three things: who the token
belongs to, that member's profile, and a 96 pixel thumbnail of their
picture. The player gets that name under their token and that picture in it.

The token is the member's whole account, so:

- it goes to the homeserver of its own session, in the `Authorization`
  header of those three requests, and nowhere else: not into an address, a
  log, or anything the page shows or keeps for a test to read
- that homeserver must be reached over https (or be this machine, for a lab)
- a redirect is never followed, and a profile's picture is only ever asked
  of the homeserver, as `mxc://server/id`: a profile cannot send the request
  elsewhere
- it is never renewed here. A token the homeserver refuses makes a guest:
  renewing is the chat's to do, and a second renewal would sign the chat out

What the page shows, beside the zoom:

| The chat in this browser | The player | Beside the zoom |
| --- | --- | --- |
| signed in | their name and picture | their name |
| not signed in | Guest | **Sign in**, to the chat |
| signed in, and the homeserver refuses the session | Guest | **Sign in again** |
| signed in, and the homeserver does not answer | Guest | chat unreachable |

A display name is whatever its owner typed. It is drawn as text, without the
characters that are not seen or that turn text around, and cut at 32. A
member without one gets the first part of their user id. A picture that is
not a PNG, JPEG, WebP or GIF, or weighs more than 1 MB, is not shown.

The village does not wait for the homeserver: after a second and a half it
starts with a guest, who becomes the member when the answer comes. When the
chat signs in, signs out or changes account in another tab, the village
starts again as whoever is there. A token renewed for the same member
changes nothing.

Its limits, all of them consequences of reading another program's session:

- **Only where the chat is.** A copy served from another address has no
  session to read: everyone there is a guest.
- **Only WizardChat's session.** Element, at `/old`, is another program
  with a session of its own, which the village does not read. And Element
  empties `localStorage` when one signs in or out of it, WizardChat's
  session included: read in its `Lifecycle.ts` (`clearStorage`), not tried
  here.
- **The shape of that session is WizardChat's** (read in its script at
  v26.12.11). A version that changes it makes guests, not errors, here and
  in the forum view: to look at with each upgrade of WizardChat.
- **Nothing else trusts it yet.** The page knows who the player is because
  the homeserver said so to this browser. A server that shares positions
  will have to ask for itself, as the forum mirror does (an OpenID token),
  and not take the page's word.

## On the server

The `village` service of `compose.yml` is an image built on the server, as
WizardChat's and the bridge's are. Its `Dockerfile` fetches Valour's files
(`upstream.sh`), runs `build.py` with the artwork, and puts the result in
the Caddy image the stack already uses, with a `Caddyfile` of its own. The
site's Caddy sends `/village/*` to it as it is.

A page that reads a token is served with a policy that lets it load its own
files and nothing else, and talk to the homeserver only. The village's own
`Caddyfile` sets it, so that it travels with the page:

```
default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:;
connect-src 'self' https://matrix.gocosmos.org; frame-ancestors 'none';
base-uri 'none'; form-action 'none'
```

With `connect-src` naming one homeserver, a session of another is a guest in
the village (chat unreachable): the browser refuses the request before it
leaves. That is the case of an account of another homeserver signed in to
our WizardChat. `VILLAGE_HOMESERVER`, in the container's environment, names
another one (a lab).

The page is asked again at each load (`Cache-Control: no-cache`), so a
deploy reaches everyone at their next one. The atlas is kept: its address
carries the hash of its picture.

WizardChat's service worker covers the whole site. On a click on a
notification it handed the room to the first window it found, the village's
included: `/village` is among the paths it now leaves alone
(`wizardchat/Dockerfile`, `OTHERS`).

To set it up, once:

1. Pack the artwork ([Artwork](#artwork)) and put the art dir on the server
   as `village/art`: `library-atlas.png` and `library-atlas.json`. Git
   ignores it, a deploy leaves it there, and the image holds the atlas in
   its envelope only.
2. Add `village` to `COMPOSE_PROFILES` in `.env`.
3. Deploy. The workflow builds the image where that profile is on. A build
   that fails (a rule of `build.py` that no longer fits, the artwork
   missing or packed for another commit) leaves the image that was running,
   and the health check then fails: the image keeps the name `id.sh` gives
   to the files it was built from, and that name is no longer the
   checkout's.

A newer commit of Valour changes the manifest the artwork is packed for:
pack again and replace `village/art` before the push that changes `COMMIT`.

## Build and look

```bash
./upstream.sh upstream
python3 -I build.py upstream dist
python3 -m http.server 8792 --bind 127.0.0.1 --directory dist
```

then <http://127.0.0.1:8792/>. Served that way everyone is a guest: the
session is the chat's, on the chat's site. `upstream/` and `dist/` are not
committed.
It needs git, Python 3 and a Node that has `module.stripTypeScriptTypes`
(22.24 here).

## Checked

With the commit `build.py` names, in the browser of the test harness
(Chromium), on builds served under a sub-path:

- **A walk through the whole world**, with real key presses: from the spawn
  to each of the four doors, in, around the room, out. 305 actions, each
  compared with the tile `scene.py` expects: 244 steps and 61 tries against
  something `scene.py` says is in the way, where the player must not move.
  All as expected, so the engine and `scene.py` agree on every tile of that
  route. It says nothing of the tiles the route does not pass.
- The page asks for nothing outside its own directory except the browser's
  `/favicon.ico`, and logs no error or warning.
- A click on a building shows its card, and **Go in** enters it. The zoom
  buttons and the wheel stay between 50% and 200%.
- On a phone-sized screen with touch: a finger held to one side walks the
  player, releasing stops, a tap does not move.
- Other players and chat bubbles, given to the engine by hand with Matrix
  ids (`@alice:gocosmos.org`): drawn with their names. Nothing sends them
  yet.
- **Drawing from an atlas**, with a stand-in for the artwork: a picture of
  the atlas's size where each of its 261 rectangles is one flat colour of its
  own. Outdoors 94% of the canvas, and 67% in each of the four rooms, is
  drawn from it, walls included, and no colour comes from a rectangle the map
  shown does not use. A manifest moved by hand for one tile is caught by the
  same count. The atlas is asked for once, under the build's own path, the
  credit shows, and the walk gives the same 305 results. This proves the
  wiring, not what LimeZu's artwork looks like here.
- **The road a bought pack will travel**, with stand-ins for the two packs:
  pictures with the names and sizes of the real ones, and a copy of the
  checkout whose lock and manifest are theirs. Valour's packer runs on them
  through `art.py`, `build.py` takes the art dir, the page draws from it and
  the walk gives the same 305 results. `art.py` refuses each of nine wrong
  inputs (sheets of another version, pixels its lock does not know, a
  manifest laid out otherwise, a picture missing, a folder that is not the
  pack...) and leaves nothing behind.
- **With the real atlas**: the walk gives the same 305 results, the atlas is
  asked for once, the credit shows and nothing is logged. Each map was looked
  at, the commons in front of its four buildings and the four rooms: no
  object missing or out of place.
- **In LibreWolf 162** (Firefox's engine), without a window and with a new
  profile: the page loads with the artwork, a key press moves the player one
  tile, nothing is logged, and the picture it takes shows the commons as
  Chromium does.
- **The porch**: a walk over the ground of the four houses, 24 cells, with
  130 steps and 24 tries against their walls, all as `scene.py` expects. On
  each cell the player's token is drawn whole, counted by its colour on the
  canvas; with Valour's engine unchanged it is not drawn at all on the
  twelve cells in front of the doors. On the 103 steps of that walk outside
  the houses' ground, and on their bottom rows, the canvas is the same pixel
  for pixel with and without the change: nothing else moved.
- **The joystick**, counted as the engine draws it. Not drawn for a browser
  that says what LibreWolf says (five touch points, a mouse), where Valour's
  engine unchanged draws it. Drawn on a phone, on a tablet under a desktop's
  name, and on a desktop once it is touched, where the finger also walks the
  player. In LibreWolf itself, a picture of the page with and without the
  change differs only in the square of the joystick.
- **Who the player is**, without any account: against a stand-in homeserver
  that answers the three requests as Synapse does, and sessions written in
  WizardChat's shape for a cast of made-up members.
  - The rules of `account.js`, under Node: 96 cases of what is a session,
    where a token may go, which name is drawn and which picture is asked
    for, then 141 checks of what the stand-in was asked for 17 sessions (a
    member, one without a picture or a name, a refused token, a token of
    someone else, a homeserver that is down, a picture that is a web page,
    too big, or a redirect) and of a homeserver that is slow or never
    answers. Each request
    carried the token of the active account, and no address did. Eleven
    copies of the file with one rule taken out each fail these tests. The
    limit on a picture's weight is held twice, and they fail once both are
    out.
  - In Chromium, served with the policy above from another origin than the
    homeserver's: the four states, the name under the token and the picture
    in it (counted by its colour on the canvas), nothing asked of the
    homeserver for a guest, three requests for a member, no error and
    nothing refused by the policy. A name that is a piece of HTML is drawn
    as text. A session of a homeserver the policy does not name is a guest,
    and that homeserver receives nothing. With a homeserver that takes three
    seconds, the village runs after a second and a half and the guest
    becomes the member. Changes
    made by another page of the site reach it: sign in, sign out, another
    account and an emptied storage start it again, a renewed token and
    another key do not. The whole walk gives the same 305 results signed in.
  - In LibreWolf 162, the same way as above: a guest, a member with their
    picture, a refused session. It sent the three requests without the
    preflight request Chromium sends before each: what it does against a
    real homeserver was not seen.
  - On a screen 390 pixels wide, the three parts of the top bar stay side by
    side for each state, and a long name is cut, not folded. At 360 names
    lose their end sooner: a member's of twelve letters, and the place's
    beside "Sign in again" or "chat unreachable".
  - On matrix.gocosmos.org, without a token, on 26 December 2026: the
    homeserver lets a page of chat.gocosmos.org send an `Authorization`
    header, answers 401 to "who am I" and to a thumbnail, 404 to the
    thumbnail's old address, and gives a profile to anyone.
  - Against a real Synapse (1.167.1, a lab), with sessions in that shape
    whose tokens its own sign-in gave: a member with a name and a picture,
    whose thumbnail came through the authenticated media address, a member
    with neither, and a token signed out since, which makes a guest ("Sign
    in again").
- **As it is served**: the image, built by `podman`, holds the very files a
  build on this machine makes, and no readable picture. In a copy of the
  stack with the site's real Caddy block, WizardChat at the root and Element
  at `/old`: the walk gives the same 305 results, nothing is asked outside
  `/village/` but the site's icon, the policy refuses nothing, a request
  that names the copy it holds is answered 304, and both clients load and
  ask for nothing that is not theirs.
  WizardChat's worker, with the three paths, passes ten made-up clicks on a
  notification; the one served before failed the two with the village open.
  The two scripts of the deploy workflow ran against stand-ins for `docker`
  and `git`, one case per state of the service (off, built, build failed,
  older image, not running).
- **On chat.gocosmos.org**, on 26 December 2026, the day it went online:
  - A build on the server, tried before the push, took 13 seconds. The
    deploy's health check read from the running container the name of this
    commit's files. During the deploy the chat site answered 502 for 8
    seconds, as at every deploy (WizardChat's container is made again), and
    Matrix never failed.
  - The 17 files served under `/village/` are, byte for byte, those a build
    on this machine makes. The page comes with both policies, the site's and
    its own, and `/village` leads to `/village/`.
  - In Chromium, as a guest: the walk gives its 305 results, the policy
    refuses nothing, and nothing is asked outside `/village/` but the site's
    icon, with and without WizardChat's worker in charge of the page.
    WizardChat and Element load and ask for nothing that is not theirs; the
    worker served is the one with the three paths.
  - In LibreWolf 162, driven without a window through Marionette: the
    village is drawn with its artwork, a real key press moves the guest one
    tile, and no joystick shows.
- The packing module, with its types stripped, lays the atlas out exactly as
  the manifest in Valour's repository says: 257 definitions and 6 wall sets.
- `build.py` refuses each of nineteen changed inputs (a rule that no longer
  fits, TypeScript that is not only types, another picture in the manifest,
  a door nobody can reach, an atlas for another commit, another manifest or
  of another size, another commit, an out directory that is not empty...)
  and leaves nothing behind. Its own check also stops a `scene.py` changed
  to hide a member on a porch, or to let one into a wall.

Not tried: **a session WizardChat itself wrote**. That needs someone signed
in to the chat: until a member has walked in under their name, that
WizardChat writes the shape read here rests on its script and on the forum
view, which reads it so in production. Nor a real phone, nor a whole
walk in Firefox (one step was). Valour's handheld controls (a D-pad it can
show on phones) belong to its page, not to the engine, and are not here.

A tab the browser hides stops its frames, and the player with them, as in
Valour: the engine moves on `requestAnimationFrame`.
