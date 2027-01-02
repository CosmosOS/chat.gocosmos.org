# Village

A small 2D world for the chat: members walk around a village with their
avatar, meet whoever else is there and talk in the room of the place they
stand in. It is the village of
[Valour](https://github.com/Valour-Software/Valour), taken out of Valour and,
step by step, put on Matrix.

It is served at <https://chat.gocosmos.org/village/>, beside the chat
(see [On the server](#on-the-server)). Since 1 January 2027 the page there is
the one written in C#: `web/` and the engine this directory builds are the page
it was ported from, and a change of theirs does not reach the site (see
[The page in C#](#the-page-in-c)).

## Where it stands

Valour's engine runs outside Valour, the player is whoever the chat is signed
in to, and members meet there.

- The world Valour bundles: a commons of 52 by 40 tiles with four buildings
  (Town Hall, Voice Lounge, Maker House, Studio), a room inside each, and
  five parcels. East of it, a quarter of our own: twelve empty parcels along
  the same road. Around it all, a forest to walk in, which makes the map 220
  by 82 and leaves no edge to see (see [The forest](#the-forest)).
- A member claims a parcel there, one each, and is then the only one to
  furnish it (see [Parcels](#parcels)). They build a house on it, of six, with
  a furnished room inside that is theirs to furnish and everyone's to visit
  (see [Houses](#houses)).
- Walking with the keys or with a finger, collisions, doors in and out, a
  card for the building or parcel that was clicked, zoom.
- The player has the name and the picture of their Matrix account, when the
  chat is signed in to in the same browser, and is a guest otherwise. On a
  phone, where the chat does not open, one signs in from the village itself
  (see [Who the player is](#who-the-player-is)).
- Members see each other walk, each under their name and picture (see
  [The others](#the-others)).
- In the corner, the whole map made small, with everyone on it and, from
  outdoors, whoever is in the buildings (see [The small map](#the-small-map)).
- Each of the six maps has a Matrix room: its last lines show, what is
  written there shows above the head of whoever wrote it, and one writes
  there from the village. Walking into a building changes room (see
  [Rooms and bubbles](#rooms-and-bubbles)).
- A manager of the community's space chooses, from the card of a building,
  the room said inside (see [Links](#links)).
- Every member furnishes: placing, moving and removing trees, desks, lamps
  and rugs, outdoors and in the rooms, for everyone at once (see
  [Furniture](#furniture)).
- On their parcel and in their house they also paint the ground and build
  walls, and a manager does everywhere nobody lives (see
  [Ground and walls](#ground-and-walls)).
- What is written in the room of a map is read aloud, each writer in a
  voice of their own, as on loult-ng, and so is what the old tree answers
  (see [Lines said aloud](#lines-said-aloud)).
- The Studio is a club: any member puts a YouTube video on, everyone there
  hears it from the same moment, and the room is lit while it plays (see
  [Music](#music)).
- At the end of the way north of the fountain, a cinema: forty-two seats, and
  a big screen where everyone watches the same film or the same live, in the
  dark (see [The cinema](#the-cinema)).
- Past the ruins, a barrier nobody passes yet, and behind it an abandoned
  castle, with a dungeon behind its door, where
  five creatures wait and do nothing yet (see [The castle](#the-castle)).
- Playing at an arcade cabinet puts it before the whole page. One chooses on
  its screen among wasm4.org's games, and goes from one to another there (see
  [Arcade cabinets](#arcade-cabinets)).
- Walking, digging and fishing make a member hungry, meals feed them, and what
  they do often they do a little better (see [How one is](#how-one-is)).
- A guest walks alone: nobody is shown to them and they are shown to nobody.
- Drawn with LimeZu's artwork when the build is given an atlas, and as plain
  shapes without one (see [Artwork](#artwork)). The water of the fountain
  moves, the fires of the forest burn, and trees and bushes lean with the
  wind.
- Day and night follow each other, and so do fair weather, rain and storms,
  the same for everyone. At night lamps, fires and windows light the village;
  a storm carries off what lies outdoors (see [The sky](#the-sky)).

Not there, and not written: changing the size of the map, its parcels or
Valour's buildings from the page, and any moderation of its own beyond
who may furnish and who has a parcel. Whoever has an account of this
homeserver can walk in, whatever the rooms think of them: a room keeps its
own rules for what is written, the village has none for who stands there.
Nor does anyone speak with a microphone: Valour's engine can play a call from
where each member stands, and nothing here gives it one.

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
| `art.py` | Packs the atlas from LimeZu's packs, with Valour's own packer, and adds the frames of what moves and the pictures of the forest: see [Artwork](#artwork) |
| `gui.py` | Cuts the frames, buttons and icons of the page out of a third pack of LimeZu's: see [The page around the map](#the-page-around-the-map) |
| `scene.py` | Builds the scene from a world and its tileset, and knows where one can walk. Valour's `VillageWorldService.BuildSceneAsync` and the parts of `VillageCollisionService` it needs, in Python |
| `quarter.py` | Adds the quarter of parcels to Valour's world, and says why a world so made could not be used: see [Parcels](#parcels) |
| `forest.py`, `forest.json` | Puts the forest around the village, and says why a world so made could not be used. Its plan, which ground and which tree on each tile, is the JSON file: see [The forest](#the-forest) |
| `forest_pictures.py` | What the pictures of the forest are made of, and the ground each takes |
| `cinema.py` | Puts the cinema on the commons and its hall behind it, and says why a world so made could not be used: see [The cinema](#the-cinema) |
| `cinema_pictures.py` | Its pictures: which pieces of LimeZu's, and what is drawn here. Read by `art.py` alone |
| `castle.py` | Puts the abandoned castle in the forest and its dungeon behind it, and says why a world so made could not be used: see [The castle](#the-castle) |
| `castle_pictures.py` | Its pictures: which pieces of LimeZu's, and what is drawn here. Read by `art.py` alone |
| `forest_plan.py`, `castle_plan.py` | Draw the plan of the forest, then make it wider for the castle. Run by hand, never by a build |
| `sayings.py` | What the old tree, the mushroom and the backpacks answer, each fact with the page it was checked on: see [What one does with a piece](#what-one-does-with-a-piece) |
| `items.py` | The things members pick up, carry, hold and wear, a line each, what one does with them, and where they lie about by themselves: see [What one carries](#what-one-carries) |
| `body.py` | What makes a member hungry, what each food is worth, and what they get better at: see [How one is](#how-one-is) |
| `sky.py` | What the wind moves of each picture, where its lamps are and its windows: see [The sky](#the-sky) |
| `animals.py`, `fauna/` | The animals: their pictures, where each lives, what it needs and what one does with it, a file for each kind. See [The animals](#the-animals) |
| `drawings.py` | Those of them drawn for this village, a letter a pixel. Read by `art.py` alone |
| `games.py` | Lists the games of wasm4.org a cabinet may start, in `web/games.json`. Run by hand, never by a build: see [Arcade cabinets](#arcade-cabinets) |
| `houses.py` | The houses members may put there and the room inside, worked out for the page and for the live server: see [Houses](#houses) |
| `web/` | The page, `host.js`, the object the engine calls back, and what it talks to Matrix with: `account.js` (who the player is; `login.html`, `login.css` and `login.js` are the page one signs in from on a phone), `live.js` (the others), `rooms.js` (the room of a map), `links.js` (the addresses in its lines), `clipboard.js` (the picture in what is pasted), `video.js` (the YouTube video a line links to), `speech.js` (its lines, said aloud), `stay.js` (the page kept awake on a phone), and `manifest.webmanifest`, what it is installed from. `furniture.js` and `palette.js` are the furniture and the panel one furnishes from, `objects.js` the box a click on a piece opens, `minimap.js` the map made small in the corner, and before the whole page, `music.js` what plays in the club and its panel, `film.js` what plays in the cinema, `arcade.js` the arcade cabinet one plays at and `games.json` what it plays, `bag.js` the bag and picking up, `body.js` the hearts, the food and the skills. `sky.js` is the hour of the village and its weather, and `update.js` whether the site has a newer village. And fifteen the engine asks: `stride.js`, how one walks, `bases.js`, what the pieces stand on, `forest.js`, the trees near the window, `club.js`, the lights of the club, `cinema.js`, the curtain, the dark and the view of the cinema, `parcels.js`, whose the parcels are, `houses.js`, the houses on them, `paint.js`, the ground and the walls members painted, `seats.js`, who sits, `items.js`, what lies about and what members hold and wear, `wind.js`, the wind in the plants, `weather.js`, the night, the rain and the lightning, `ghosts.js`, who speaks without being there, and who has no heart left, `voices.js`, what a piece says and where from, and `bubbles.js`, the pictures in what is said |
| `live.py` | The live server: tells each member's page where the others stand, has the lines a page shows said aloud, asks YouTube the title of a video, and keeps the furniture, whose the parcels are, the houses on them, what is painted, what plays in the club and in the cinema, what members carry, how they are and what lies about. Valour's `VillagePresenceService` and the furnishing of its `VillageWorldService`, for Matrix accounts: see [The others](#the-others) |
| `rooms.json` | The Matrix room of each map, until a manager chooses another: see [Links](#links) |
| `speech.py` | The speech server: says a line aloud, with voxpopuli: see [Lines said aloud](#lines-said-aloud) |
| `voxpopuli.sh` | Fetches voxpopuli, the version and the sum it names |
| `Dockerfile`, `Caddyfile`, `id.sh` | The three images, the page's, the live server's and the speech server's: see [On the server](#on-the-server) |

## What is changed in Valour's files

- **The engine** (`VillageWindowComponent.razor.js`, 3,450 lines): 105
  places, by ninety-seven rules of `build.py`. Seven name its helper modules, which
  sit elsewhere in Valour's tree. Two are addresses on Valour's site, the
  tileset's definitions and its picture: both are worked out from the
  engine's own address instead, so the village works under any path and in
  any page. Thirty-six change what it does, twenty-six of them
  for the quarters of a tile and six for walking, and the others add what it does not do: see
  [Where it differs from Valour](#where-it-differs-from-valour).
- **Its seven helper modules** are TypeScript. Their types are taken out with
  Node's own stripper, which blanks them and leaves the code and its line
  numbers as they are. Valour compiles them with `tsc`.
- **The tileset's manifest** names our atlas in place of Valour's, or no
  picture when there is none. The double beds stand on two rows there, not
  three (`GROUNDS`). When the atlas has the frames of a picture
  that moves, it says where they are (`frames`), and with an atlas it says
  which pictures sway, and which of their rows (`sway`), which give light
  (`lamps`) and where the windows of a house are (`panes`).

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

The cat is of a third, *Modern Farm*, bought in January 2027, and the page
around the map is drawn with a fourth, *Modern User Interface*, both under the
same terms. With the four unzipped, each in a folder of its own:

```bash
python3 -I art.py upstream <Modern Interiors> <Modern Exteriors> <Modern Farm> art
python3 -I gui.py <Modern User Interface> art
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

Then it adds what Valour's village does not have: the frames of the pictures
that move (`ANIMATED` in `art.py`, the fountain so far). *Modern Exteriors*
sells them as sheets of their own, the frames side by side, with a GIF that
shows each for a tenth of a second. `art.py` takes a sheet only when it is
the picture Valour packed, moving: where its frames do not differ from each
other, they must be that picture (LimeZu drew the fountain's again, and 3 of
those 1,298 pixels are not the still one's; one in a hundred is let through).
The frames go into the first cells of the atlas that nothing is drawn from,
a free cell around and between them, each with its edge repeated one pixel
out as the packer does. Around them the atlas stays the packer's, pixel for
pixel.

Then come the pictures of the forest, which are of *Modern Exteriors* too
(`forest_pictures.py`): 85 that stand and 74 tiles of ground. Fifteen are in
no pack, put together from several of its pictures: a lantern on a stump, a
trunk with moss and mushrooms, standing stones made of the rocks of its
seaside without the foam. They go under the atlas, on a second half as large
as the first, which stays pixel for pixel what it was.

Then the twenty-four pictures of the cinema (`cinema_pictures.py`), in what
that second half has left. No pack has a cinema. Its storeys, its roof, its
glass doors, the walls of the hall, the gold ropes and the camera that stands
for the projector are LimeZu's; the sign, the reel, the canopy, the posters,
the stage, the curtains, the seats, the carpets and the popcorn cart are drawn
in that file, in his colours. `build.py` refuses an art dir packed without
them.

Last, the 157 pictures of the castle (`castle_pictures.py`), which do not fit
there: they are on another picture, that one with 68 rows more. The house, its door, the graves, the cells, the traps
and the creatures are LimeZu's. No pack has a rampart, a tower or a large
beast: the walls, the towers, the wall behind the last room, the gold and the
carpet are drawn in that file, in the inks of the stone of his chapel. The
dragon is a skeleton of his museum, given wings, horns, an eye and an ember.

It writes an art dir of three pictures, each with a note. `castle-atlas.png`
and `castle-atlas.json` are what the village is built from. `village-atlas` is
the same without the castle, `library-atlas` without the forest either: a
deploy of a commit from before one of them asks for its own, and finds it.
A note has the commit it was packed for, the sha256 of the picture, the
sheets it came from, where the frames are, and where each picture of the
forest is. `build.py` refuses a picture that is not
the one of its note, was packed for another commit or another manifest, or
has another size, and frames or pictures of the forest that lie outside the
atlas or over anything else that is drawn from. An art dir packed before `art.py` added frames is taken
as it is, and nothing moves. It
then serves the atlas the way Valour does, as `media/library-atlas.vtex.bin`,
which the engine decodes in the browser: the readable picture is not a file
of the site. That keeps it from being saved with a click; it is not
encryption. The page names the artist, with a link, whenever it shows the
artwork.

The art dir, the packs and anything made of them stay out of this repository,
which is public (`.gitignore` refuses `art/`, `*.png` and `*.vtex.bin` here).
`art.py` and `gui.py` need Pillow.

### The page around the map

The name of the place, the room, the panels and the buttons are HTML over the
canvas, drawn with the wooden frames of *Modern User Interface* (its first
style). `gui.py` cuts six frames, two buttons in the three positions they go
down by, a knob and eight icons out of one sheet, into `art/gui`. A frame is
its corners and one pixel of each side: `village.css` stretches it with
`border-image`. One pixel of the artwork is two of the page, everywhere.

`build.py` refuses an art dir where one of them is missing or is not what
`gui.json` says, and a `village.css` that asks for a picture `gui.py` does not
cut, or leaves one out. Unlike the atlas, these are plain PNG files of the
site: CSS cannot decode an envelope. Without an art dir the page has plain
borders in the same colours, and no icon.

Words are in [Fusion Pixel](https://github.com/TakWolf/fusion-pixel-font)
(SIL Open Font License, `web/fusion-pixel-OFL.txt`), 12 pixels high, cut down
to the Latin, Greek and Cyrillic letters it has: 11 KB. A letter it does not
have, an emoji for one, is the system's. What the engine writes on the canvas,
names and bubbles, is as it was.

**Run on the packs as sold on 26 December 2026.** Their eight sheets are the
ones Valour packed (same sha256), the lock accepted every object, and the
manifest the packer wrote is the one of the checkout. The PNG is not byte for
byte Valour's, which another version of the encoder explains; its pixels were
not compared with Valour's atlas, which is not ours to fetch. The fountain's
eight frames went to the cells (65, 10) and after. The atlas on the server
also holds 32 frames of a ghost, which nothing draws any more.

## Where it differs from Valour

What this village does not do as Valour's does. All are to be looked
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
- **A click means the piece that stands there.** In build mode the engine
  takes, of the pieces whose picture covers the tile that was clicked, the
  one drawn over the others, the empty corners of its picture included: a
  click on a chair near a tree removed the tree. One rule puts a piece that
  stands right there first. The leaves are the tree's everywhere else.
- **One walks, and places a piece, by quarters of a tile**, and a piece blocks
  its base alone: the trunk of a tree, the feet of a table. Valour's village
  goes by whole tiles, all of a piece's ground blocks, and one could not pass
  between two trees with a tile and a half of grass between them. The bases
  are a table (`BASES` in `scene.py`): widths measured on LimeZu's pictures,
  depths read on them by eye. The build stops when a piece that blocks has
  none, or one that is not under its picture. The engine asks `web/bases.js`
  for them, through 26 rules in `build.py`. A member stands on a box of half a
  tile, under their token. A tile still takes 300 ms, without the stop there
  was after each. A door or a mat acts when the feet come onto its tile. Walls,
  buildings, houses, parcels and the ground still go by whole tiles.
- **One walks aslant, and sprints.** In Valour's village one goes four ways at
  one pace, and of two keys held the last one pressed wins. Here two keys make
  a slant, as fast as a line, and Shift held makes one 1.75 times as fast. On a
  touch screen the stick leads eight ways, and one sprints with the finger 64
  pixels or more from where it landed, out of the ring that is drawn. A slant
  needs both its sides free, so nobody goes through a corner; when they are
  not, one goes along what is in the way. The engine asks `web/stride.js`,
  through seven rules. Walking up to a piece one clicked is as it was: four
  ways, and at a sprint only with Shift held.
- **A double bed stands on two rows.** Valour gives its five double beds all
  three rows of their picture for ground, and the first holds only the top
  of the headboard, six pixels of it: against a wall, a bed was refused or
  stood a row away. Here that row is not ground (`GROUNDS` in `build.py`,
  which changes the manifest before anything reads it): the headboard is
  drawn over the wall, as the top of a wardrobe is, and one may walk behind
  it. The two beds of the world as built start a row lower, so they are
  drawn where they were. Single beds and the bunk bed are Valour's.
- **A click on a piece opens a box, and one sits.** In Valour's village a
  click outside build mode is for houses and parcels, no piece does anything,
  and nobody sits. Eight rules: a click says which piece it is on, the page
  may put a piece in hand and make the player step, and whoever sits is drawn
  on the seat with what they say above it (`web/seats.js`). See
  [What one does with a piece](#what-one-does-with-a-piece).
- **One carries things.** Valour's village has furniture, and nothing one
  could pick up: no bag, nothing held or worn. Six rules: the engine asks
  `web/items.js` to draw what lies about among what stands, and what a member
  has on over their token, how large that member is, and how far the player
  sees, who may hold binoculars. See [What one carries](#what-one-carries).
- **The Studio is a club.** Two rules: the engine asks `web/club.js` for a
  floor under whatever stands and for the light over all of it. On a map
  where no music plays it draws nothing. See [Music](#music).
- **There is a cinema.** Six rules: the engine asks `web/cinema.js` for what
  its canopy says, for the curtain before its screen, for the dark over the
  hall and for the view of whoever sits there, and draws a building that has
  frames from the one of the moment. See [The cinema](#the-cinema).
- **There is a castle.** Three rules: the engine asks `web/castle.js` for its
  door, once the castle is drawn, then for the mist of its yard and the moon in
  its last room, once the light is on. See [The castle](#the-castle).
- **A parcel says whose it is.** Valour's engine draws a parcel as a dashed
  line and names nobody. Four rules: the engine asks `web/parcels.js` for the
  sign before each, and takes no piece on the parcel of another, nor on one
  nobody has. In Valour a parcel is bought, or claimed as a first home when
  the village has no currency; here it is only claimed. See
  [Parcels](#parcels).
- **A house is built from the panel.** In Valour a member's home is made by
  its server, in a place of its choosing, and a house taken down loses its
  room. Here a house is placed as a piece of furniture is. Four rules: the
  engine asks `web/houses.js` where it goes under the pointer and whether it
  may. See [Houses](#houses).
- **One paints on one's own land.** Valour's engine lets one paint wherever
  one may furnish. Here anyone furnishes the commons, and only a manager
  paints them. Three rules: the engine asks `web/paint.js` whether a tile may
  be painted, and which land to show as one's own. See
  [Ground and walls](#ground-and-walls).
- **The fountain's water moves.** Nothing of Valour's village moves but its
  members: every object is one still picture. Here an object the atlas has
  frames of is drawn from the frame of the moment (two rules: the engine
  keeps what the manifest says of frames, and `drawDecoration` reads it).
  The frames are LimeZu's own, from the pack, at the pace of its GIF; which
  frame shows is worked out from the page's clock, so two members do not see
  the same one at the same instant. It is drawn at every picture of the
  screen like everything that stands, and asks nothing more of the network
  than a slightly larger atlas. Only objects move so: the ground is painted
  once and kept.
- **Trees and bushes lean with the wind.** Valour's plants stand still, and
  LimeZu's packs hold no tree in the wind: a plant is one picture. Here its
  foot stands (the trunk, the planter) and the rows above move to the side the
  wind goes to, the top one the most and each row under it less, by whole
  pixels of the picture: every row shown is a row LimeZu drew, moved
  (`web/wind.js`; two rules: the engine asks that script, and `drawDecoration`
  draws through it a picture the manifest says sways). A picture is made once
  for each way it leans, and kept. When nothing leans, the engine's own line
  draws it. Which pictures, and which of their rows, is a table of `sky.py`
  (`PLANTS`), read on the pictures as this commit cuts them, and for the
  forest's in `forest_pictures.py`. On a fine day a large tree's top goes two
  pixels of the picture, in a storm eight. A bush in a box moves by its top
  rows only: under them the corners of the box begin. A gust crosses the
  commons the way the wind goes in five seconds, a row of trees leans one after
  another, and two members do not see the same gust. Nothing is sent.
- **There is a sky.** It is always noon in Valour's village, and it never
  rains. Four rules, and `web/weather.js`: see [The sky](#the-sky).
- **There is no edge to see.** Valour's map ends on a plain colour. Here the
  engine asks `web/forest.js` what stands near the window, past the edge of
  the map as well (four rules). See [The forest](#the-forest).
- **Ghosts.** Valour's village shows who is in it. Here the room of a map is
  a room of the chat, and most of what is said there is written from the
  chat, or from Discord through the bridge. Whoever writes in the room of a
  map without standing on it comes as a ghost (`web/ghosts.js`; three rules:
  the engine asks that script, draws the ghosts after the world and before
  what is said, and puts a ghost's bubble above it). It appears where the
  member is looking and flies about at random, over the houses and the
  trees: it picks a place in sight, goes there on a bent path at two tiles a
  second, hovers, picks another. It turns to whoever reads and hardly moves
  for three seconds after a line, keeps clear of the page's bar and of the
  room's log, and hurries back when the member walks on. It fades twenty
  seconds after its last line, or as soon as the one it is of walks onto the
  map. Eight at most: one more, and the one silent the longest leaves. Each
  page flies its own, so two members do not see a ghost at the same place,
  and nothing is sent. It is as big as a member, in the place of a token,
  and drawn in pixels on the grid of the artwork, eleven by twelve, a sheet
  whose hem floats behind. The world shows through it, not through its
  name; its face is in the place of the sheet and not over it, or it would
  hide what is behind. The sprite is this village's own, written out in
  `ghosts.js`: the packs' ghosts are twice as high and have no place for a
  face. The face is the picture of whoever it is of (`live.js` asks the
  homeserver for it, as for those on the map), in 14 pixels by 14, or two
  eyes when they have none.
- **Pictures in the bubbles.** Valour's bubbles hold words. Here a picture
  sent in the room of a map shows in the bubble of whoever sent it, on the
  map or as a ghost, with the words sent along under it (`web/bubbles.js`;
  two rules: the engine asks that script, and `drawBubbles` draws the words
  when the script has no picture for a message). It is four tiles wide and
  three high at most, and never under 120 by 90 pixels of the page nor over
  240 by 132, so that a phone shows more than a stamp and a member who looks
  from near still sees the map. Of several from one person the last is that
  large, and those before it half as large, above it. A strip is cut from
  its middle, and a small picture is not blown up. A canvas draws the first
  image of a GIF and no other, so one that moves is an image of the page,
  behind the canvas (`village-moving`), which is cut open over it where the
  bubble has room for it, at each frame. What is drawn after, a neighbour's
  words, stays over it. The bubble comes once the picture has, stays as long as
  any, and holds the words that name the picture when the homeserver does not
  hand it out.

## Who the player is

On a computer the village has no sign-in of its own. Served on the chat's
site, it shares the browser's origin with WizardChat, which keeps its session in
`localStorage` under `wizardchat.accounts`. `web/account.js` reads that text,
as `wizardchat/forum-view.js` does, and never writes it. It takes three
things from the active account: the Matrix user id, the homeserver and the
access token. Then it asks the homeserver three things: who the token
belongs to, that member's profile, and a 96 pixel thumbnail of their
picture. The player gets that name under their token and that picture in it.

The token is the member's whole account, so:

- it goes to the homeserver of its own session, in the `Authorization`
  header of each request, and nowhere else: not into an address, a log, or
  anything the page shows or keeps for a test to read. Those requests are
  the three above, the profile and picture of each member met, the room of
  the map (read, write, join), the pictures sent there, and the one that asks
  for an OpenID token
- the village's own server never gets it: see [The others](#the-others)
- that homeserver must be reached over https (or be this machine, for a lab)
- a redirect is never followed, and a picture, of a profile or of a room, is
  only ever asked of the homeserver, as `mxc://server/id`: neither a profile
  nor a message can send the request elsewhere
- it is never renewed here. A token the homeserver refuses makes a guest:
  renewing is the chat's to do, and a second renewal would sign the chat out

What the page shows, beside the zoom:

| The session in this browser | The player | Beside the zoom |
| --- | --- | --- |
| the chat's | their name and picture | their name |
| the village's own | their name and picture | their name, which leads to **Sign out** |
| none | Guest | **Sign in**, to the chat, or on a phone to the page below |
| one the homeserver refuses | Guest | **Sign in again**, the same way |
| one, and the homeserver does not answer | Guest | chat unreachable |

### On a phone

WizardChat does not run on a phone: whatever the address, it shows a page
about its apps, and no sign-in. Everyone there was a guest. So on a phone
**Sign in** leads to `login.html`, a page of the village's own, with the look
of `/join`. A tablet and a computer still go to the chat: `chatOpens` in
`account.js` is WizardChat's own rule.

- The accounts are those of `gocosmos.org`. A name is taken with or without
  its `@` and its server, and one of another server is refused before
  anything is sent.
- The password goes to the homeserver the page's policy names (`Caddyfile`
  answers it at `/village/homeserver`), once, over https, and is kept
  nowhere. The village's servers never see it.
- What comes back is kept in `localStorage` under `village.account`: the user
  id, the token and the homeserver. WizardChat's text is not touched.
- It stands before the chat's session where a browser has both, such as a
  phone that asked for the desktop's site: somebody signed in there on
  purpose, and a dead session of the chat's would otherwise hide it for good.
- The account's list of sessions calls it `Cosmos village`. It has no
  encryption keys, so it is never a verified one, and other clients may
  say so. The village reads no encrypted room.
- The member's name, beside the zoom, leads back to that page, which then has
  **Sign out**: the homeserver forgets the token, then the browser does. When
  the homeserver does not answer, the page says so and the session stays.
- Before the password leaves, the captcha of `/join` has to be solved, and the
  server of `/join` agrees (`/join/check`, `join/join.py`: it gets the
  solution, not the password). One solution, one try. It stands before this
  page, not before the accounts: the homeserver's own sign-in is what
  WizardChat, Element and the phone apps use, and has no captcha.
- There, tries are limited by Synapse, per address and per account: the page
  says how long to wait.
- The page has a policy of its own (`Caddyfile`), for the captcha's worker and
  its style. That style is named by its hash: a new `join/altcha.js` needs the
  new hash there, or the captcha shows without its style.

### As an app

The village installs from the browser's menu (**Install**, or **Add to Home
screen**), and then opens in a window of its own, without the browser's bars.
`manifest.webmanifest` is all there is to it: its name, its icons
(`caddy/assets/village-*.png`, the Cosmos logo on the village's grass) and
the addresses that are its own, `/village/` and what is under it. It is the
same page, with the session of the browser it was installed from. There is no
service worker: without a network there is no village.

### From another app

A phone puts a page one has left to sleep. On Android 16 its connection was
dead after 68 seconds in Chromium and 109 in Firefox, the live server then
took the member out, and no line was said any more. A page that plays sound is
left awake, as a music player is. So on a phone the page plays one nobody
hears (`web/stay.js`): a hum of 40 Hz, 60 dB under the loudest. Firefox takes
plain silence for no sound, and lets the page sleep.

- It starts with the first touch, muted, and is let out when the page is
  left. Muted it takes nothing from another app. Let out, it takes the phone's
  sound: **music another app was playing stops**, since a phone has one app
  play at a time.
- The phone shows it as it shows music, under the name of the village and of
  the place. **Pause**, there, takes the member out of the village, until they
  come back to the page.
- When another app takes the sound (a video, a call), the page may sleep. The
  live server then keeps the member where they were for ten minutes
  (`VILLAGE_AWAY`), and the page connects again when it is shown.
- The room goes on being read, every twelve seconds instead of four, and at
  once when someone in the village wrote. This is so on a computer too, as
  long as **Read aloud** is on: its lines are heard from another tab.
- **Stay here**, beside **Read aloud**, turns it off and on. The choice stays
  in the browser. A computer has no such button: it lets the page be.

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
- **Only WizardChat's session, or its own.** Element, at `/old`, is another
  program with a session of its own, which the village does not read. And
  Element empties `localStorage` when one signs in or out of it, WizardChat's
  session and the village's included: read in its `Lifecycle.ts`
  (`clearStorage`), not tried here.
- **The shape of that session is WizardChat's** (read in its script at
  v26.12.11). A version that changes it makes guests, not errors, here and
  in the forum view: to look at with each upgrade of WizardChat. So are the
  browsers it opens in (`chatOpens`).

## The others

Where each member stands is told by a small server of the village's own,
`live.py`: one WebSocket per page, at `/village/live`. Positions are no
business of a Matrix room, where each step would be an event kept for ever.
They are kept in memory, per map, as Valour's `VillagePresenceService` keeps
them, and nowhere else: a restart empties the village until the pages come
back, which they do by themselves.

That server does not take the page's word for who the member is, and is
never shown their access token. The page asks its homeserver for an OpenID
token, which Matrix has for exactly this: whoever holds one can ask the
homeserver whose it is, and nothing more. The server asks Synapse, inside
the stack, as the forum mirror does, and takes accounts of this homeserver
only.

What it holds members to is Valour's rule, by quarters of a tile: stand where
nothing blocks under one's feet, move up, down, left or right, a tile at a
time at most and through places one can stand on, or a quarter aslant with
both its sides free, and no more than 48 quarters a second once a few tiles
are used up: a walk is 13, a sprint 23, a sprint aslant 33. What blocks is what `scene.py` works out, which `build.py` writes for
it (`walk.json`) from the same world the page is built from, and the build
stops if the engine could put a member on a tile the server would refuse. A
page that walks through walls is seen doing so by nobody.

It sends ids and tiles, never a name: the page asks the homeserver for the
name and the picture of each member it meets, as it does for its own.

A member is told where the others stand on their own map. Outdoors they are
also told who is in each building, though not where in it, when they come
and each time somebody goes in or out. Inside, nothing is said of the rest.

- **One member, one connection.** Opened in a second tab, the village moves
  there. The first one says so, with a link to take it back, and does not
  take it back by itself.
- **Leaving the page is leaving the village.** A browser may keep a page one
  left, asleep, for the way back, with its connection open: the page closes
  it when it is left, and opens it again if one comes back.
- **Going silent is not.** A connection that ends without a word, or answers
  nothing for 70 seconds, is one a phone put to sleep or that lost its
  network. For the others, the member stays where they were for ten minutes,
  unless they come back sooner. The same goes for a browser that was killed.
- **It keeps nothing and logs little**: a line when a member comes in or
  goes out, with their user id. Never a token, never a position. The rooms
  managers chose are the exception ([Links](#links)): they are in a file,
  each with who chose it and when, and make a line of the log. Of the
  lines it has said aloud ([Lines said aloud](#lines-said-aloud)) it keeps
  the sounds for a while, 8 MB of them at most, in memory and under a hash:
  not the text, which it logs no more than the rest.
- It refuses pages of another site, connections that do not say who they
  are within ten seconds, and more than 400 at once.

### The small map

The whole of the map one stands on, in the lower right corner
(`web/minimap.js`). The engine draws it (`drawWhole`, which one rule adds to
its runtime), in the artwork's own pixels, and the page makes it small by
halves: what members furnished, built and painted is on it. It is drawn once,
and again a moment after any of that changes. What lies about is left out.

- Everyone on the map is a disc with their picture, as in the village. The
  player has a white ring and is above the others.
- **From outdoors, those in a building are on that building**, members' houses
  included. Up to three stand side by side. Of more there are two, and a disc
  that says how many the others are. So any member who is outdoors knows who
  is in whose house, where one had to walk in before. The large map does not
  show it.
- In a building it is the room, and who is there.
- A guest sees the map and themselves.
- It takes 440 by 164 pixels in a window 1,600 wide, 330 by 123 under that,
  and 220 by 82 under 761. In a window of 600 or less it rests on the room of
  the map, in place of the corner, and gives way to a video played there.
  From 890 to 1,240 it stands a line higher, over the end of the row of the
  hearts.
- The cross puts it away and **Map** brings it back; the browser remembers
  which. The cross is on a tab above the frame: in any corner of the map it hid
  whoever walked there. While one builds, neither is there.
- **A click on it opens it before the whole page**, as large as fits, under
  the name of the place. It goes on with the village: whoever walks, goes in
  or furnishes shows there too. Close, Escape or a click beside it closes it.
  Nobody walks meanwhile.
- There a member is a disc of 24 pixels, and in a building at least as wide as
  in the village. The map is drawn for that size, not the small one stretched.
  Each pixel of the artwork is a whole number of the screen's where that costs
  a tenth of the size at most.
- An upright phone is 390 pixels wide and the outdoors nearly three times as
  wide as high: it is 367 by 137 there. Lying down it takes the whole height.
- A finger opens it by a tap, and still steers from the small map by a drag:
  past 18 pixels, as the engine counts, the touch is handed to the village.

## Rooms and bubbles

`rooms.json` names the Matrix room of each map: the commons, and the inside
of each building. Two maps may have the same one: whoever writes in the
cinema is read in the Voice Lounge too, and shows there as a ghost. So do the
dungeon of the castle and the commons. The live server hands the list to the page of a member,
and the build refuses a room for a map the world does not have.

| Map | Room |
| --- | --- |
| Village Commons | `#off-topic` |
| Town Hall | `#cosmos-general` |
| Voice Lounge | `#voice-text` |
| Maker House | `#dev-general` |
| Studio | `#music` |
| Cinema | `#voice-text`, as the Voice Lounge |
| Abandoned castle | `#off-topic`, as the commons |

Standing on a map, a member sees the last lines of its room, then the new
ones as they come, and writes there with Enter. Enter, from the map, puts
the keys in the line's box, and they stay there once a line is sent, as in
Valour: the next one is typed straight away. Escape, or a click on the map,
gives them back to walking, which the page says under that box while one
writes. The room's name and **Read aloud** are at the very bottom. What they
write is an ordinary message of that room, sent as them by their homeserver:
the chat shows it, and the bridge carries it to Discord as it does any other.
A line written by someone who stands on the same map shows above their head
as well, in Valour's bubbles. Written by anyone else, it brings their ghost,
with the line above it: see
[Where it differs from Valour](#where-it-differs-from-valour). The history
read when a room opens brings none, and of a page of lines that comes at
once only the last three do, the ones that are read aloud. A bot that writes
in the room has a ghost like anyone. A member who is not in a room is
offered to join it.

The page reads a room with `/messages`, a page of history and then what came
after it, asked again every four seconds, and at once when the live server
says that someone on the map just wrote (it says who, never what: the text
always comes from the room). Never with `/sync`: the session is the chat's,
and a second reader of its sync would take the keys and messages sent to
that device before the chat saw them. So the village shows nothing of an
encrypted room. A page that is not shown leaves the room alone.

Only plain messages are shown, as plain text: the `body` of a message, never
its HTML, cut at 400 characters in the log and 120 above a head. A video or
a file sent in the room is named, not loaded. An edit, a reaction, a redaction are passed by:
the line stays as it was first read.

In the log, an address written in full is a link, opened in another tab
(`web/links.js`). Only `http` and `https`, and not one with a name before its
host (`https://known.example@other.example`), which reads as another place
than the one it goes to. Markdown is not read: of `[this](address)` the
address alone is a link.

A picture sent in the room shows small under the name of who sent it, with
the words sent along, and a click shows it as it was sent, over the page;
Escape or another click closes it. The small one is a thumbnail of the
homeserver's, asked for once its line shows. Both are asked for with the
member's token, which an image of a page cannot carry: the page fetches them
and draws its own copy, let go with the line. Only PNG, JPEG, GIF and WebP
are drawn, up to 32 MB. One the homeserver does not hand out, or of an
encrypted room, is named. What the line shows is what shows above the head of
whoever sent it as well: nothing more is asked for. Aloud, a picture stays the
words that name it.

A GIF moves in its line and above the head. The homeserver's thumbnail of one
is still: it shows first, and the GIF itself takes its place once it has come.
One of more than 10 MB, the most Discord takes from anyone, stays still there
and moves once clicked. What a message says is animated (`is_animated`) is
treated as a GIF. A GIF chosen in Discord's own list is no GIF by the time it
is here: the bridge hands over the silent video Discord made of it, and marks
it (`fi.mau.gif`). It plays in its line as a GIF would, over and over. Any
other video is still named, not shown. LibreWolf, and Firefox where one asks
it to, plays no video on a page nobody has touched: those wait for the first
key or click.

A picture pasted on the page (`web/clipboard.js`), from the map or in the
line's box, waits above that box with its name and a cross to take it off.
Nothing leaves the page before the line is sent, with Enter or the arrow, with
words or without. Then the picture is handed to the homeserver, as the member,
and the message is an ordinary picture of the room, its words in `body` and its
name in `filename`. The cross stops one on its way. One that did not go stays
there, with the words, to be sent again. It goes to the room it was sent from,
even if the member has walked out since.

One picture at a time, PNG, JPEG, GIF or WebP, no larger than the homeserver
says it takes (20 MB here), which is asked before it is sent. It goes as it
is: what a photo's file says of where it was taken goes with it. A picture
often comes with words: the address of the page it is from, or its path, are
left out, and any other words win over it, so that the cells of a spreadsheet
are pasted as text.

A link to a YouTube video (`web/video.js`: a video, a short, a live, with the
time it starts at) has a card under its line, with the title and a small
picture. A click plays it there, in the line, in place of its card, one at a
time, while one walks and talks on; a cross gives the card back. The line
stays at the top of the log and the newer ones pass under it. The log grows
for it, and the older lines wait until it is closed. Walking to another map
does not stop it: it is then at the top of that room's lines. Of several
links in a line the first has a card, and a playlist has none.

Nobody is shown to YouTube for having read a room. The title and the picture
are asked by the live server, once for everyone, and kept for six hours; the
page gets them from it. The player, youtube-nocookie.com's, is loaded for
whoever clicks: from then on YouTube sees that visitor, as on any site that
shows its videos. Without an answer from YouTube the card has neither title
nor picture, and plays. A video that is private, gone, or that its owner lets
no other site show has no card, only its link.

A link, a picture and a video are the only parts of the log that take a
click, the rest goes to the map, and none moves the player nor takes the keys
from the line being written.

### Links

`rooms.json` is what a village nobody touched starts with. A manager changes
the room of a building from the page: a click on it, **Change room**, a
choice in the list, **Save**. Everyone's page follows at once, without being
loaded again, that of whoever stands inside too: they are then in the other
room. A building may also have no room. The commons have no card, so their room is changed in
`rooms.json` only.

**Who is a manager** is not a list kept here: it is whoever may change what
the community's space, `#cosmos:gocosmos.org`, holds. Matrix writes that in
the space's power levels, as the level asked for `m.space.child` (50 there).
A moderator named in the space is a manager of the village, and is no longer
one when the space says so. The levels of the bridge's rooms do not count,
nor does being an admin of the homeserver.

An account of the village's own reads those levels, `@village`. It is a
plain member of the space, no server admin, and can change nothing there.
Its token (`VILLAGE_TOKEN`) is known to the live server alone, which sends it
to Synapse inside the stack, in a header. **The rooms offered** are those the
homeserver shows that account under the space: a room by invitation, the
staff's, is not among them, so the village cannot name it to anyone. Nor are
encrypted rooms, which the page cannot show, and calls.

The page's word counts for nothing. At each link the server asks the
homeserver again who the managers are and which rooms there are, whatever it
was told before, and refuses when it gets no answer. A page is told that its
member is a manager when they come in: someone named meanwhile gets the
button the next time they open the village.

What was chosen is in `/data/links.json`, on the volume `village-data`: the
room, its name that day, who chose it and when. It goes over `rooms.json`,
map by map. The file is written whole or not at all, and a server that
cannot read it does not start, rather than forget it. Deleting an entry, with
the server stopped, gives the map its room of `rooms.json` back.

## The forest

The roads of the village go on into a wood: two to the south, one to the
east. There one finds a camp with its fires, a pond under a waterfall with a
pier to fish from, a tree hung with lanterns, a wood in autumn, a mushroom one
can knock at, a tree house, a ring of standing stones, ruins, an old tree with
a face and a place to picnic. What one can do something with is used as any
piece is (see [What one does with a piece](#what-one-does-with-a-piece)).

**Nothing of the village moved.** The map grew to the right and downward
only, so every tile keeps its place, and with it what members put there. The
build compares the two worlds and stops if one thing of the village differs.

**Where one walks** are the ways and the clearings. All the rest is thicket
and blocks, for the page and for the live server alike: nobody gets to the
right or the lower edge, and the build refuses a plan where one could, or
where a clearing cannot be walked to. On the left and above, the village
still goes to the edge of the map, and trees stand right behind it. The
thicket blocks whole tiles. A piece in a clearing blocks its base, as one of
the village does (`BASES` in `scene.py`).

**There is no edge to see.** Around the map the plan has ten more tiles of
wood, and past them a square of 46 by 38 tiles, planted so that its sides
meet, is repeated for as far as the window shows. Only the trees near the
window are handed to the engine. The ground of the map is painted once, at
the artwork's own size, whatever the zoom: painted as large as it shows, as
Valour does, it would be too large a picture at most zooms.

**What members do there.** They furnish the clearings as they do the commons.
The 47 pieces the forest was made with stay: nobody moves them or takes them
away, and a manager does not either (`rooted`). A piece that would leave no
way to walk to one of them is refused, as before a door: a few pieces across
the way were enough to close the ruins. The same pictures are in the panel, for members to
put where they like, but for the waterfall and the fish.

### Before a change

The plan is drawn once and kept (`forest.json`), and a build only reads it. A
member's piece is known by its place: with a tree moved from one plan to the
next, somebody's bench would stand in it. So before drawing another

```bash
python3 -I forest_plan.py <Modern Exteriors> forest-166.json <picture.png>
python3 -I castle_plan.py <Modern Exteriors> forest-166.json forest.json
```

know that the wood is planted again whole, whatever was changed, in
`forest_plan.py` or in a picture. The second makes the map wider for the
castle: left of column 156 it only cuts the trees its way goes through, and it
writes nothing when a tile one walked on would be shut. Look at the result, then try the furniture
the server holds on the new build. New pictures also mean a new art dir, on
the server before the push.

## The sky

`web/sky.js` says what time it is in the village and what the weather does.
Both are worked out from the time and from nothing else: nobody decides them,
nothing is kept, and whoever looks, a guest too, has the same sky. The page
goes by the server's clock, which it reads on the first answer it gets.

- **A day lasts a hundred minutes**: 36 of full daylight, 20 of dusk, 27 of
  night and 17 of dawn. With ours, whoever comes in the evening would never see
  the village by day.
- **The weather may change every quarter of an hour**: fair three times in
  five, rain most of the rest, a storm one time in twelve, some seven a day.
  It always rains before a storm and after it. It takes 75 seconds to turn, and
  the ground some minutes to be wet and to dry.
- **The wind has a side**, left or right, and all goes that way: trees, rain,
  leaves, gusts. It does not turn while bad weather lasts, and turns after each
  storm.

**What one sees of it** (`web/weather.js`). The light is a small picture, in
the artwork's own pixels, that multiplies what is drawn, as the lights of the
club: what a lamp lights keeps its colours. Fires, lanterns, lamps, arcade
cabinets and the windows of the houses give light, members' houses included.
Most windows are lit in the evening and few late at night; those of the castle
all night, in green. The ground around
each member, their name and their token stay readable in the dark. It rains on
the ground, puddles stay on what is paved, and nothing of all this is drawn in
a room, on the small map, nor while one builds: one sees what one builds. One
map is dark at any hour, the dungeon of the castle (`Light` in `castle.py`): its
lamps light it, and each member carries a light there.

There is one flash of lightning at a time, seconds apart, since several in a
second can harm someone with epilepsy, and none for whoever asked their system
for less motion.

**What a storm moves.** Furniture is its owner's and blocks the way: tents,
signs, chairs and lamps are shaken, by a few pixels, and come back. What one can
pick up goes for good (see [What one carries](#what-one-carries)). `live.py`
works out the weather too, by the same rules: whoever changes them in `sky.js`
changes them there.

Which rows of a picture lean, where its lamps are and its windows is read on
LimeZu's pictures and written in `sky.py`. A new house or a new lamp needs its
line there, or stays dark. The build refuses a line that does not fit the
picture.

## The animals

What there are is in `fauna/`, one file for each kind, plain data that
`animals.py` explains field by field and that the build checks: a picture for
all it does, a place to live that is no parcel, and nothing in its way from one
spot to the next, or to where its file has it turn. What is drawn of one besides its picture is in
`web/fauna-<kind>.js`.

**Where one is follows from the time**, as the weather does. The page
(`web/animals.js`) and the live server (`Animals`, in `live.py`) work it out by
the same rules, so everybody sees it at the same place, guests too, and nothing
is sent. Whoever changes these rules changes them in both files.

**What it needs decides what it does**: food, rest at its own hours, shelter
from the rain or the rain itself, and safety. Hungry, it comes to whoever holds
what it likes. It leaves when a stranger walks up to it, and no longer minds
who fed it often enough. Asleep or sheltering it comes to nobody, but for the
cat, which a fish gets up at any hour.

**The cat walks** (`finds`). Whoever holds a fish within twelve tiles has it
come on foot, sit down beside them, and follow them as they go; it eats, then
walks back to where it would have been. The live server looks for the way
(`trail`, in `live.py`): around the walls, the houses and what members put
down, since it knows them all, at most twice a second and only while there is
somebody to follow. It sends where the cat turns and how long it takes, never
a position at each step. Shut away from who calls it, it stays where it is.
From one of its own places to another it needs no server: it goes by the
turns its file gives, which the build checks.

**What one does with it.** A click opens a small box (`web/meet.js`) whose
buttons walk the member up to it. The live server decides, as for all one
carries: it says why not, uses up what was eaten, and tells whoever is there.
A guest reads the box and has no button.

**What is kept** is in `/data/animals.json`: when each last ate, and how many
meals each member gave it. A member is told their own meals and nobody else's.

What an animal has no picture for is not seen: LimeZu drew no flying gull. The
cat is the grey one of his *Modern Farm*, which has ten others, all laid out
alike. There it walks, eats and stands in four directions, sits in profile and
sleeps rolled up. All its frames are cut alike (`cat`, in `animals.py`), so that
it does not jump aside when it turns. A picture no pack has can still be drawn
in the file of an animal (`DRAWN`), a letter a pixel: the page paints those by
itself, and the atlas knows nothing of them.

| | How many | What it is good for |
|---|---|---|
| Cat | 2 | Follows who holds a fish, even out of its sleep. Purrs, and brings something now and then |
| Butterfly | 14 | Settles on who holds a flower |
| Crow | 19 | Flies off early. Fed three times, it pays its meals back |
| Pigeon | 18 | Come around who holds bread |
| Frog | 7 | Dives. Up at night and in the rain. Kissed, it makes one quick for a minute |
| Gull | 3 | A thief: out of the hand, or a fish just caught. Walking up to it sends it away |
| Worm | 10 | Out in the rain. With one in the bag no fish gets away |
| Spider | 5 | Out at night. Its silk is a rope |
| Fish | 6 | Come to bread and to worms |

## Furniture

A member presses **C**, or the button with a chair (see [What one has at
hand](#what-one-has-at-hand)). The panel has the 192 pieces Valour's tileset has beside its houses, two fish tanks and 81 of the forest, under
a kind of their own, to find by kind or by name, and
three tools: look around, move, remove. The engine shows the piece under the
pointer, green where it fits and red where it does not. While one builds one
does not walk; Escape or **Done** ends it. A change shows on everyone's page
at once, wherever they stand, and nobody is moved.
A guest sees the village as it is furnished when they come, and has no
button.

**Who may**: every member of this homeserver, on any map, whoever placed what
is there, but for the [parcels](#parcels), which only whoever has them
furnishes. In Valour one furnishes nothing but what one owns. Who is banned from the community's space,
`#cosmos:gocosmos.org`, may still walk and no longer furnish: that is how to
stop someone, and it takes a minute at most. The live server asks Synapse as
`@village`, which is in the space (see [Links](#links)). When Synapse does not
answer, nobody it was not asked about already may furnish. A village without
that account asks nothing and lets everyone.

**The rules** are Valour's, held by the live server whatever the page says, but
a piece is held to them by its base, and goes by quarters of a tile: a piece
of the catalog, its base whole on the map, over nothing that stands there; what
goes on a desk goes on a desk, and a desk that holds something is neither
moved nor removed; a rug lies under anything but another rug; not on
somebody. Since anyone may furnish, two more. A piece blocks none of the
tiles the engine puts a member on by itself (where a map is entered, in front
of a door), and a piece that would leave a door no way to walk to is refused.
A map holds 400 pieces, not counting those the forest was made with, and each
parcel 100 of its own. One member makes thirty changes in a row, then two a
second.

What blocks is the piece's base, the same for the page, the build and the
server (`scene.py`, `BASES`): that of a tree in a planter goes over the row
above its ground as well. The page shows it, green or red, under what one
holds. Five planters of Valour's world are
walked through although the catalog says they block. They still are once
moved, a new one is not.

**What is kept** is what differs from the world as built, in
`/data/furniture.json` on the volume `village-data`: the piece, its place, who
put it there and when, or that a piece of the world is gone. It is written
whole, before anybody is told, and a server that cannot read it does not
start. Beside it `/data/furniture.log` has a line for each change, with what
was there before: that is what to undo by hand from when someone empties the
village. Deleting an entry, with the server stopped, gives the piece of the
world back; deleting the file gives back the village as built. Neither names
anyone to the page.

A newer world of Valour's with other pieces keeps what still makes sense: an
entry for a map, a piece or an id that is gone is left out, which the log
says at the start, and is forgotten at the next change.

### Parcels

East of the commons the main road goes on, with twelve parcels of ten tiles by
seven, six on each side, and a small square halfway. A click on a parcel, or
on the sign before it, shows its card:

- **Claim this parcel**, for a member who has none. The sign takes their
  name, for everyone at once.
- **Give it back**, for whoever has it, and **Free this parcel**, for a
  manager (whoever may link a room, see [Links](#links)). Both are asked
  twice. What stands there stays.

**The rules**, held by the live server whatever the page says. One parcel
each. On a parcel somebody has, only they place, move and remove: a manager
does not either. Anyone may walk and sit there. On one nobody
has, nothing is placed, and what was left there is anyone's to take away. A
piece that stands on it in part counts as on it. A piece that would leave no
way to walk to the front of a parcel is refused, as before a door, so that
nobody is walled in. Who is banned from the space claims nothing, and keeps
what they have until a manager frees it. A guest sees which are taken, and
not by whom.

**What is kept** is in `/data/parcels.json`, on the same volume and in the
same way as the furniture: written whole before anybody is told, a server that
cannot read it does not start, and `/data/parcels.log` has a line for each
change with who asked and whose it was. Members are known there by their
Matrix id, which other members' pages are told, to ask for the name.

**The quarter** is made by `quarter.py` from Valour's world as it is
published, on its right-hand side only. Nothing of the commons moves, and
neither does what members put there, which is kept by its place. That is also
why the parcels are not to be moved once some are claimed: a parcel is known
by an id given in order, and what stands on it by its place. LimeZu's houses
decide the distances: they stand on eight tiles by five, are drawn eight rows
higher and hide what is there, and all look south. So the parcels are side by
side and never one behind the other, and those south of the road open on a
lane of their own. The build puts a house on each and refuses a quarter where
one hides a parcel, is cut by the edge, or cannot be walked to.

Valour's own five parcels are not for claiming: four have a building on them,
and Founder's Grove is narrower than a house.

### Houses

Whoever has a parcel finds six houses in the panel, before the furniture, as
long as none stands there: LimeZu's medium house in red, brown and blue, and
three buildings. The house follows the pointer and stays on the parcel, red
where it may not go. Once it stands, one walks in by its door and out by the
mat. A click on it shows its card, which is its parcel's as well: who lives
there, **Go in**, **Take it down**, **Give it back**.

**The rules**, held by the live server whatever the page says:

- One house to a parcel, whole on it. South of the road it stands on the last
  rows: higher up its roof would be drawn over the road, and hide who walks
  there (`HouseTop` in `quarter.py`).
- The pieces on its ground go, and those of the parcel its picture would hide,
  which no click would find any more. The server counts them and the page asks
  once; nothing beside the parcel is touched.
- Nobody is built over. Whoever builds and stands there is put before the
  door, for anyone else it is refused, as is a door that something blocks.
  From then on no piece is placed before that door, nor leaves it no way.
- Whoever has the parcel takes the house down, or a manager. Those inside are
  then before where its door was.

**The room inside** is the one Valour gives a member's home, eighteen tiles by
thirteen, with twelve pieces. Each parcel has its own, a map like the others:
everyone walks in, and a manager may link a room of the chat
to it. Only whoever has the parcel furnishes it. It outlives the house: take
one down, build another, and what was inside is there.

**A parcel given back**, or freed, keeps its house and what is in it, for
whoever claims it next. Until then anyone may go in, and nobody moves a thing.

**What is kept** is in `/data/houses.json`, with `/data/houses.log` beside it,
as the parcels are. The furniture of the rooms is with the rest, in
`furniture.json`, under the id of each room (`h` and the parcel's). Should the
server stop between a house and the pieces it took the place of, they are left
out at the next start.

`houses.py` works out the walls, the doors and the tile one comes out on, from
the masks of the pictures, once for the page and once for the server. The
build tries every house on every place of every parcel, and refuses one whose
door could not be walked to, that is cut by the edge or finds no place. It
also joins the walls of Valour's own rooms with the rule used for ours, and
stops when one differs. To add a house, add its picture to `LOOKS`. The twelve
pieces of the room are known by their rank: add at the end, take none out.

LimeZu's tallest building is not among them, its roof would be cut by the edge
of the map, nor the police station, which is no place to live.

### Ground and walls

Two more tools of the panel, for whoever may paint where they stand. **Ground**
has the eleven grounds of Valour's tileset (four of grass and earth, seven
floors) and **Original ground**, which gives back what was built. **Walls** has
its six styles. A click paints a tile, a drag a line, and with Shift held a
rectangle: filled for the ground, its four sides for walls. **Remove** takes
one wall away. Where two grounds meet and where a wall turns or ends, the
right picture comes by itself.

**Who may**, held by the live server whatever the page says: whoever has a
parcel, on it and in the house on it. A manager everywhere else, Valour's
buildings included, and on no parcel but their own. On a parcel nobody has,
nobody.

**The rules.** Any ground can be walked on, and what stands on it stays. A
wall blocks its tile, so:

- none on somebody, on a piece (a rug apart), on a building, on a tile the
  engine puts a member on, nor on a door;
- none that would leave no way to a door or to the front of a parcel;
- none that would shut in whoever enters a map: from the entry one must reach
  half of what can be walked on, or more. Furniture is held to that too, or a
  chair would close what the walls left open. A corner shut off for oneself is
  fine;
- none that would shut somebody else in. Whoever builds may be, and takes the
  wall down again.

The walls around a room take another style and do not go. A house built over
walls takes their place, those its picture would hide included: they are
counted with the pieces, and the page asks once. The ground stays under it. A
parcel given back stays as it is painted, for whoever claims it next.

One stroke is 4,096 tiles at most, told in 150 rows. One member makes twenty in
a row, then two a second.

**What is kept** is in `/data/paint.json`, over the world as built, with
`/data/paint.log` beside it, as the parcels are: for each tile, which ground
and which style of wall somebody chose. No picture is named there. Which one it
makes is worked out by the page with the engine's own rules (`web/paint.js`), so
that a stroke looks the same while it is drawn and once it is kept. A line of
the journal has the tiles, and what was there before: what to undo by hand
from. A ground, a style or a tile that a newer world no longer has is left out
at the start.

Two things the artwork decides. The earth path has its edges drawn against
dark grass only: on the light grass of the commons it ends square, and it needs
three tiles of width to look like a path. And the walls are those of rooms:
around a parcel they look like a room without a roof. The tileset has no fence.

### What one does with a piece

A click on a piece, outside the panel, opens a small box above it:

- **Sit**, on one of 31 kinds of chair, bench, sofa and stool. The member
  walks up to it, then sits, on the free place nearest to the click. **Stand
  up**, or a step, takes them off it.
- Or what one does with such a thing: **Play** the piano, **Read** a book,
  **Toss a coin** in the fountain. They walk up to it, and everyone on the map
  reads it above their head, as an emote (*\* reads a book*). It changes
  nothing and is not written in the room. 76 pieces have one, the 85 others
  (rugs, tables, trees, lamps) do nothing.
- Some of the forest's **answer**, in a bubble over the piece itself: the old
  tree tells a fact about operating systems, somebody in the mushroom says
  why the door stays shut, and a backpack holds something else each time.
  Nothing is read above who asks the old tree: its own bubble is enough. The
  tree is heard too, in a voice of its own; the two others are only read.
- **Move**: the piece is in hand, and the next click says where it goes.
  Escape or **Cancel** lets go of it.
- **Delete**, at once.

The last two are those of the panel, by the same rules. A piece somebody sits
on is neither moved nor deleted. A guest may only sit, and nobody sees them.
A house keeps its own card.

Someone who sits keeps the tile they came from: for the live server and for
the engine they stand there, so nobody can furnish that tile. A seat is taken from a tile right beside it, by one
member to a place, and the live server decides who. It is kept nowhere: a
page that comes back after a lost connection asks for its seat again.

What is a seat, how high one sits and whether its back hides them were read
on LimeZu's pictures (`scene.py`, `SEATS`), as were what one does and its
words (`ACTS`). The build refuses a list that names a piece the manifest no
longer has. To add one, add a line there.

What a piece answers is in `sayings.py`, and the live server picks it: all
who are on the map read the same line. A list is gone through in an order
drawn anew each time, so nothing comes back before all of it was said. A
piece that has just spoken says nothing more for three seconds, so two who
ask together read one line. The page draws that bubble itself
(`web/voices.js`): the engine's own stops after three rows, in letters of 10
pixels. The facts are in English and each names the page it was checked on;
the build refuses a line over 120 letters, or a list for a piece one does
nothing with.

### Arcade cabinets

**Play**, on a cabinet: the member walks up to it, everyone reads that they
play, and the cabinet stands before their whole page, in the colours of the one
they clicked. Its screen shows [wasm4.org](https://wasm4.org/play/)'s games, by
title, each with its picture and who made it. A click or a finger on one starts
it. So does **Enter** on the one the arrows are on, and what is typed leaves the
games whose title or authors have it.

**Games** ends the game and goes back to the others, on the one just played,
without leaving the cabinet. **Quit** leaves the cabinet, or a click beside it,
and the keys walk again. The next cabinet opens on the game one left.
Nobody else sees the game. A guest may not play, as with the other pieces.

**The games are not here.** The screen is a frame that holds wasm4.org's own
player, told which game: they are under CC BY-NC-SA 4.0, whose authors the
sign over the screen names, with a link to the game's page. Their pictures are
that site's too, asked for as they come in sight. wasm4.org learns that somebody
is at a cabinet and what they play, without the address of our page
(`no-referrer`), and is asked nothing before **Play**. What a game keeps, a high
score, it keeps in the browser under wasm4.org's name.

**Which ones** is in `web/games.json`: 121 of the 151 there were on 26 December
2026. The thirty others are named in `games.py`: demos, sound and drawing
tools, games nobody can play alone, and one that ends the browser's tab at the
first key. To take the newer ones, `python3 -I games.py <checkout of
https://github.com/aduros/wasm4>`, then look at each new one: a page offers any
it finds there.

**The keys** are the game's: the arrows, X, and Z or C, the same key on a
French keyboard as on an English one. So is Escape, which a page cannot hear
from a frame of another site. When the keys are not in the game, Escape goes
back to the games, and from there out of the cabinet. On a touch screen
wasm4.org draws a pad, under the game or on both sides of it, and **Games** and
**Quit** are beside the name.

**A browser that asks before WebGL shows nothing at first.** The games are
drawn with it, and LibreWolf (since 149) wants its user to allow it for
wasm4.org, by an icon in the address bar and not a word. The cabinet says so on
its screen, behind the game, which hides it when it comes. Allowing it loads
the page again, and it is kept.

`web/arcade.js` draws the cabinet, a pixel at a time, in the colours of LimeZu's
two. A pixel of the game is a whole number of the screen's.

### What one carries

Small things lie about the forest, the commons and the rooms: 31 kinds, 68 of
them lying there at once and three keys in the ground. They are no furniture:
they block nobody, and a piece of furniture does not go in a bag. Each is good
for something, or is worn: one that would only lie there is not in the list.

- **Picking up.** A click, or a finger, on what lies there walks the member up
  to it and picks it up. **E** picks up what is at hand, whose name shows.
- **The bag** (**B**, or **I**) holds twenty kinds of thing, and 99 of each.
  From there a member holds one in the hand, wears one on the head and one on
  the face, puts it away, or lays one or all of them down.
- **What is laid down is anybody's.** It lies before whoever laid it down, on
  the land of whom it may be, and everyone sees it. The first to pick it up
  has it. Two who reach for one at once: one has it, the other is told.
- **What lay there by itself comes back**: ten minutes after it was picked up
  there is another, somewhere else in the same place (forest, commons or
  rooms). What a member laid down stays until it is picked up.
- **A storm blows away what lies outdoors**, whoever laid it there and on
  whose land. Every six seconds a gust takes some of it, half a tile to a tile
  and a half the way the wind goes, around a trunk if it can, until something
  stops it. It never ends where it would not be seen, on another thing nor
  where nobody can walk, and one can pick it up on its way. What is in the
  rooms stays, and so does what is planted. A guest has no connection, and sees
  where it all is when they come.

The live server decides of all of it, from where it knows the member to be: a
tile and a half away at most, on their map. One member has forty heaps lying
about at most, and a map three hundred of them. Whoever is banned from the
space picks up, lays down and uses nothing; a guest sees what lies about. What
lay where a house is built goes before its door.

**What one does with them.** The bag says what each is for. What is eaten,
read, planted or put together is used from there. What is in the hand is used
with **F**, or by the button that says what it would do where one stands; at a
fire, a fountain, the pond or the door, a click on it too.

| Thing | What it is for |
| --- | --- |
| Apple, orange, bread, donut, mushroom, coffee | Feeds, and one walks 1.3 times as fast for a minute, sprinting too |
| Red mushrooms | One is small for a minute, and everyone sees it |
| Stick and rope | Together, a fishing rod |
| Fishing rod | Fishes at the pond of the forest: four to nine seconds, a fish three times in four. A step ends it |
| Raw fish | Grilled at a campfire, in three seconds. Eaten then, it makes one fast for three minutes |
| Shovel | Digs in grass and earth. One time in three there is a stick, a mushroom, a rope, a key or a book |
| Key | Opens the mushroom house, once, for a hat or glasses one has not yet |
| Flower | Planted in grass or earth, it waits a day for water, and five minutes after it there are three |
| Bucket | Filled at a fountain, a sink or the pond, it waters all that is planted two tiles around |
| Book | Read aloud: everyone there reads a fact of the old tree's over one's head |
| Binoculars | Held, outdoors: one sees farther |
| Basketball | Thrown to whoever stands before one, or six tiles away. Who is where it lands with a free hand has it |
| Detective hat | Shows where the keys are buried, and which way the nearest is |
| Work helmet | Digging gives something twice as often |
| Chef hat | Two fish are grilled at once |
| Caps, beanie, glasses | Just for style |

Food, keys, sticks, ropes and flowers are used up, tools are not. Hats and
glasses lie nowhere by themselves: they are behind the door of the mushroom.
Nobody digs or plants in paving, nor on the parcel of another. A member has
twenty holes open at most, which fill up after ten minutes, and what they
planted counts among their forty heaps. Where a house is built, a flower goes
before its door and a key is buried somewhere else. Only whoever wears the hat
is told where the keys are, so no page can know it.

The server decides of all this too, chance included. One thing is the page's,
as it always was: how fast one walks. The server lets every page take the
steps of somebody who sprints after a meal.

**What one sees of it** is `web/acts.js`. The line is thrown, the float moves
with the water, and the fish comes out of it on the line; the shovel goes in
three times and the hole grows; water falls from the bucket on each flower; an
apple is eaten in three bites; the key turns in the door, and the hat comes
out. What one got is held up over one's head, and said there at that moment and
not before. LimeZu's packs have no picture of any of this: the things
themselves are moved, with a few pixels of the artwork's size around them. This
takes the place of the lines that used to be read overhead ("is fishing").

The server only says who does what (`did`: which thing, at which piece, at
which places, what they got), and for what takes a while how it ended (`done`),
to everyone on the map and to the member themselves, before all the rest it
tells of it. Each page then draws it by its own clock. Whoever comes while
somebody fishes sees the line at the next cast.

**What is kept** is in `/data/items.json`: the bags, what everyone has on, what
lies about, what is planted and what is buried, in one file, written before
anybody is told, so that a thing is never both in a bag and on the ground.
`items.log` beside it has who picked up, laid down and used what, and whose it
was. As with the furniture, a file that cannot be read stops the server and is
not written over. Holes, and what one feels after a meal, are kept nowhere: a
restart ends them. A thing taken out of the list is gone from every bag at the
next start.

**On a member.** A token is a round of twelve pixels, and LimeZu draws hats
and glasses for heads of sixteen: on a token his caps look like mushrooms. So
all that is worn but the helmet, and most of what is held, is drawn for this
village (`drawings.py`), 26 of the 31, and so are the hole, the sprouts and
the mark of what is buried. What one holds is in
a hand of the colour of one's ring, at the place `items.py` says for each
(`grip`), and a peak points away from that hand. On the ground and in the bag
it is the same picture.

To add a thing, add a line to `KINDS` in `items.py`, with what one does with it
(`DEEDS`) and what the bag says of it, and its picture to `drawings.py` if no
pack has a good one; look at it on a token at the size of the game. Then pack the artwork again and put the art dir on the server before
the push: the build refuses an art dir that has not the pictures of exactly
those things. It does not see that a picture changed under the same name.

### What one has at hand

Nothing has to be opened for it. Which of the two a page has is asked once, as
it opens: whether it is steered with a finger.

- **With a mouse, a bar under the player.** Five pockets, then the bag and
  build mode, each with its key on its corner. **1** to **5**, or a click,
  take what is in a pocket in the hand; the same again, or **F**, uses it. The
  bag opens over the bar, low and wide, and the player stays in sight. The
  figures are read by where they are on the keyboard: on a French one they
  would want Shift.
- **With a finger, the corner of the thumb.** A large button picks up what
  lies at hand, or uses what is in the hand, and says which. The bag and build
  mode are at one length of it. The small map is at the top right, where one
  looks and does not press. A panel, or the keyboard, takes the corner.
  The large button works as the finger lands, so that one walks with one thumb
  and acts with the other: a browser makes no click of a second finger. It is
  also pressed up to 12 pixels beside it, where the map would take the two
  fingers for a zoom and stop the walk.

A thing keeps its pocket while one has some of it, in the bag or in the hand,
so that the fingers can learn it; the browser remembers them. What is of use
comes first, and what is only worn has none. The rules are in the game's
repository (`game/Play/Pockets.cs`, `BagKeeper.cs`), the page's side in
`web/src/Page/HandBar.cs` and `BuildBar.cs` there; here are the two rows of
`index.html` (`village-ways`, `village-reach`), their style, and the two
pictures `gui.py` cuts from *Modern User Interface* (`ALONE`).

### How one is

Five hearts and five drumsticks stand over the two ends of the bar of what one
has at hand, or under the name of the place with a finger, and in a window
under 890 pixels wide or 481 high. A click on them opens
a panel with the level of each skill and what it gives. The rules are in
`body.py`; the live server counts (`Body`, in `live.py`), and the page shows
(`web/body.js`).

- **Effort makes hungry, time does not.** A stomach holds 100 points. One goes
  every 50 tiles walked, for each hole dug and each cast that comes to its end.
  Who stands there and talks spends nothing.
- **What each meal is worth**: a coffee 10, an apple, an orange or a mushroom
  20, bread or a donut 30, a grilled fish 50. Red mushrooms feed nobody.
- **On an empty stomach** one no longer sprints, and each point of effort takes
  half a heart instead: ten holes, or some 500 tiles, for all five.
- **With no heart left one is a ghost**, for everyone who sees them: the
  drawing of those who [speak without being
  there](#where-it-differs-from-valour), in the place of their token, where
  they stand and go, with their name and what they have on
  (`drawHaunted`, in `web/ghosts.js`; one rule of `build.py`). A ghost walks,
  talks, picks up and eats. It neither sprints, digs, fishes nor grills, and
  walls stop it, or it would come back to its body inside one. Any meal brings
  one back, with one heart, whoever found it or laid it down there. Red
  mushrooms are no meal: they make a small ghost. Nothing one has is ever lost.
- **From half a stomach on**, hearts come back, one a minute, whether one is
  there or not.

| Skill | Goes up with | Each level gives |
| --- | --- | --- |
| Digging | A hole | Something found 2 times more in a hundred, twice that with the helmet |
| Fishing | A cast, whatever comes of it | A fish kept 2 times more in a hundred |
| Cooking | A fish grilled, or two at once | 3 points more in a grilled fish one eats |
| Gathering | A thing picked up that lay there by itself | 3 tiles more to a point of food |

The second level takes ten times, the fifth a hundred, the tenth and last 450.
What a member laid down teaches nobody, or one would lay a thing down and pick
it up again for ever. Writing in the room gives nothing either.

One is told how one is, and nobody else is. Whoever is on the map sees two
things of it: who is a ghost, and the level somebody reaches, said over their
head once what they did has been seen, and drawn over the night (`drawRisen`,
in `web/items.js`).

**What is kept** is in `/data/body.json`, written a few seconds after a change
and when the server stops: a crash loses those seconds, and nothing one
carries. Without that file, as on the day this came, the skills are counted from
`items.log`, and everyone begins fed and well. The page works out the level of a
skill from how often it was done, by the steps `body.py` gives both sides.

**Going back** to a version from before there were ghosts: that one refuses a
file with less than one heart in it, and its live server does not start. Stop the
live server, raise every `hearts` under 2 to 2 in `/data/body.json`, then deploy.

One rule is the page's alone, as how fast one walks always was: that nobody
sprints on an empty stomach (`web/stride.js`). Whoever writes their own page can
sprint; they lose their hearts like anyone.

To add a food, add it to `items.py` and what it is worth to `FEEDS`: the build
refuses a food without it.

## Music

Not Valour's. The Studio is a club (`VILLAGE_MUSIC`, the map's id, empty for
none). Its panel is there while one stands in it:

- **A link pasted** plays, or waits behind what plays: thirty at most. It is
  a YouTube video's, a live one's or a short's; of a playlist's, the video it
  names. **Skip** goes on to the next for everyone, and a cross takes one off
  that waits. Any member does all three, whoever added it: only who is banned
  from the space does not. Who added each is written under it.
- **Listen** plays it here, **Stop** stops it here. The volume and the
  **Lights** are one's own too, and kept in the browser.
- A guest hears and sees the same, and changes nothing.

**The same for everyone.** The live server plays nothing. It keeps which
video it is and when it began, and each page plays it from where it is by
then: a second and a half from the others at most. A page further than that
(it was paused, an advertisement was shown) is sent after them, once every
eight seconds at most. YouTube does not tell the server how long a video is,
but tells whoever plays it: the first page that hears says so, and the next
one begins at its end. When nobody listens nobody says, and it is given ten
minutes. A live one plays until somebody goes on. What plays and what waits
is in `/data/music.json`, so a deploy does not stop the music. Losing that
file is no harm, and one that cannot be read does not stop the server. Its
log says who added, skipped and took off what.

**YouTube** learns that a member is there once they press Listen or add a
video, not before: their page then shows its player, with the address of the
site. **In some browsers YouTube stops after a minute.** Since 2 December
2026 it sends them the first sixty seconds and no more, on any site that
shows its player: error 5, about 45 seconds in. Those that hide their time
zone and the size of their screen are cut off (LibreWolf as it comes, Firefox
with `privacy.resistFingerprinting`: Mozilla's bug 2101361), and so are
browsers without a window, a test's. Google calls it unexpected (issue
594831880 of its tracker). A page can do nothing about it: ours tries three
times, then says so. The others go on listening. The player stays in sight
and 200 pixels high, as YouTube asks, and goes away with the panel. The page
speaks to it with the messages YouTube's own script sends (`web/music.js`);
that script is not loaded, and the page's policy is as it was. When the
player stumbles (YouTube's servers leave it without an answer), a new one is
tried, three times.

**The lights** (`web/club.js`): the room goes dark, the floor before the back
wall lights up under the furniture, five lamps sweep it, a mirror ball sends
its spots around, speakers breathe wherever members put them, and each person
keeps a light of their own so that their name can be read. They are worked
out from the time since the video began, so everyone sees the same. They keep
a beat of their own, 120 to the minute: a page cannot hear what YouTube's
player plays. **No place flashes more than three times a second**, the limit
of WCAG 2.3.1 for people with epilepsy: the test counts them on every tile
through the whole loop, and a change of the lights must pass it. Whoever asked
their system for less movement finds them off. The floor and the lamps are
drawn for the Studio as Valour made it, at the places `club.js` names: they
do not follow the furniture, nor fit another map.

## The cinema

Not Valour's. The building is at the end of the way north of the fountain, on
ground where nothing stood (`cinema.py`), and its hall is a map of its own
(`VILLAGE_FILM`, the map's id, empty for none). What plays there is chosen as
[in the club](#music): a member pastes the link of a YouTube video or of a
live, thirty may wait, and each page plays it from where it is by then. It is
the same code, with another list (`/data/film.json`), and this is different:

- **The screen is on the map.** YouTube's player is a box of the page put over
  the canvas where the screen of the hall is, and moved with it. Nothing is
  drawn over it, and nobody can stand before it. Until **Watch** is pressed it
  holds that button instead, and YouTube does not know the member is there.
- **Who sits sees the screen whole.** The view is set on it, as near as it
  fits beside the panel: on a phone the map is drawn smaller than one may
  choose to elsewhere. It comes back when they get up. **Full screen** puts
  the film over everything.
- **One does not end it for the others alone.** One sits there for an hour or
  two. Who added a video goes on to the next, or a manager does. The others
  ask, sitting, and it goes on once half of those who sit there did: **Skip**
  says how many. Who got up, or whose page went silent, does not count. A
  video that waits is taken off by who added it or by a manager.
- **How long it is** is believed of who added it, or of half of those who sit.
  Said by one page alone, it is given ten minutes at least: a page that lies
  does not end the film. Six hours at most.
- **A live one** has no beginning to go back to: each page is where YouTube
  puts it, a few seconds from the others, and nobody is sent anywhere. The
  server is told that it is one, for the canopy.
- **Nobody talks during the film.** What is written in the room shows, above
  the seats too, and is not said aloud meanwhile.
- **Outside**, the canopy says what plays, with LIVE in red before a live one,
  in letters of its own: what they do not have (an emoji, Japanese) is left
  out. The page of a guest asks once a minute.

**In some browsers YouTube stops after a minute**, a live as well as a film:
those that hide their time zone and the size of their screen, LibreWolf as it
comes among them. It is said under [Music](#music), and matters more here. The
page tries again, then says so, and the others go on watching.

The lights go down, then the curtain opens; when nothing waits any more it
shuts, and they come up. `web/cinema.js` draws the dark and the light of the
screen on the seats, twenty times a second. **That light does not follow the
film**: a page cannot see what YouTube's player shows. It goes from one colour
to the next in seconds, never as a flash, and stands still for whoever asked
their system for less movement.

What the hall was made with stays there, and so do the ropes outside: members
furnish the rest as any room. Nothing may shut the way to a seat, nor stand on
the red carpet.

## The castle

Not Valour's. A way leaves the ruins and ends before a gate; behind it are a
yard with graves and a chapel, then the castle (`castle.py`). Its dungeon is a
map of its own: a hall, a way of traps, and five rooms where somebody waits.

| Room | Who waits |
| --- | --- |
| Library | the witch |
| Cells | the zombie |
| Crypt | the bride |
| Room of mirrors | the possessed |
| Last room | the dragon |

**Nobody goes there yet.** Railings stand across the way at its start, between
two stone lanterns, where one sees the castle over the trees. Nobody takes them
away, and there is no way around. All that is past them is shut, for the page
and for the live server: a page that says its member is in the yard is not
believed, nor one that says they are in the dungeon (`barred`, in `walk.json`).
`OPEN = True` in `castle.py` takes all of it away, and nothing else has to
change. The build walks from where one comes into the village and refuses a
barrier one can pass.

**Nobody fights there either.** They breathe and block their tiles; the blades and
the floors that turn only move, and hurt nobody. A pit is crossed on the stones
that float over it.

- **The map grew to the right only**, from 166 columns to 220, so that what
  members put in the village and in the forest keeps its place. One pine was
  cut for the way, and the wood along the old right edge was planted again.
- **Nobody furnishes nor paints the dungeon**, a manager neither (`closed`, in
  the scene and in `walk.json`): it stays as it is for whoever will fight there.
  Nothing lies about in it by itself. The yard is furnished as the clearings
  of the forest are, once one goes there, around the pieces it was made with,
  which stay.
- **Its pieces are in the panel**, 90 of them, and its three walls: members may
  put a tomb or a haunted mirror in their house. Who waits, the traps and the
  gold the dragon sleeps on are not.
- **The door** is drawn over the castle by `web/castle.js`: a hand opens it to
  whoever comes within five tiles, on their own page alone.
- **The mist** of the yard moves by whole pixels, eleven times a second. It is
  not drawn while one builds, and goes away by itself on a machine that draws
  most pictures in more than 34 ms: it covers the window, which costs most
  where there is no graphics card. Mist, door and dust are still for whoever
  asked their system for less movement.

## Lines said aloud

What is written in the room of a map is read aloud to whoever stands there,
as on [loult-ng](https://github.com/4577/loult-ng): the member's own lines
and the others', those written from the chat or carried by a bridge too.
Each writer has a voice of their own, always the same.

The old tree is heard the same way when it answers, by everyone on its map
whose **Read aloud** is on. `ALOUD` in `sayings.py` says which pieces are, and
under what name: the voice is drawn from it as from a member's id, and *the
old tree* gets a man's, slow and low (`us3`, 107 words a minute, a pitch of
22). The live server takes such a name as a writer beside the members' ids, and
no other.

The sound is made on the server, by
[voxpopuli](https://github.com/hadware/voxpopuli) (MIT), which comes from
loult-ng: espeak writes the phonemes of a line and MBROLA says them with one
of its recorded voices. `speech.py` is a small server around it. Which of
the voices a writer gets, how fast and how high it speaks are drawn from
their id as loult-ng draws them from a visitor's cookie: three American
voices (`us1`, `us2`, `us3`, the rooms being written in English), 90 to 169
words a minute, a pitch of 0 to 99. A voice reads every line as its own
language is read: French comes out as an American would read it. Other
voices are other packages in the `Dockerfile` and `SPEECH_VOICES`.

The page asks for the sound of each new line it shows, over the connection
it already has to the live server, and plays what comes back, a wav, as
soon as it is there (`web/speech.js`): no line waits for another, and lines
that come close together are said over one another, as on loult-ng. The
live server asks the speech server once for a line, however many pages want
it, and keeps the sound for a while. What a page shows when it opens a room is not read, nor more than
the last three of lines that come together, and nothing is said on a page
nobody has touched yet: a browser plays no sound before the first key or
click, or before the end of the first touch. **Read aloud**, beside the room's name, turns it off and on, and the
choice stays in the browser.

Of a line, the first 200 characters are said, 20 seconds at most, and a
link is said as "link". A member's page may ask for eight lines at once,
then one every two seconds: nothing else limits how many voices speak
together.

A line of chat is text that anybody wrote, and voxpopuli hands it to espeak
on a command line. Its quoting keeps a shell out of it, not espeak's own
options: a line that reads `-f/etc/hostname` had espeak read that file
aloud. `speech.py` makes each line one line of printable characters and
takes off its start what loult-ng takes off, the dash among it, before
voxpopuli sees it. And since the two programs are old and are given
whatever was written:

- the speech server holds no key and no token, and is told nothing of who
  listens: a writer's id and a line, which are the room's;
- each line is said by a process of its own, with nothing in its
  environment, that gets six seconds, may write no file, and is killed with
  everything it started;
- in the stack it stands on a network of its own with the live server,
  which nothing else joins and from which nothing leaves.

To have a line said, a page sends it to the live server, which until then
saw no line at all. They are the lines of the rooms `rooms.json` names,
which the homeserver on the same machine holds unencrypted: a room that is
not for everybody to read should not be the room of a map.

espeak starts a MBROLA of its own at each line and ends without waiting for
it. In a container nobody else would: `speech.py` runs as the child of a
process that only waits for whatever ends, or every line would leave one
behind until the container may start no more.

MBROLA is free software (AGPL-3.0), its voices are not: free of charge, to
use with MBROLA only, not to be sold. Debian keeps them in `non-free`, and
the image takes them from there. They are in no file of this repository.

## On the server

Three services of `compose.yml`, built on the server from one `Dockerfile`,
as WizardChat's and the bridge's are:

- `village`, the world, the pictures and the games, and the page in
  JavaScript, which nobody is sent to any more. The build fetches Valour's files (`upstream.sh`),
  runs `build.py` with the artwork, and puts the result in the Caddy image the stack already uses, with a
  `Caddyfile` of its own. The site's Caddy sends it all of `/village/*` but the
  page, which is `caddy/village`.
- `village-live`, the live server: `live.py`, `walk.json` as that same build
  made it, and `rooms.json`, in the Python image the stack already uses. The
  site's Caddy sends `/village/live` to it. It runs as nobody, on a file
  system it cannot write but for its volume, which holds the rooms managers
  chose, what members changed of the furniture, whose the parcels are, the
  houses on them, what is painted, what plays in the club and in the cinema,
  what members carry, how they are and what lies about, and reaches
  Synapse inside the stack.
  Outside it, it asks YouTube alone (`VILLAGE_YOUTUBE`,
  `VILLAGE_YOUTUBE_PICTURES`, empty for nothing asked), with a video's id.
- `village-speech`, the speech server: `speech.py`, voxpopuli as
  `voxpopuli.sh` fetched it, and from Debian espeak, MBROLA and three of its
  voices, in the same Python image. No address of the site leads to it: the
  live server alone reaches it, on the network they share. It runs as
  nobody, on a file system it cannot write. Without it (`VILLAGE_SPEECH`
  empty for the live server) no line is said and the page shows no button.

A page that reads a token is served with a policy that lets it load its own
files and nothing else, and talk to two places: its own site, where the live
server is, and the homeserver. Two other sites may show in a frame, YouTube's
player and wasm4.org's, which the browser keeps from reading anything of the
page. The pictures of wasm4.org's games may show too. The village's own
`Caddyfile` sets it, so that it travels with the page:

```
default-src 'none'; script-src 'self'; style-src 'self';
img-src 'self' blob: https://wasm4.org/carts/;
font-src 'self'; media-src blob:; manifest-src 'self';
connect-src 'self' https://matrix.gocosmos.org;
frame-src https://www.youtube-nocookie.com https://wasm4.org;
frame-ancestors 'none'; base-uri 'none'; form-action 'none'
```

With `connect-src` naming one homeserver, a session of another is a guest in
the village (chat unreachable): the browser refuses the request before it
leaves. That is the case of an account of another homeserver signed in to
our WizardChat. `VILLAGE_HOMESERVER`, in the container's environment, names
another (a lab).

The page is asked again at each load (`Cache-Control: no-cache`), so a
deploy reaches everyone at their next one. The atlas is kept: its address
carries the hash of its picture.

A page left open goes on with what it was loaded with, and says when that is
no longer what the site has: "The village was updated", with a button that
loads it again and a cross that puts it off until the deploy after
(`web/update.js`). It never loads itself again: somebody may be writing, or
watching a film. `build.py` names each build by all that a page loads, in the
page and in `build.txt`, which the page asks for once a minute while it is
shown, and when one comes back to it. That of the page in C# is made by its
`site.sh`, of the page alone: a deploy that changes the world or the pictures
does not say so to the pages left open. A deploy that changes the live server
alone, or another service, says nothing. That name is not the one of `id.sh`,
which counts the servers and not the artwork.

WizardChat's service worker covers the whole site. On a click on a
notification it handed the room to the first window it found, the village's
included: `/village` is among the paths it now leaves alone
(`wizardchat/Dockerfile`, `OTHERS`).

To set it up, once:

1. Pack the artwork ([Artwork](#artwork)) and put the art dir on the server
   as `village/art`, its four files. Git
   ignores it, a deploy leaves it there, and the image holds the atlas in
   its envelope only.
2. Add `village` to `COMPOSE_PROFILES` in `.env`.
3. Run `./scripts/setup-village.sh`: it makes the account `@village`, puts it
   in the space and its token in `.env`, and says who may link a room (see
   [Links](#links)). Without it the village runs, and nobody may.
4. Deploy. The workflow builds the three images where that profile is on. A
   build that fails (a rule of `build.py` that no longer fits, the artwork
   missing or packed for another commit, a voxpopuli that is not the one
   pinned, a package Debian no longer has) leaves the images
   that were running, and the health check then
   fails: each image keeps the name `id.sh` gives to the files it was built
   from, and that name is no longer the checkout's.

A deploy that changes anything in `village/` makes the live server again:
everyone is out for a moment, and their pages come back by themselves. The
speech server is made again too: a line written in that moment is not said.

A newer commit of Valour changes the manifest the artwork is packed for:
pack again and replace `village/art` before the push that changes `COMMIT`.
A world with other maps needs `rooms.json` looked at again: the build stops
on a room for a map that is gone, not on a map that changed its meaning.

## The page in C#

The page of `/village/`: the same village, written in C# instead of JavaScript. The C# is
made JavaScript by Transpose, no WebAssembly, so that one source
(<https://github.com/valentinbreiz/cosmos-village>) makes the page and, compiled natively,
the game on consoles.

- `caddy/village/` holds it: the script, the two pages, their styles, the manifest, the name
  of the build and, under the AGPL, its source (`engine/village-source.tar.gz`, what the
  page's "Source" leads to). It is generated by `web/site.sh` of the C# repository: nothing
  there is edited by hand.
- Everything else comes from the `village` container, through the site's Caddy: the scene,
  the pictures and the games. No picture of LimeZu's is in `caddy/village/`.
- It is a port of `web/` and `engine/` as they were at commit `b237b74`. The bag and build
  mode do the same there, on a panel the game draws itself: the one the consoles have. A
  change of the page is made in the C# repository, not here. A change of `scene.json`, of the
  tilesets or of the live server's messages reaches it at once: try the page with it before
  deploying one.
- Its content security policy is in `caddy/Caddyfile`, a copy of the two in
  `village/Caddyfile`: change them together.
- It was at `/village/v2/` for a day, beside the JavaScript: each of those addresses leads to
  the same one here.
- To go back to the page in JavaScript: in `caddy/Caddyfile`, send all of `/village/*` to the
  container (`handle /village/* { reverse_proxy village:8080 }`). It is still built there, and
  the pages left open say that the village was updated.

## Build and look

```bash
./upstream.sh upstream
python3 -I build.py upstream dist
python3 -m http.server 8792 --bind 127.0.0.1 --directory dist
```

then <http://127.0.0.1:8792/>. Served that way everyone is a guest, alone:
the session is the chat's, on the chat's site, and the others need the live
server and a homeserver. `upstream/` and `dist/` are not committed.
It needs git, Python 3 and a Node that has `module.stripTypeScriptTypes`
(22.24 here).

## Checked

With the commit `build.py` names, in the browser of the test harness
(Chromium), on builds served under a sub-path. Until 27 December 2026 each
map had a call, on LiveKit: what the entries say of a call, or of voice on, is
from before it was taken out.

- **A page left open across a deploy**, on 30 December 2026, in the local copy
  of the stack.
  - A member at a desk and a guest on a phone of 390 pixels, in Chromium, while
    the three containers were made again from another version: both were told
    within a minute, the member's button brought the new page, and the guest's
    cross kept it quiet for the two minutes watched. In LibreWolf, without a
    window, one build put in the place of the other: told after 55 seconds, and
    the button brings the new one.
  - Eight sizes of window, from 320 pixels to 1280: it covers neither the
    hearts, Build, Bag, the room nor the account, and what one opens comes over
    it.
  - `update.js` under Node and the name of the build: 21 checks. An error of the
    proxy, the chat's page in its place or no network say nothing. Copies with
    one rule taken out all fail: 12.
  - On chat.gocosmos.org, after the deploy: the 86 files served are byte for
    byte those of a build here, and what members had built is as it was. The
    chat site answered 502 to 4 of 126 requests, Matrix to none. As a guest in
    Chromium, the page asks for `build.txt` once a minute and says nothing while
    it is its own; given another name in that browser alone, it says so within
    the minute, and the button brings a new page. The village opens in LibreWolf
    and one walks.
  - Not tried: a real phone, and a real deploy under a page open on the site:
    those opened before this one cannot say it.
- **The castle**, on 30 December 2026, on a build with the artwork, with what
  members have on the site, then on the site the same day, behind its barrier.
  - The place and the live server: 167 checks, two members who meet in the
    dungeon among them: a step off the stones of a pit is not taken, and nobody
    furnishes nor paints there, a manager neither. The door, the mist, the moon
    and the light under Node. Copies with one rule taken out all fail: 51.
  - The barrier: each of its five pieces taken out is refused by the build, and
    so is a gap in the thicket beside it. On a live server, a page that says it
    is past it, in seven places, is refused each time, a manager's too. By the
    keys, from each place before it, straight and aslant: nobody gets past. With
    `OPEN = True` the build gives, file for file, the castle checked below.
  - What members have is all there on the new map: 247 changes of furniture, six
    houses, 490 painted tiles, and nothing is shut in.
  - By the keys, in Chromium: through the gate, in by the door, over the pits up
    to the dragon, and out again. As a member on a live server, two others in
    the hall: each has a light, and Build is not offered there. In LibreWolf,
    without a window: the village loads and its log is empty.
  - What a picture costs in a window of 1,920 by 1,000, at night, with a graphics
    card: 17.9 ms in the yard, 17.3 at the camp, 15.1 on the place of the
    village. With none, and the processor made four times slower: 53, 37 and 32,
    and 44 in the yard once its mist is gone.
  - On chat.gocosmos.org: the 84 files served are those of the build. As a guest
    in Chromium, by the keys, nobody gets past the barrier from five places before
    it, with the chat's service worker in charge too. In LibreWolf, without a
    window, the village loads and one walks. What members have is all there, and
    those who were in the village came back by themselves.
  - The way back: the version from before the castle builds on the new art dir and
    starts on what members keep, but leaves out the pieces and the walls of the
    castle they placed since.
  - Not tried: a real phone, more than two members in the dungeon, the way there
    in LibreWolf, and on the site itself what a member does.
- **The cinema**, on 29 December 2026, on a copy of the stack with a real
  Synapse and YouTube's real player, then on the site on the 30th.
  - The live server alone: 53 checks (who ends a film, half of those who sit,
    one who gets up or whose page went silent, a length one page alone says,
    the server made again meanwhile). `film.js` and `cinema.js` under Node: 76,
    among them the view of who sits in eight sizes of window. Copies with one
    rule taken out all fail: 25 of `live.py`, 34 of the scripts, 5 of the place.
  - Two members and a guest in Chromium: a film, 0.1 second apart, and a live.
    Nothing is asked of YouTube before Watch. Standing one is told to sit
    down; seated, one of two is half, and the next one begins. A line shows
    above the seat it is written from. Full screen, the way out and back in.
  - As a phone of 390 pixels: the guest watches the live. In LibreWolf, without
    a window: the film plays aloud, the screen is whole beside the panel, the
    keys stay the map's after a click in it, and the policy refuses nothing.
  - What it costs, dark: the main thread is busy 34 to 39% of the time, as in the
    club when it is lit (34%), and less than outdoors (64%). Made four times
    slower: 34 to 41 pictures a second, the club 41, outdoors 26.
  - **Neither the film nor the live went past a minute there**: YouTube cuts the
    test's browsers off, which have no window (see [Music](#music)).
  - One live of the two tried was off that day: YouTube says so on the screen,
    and the panel says to skip it.
  - The walk through the whole village in LibreWolf, the cinema among it: 10,596
    actions as expected.
  - On the site: the files served are those built here, and what members had is
    all there (247 changes of furniture, six houses, 490 painted tiles). As a
    guest: in by each of the four doors and out again, the hall lit, its curtain
    shut, and nothing asked of YouTube.
  - Not tried: a member on the site, a real phone, an advertisement, a film
    heard whole in a browser with a window, more than two members at once.
- **The small map opened before the whole page**, on 29 December 2026, on this
  commit's own page and live server, with a stand-in homeserver, made-up
  members and what members have on the site:
  - In Chromium, thirteen windows from 320 to 2,560 pixels, phones upright and
    lying down, a tablet, dense screens, outdoors and in a building: it is within
    the window, and takes nine tenths of it at least, across or down. It opens in
    a tenth of a second at most.
  - Close, Escape and a click beside it close it, and the keys are the
    village's again; a click on it, or one that began on it, does not. No key
    walks meanwhile. A member who goes in shows on it at once, and it follows the
    player through a door.
  - A finger: a tap opens it, a drag of 40 pixels from the small map walked
    five tiles, and two fingers, one of them on it, still zoom.
  - The same in LibreWolf, by mouse, key and finger, with nothing refused by the
    page's policy. The recorded walk there: 10,189 actions of 10,189.
  - `minimap.js`, and what `live.js` hands it, under Node: 103 checks. Copies
    with one rule taken out, 93, all fail.
  - On the site, after the deploy: the 81 files served are the ones built, and
    what members made is as it was. A guest in Chromium opens it, leaves it in
    the three ways and walks again, and as a phone by a tap and a drag. The chat
    site answered 502 for some 7 seconds, Matrix never failed.
  - Not tried: a real phone, and a member's page on the site.
- **Who has no heart left**, on 29 December 2026, in the local copy of the
  stack, with its own Synapse:
  - `live.py` against made-up pages: 100 checks; the page under Node: 56;
    `ghosts.js`: 110. Each rule taken out of a copy is caught by one of them.
  - Two members in Chromium: one digs with half a heart left and is a ghost
    for both, walks, goes no faster with Shift held (3.3 tiles a second), and
    is refused a hole and a grill. A red mushroom makes a small ghost. After
    an apple they have their token again, on both pages, once it is eaten, and
    the same grill is theirs. What a ghost says is above it, and brings no
    second one. It is still one after the page is opened again, and for whoever
    comes out of a house.
  - By day and by night; on phones of 390 pixels, and 740 held sideways: nothing
    is cut. In LibreWolf, without a window: drawn as in Chromium, and
    nothing refused by the page's policy.
  - The version before does not start on a file with a ghost in it, and does
    once its hearts are raised.
  - On the site, after the deploy: the 81 files served are the ones built, the
    six members are as they were, and the live server's log has no error. The
    chat site did not answer for some 8 seconds, Matrix never failed. As a
    guest, in Chromium: one walks, and a member without a heart, made up in the
    page alone, is drawn as here.
  - Not tried: a member who runs out of hearts on the site, and a real phone.
- **How one is**, on 29 December 2026, in the local copy of the stack, with its
  own Synapse:
  - `live.py` against made-up pages: 85 checks (what tires, what feeds, the
    hearts with time, the levels, who is told what, what is kept through a stop,
    and a file that cannot be written). The page under Node: 44. Each rule taken
    out of a copy is caught by one of them.
  - Two members in Chromium: one digs their thirtieth hole and the other sees the
    level, by night in the rain; fishing, grilling and eating. On an empty
    stomach a sprint goes from 5.8 tiles a second to 3.2, a hole takes half a
    heart, and at the last heart it is refused until a meal.
  - Phones of 390 and 360 pixels, and one held sideways: nothing is cut nor over
    the room. A guest sees none of it. In LibreWolf, without a window: the
    panel, a meal, and nothing refused by the page's policy.
  - The recorded walk in LibreWolf: 10,189 actions of 10,189.
  - The journal of the site, read there with nobody named: its six members
    would begin at levels 2 to 8. The furniture, the houses and the paint they
    made are all taken.
  - On the site, after the deploy: the 81 files served are the ones built, the
    six members began at levels 2 to 8, and a guest walks and sees none of it. A
    member dug twenty holes and fished seven times in under four minutes: 29
    points, counted as they should be. No error in the live server's log.
  - Not tried: a real phone, an empty stomach on the site, and how long one lasts
    for those who play less busily than that.
- **The animals**, on 29 December 2026, on a build served on this machine with
  a stand-in homeserver:
  - `live.py` against made-up pages and made-up animals: 39 checks (who may do
    what, what is used up, a theft, a present, what is kept). The page and
    `live.py` have each of the 63 at the same place, 6,000 times. `animals.js`
    under Node: 7 checks.
  - In Chromium, with the server's clock set to the hour and the weather one
    wants: each kind by itself, each deed by a real click, by day, at night
    and in the rain. A guest on a small touch screen reads the box and has no
    button.
  - Sixty pictures a second in the commons and by the pond with a processor
    slowed four times: the animals take a third of a millisecond of each. For
    thirty members outdoors the server takes about one, four times a second.
  - What members keep on the site, read and loaded: all of it is taken.
  - In LibreWolf, without a window: the page in the rain, with pigeons under
    their trees, the cat by the stall and worms out. The recorded walk: 10,189
    actions of 10,189, and where one can walk is what it was.
  - On the site, after the deploy: the 81 files served are the ones built, the
    63 animals are there and a guest's click on one opens its box. Two members
    came back by themselves; 234 changes of the furniture, six houses and 490
    painted tiles are kept. No error in the live server's log.
  - Not tried: a member signed in on the site, a real phone, two members side by
    side in browsers, a whole day of the village.
  - The four crabs of the pond were taken out the same day: 59 animals since.
  - Then fourteen crows more, five of them at the ruins, and eleven pigeons in
    the streets of the parcels: 84. Each place was looked at with what members
    had built by then. As many pictures a second at the ruins as before.
  - Then the cat on its feet, the same day. 55 checks of `live.py` and 21 of
    `animals.js`, which have each animal at the same place 9,000 times; the
    build refuses six cats that are wrong. With the real live server, the
    village as members had it and a member who walks with a fish (from its sleep
    in the rain, aslant, sprinting, in the Lounge), the cat was in sight at
    every reading and never jumped. LibreWolf 162 draws its walk. A page opened
    before the deploy has no error and does not see it walk until a reload.
  - On chat.gocosmos.org, after the deploy: the 81 files served are the ones
    built. On a guest's page told by hand that the cat is called, it walks,
    turns and sits down, and nothing is refused. The chat site answered 502 for
    some 8 seconds, Matrix never failed. Not tried there: a member with a fish.
- **The sky**, on 28 December 2026, on a build served on this machine, then in
  the local copy of the stack.
  - Under Node: 14 checks of `web/sky.js`, 23 of `web/wind.js`, 30 of
    `web/weather.js` on canvases that write down what is drawn. Over 120 days,
    quarter by quarter, the page and `live.py` work out the same weather and
    the same wind; nothing jumps from one half second to the next; what is
    drawn is at places that are numbers, at 1,500 hours, weathers and windows
    drawn at random. `live.py` against made-up pages: 25 more checks. The build
    refuses ten wrong lines of `sky.py`, a `weather.js` without what the engine
    asks and a house drawn another way upstream, and says why. Seventy-four
    copies with one rule taken out each fail them.
  - Storms played one after the other on what members have on the site: 234
    changes of the furniture and six houses. All of the 55 things outdoors move
    in each, some twenty tiles for most, and none ends hidden, shut in, in a
    room nor lost. A gust takes the server two milliseconds.
  - With the real atlas, five rooms at night in a storm: the same pixel for
    pixel as before the change. The small map is the same by day and in a
    storm at night, and differs from that of before by its plants alone, which
    stand still there now.
  - The scene, and where one can walk, are what they were. The walk in
    LibreWolf: 10,189 actions of 10,189.
  - Lightning, filmed for nine seconds at twenty pictures a second: one flash a
    second at most, anywhere on the picture.
  - Signed in, in Chromium, with the server's clock set forward: the rain turns
    into a storm and nothing slides before it is there; in half a minute 48 of
    53 things went, all with the wind; a flower picked up, and laid down where
    one comes in, was carried off. Found on the way: it was not, at first, as
    nothing could end before a door and no gust went past it.
  - In LibreWolf, without a window: nothing refused by the policy. In a window
    of 1920 by 1080, without a graphics card: 60 pictures a second by day in
    the commons, 40 at night and 33 in the rain; in the forest 56, 38 and 30.
    It was 60 in both before.
  - Not tried: two members in browsers side by side in a storm, a real phone, a
    whole day of the village from end to end.
- **The small map**, on 28 December 2026, on this commit's own page and live
  server, with a stand-in homeserver and made-up members:
  - Members went into the Town Hall, the Studio and a member's house, came
    out, and left the village from inside: each showed at once on the map of
    one who stood outdoors. The same in LibreWolf, whose policy refused nothing.
  - Put away, had back, and the page opened again. At 320, 360, 390, 667 and
    844 pixels as a phone, upright and lying down, a tablet, and windows of
    1,024 to 1,920: it covers neither the room, nor the zoom, nor the buttons.
  - It takes some 50 ms to draw here, once, and the village still draws 60
    pictures a second.
  - `minimap.js`, and what `live.js` hands it, under Node: 62 checks. The live
    server says who is indoors to those outdoors alone, and not at each step:
    in its own suite, now 148 checks. Copies with one rule taken out, 55, all
    fail.
  - The recorded walk in LibreWolf: 10,189 actions of 10,189 as expected.
  - Not tried: a real phone, a real Synapse, and more members at once than
    seven.
- **The village on a phone one uses for something else**, on 27 December 2026,
  on Android 16 in an emulator, with Firefox 162 and Cromite 153, which is
  Chromium, and a copy of the stack with a real Synapse:
  - As it was, a page left for another app answered for the last time after
    109 seconds in Firefox and 68 in Chromium. Kept awake as `stay.js` does, a
    test page answered every three seconds for twelve minutes in both, on
    battery and with the screen off, and played a sound every fifteen.
  - In the village, a member left it for 200 seconds after one touch: ten
    lines written meanwhile, ten sounds handed out, and never out. The phone's
    pause takes them out, the page shown again brings them back.
  - Another app that plays takes the sound: the page then went to sleep, the
    live server kept its member, and they were back seconds after the page.
  - Cromite installs it, in a window of its own: eight lines of eight heard
    from another app. Firefox takes the lab, which has no https, for a plain
    shortcut to a tab: eight of eight there.
  - `live.py` alone, on who goes silent: 16 checks. `stay.js` alone: 36. Copies
    with one rule taken out, 24, all fail.
  - On a computer, a line written while the tab was behind another is said.
    LibreWolf without a window, as a member: nothing refused by the policy.
  - On chat.gocosmos.org, after the deploy: the 61 files served are byte for
    byte those of a build here, Chromium finds nothing against installing it,
    as a phone and as a computer, and the page's policy refused nothing. The
    232 changes of furniture, 5 houses and 6 parcels of before are there. The
    chat site answered 502 for some 9 seconds, Matrix never failed, and two
    members were in the village within the minute.
  - Not tried: a real phone, Chrome itself, an iPhone, the deepest sleep of
    Android, Firefox's own window over https, what it costs in battery, and a
    member's page on chat.gocosmos.org.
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
- **The live server**, alone: `live.py` against made-up pages, each a raw
  socket whose handshake and frames are written by hand, beside a stand-in
  homeserver and a stand-in speech server. 131 checks: the request it takes
  (the path, the site the page is from), who a token belongs to (another
  homeserver's account, a token nobody knows, a homeserver that is down),
  standing and walking (a wall, two tiles at once, a step aslant, a tile that
  is not a number), maps, one member one connection, leaving, frames a
  browser never sends, its limits (steps faster than anyone walks, a flood,
  sixty connections that never say who they are), its log, which never holds
  a token, the settings it refuses to start with, and its own health check.
- **The room of a map**, alone: `rooms.js` under Node against a stand-in
  homeserver. 74 checks of what is a line (an edit, a reply, a picture, a
  message taken back, HTML that is never shown), of the order and the
  freshness of what is read, of what is sent and where the token goes (a
  header of every request, no address), of a room the member is not in and
  of a homeserver that answers badly. Twelve copies of the file with one
  rule changed each fail them.
- **Together**, in a copy of the stack with a real Synapse (1.167.1), the
  stack's LiveKit and its token service, the page on another site than the
  homeserver as in production, and two browsers signed in as two accounts:
  - Each sees the other under their name and picture, step by step, and the
    count beside the map's name. Through a door, one leaves the other's map
    and finds the next room.
  - A line typed with real key presses (Enter, the words, Enter) shows in
    both logs and above its writer's head on both pages. A line written from
    another client by someone who stands elsewhere shows in the log, within
    the four seconds, with no bubble.
  - A member the room does not have is offered to join, and told when the
    room does not let them in.
  - The same account in a second browser: the first page says the village
    is open elsewhere, goes on walking alone, and does not take the place
    back.
  - Leaving the page for another one, in the same tab: gone from the map at
    once. Back with the browser's button, the page as it was kept: there
    again.
  - The live server made again in the middle of a call: both pages come
    back by themselves, the one watched within two seconds, the call with
    it, hearing the other. The same with the proxy made again, which cuts
    a page off from everything: back within half a minute.
  - A guest asks nothing of the live server nor of the homeserver.
  - On a phone-sized touch screen the room sits above the hint, the joystick
    rests above the room, and nothing is wider than the screen.
  - The page's policy refused nothing, and nothing was logged but LiveKit's
    own warnings while the proxy was down.
  - In LibreWolf 162, without a window, signed in as a member: it reaches
    the live server, sees the other, a typed line is sent and shows above
    the head, and the policy refuses nothing.
- **Furnishing**, on 26 December 2026.
  - The live server alone, beside a stand-in homeserver: 79 checks of the
    rules above, of who may, of two members asking for one tile at the same
    time, of a file that cannot be written or read, of what a newer world no
    longer has, and of the log, which holds no token. `furniture.js` alone,
    on the scene of a build: 21, among them that changes told one by one, all
    at once or after a connection that came back show the same. 38 copies
    with one rule taken out each fail them.
  - In a copy of the stack with a real Synapse, with a real mouse: a tree
    placed then moved by one member is there on the other's page, who has not
    moved. Two in a call in the Studio go on hearing each other while one
    puts a lamp, a screen on the table and a rug, and the other then cannot
    walk through the lamp. A fence of chairs before the Studio's door: the
    last chair is refused. A chair under the leaves of a tree is removed and
    the tree stays. The server made again: all of it is still there. The
    server stopped while one builds: told so, and the panel, the piece in
    hand, goes on once it is back.
  - A member banned from the space is refused and walks on, and may again a
    minute after the ban is lifted. A guest sees the furniture and has no
    button.
  - On a phone-sized touch screen, at 390 pixels wide: placed, moved and
    removed with a finger. At 360 and 320 nothing of the panel is cut.
  - In LibreWolf 162, without a window, signed in as a member, with a real
    mouse and keys: a chair looked up by name, placed, refused on oneself,
    moved, removed, then Escape and a step. The policy refuses nothing.
  - The walk through the whole world, on that build: its 305 results.
  - On chat.gocosmos.org, after the deploy: the 31 files served are byte for
    byte those of a build here with the server's atlas. The chat site
    answered 502 for some 11 seconds, Matrix never failed. As a guest: the
    furniture is read and drawn, there is no button, the walk gives its 305
    results and nothing is refused; in LibreWolf 162 a key press moves the
    guest. Members furnished within the minute: 76 changes by four of them in
    the first four minutes, 49 placed and 27 removed, in the server's log,
    which holds no error.
  - Not tried: a real phone, and what a member's page on the site shows, seen
    only through the server's log.
- **What one does with a piece**, on 26 December 2026, on a copy of the stack
  with a real Synapse:
  - `live.py` alone: 43 checks (one member to a place, only from beside it, a
    seat not taken away, a step or a door that ends it, a seat taken while
    its removal is written, no end of questions). 16 copies with a rule taken
    out: all caught. `seats.js` alone, under Node: 16 checks. What was checked
    before still passes.
  - Two members with a real mouse: both ends of a bench, each seen there by
    the other; the bench under them neither moved nor deleted; a chair seen
    from its back; the live server made again, and both sit where they sat.
    A walk to a seat ended by a key. A coin in the fountain and a book, read
    by their page as a bubble. A bench moved and a planter deleted, which the
    other sees. The panel opened with a piece in hand.
  - A guest: the box of a bench has **Sit** alone, the fountain has none.
  - With a finger, at 390 pixels wide: sit, stand up, move, cancel.
  - In LibreWolf 162, without a window, with a real mouse: sit, a step, a
    bench carried and put back, Escape. The policy refuses nothing.
  - The walk through the whole world: its 305 results.
  - On chat.gocosmos.org, after the deploy: the 34 files served are byte for
    byte those of a build here with the server's atlas, and the 91 changes
    members had made to the furniture are all kept. The chat site answered
    502 for some 11 seconds, Matrix never failed. As a guest: the box of a
    bench has **Sit** alone, they walk up and sit, a step takes them off it,
    and the policy refuses nothing. In LibreWolf 162 the page opens and a key
    press moves the guest.
  - Not tried: on the site as a member (move, delete, being seen seated), a
    real phone, and each of the 31 seats in the village itself (they were
    looked at one by one on the pictures).
- **The parcels**, on 26 December 2026, on a copy of the stack with a real
  Synapse, then on the site.
  - The live server alone: 75 checks (one each, two who ask for the same one
    at once, who furnishes where to the last tile, no way walled off, a file
    that cannot be written or read, a guest who is told no name).
    `parcels.js` alone, on the scene of a build, too. Copies with one rule
    taken out each fail them. The build refuses eight quarters drawn wrong.
  - With a real mouse, three members: one claims from the sign, puts a sofa
    there, and none on the free parcel next door; the other sees the name,
    sits, and may neither move nor remove the sofa; given back, the sofa is
    taken away and the parcel claimed by the other; a manager frees it. The
    live server made again while a card is open: its buttons come back.
  - A guest reads that it is taken, not by whom. On a phone-sized touch
    screen, at 390 pixels wide: a sign touched, the card.
  - In LibreWolf, without a window, with a real mouse and keys: claimed,
    furnished, refused across the road, given back. The policy refuses
    nothing.
  - The walk through the whole world, quarter included: 481 actions, all as
    expected.
  - How smooth it is, walking, in a window of 1920 by 1000: as the map of 52
    by 40 on this laptop. With its processor slowed four times, 52 pictures a
    second at 100% zoom where there were 119, and no less at the others.
  - On the site, after the deploy: every file served is the one built, the 97
    changes members had made to the furniture were all kept, and a member had
    claimed a parcel and furnished it within minutes, nobody else on it. As
    a guest, a walk to the front of each of the twelve, the card of a free
    one and of the one taken. The chat answered 502 for about eight seconds,
    Synapse never stopped.
  - The recorded walk stops there on a plant a member put on its way: it is
    drawn up for the world as built.
  - Not tried: a real phone.
- **The houses**, on 26 December 2026, on a copy of the stack with a real
  Synapse.
  - The live server alone: 90 checks (each house on each place of a parcel on
    either side of the road, what goes with it, who stands in the way or sits
    there, the door, who furnishes the room, a parcel that changes hands, a
    house taken down with people in it, a file that cannot be written or
    read, a guest who is told no name). `houses.js` alone: 47. Copies with
    one rule taken out each fail them, 40 of `live.py` and 16 of `houses.js`.
    The build refuses seven houses, rooms or quarters written wrong.
  - With a real mouse and keys, three members and a guest: a house over a
    chair and flowers, after the question; in by the door, a chair placed
    inside; a visitor who sits and moves nothing; taken down with the visitor
    in it, who stands where the door was; built again over the one who builds,
    not over the other, with the chair still inside; the call of the house
    with both in it, and a room of the chat linked to it. The parcel given
    back, a guest in the empty house, then claimed with the house by a third.
  - The live server stopped, the house gone when it comes back: both pages
    that were in it walk out by themselves, their call with them.
  - On a phone-sized touch screen, 390 pixels wide: claimed, taken down, built.
  - In LibreWolf, without a window: claimed, built over a chair, in, out,
    taken down, given back. The policy refuses nothing.
  - On the site, after the deploy: every file served is the one built, the 140
    changes members had made to the furniture, the three parcels claimed and
    the linked room are as they were. As a guest, a walk to the front of each
    of the twelve, and the page in LibreWolf. The chat answered 502 for about
    eight seconds, Synapse never stopped. No house had been built there yet:
    building one, and walking into it, was seen on the copy of the stack only.
  - Not tried: a real phone, nor twelve houses at once.
- **The ground and the walls**, on 26 December 2026, on a copy of the stack with
  a real Synapse.
  - The live server alone: 114 checks (who may, on each kind of place; where a
    wall may not go; a box around the entry, closed by a wall or by a chair;
    somebody shut in; a house over walls; a parcel that changes hands; a file
    that cannot be written or read; a guest who is told no name). `paint.js`
    alone, with the engine's own modules: 49, among them that every wall of
    Valour's rooms comes out as it was joined there. Copies with one rule taken
    out each fail them, 42 of `live.py` and 25 of `paint.js`. The build refuses
    five inputs changed for it.
  - With a real mouse and keys, a member, a manager and a guest: a garden with
    a path and a floor, walls around it, a gate opened in them; refused on the
    road, on a parcel, on somebody, with the manager standing inside, around
    the mat of Town Hall; a house built over eight tiles of wall, after the
    question; the room inside repainted, its outer wall in another style.
  - A stroke held while somebody else paints: both are kept. The live server
    stopped with the tool in hand: it says so, and the next stroke is taken
    once it is back.
  - On a phone-sized touch screen, 390 pixels wide, and in LibreWolf without a
    window: painted, built, taken away. The policy refuses nothing.
  - The twelve parcels painted and walled whole, 1,104 tiles: 60 pictures a
    second as without, on this laptop.
  - The walk through the whole world: 481 actions, all as expected.
  - With a copy of what the server keeps: the 123 changes to the furniture are
    all taken, no entry is found shut, the three parcels claimed can be painted.
  - On the site, after the deploy: every file served is the one built, the 123
    changes to the furniture, the three parcels claimed, the house and the linked
    rooms are as they were. A guest has neither tool, and the page opens in
    LibreWolf. The chat answered 502 for about eight seconds, Synapse never
    stopped. Nobody had painted there yet: painting was seen on the copy of the
    stack only.
  - Not tried: a real phone.
- **The music**, on 26 December 2026, on a copy of the stack with a real
  Synapse and YouTube's real player, then on the site.
  - The live server alone: 83 checks (who changes the list, two who skip at
    once, a video YouTube does not have, a full list, the next one at the end
    of the one before, a file that cannot be read or written, what a guest
    reads). `music.js` and `club.js` alone: 71, the flashes counted among
    them. Copies with one rule taken out each fail them, 33 of `live.py` and
    37 of the two scripts. The build refuses an engine that draws the world
    another way.
  - Two members and a guest: a link pasted, one more behind it, skipped, the
    next one by itself at the end, a live radio, a pause and back, the live
    server made again while it plays. YouTube is asked nothing before Listen,
    and nothing once outside. The pages were 0.1 to 1.4 seconds late.
  - **Few videos were heard for longer than 45 seconds**: YouTube cuts the
    test's browsers off, which have no window. In LibreWolf one song played
    for over two minutes, and eight other videos of eight stopped, in a page
    that holds YouTube's player and nothing else too. A song heard whole in
    an ordinary browser with a window was not seen.
  - On a phone-sized touch screen the panel folds and fits. The video put on
    there was one YouTube cut off: none was heard.
  - The walk through the world, 481 actions, without a failure. Ground
    painted and a wall built in the Studio while it is lit: both are drawn
    under the light, and the music goes on.
  - On the site, after the deploy: every file served is the one built, the 126
    changes to the furniture, the three parcels claimed, the house and the 14
    painted tiles are as they were. A guest finds the panel, with nothing to
    change, and their page asks YouTube nothing. The page opens in LibreWolf.
    The chat answered 502 for about eight seconds, Synapse never stopped.
    Nobody had put a video on yet: music and lights were seen on the copy of
    the stack only.
  - Not tried: a real phone, an advertisement, listeners on several machines.
- **The double beds**, on 27 December 2026.
  - The rules of the live server, three new checks: the five stand on two
    tiles by two, one goes against a wall and against another bed, and one
    walks behind its headboard. They fail on the build before. The build
    refuses five ways a newer manifest or a wrong table would not fit.
  - In Chromium, a bed held by the panel's own tool: green on the row under
    the wall, red in the wall and on another bed. The walk through the world,
    481 actions, without a failure.
  - On the site, after the deploy: every file served is the one built, and the
    169 changes to the furniture, the five parcels claimed, the three houses
    and the 120 painted tiles are as they were. The one bed a member had
    placed is drawn a row higher, its headboard at the wall. The page opens in
    LibreWolf. The walk was not finished there: a member's plant stands on
    its second tile. The chat answered 502 at moments for about nine seconds,
    Synapse never stopped.
  - Not tried: a bed placed by a member on the site, nor one in LibreWolf.
- **Bases, and quarters of a tile**, on 27 December 2026.
  - What the furniture and the houses kept on the site that day make: the
    engine and the live server agree on every quarter of a tile of the nine
    maps, 98,223 places one can stand on. No piece placed before is refused
    where it stands.
  - Of 4,800 places drawn at random for a piece, the page and the server say
    the same, but where only the server knows: a way that would be shut.
  - The walk through the whole world, by quarters: 1,663 actions, none
    failed. A tile takes 301 ms, as before.
  - On a copy of the stack, two members in Chromium: one places a bed by
    quarters against a wall, plants two trees and walks between the trunks;
    the other sees them glide without a jump, and the live server refuses no
    step. One walks to a bench by a click, around a sofa put in the way
    meanwhile, and sits. With the live server stopped a piece is not placed,
    and the panel says so; what was placed is there when it is back.
  - A guest walks with a finger on a phone-sized touch screen in Chromium,
    and with the keys in LibreWolf.
  - Found on the way: a piece placed behind a house once it stood was left out
    at the next start of the live server. It stays now; walls painted there
    still go, since when they were is not kept.
  - Not tried: a real phone, more than two members at once.
- **Signing in on a phone**, on 27 December 2026, on a copy of the stack with
  a real Synapse, and with a stand-in homeserver.
  - The sign-in and sign-out of `account.js`, under Node: 70 checks (the names
    taken, the browsers sent there, what is kept, a homeserver that refuses,
    asks to wait, sends elsewhere or does not answer). 17 copies with one rule
    taken out each fail them. The same functions with the real Synapse: a
    wrong password, an unknown account, in, out, and the token refused after.
    With the limits Synapse has by itself, the fourth wrong try in a row is
    asked to wait 6 seconds and the sixth some 6 minutes.
  - On a phone-sized touch screen, 390 pixels wide, with taps: **Sign in**, a
    refusal, too many tries, no answer, an account of another server, in, the
    name, back, **Sign out**. The same in LibreWolf 162 under the name of
    Firefox on Android. The policy refuses nothing. The page fits from 320
    pixels, and scrolls when the phone lies down.
  - With such a session on the copy of the stack: the others, the room read
    and written, the call with a microphone, furniture placed. The member who
    stayed sees them leave at **Sign out**.
  - A computer and a tablet are sent to the chat as before.
  - On the site, after the deploy: every file served is the one built, and what
    members furnished, claimed, built and painted is as it was. Under a
    phone's name, **Sign in** leads to the form, a made-up account is refused
    by the homeserver, and the policy refuses nothing. A computer still goes
    to the chat. The village opens in LibreWolf. The chat answered 502 for
    about seven seconds, Synapse never stopped.
  - The captcha, added the same day. `/join/check` alone: 22 checks (a
    solution spent, forged, expired, sent eight times at once, the limit per
    address, accounts made as before), and five copies with one rule changed
    each fail them. On the page, in Chromium and in LibreWolf: without it, or
    with one already spent, nothing is sent to the homeserver, and after a
    refusal it is to be solved again. Behind the site's Caddy with a real
    Synapse, the policy refuses nothing, and `/join` makes an account that
    signs in.
  - On the site, after the deploy: nothing is sent to the homeserver without the
    captcha, a solution is taken once, a made-up account is refused after it,
    and the policy refuses nothing. The widget of `/join` shows as before.
  - Not tried: a real phone, its keyboard and what it offers to fill in, how
    long the captcha takes there; and the form sent with a password typed in it. The tests' browsers type none:
    there it was sent empty, to an account of the stand-in that has none.
- **On the server**, read only, on 26 December 2026: the five rooms of
  `rooms.json` are there under those ids, not encrypted, with 83 to 145
  members each; Synapse answers the OpenID question from inside the stack
  (401 for a made-up token), and LiveKit is reached from the village's
  container.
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
- **The fountain**, on 26 December 2026, on a build served on this machine.
  - With the stand-in atlas, where each of the eight frames is a colour of
    its own: over 2.4 seconds, each of the 145 pictures the screen was given
    showed the frame of its moment and no other, in order, and never the
    still rectangle; no colour comes from a rectangle the map does not use,
    outdoors and in the four rooms. Three engines with the rule written
    wrong (frames taken side by side, another pace, no return to the first)
    are caught by the same count.
  - With the real atlas: eight pictures of the fountain follow each other, a
    tenth of a second each, and a tree beside it does not change. Against a
    build of the commit before, the canvas differs inside the fountain's
    rectangle only, and the four rooms are the same pixel for pixel. The
    walk gives its 305 results.
  - In LibreWolf 162, without a window: of twelve pictures taken in a row,
    seven differ, and only where the water is.
  - `build.py` refuses each of sixteen wrong notes (frames over a picture,
    over a wall set, outside the atlas, one over the other, a time of zero,
    a number that is a text...) and says why, and `art.py` each of six wrong
    sheets (missing, another size, one frame, frames all alike, another
    picture). Fourteen copies of the two scripts with one check taken out
    each fail those cases.
  - On chat.gocosmos.org, the same day. The new art dir went to the server
    before the push, in place of the one that was there and only of that
    one, and a build there made the 24 files of a build here. After the
    deploy the 24 files served are those, byte for byte, and the manifest
    says where the frames are. As a guest, in Chromium: the fountain shows
    eight pictures, one for each tenth of a second, with and without
    WizardChat's worker in charge; the walk gives its 305 results both
    times and the page's policy refuses nothing. In LibreWolf 162: of
    twelve pictures in a row eight differ, only where the water is. The
    chat site answered 502 for 11 seconds, Matrix never failed, and the two
    members who stood in the village were back in it by themselves.
  - Not tried: a phone, and a slow machine.
- **The wind**, on 26 December 2026, on a build served on this machine, then
  on chat.gocosmos.org (the last entry but one).
  - `web/wind.js` alone, under Node: 21 promises hold (the bands are the
    whole picture, the foot never moves, a row goes what the rule says, each
    band is the engine's own drawing moved by whole pixels of the screen, at
    five densities of screen and seven zooms, the wind never jumps from one
    picture to the next...). Twenty copies of the script with one of them
    broken each fail.
  - With the stand-in atlas, where a plant is one flat rectangle: from
    twelve places of the commons, 6,513 drawings of 35 of its 39 plants were
    read on the canvas, and each is the bands `wind.js` gives for that
    plant's tile at that instant. The four others, large trees above the two
    upper houses, are never whole there: in that atlas a house is a full
    rectangle, which crosses theirs. The same holds on screens of 1.25, 1.5
    and 2 pixels for one. Four engines with the rule written wrong (the
    tile's x and y swapped, the still picture drawn over the leaning one, a
    clock that stands, the screen's density not passed on) are caught, the
    last one on a dense screen only.
  - With the real atlas: at five places the canvas differs from that of the
    commit before in the leaning rows of plants and by no pixel anywhere
    else, the fountain apart, and the four rooms are the same pixel for
    pixel. A build whose trunks move with their crowns fails that
    comparison. The walk gives its 305 results and nothing is logged.
  - In LibreWolf 162, without a window: twelve pictures taken in a row all
    differ, at the fountain and at the five plants in view, nowhere else.
  - What it costs, in Chromium with ten plants in view: 26 drawings for each
    picture of the screen where there were 17, and 17 clips where there
    were none; 0.43 ms of the page's time for 0.38. At a sixth of the
    processor and a zoom of 50 %: 59.2 pictures a second where there were
    60.0, in 1.4 ms of the page's time, where two readings of the build
    before gave 0.6 and 1.3: too far apart to say what the wind adds there.
    What the graphics card makes of the clips was not measured.
  - `build.py` refuses each of seventeen wrong tables or sources (rows
    under the picture, a reach under which nothing moves, a picture cut
    otherwise upstream, the object drawn another way, no `wind.js`...) and
    says why. Twelve copies of it with one check taken out each fail those
    cases.
  - On chat.gocosmos.org, the same day. A build on the server made the 26
    files of a build here before the push; after the deploy the three
    containers are of this commit, the 26 files served are those, byte for
    byte, and the manifest names the nine pictures that sway. As a guest, in
    Chromium: the fountain shows its eight pictures and plants stir across
    the commons, with and without WizardChat's worker in charge; at the
    spawn the canvas differs from that of the build before the wind in the
    leaning rows of plants and by no pixel anywhere else, the fountain
    apart; the walk gives its 305 results both times and the page's policy
    refuses nothing. In LibreWolf 162: twelve pictures in a row all differ,
    at the fountain and at the five plants in view, nowhere else. The chat
    site answered 502 for 12 seconds, Matrix never failed. Read in the live
    server's log, not tried: the four members who stood in the village were
    back in it within the minute.
  - Not tried: a phone, and a slow machine.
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
  and `git`, one case per state of the two services (off, built, build
  failed, older image, not running, the page of this commit beside an older
  or a missing live server, and the other way round): thirteen checks.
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
- **On chat.gocosmos.org**, the same day, once the others, the rooms and
  voice were deployed:
  - Before the push, on the server: both images built in ten seconds, the
    page's 24 files the same as a build on this machine, the live server's
    three files the repository's, and that server started alone, outside
    the stack and without a key, healthy by its own check under Docker.
    A dry run of the new `compose.yml` left every running container as it
    was.
  - The deploy's health check read this commit's name from both containers.
    The chat site answered 502 for 11 seconds, Matrix never failed.
  - The live server runs as nobody on a file system it cannot write, with
    no port of its own, and says at start: 5 maps, 5 rooms, voice on. From
    inside it, with its own code: Synapse answers the OpenID question, and
    LiveKit takes the key it signs with (404 for someone who is not in a
    call) and refuses another (401).
  - `/village/live` answers 426 to a plain request, takes a WebSocket from a
    page of the chat's site and refuses one from another site or from none
    (403). From the village's page, under its policy, a connection that
    shows a token nobody has is told so and closed.
  - The 24 files served are byte for byte the build made here, the page
    with the policy above.
  - In Chromium, as a guest: the walk gives its 305 results, with and
    without WizardChat's worker in charge; nothing is asked of the live
    server, of the homeserver or outside `/village/`, and the policy refuses
    nothing. WizardChat and Element load and ask for nothing of the village.
  - In LibreWolf 162, as a guest: drawn with its artwork, the line that
    invites to sign in above the hint, a key press moves the guest.
- **Lines said aloud**, on 26 December 2026, in the local copy of the stack:
  - `speech.py` alone, 103 checks: what is said of a line (eighteen lines that
    start as an option of espeak, links, what cannot be printed, lines too
    long), whose voice, how long a sound may be, then the image itself, run
    as the stack runs it. A line is a wav of 16 kHz with sound in it, the
    same bytes each time, in the voice drawn for its writer. `-f/etc/hostname`
    gives the very sound of `f/etc/hostname`, where espeak given that
    argument reads the file. Six lines written to run a command run
    none. After 95 lines, 24 of them asked together, two processes are left,
    the one that waits and the server. A line whose espeak never ends is
    given up after its seconds and nothing it started still runs; one whose
    espeak fails is not said, rather than pass for a silence. The image says
    a line with no network at all. Thirteen copies of `speech.py` with one
    rule changed each (no dash taken off, no process waited for, the
    server's environment handed on...) fail those checks.
  - `live.py`, 36 more checks than before, against a stand-in speech server:
    a line asked for comes back under its number, to the page that asked
    and nobody else; asked again, or by two pages at once, the speech server
    is asked once; sounds leave in the order asked; a page that waits for
    four lines, or asked for eight in a few seconds, is told so; a sound
    over a megabyte or that is no wav is not handed on. A page that reads
    late gets three sounds of 900 kB whole, with the steps the others took
    meanwhile, and one that reads nothing is dropped after 30 seconds.
    Fifteen copies of `live.py` with one of those rules changed fail them.
  - In Chromium, with a meter on what the page plays, as two accounts: a
    line written by one is played on the other's page and on their own, for
    as long as the wav the speech server makes of it has sound, to a tenth
    of a second or so (2.82 s counted for 2.82 on the writer's page and 2.73
    on the other's, 5.12 for 5.08, 1.54 for 1.41). A line written from
    outside the village is read too. Turned off, nothing is played, and the
    page opened again is still off. The lines a room shows when it opens
    are not asked for. Of six lines that come together the last three are
    read. `-f/etc/hostname` typed in the room is played as long as its
    letters are. A line of 544 characters is read to its 200th and the
    connection holds. With the speech server stopped nothing is played and
    nothing else changes; started again, the next line is read. Through a
    door, the lines of the room one left are no longer read. The page's
    policy refuses nothing, and a guest is shown no button and asks nothing.
  - In LibreWolf 162, signed in, without a window: a typed line is asked
    for and decoded, there is sound in what the page plays for about 2.7 s
    (the wav has 2.6 s of it), none before, and the policy refuses nothing.
  - In the stack, the speech server reaches neither Synapse, nor Caddy, nor
    anything outside. It reaches the live server, which reaches it: that is
    the network they share, and the live server takes from there what it
    takes from any page.
- **On chat.gocosmos.org**, the same day, once lines were read aloud:
  - Before the push, on the server: the three images built, the speech
    server's in 13 seconds with Debian's packages and voxpopuli fetched
    from there. The page's 25 files are those of a build on this machine,
    `speech.py` the repository's. The speech server, started alone with no
    network at all, is healthy by its own check under Docker, says a line
    in 0.2 s, gives `-f/etc/hostname` the sound of `f/etc/hostname`, and
    two processes are left after its lines. A dry run of the new
    `compose.yml` left every running container as it was but the live
    server, made again.
  - The deploy's health check read this commit's name from the three
    containers. The chat site answered 502 for 12 seconds, Matrix never
    failed.
  - The speech server runs as nobody on a file system it cannot write,
    with no port of its own, on a network marked internal that holds it and
    the live server. From inside it neither Synapse, nor Caddy, nor LiveKit,
    nor Postgres, nor an address outside is reached. The live server says
    at start: voice on, speech on, and gets a line said in 0.2 s.
  - No address of the site leads to the speech server (404 where one would
    be), and the 25 files served are byte for byte the build made here.
  - In Chromium, as a guest, with and without WizardChat's worker in
    charge: no button, nothing asked of the live server, the walk's 305
    results, and the policy refuses nothing. A connection that asks for a
    line before it says who it is gets no answer. In LibreWolf 162, as a
    guest: drawn, and a key press moves the guest.
  - Four members stood in the village at the deploy and came back by
    themselves. In the seven minutes that followed, 102 messages were
    written in the room of the commons: the live server had 88 lines said
    and handed their pages 330 sounds, the speech server failed none and
    refused none, and two processes were left in it. Counted on the server:
    what those pages played is theirs to say.
- **Voices over one another**, the same day, in the local copy of the stack.
  Until then a page played one line after the other, and passed over a line
  when three were waiting.
  - `speech.js` alone, under Node against a stand-in for the browser's
    sound, 31 checks: two lines whose sounds come together are both being
    played; one whose sound is late holds no other up; six that come while
    a line is being said are played over it; turned off, every voice stops,
    and a sound that arrives or is decoded afterwards is not played; nothing
    is asked before a key or a click. The file from before fails them, and
    so do twelve copies with one rule changed each.
  - In Chromium, as two accounts, with a note of every sound a page starts
    and a meter on what it plays. Three lines written together by two
    writers start within half a second of being shown and are said at once:
    on the page that was shown the three together, 4.5 s of sound for wavs
    of 4.6, 5.3 and 3.8 s. A line that comes four seconds into one of
    12.5 s starts within 0.2 s of being shown and ends six seconds before
    the other. A line typed in the village is said over the one being
    read. Of six lines that come together the last three are read, at
    once. Turned off while three voices speak, the three stop together and
    the next line is not asked for. Twelve lines typed in under five
    seconds: nine are said, six at once at most, and the live server
    refuses the three others.
  - In LibreWolf 162, with a line written from outside every second: seven
    lines of about 2.5 s said to their end within nine seconds of the first
    key, and the page's policy refuses nothing.
  - The walk gives its 305 results on that page, as a member.
  - On chat.gocosmos.org, after the deploy: the three containers carry this
    commit's name, the 26 files served are byte for byte those of a build
    here, and the `speech.js` served passes the 31 checks. As a guest, in
    Chromium without and with WizardChat's worker in charge: no button,
    nothing asked, the walk's 305 results, and the policy refuses nothing.
    In LibreWolf 162, as a guest: drawn, and a key press moves the guest.
    The chat site answered 502 for 12 seconds, Matrix never failed. Two
    members stood in the village and came back by themselves: in the six
    minutes that followed, 65 messages were written in the room of the
    commons, 51 lines were said and 112 sounds handed to their pages, none
    failed. Counted on the server: whether those pages play them over one
    another is theirs to say, and a page open since before the deploy runs
    the script it loaded until it is loaded again.
- **The room in one card, and a line after another without a click**, the
  same day, in the local copy of the stack. Until then a line sent gave the
  keys back to walking, and the room was a box for its head, one for each
  line and one for the line to write.
  - In Chromium, as a member: three lines typed in a row with Enter alone
    are three messages, the keys in the line's box after each; an arrow key
    then moves nobody, Escape or a click on the map gives the keys back and
    the next arrow is a step. The arrow that sends, pressed with the mouse
    or tapped with a finger, sends and leaves the keys in the box.
  - The card and the hint under it measured in each state (a guest, a
    member outside the room, a room open, a line being written, a call) in
    windows of 1280, 600, 360 and 320 and on phones of 390 and 360: the
    same right edge, six pixels apart, nothing out of the card, the page no
    wider than its window, and the policy refuses nothing. In the windows
    of 360 and 320, steered with a mouse, the words on how to move are cut
    short: the credit and the source stay.
  - In LibreWolf 162, as a member: the keys in the line's box after a line
    sent, the card drawn as in Chromium, nothing refused.
  - The walk gives its 305 results on that page, as a member.
  - On chat.gocosmos.org, after the deploy: the 26 files served are byte
    for byte those of a build here. The chat site answered 502 for 12
    seconds, Matrix never failed. As a guest, in Chromium without and
    with WizardChat's worker in charge: the card and the hint as measured
    here, the walk's 305 results, and the policy refuses nothing. In
    LibreWolf 162, as a guest: drawn, and a key press moves the guest. A
    member's page there was not tried: the keys after a line sent, and the
    room's card with lines in it, are a member's to say.
- **The room see-through, and smaller**, the same day, in the local copy of
  the stack. The card was one dark block over the map. It is gone: the name's
  bar, each line said and the line to write have a ground of their own, which
  the map shows through, and between them there is only the map.
  - In a window of 1280 by 800 with the log full, 60,700 square pixels are
    covered with the hint, where the card and its hint covered 134,200.
    What a line covers depends on its words.
  - In Chromium, as a member: a click on a line said goes to the map, and
    the keys with it. A line sent leaves the keys in the line's box, whose
    ground is darker while one writes.
  - The same states, windows and phones as the card's: one right edge, six
    pixels between the room and the hint, nothing out of its place, and the
    policy refuses nothing. In the windows of 360 and 320 steered with a
    mouse, the words on how to move are still cut short.
  - In LibreWolf 162, as a member: drawn as in Chromium. The walk gives its
    305 results.
  - On chat.gocosmos.org, after the deploy: the 26 files served are byte
    for byte those of a build here. The chat site answered 502 for some 9
    seconds, Matrix never failed. As a guest, in Chromium: the bar and the
    hint as measured here, the walk's 305 results, and the policy refuses
    nothing. In LibreWolf 162, as a guest: drawn, and a key press moves the
    guest. A member's page there was not tried.
- **Ghosts**, the same day, in the local copy of the stack, then again at
  each change of their look, the last one eleven pixels by twelve and
  see-through.
  - `ghosts.js` alone, under Node: 98 checks (when one comes, stays, fades
    and leaves; where it may fly, two minutes of flight; which way it faces;
    in the place of a member's token and as big; every pixel on the grid, an
    outline all around, no gap and no pixel drawn twice at five zooms on
    four kinds of screen, its face counted; with and without a picture), and
    each of 99 copies with one promise broken fails them.
  - `build.py` refuses a `ghosts.js` that lacks what the engine asks, and
    three ways an upstream change would break the rules.
  - In Chromium, as a member: none for the history of a room nor for one's
    own line; one for a member who writes from outside, with their name and
    the line above, which is read aloud (2.2 seconds of sound measured), and
    gone 26 seconds later. Ten lines at once from one member are one ghost.
    When that member walks in, the ghost leaves, and what they write next is
    above their own head. Going into a house leaves the ghosts of the
    commons behind, and a line in that house's room brings one inside its
    walls.
  - With eight ghosts a picture takes the time it takes with none (16.7 ms,
    the screen's pace, on a screen of 1.25). On a phone of 390 the ghost
    stays above the log. The walk gives its 305 results with ghosts about, and the policy refuses
    nothing.
  - In LibreWolf 162, as a member: drawn as in Chromium, flying, nothing
    refused, with the picture of the one it is of.
  - On chat.gocosmos.org, with the drawing before the last (thirteen by
    sixteen, hardly see-through): the 27 files served are byte for byte
    those of a build here. The chat site answered 502 for some 9 seconds,
    Matrix never failed. As a guest, in Chromium, two ghosts called
    up in the page alone, one with a picture: drawn as here, gone after
    their stay, the walk's 305 results, and the policy refuses nothing. A
    guest reads no room, so a ghost brought by a real line, and one of
    someone on Discord, were not seen there.
- **The room's bar at the very bottom**, the same day, in the local copy of
  the stack: the last lines, the line to write, the hint, then the room's
  name with **Read aloud** and the call.
  - In Chromium, measured in the states, windows and phones of the
    see-through room's entry: that order, six pixels between two parts, sixteen under the last,
    one right edge, and the policy refuses nothing. The joystick of a touch
    screen rests above the lines. In a call the bar has two rows and the
    rest goes up by 28 pixels.
  - In LibreWolf 162, as a member: drawn as in Chromium. The walk gives its
    305 results.
  - On chat.gocosmos.org, after the deploy: the 27 files served are byte
    for byte those of a build here. The chat site answered 502 for some 8
    seconds, Matrix never failed. As a guest, in Chromium: the hint, then
    the bar, as measured here, the walk's 305 results, and the policy
    refuses nothing. In LibreWolf 162, as a guest, a key press moves the
    guest. A member's page there was not tried.
- **Links and pictures in the room**, the same day, in the local copy of the
  stack.
  - `links.js`, what `rooms.js` says of a picture and what `account.js` asks
    for one, under Node: 67 checks (what ends a sentence, brackets, Markdown,
    a script, a name before the host, an address cut with its line, a web
    page or an SVG called a picture, a redirect, the longest messages read in
    less than 150 ms). Each of 24 copies with one rule taken out fails them.
  - In Chromium, as a member, sent by another from outside the village: a
    WebP, a PNG, a JPEG, a GIF and a strip of 3000 by 70 pixels show small,
    then as sent once clicked. A picture nobody has, a web page called one
    and one of an encrypted room are named. A click on a link opens it in
    another tab. Neither a link nor a picture moves the player, and half a
    line being written is still there after. The arrows do not walk while a
    picture is large. Of eleven pictures in the log, the one in view was
    asked for. What the page holds of them is let go on another map.
  - On a page as large as a phone's, a tap opens a picture. The walk gives
    its 305 results, and the policy refuses nothing.
  - In LibreWolf 162, as a member: drawn as in Chromium.
  - On chat.gocosmos.org, after the deploy: the 28 files served are byte
    for byte those of a build here. The chat site answered 502 for some 8
    seconds, Matrix never failed. As a guest, in Chromium: the walk's 305
    results, and the policy refuses nothing. In LibreWolf 162, as a guest, a
    key press moves the guest. In the minutes after, the homeserver handed
    members two thumbnails of the size only the village asks for, and none
    in the three hours before.
  - Not tried: what a member's page there draws of them, a real phone, and a
    picture kept on another homeserver.
- **Pictures above the heads**, the same day, in the local copy of the
  stack.
  - `bubbles.js` alone, under Node: 41 promises hold (which message, the size
    from afar and from near, a strip, the words and an address too long for
    a line, several from one person, the canvas left as it was...). Each of
    34 copies with one of them broken fails.
  - `build.py` refuses a `bubbles.js` without what the engine asks, an engine
    that cuts words into lines otherwise, and one that draws a bubble another
    way: 110 cases of builds pass in all.
  - In Chromium, as a member: a picture sent from the chat shows above its
    ghost, one sent by a member who stands there above their token, one's own
    above one's own, with its words. Three at once pile up. A line written
    right after goes under it. They are gone with the bubble, and none shows
    for the history, nor when the member leaves the map while it loads. A
    picture nobody has keeps its words. The walk gives its 305 results, and
    the policy refuses nothing.
  - On a page as large as a phone's, 120 pixels wide, and at a zoom of 200 %,
    169. In LibreWolf 162, as a member: drawn as in Chromium.
  - On chat.gocosmos.org, after the deploy: the 29 files served are byte
    for byte those of a build here. The chat site answered 502 for some 11
    seconds, Matrix never failed. As a guest, in Chromium: the walk's 305
    results, and the policy refuses nothing. In LibreWolf 162, as a guest, a
    key press moves the guest.
  - Not tried: what a member's page there draws above a head, and a real
    phone.
- **Pictures that move**, on 29 December 2026, in the local copy of the stack.
  - What `rooms.js` says of one, what `account.js` asks for it and where
    `bubbles.js` puts it, under Node: 83 checks and 54. Each of 38 and 43
    copies with one rule taken out fails them.
  - In Chromium, as a member: a GIF, one with a clear ground, an animated
    WebP and a GIF of Discord's list, sent from outside, move in the line and
    above the ghost of who sent them, or the member who stands there, a PNG
    does not. Over 141 frames of a walk with one's own above one's head, it
    never leaves the opening of the canvas. It fills it too at a zoom of 200 %
    and on a page as large as a phone's. What a neighbour answers goes over
    the GIF, and of two GIFs that meet one is over the other as their bubbles
    are.
    Large, they move too, and nothing is asked for again. A GIF of 16 MB is
    still in its line and moves large. A video nobody has, and a web page
    called one, are the link they were before. When one leaves the map, what
    the page held of them is let go. 60 pictures a second with two of 4 MB on
    the screen, as with none.
  - At 2 megabits a second a GIF of 4 MB comes after its bubble is gone, which
    showed it still.
  - In LibreWolf 162, as a member: a GIF moves on a page nobody has touched. A
    GIF of Discord's list does after the first key, one that came before
    included. The policy refuses nothing.
  - On chat.gocosmos.org, after the deploy: the 81 files served are byte for
    byte those of a build here. The chat site answered 502 for some 8 seconds,
    Matrix never failed. As a guest, in Chromium and in LibreWolf 162, a key
    press moves the guest, and in Chromium the policy refuses nothing.
  - Not tried: what a member's page there shows, a real phone, and a GIF that
    crossed the real bridge.
- **Pictures pasted**, the same day as those above the heads, in the local copy
  of the stack.
  - `clipboard.js`, what `account.js` asks to hand a picture over and the
    message `rooms.js` writes, under Node: 58 checks (words beside a picture,
    other kinds of files, names, a picture too large, a redirect, each
    refusal...). Each of 36 copies with one rule broken fails them.
  - In Chromium, as a member, with the browser's own clipboard and Ctrl+V:
    from the map and from the line's box, sent with words, without, with
    Enter and with the arrow. It shows in the log and above the head, and
    the homeserver keeps it with its words, its name and its size. Text and
    cells of a spreadsheet stay text. A PDF, an SVG, a text file called a
    picture and one of 23 MB are told and not sent, the words kept. One
    stopped on its way leaves nothing in the room. A line written meanwhile
    goes before it. Sent on the doorstep, it is in the room of the map left.
    When the message is refused, sending again does not hand the picture over
    twice. The walk gives its 305 results, and the policy refuses nothing.
  - On a page as large as a phone's, sent with the arrow, the paste made by a
    script. In LibreWolf 162, as a member, with Ctrl+V: as in Chromium.
  - On chat.gocosmos.org, after the deploy: the 32 files served are byte
    for byte those of a build with the artwork of the server. The chat site
    answered 502 for some 9 seconds, Matrix never failed. As a guest, in
    Chromium: a picture pasted is not taken, the walk's 305 results, and the
    policy refuses nothing. In LibreWolf 162, as a guest, a key press moves
    the guest. The homeserver lets a page of the chat site hand it a file.
  - Not tried: a picture pasted by a member there, a real phone, whose
    keyboard may not paste a picture in a line of text, a picture copied from
    another program, and what Discord shows of one. The bridge's source sends
    the words as the message and the name as the file's.
- **YouTube videos**, the same day, in the local copy of the stack.
  - `video.js` under Node: 61 checks (the forms of a link, addresses that
    look like YouTube's, playlists, times, the player's address). `live.py`
    against a stand-in YouTube: 46 (two pages at once, a title or a picture
    that is not one, an answer too long or elsewhere, ids that are none,
    twelve questions in a row). Each of 49 copies with one rule broken fails.
  - In Chromium, as a member, with YouTube's own player: a link sent from the
    chat has its card, and until the click the page asks nothing but its own
    site and the homeserver. Pressed, the video plays with its sound from the
    second the link says, goes on while one walks, when a line comes and in
    another map, and stops with the cross. Half a line being written is
    still there, and its keys. The walk gives its 305 results with a video
    open, and the policy refuses nothing.
  - In LibreWolf 162, as a member: the card, then the video with its sound,
    from the one click.
  - On chat.gocosmos.org, after the deploy, when the player still stood over
    the lines or beside them: the 35 files served are byte for byte those of
    a build here. The chat site answered 502 for some 11 seconds, Matrix never
    failed. As a guest, in Chromium: the walk's 305 results, YouTube's player
    plays on that site when it is put in the page, and the policy refuses a
    frame of another one. The live server gets titles and pictures.
  - Then in its line, in the local copy, where the checks above were made
    again. Five lines come under it while it plays, four of them seen. One
    video pressed after another takes its place, and the first has its card
    back. In a house it goes on without starting again, over the lines of
    that room. In thirteen windows from 1920 by 950 to 360 by 560, a video
    and a short each: whole, inside the window, the cross in reach. It covers
    the member in a window under 842 pixels wide and in small phones, since
    YouTube wants 200 pixels, and on a phone lying down the name of the place
    and the way into build mode.
  - That on chat.gocosmos.org, after the deploy: the 35 files served are byte
    for byte those of a build here. The chat site answered 502 for some 7
    seconds, Matrix never failed. As a guest, in Chromium: the walk's 305
    results, and the policy refuses nothing. In LibreWolf 162, as a guest, a
    key press moves the guest. A guest reads no room: a video in its line was
    not seen there.
  - The local stack has no way out: its live server asked a stand-in that
    gives what YouTube had answered. From the live server's container on the
    VPS, YouTube answers both questions.
  - Not tried: a real phone, a short filmed upright, a video that starts with
    an advertisement.
- **Links**, the same day, in the local copy of the stack, whose Synapse is
  the version of the site's.
  - `live.py` against a stand-in homeserver, 64 checks: who is a manager, by
    the space's levels as written and as nobody should write them; which
    rooms are offered; that a manager put down is refused with the page
    still open; that no answer from the homeserver lets nobody through; a
    file that cannot be written or read; no token in the log. Fifteen copies
    of `live.py` with one of those rules changed fail them. The 142 checks
    there were still pass.
  - `setup-village.sh` made the account, run a second time changed nothing.
    A plain member of the space does read its levels. A room by invitation
    and an encrypted one, both in the space, are not offered.
  - In Chromium, as a manager and a member side by side: the one who stands
    in Town Hall changes room without a reload, what they write goes to the
    new one, and the call they are in goes on. No room at all, a manager put
    down with the form open, the homeserver stopped: each says so. The live
    server made again: the link is there, and both pages come back.
  - The card with its form stays in windows of 1280, 360 and 320 and on a
    phone of 390, with the longest name chosen. The walk gives its 305
    results, and the policy refuses nothing.
  - In LibreWolf 162, as a manager: a building clicked, a room chosen from
    the keyboard, saved, nothing refused.
  - On chat.gocosmos.org, after the deploy: the account is in the space and
    in no other room, and is no server admin. From inside the live server:
    the space is read, three accounts may link rooms (one person, the
    bridge's and Draupnir's), 142 rooms are offered, 107 of them forum
    posts, and none of the staff's. The 29 files served are byte for byte
    those of a build here. The chat site answered 502 for some 7 seconds,
    Matrix never failed. As a guest: no button on the card of a building,
    the walk's 305 results, nothing refused; in LibreWolf 162 a key press
    moves the guest. Not tried there: a room linked by a manager.
- **The page around the map in pixel art**, on 27 December 2026, on builds
  with the artwork and in the local copy of the stack.
  - As a member, in Chromium: the room with its lines, a picture, one pasted
    and a video that plays; the card of a building with its form and that of a
    parcel; a bench, and a piece in hand; build mode; the club. Then an
    account that is in no room, and a guest. In a window of 1280 by 800 and on
    phones of 390 and 360 pixels, made up: nothing over another thing, and
    nothing the page's policy refused. In LibreWolf 162, the room, a line
    typed, sent and read aloud.
  - Words on the pack's papers: 4.5 to 1 at least. The cross that closes a
    video, drawn for paper, was hard to see on the dark of its line: it is
    lighter there.
  - `build.py` refuses an art dir without the frames, with one missing or with
    one changed, and a style that asks for a frame nobody cuts. `gui.py`
    refuses another pack, another version of this one, and a directory that is
    no art dir. Each says why.
  - On chat.gocosmos.org, after the deploy: the 59 files served are byte for
    byte those of a build here with the server's artwork, and the 231 changes
    of furniture, 5 houses and 6 parcels of before are there, none changed.
    The chat site answered 502 for some 7 seconds, Matrix never failed. As a
    guest, in Chromium, on a phone made up there and in LibreWolf 162, the
    frames and the font are drawn.
  - Not tried: a real phone, and a member's page on chat.gocosmos.org.
- **The pieces that answer**, on 27 December 2026, on builds with the artwork
  and in the local copy of the stack:
  - `sayings.py` and `live.py` alone: 34 checks. Each of the 57 lines is said
    once before any comes back, over forty rounds; whoever is on the map reads
    the same one, and nobody on another map does; ten bad lists are each
    refused for their reason. `voices.js` alone, under Node: 25, among them
    that every line is drawn to its last word, in a window of 320 too.
    Thirty-one copies with one rule taken out each fail them.
  - With two members and a real mouse: one clicks on the old tree from the
    other side of the clearing, walks up to it, and both pages read the same
    fact. The mushroom and a backpack answer too, and nothing is logged.
  - At 200 %, and on a phone-sized touch screen of 360: the bubble stays whole
    in the window, under the bar at its top. Both seen just before one walked
    aslant, as the build was then.
  - In LibreWolf 162, without a window: the three answer, and the policy
    refuses nothing.
  - Put somewhere by a script, a member may still be elsewhere for the server,
    which then finds the piece too far and says nothing. One who walks there
    does not meet it.
  - The world is what it was: of what the server reads, only the lines are
    new, and it takes the 231 changes of furniture, 5 houses and 484 painted
    tiles members had on the server that day.
  - On chat.gocosmos.org, after the deploy: the 42 files served are byte for
    byte those of a build here with the server's artwork, and the 231 changes
    of furniture, 5 houses and 6 parcels of before are there, none changed.
    The chat site answered 502 for some 7 seconds, Matrix never failed. As a
    guest, in Chromium, a line pushed by hand on that page alone is drawn over
    the old tree and nothing is logged; in LibreWolf 162 the village is drawn
    and a key moves the guest.
  - Not tried: a real phone, and a member asking a piece on
    chat.gocosmos.org.
- **The old tree heard**, on 27 December 2026, in the local copy of the
  stack, with two members and a real mouse:
  - One asks the tree: both pages play the same sound of 10.95 seconds, 9 of
    them not silence, once. A line a member writes meanwhile is said over it.
    With **Read aloud** off, the bubble shows and nothing is played. The
    mushroom is read, and not heard.
  - Each of the 33 facts is said whole, in 6.2 to 11.6 seconds, by the one
    voice.
  - In LibreWolf, without a window: the tree is heard, the mushroom and a
    backpack are not, and the policy refuses nothing.
  - `sayings.py` and `live.py` alone: 42 checks. Nine more copies with one
    rule taken out each fail them.
  - On chat.gocosmos.org, after the deploy: the 64 files served are byte for
    byte those of a build here with the server's artwork, the live server has
    the tree's name in its lines, and the speech server says one of them in
    that voice. The 231 changes of furniture, 6 houses and 6 parcels of before
    are there, none changed. The chat site answered 502 for some 7 seconds,
    Matrix never failed. As a guest, in Chromium and in LibreWolf 162, the
    village is drawn and a key moves the guest.
  - Not tried: ears, a real phone, and a member asking the tree on
    chat.gocosmos.org.
- **The forest**, on 27 December 2026, on builds with the artwork and on a
  copy of the stack with a real Synapse:
  - `forest.py` and `live.py` alone: 168 checks. Thirteen plans or worlds
    with one thing wrong are each refused for that reason. No piece of the
    forest is moved or removed, and pieces put one by one all around each, or
    across the way to it, never close it. `forest.js` alone, on the scene of a
    build: 76, among them that the thicket is the same tiles for the page and
    for the server, and that there is a wood wherever one looks, two thousand
    tiles away too. Sixteen copies with one rule taken out each fail them.
  - Each of the 217,792 quarters of a tile of the map asked of the engine:
    one can stand on 119,670, the same as for the live server.
  - A walk through the world and to what one uses in the forest, by quarters,
    10,189 actions long: 5,941 of them were played, in four stretches, none
    failed and nothing was logged. The rest was not.
  - The live server keeps what blocks by rows (`Blocked` in `live.py`): with
    the 90,000 quarters of the thicket one by one, each piece placed took it
    77 ms. It takes 2.
  - The four corners at 3840 by 2160, zoomed out as far as it goes: trees
    everywhere. Seen before one walked by quarters of a tile, as were the
    phone, the mouse and the slowed processor below.
  - Members together: what one does with a piece is told to the other, for
    the 29 pieces of the forest that offer something, and one sits by the
    fire on the other's page. A tent goes in a clearing, at a quarter of a
    tile. A chair on the pond,
    in the trees or off the map is refused. The live server made again: the
    tent is there. With a real mouse, a mushroom house from the panel stands
    in the village.
  - What members had on the server that day, handed to the new live server:
    223 changes of furniture, 5 houses and 371 painted tiles, all taken, and
    no way closed.
  - In LibreWolf 162, without a window, signed in as a member: down the south
    road with real keys, sixty pictures a second at six places and zoomed
    out, and nothing refused by the policy. On a phone-sized touch screen it
    is drawn, with the joystick, and nothing is wider than the screen.
  - What it costs: with the processor slowed four times, about 30 pictures a
    second in the forest at the zoom the page opens with, in a window of 1920
    by 1080, where the village had 60 before. Not slowed, 60. The atlas goes
    from 190 to 414 KB, the scene from 35 to 58 KB as sent.
  - On chat.gocosmos.org, after the deploy: the 40 files served are byte for
    byte those of a build here with the server's artwork, and the 223 changes
    of furniture, 5 houses and 6 parcels of before are there, none changed.
    The chat site answered 502 for some 8 seconds, Matrix never failed, and
    two members were back in the village within the minute. As a guest, the
    camp, the stones and the west edge are drawn in Chromium with nothing
    logged; in LibreWolf 162 the village is drawn and a key moves the guest.
  - Not tried: a real phone, a computer that is really slow, and a member's
    page on chat.gocosmos.org.
- **Walking aslant, and sprinting**, on 27 December 2026, on a build with the
  artwork and in the local copy of the stack.
  - `web/stride.js` alone: 22 checks. On the five maps, 55,680 steps from
    places with something near: the live server takes each one the page makes,
    13,352 of them along what was in the way, and the page makes each slant
    the server would take. The live server alone takes six seconds of sprint
    aslant with no step lost, and refuses two quarters aslant at once and a
    way through a corner. Fifteen copies with one rule changed each fail them.
  - A page that walks on while the server is told where it is, after it comes
    back or goes through a door, now says each step made meanwhile. It said
    the place again, without end for whoever sprints far from the server.
    Tried against a stand-in for the connection, not on a slow one.
  - In Chromium with real keys: 3.33 tiles a second in a line and 3.35 aslant,
    5.85 for both at a sprint. The same on a phone's screen with the stick.
    Shift let go of before the letters leaves no key held. Along the front of
    a house, and through its door at a sprint. The first 454 actions of the
    walk, as expected.
  - Two members: the one who stands sees the other sprint without a stop, 4.7
    pixels at most from one picture to the next.
  - LibreWolf 162, with real keys: the same distances.
  - On chat.gocosmos.org, after the deploy: the 41 files served are byte for
    byte those of a build here with the server's artwork, and the 231 changes
    of furniture, 5 houses and 6 parcels of before are there, none changed.
    The chat site answered 502 for some 7 seconds, Matrix never failed, and
    two members were back in the village within the minute. As a guest, with
    real keys: 3.33 tiles a second aslant and 5.79 at a sprint in Chromium,
    with nothing logged, and in LibreWolf 162 the distances of the local copy
    aslant. To the right of where one starts a member's plant stops one after
    a tile, so a line was tried there over that tile alone.
  - Not tried: a real phone, a real slow connection, many members sprinting at
    once, and a member's page on chat.gocosmos.org.
- **What one carries**, on 27 December 2026.
  - `live.py` alone, against made-up pages: 101 checks. Picking up from afar,
    from another map, by one banned, by two at once; a full bag and a full
    heap; laying down less than nothing, more than one has, a number that is
    none; 6,000 changes drawn at random, after which there are as many of each
    thing as before; a file cut short, and one that cannot be written.
    `web/items.js` and `web/live.js` under Node: 43. Seventy-one copies with
    one rule taken out each fail them.
  - The artwork packed from the three packs: above the things, the atlas is
    that of before pixel for pixel. The build refuses an art dir without them,
    with one less, or with one over another picture.
  - In the local copy of the stack, in Chromium, with two members: one picks
    up by a click and by the key, wears a cap and glasses, holds a lantern,
    which the other sees; lays a flower down, which the other picks up. On a
    phone of 390, with a finger. As a guest: a click says to sign in, and
    there is no bag. The live server stopped while the bag was in use, then
    started: the bag is as it was, and so is the ground. In LibreWolf 162,
    with real clicks and keys: held, put away, laid down, picked up both ways.
    A basketball picked up there lay somewhere else ten minutes later.
  - Not tried: a real phone, more than two members, a house built over a thing
    in a browser (the server alone was).
  - On chat.gocosmos.org, the same day: the 64 files served are those of the
    build. The three services are healthy, and 114 things lie about beside
    what members had placed, built and painted, all still there. Loaded forty
    times in the new server before the push, that same furniture, those houses
    and that paint had no thing in a wall, under a house or under a piece. As a
    guest, in Chromium: they are drawn, a click says to sign in, and there is
    no bag. In LibreWolf the page loads and walks. Not tried there: picking
    anything up as a member.
- **What one sees of it**, on 27 December 2026, in the local copy of the stack.
  - `web/acts.js` under Node, on a canvas that writes down what is drawn: 68
    checks. Each of the twelve deeds shows, at every moment, with and without a
    piece, a place or something got; each ends, and leaves the canvas as it
    was. Wherever one can fish from, the line lands in the water. What `live.py`
    tells of each deed, and to whom: 20 more in the 157 of its suite.
    Seventy-three copies with one rule taken out each fail them.
  - Pictures of each deed at a dozen moments, with the page's clock held still,
    looked at one by one. In Chromium, signed in, against the live server:
    fishing, a step that ends it, planting, digging, watering, filling, eating,
    drinking, shrinking, reading, making, grilling, the door, the ball, laying
    down and picking up.
  - On the page of a second member who looks on: the fishing, from the cast to
    its end. That the server tells them of the other deeds is in its suite. Not
    tried on a real phone.
- **What one does with what one carries**, on 27 December 2026, in the local
  copy of the stack.
  - `live.py` alone, against made-up pages: 137 checks, beside the 101 of
    before. Each deed with the thing in the bag, in the hand and nowhere; in
    paving, in a wall, on another's parcel, too far, at the wrong piece; with
    a full bag; a fish left for a step, two lines at once; a ball to somebody
    before one, behind one, behind a wall, with a hand taken; what cannot be
    written, which then did not happen. The page's scripts under Node: 58. A
    hundred and twenty-four copies with one rule taken out each fail them.
  - The build refuses a thing for what nobody can do, one that does not say
    what for, one nobody could ever have, a rod made of what there is not, a
    pond, a book or a door the world has not.
  - In Chromium, with two members: every row of the table but the helmet,
    which the server's tests have. One eats, shrinks and reads on a phone of
    390, and the other sees them small; one throws the ball, the other catches
    it. The
    binoculars through a door and back, build mode opened with a shovel in the
    hand, and a guest, who has neither bag nor button. In LibreWolf 162, with
    real clicks and keys: held, put away, laid down, picked up, eaten.
  - Online the same evening: the 63 files the site serves are those built here,
    and a guest has 31 kinds, no bag, and is not told where the keys are.
    Matrix answered all the while, the chat site 502 to 3 of 77 requests. The
    three keys are in the ground, and the bags lost the twelve things there are
    no more and nothing else.
  - Not tried: a real phone, more than two members, and on the site itself what
    a member does.
- **The calls taken out**, on 27 December 2026, in the local copy of the
  stack.
  - A page that was in a call, its microphone sent, when the new live server
    took the place of the old: the microphone is let go of and the button
    goes, and nothing starts again. A page loaded before that still asks for
    a call gets no answer, and LiveKit is asked nothing.
  - In Chromium, as a guest, as a member outside the room and as members in
    it, in a window of 1280 and on a phone of 390: **Read aloud** alone beside
    the room's name, the parts of the room where they were, a line written,
    shown above its writer's head and read aloud. The walk, which since the
    quarter has 481 actions, passes as a member. The policy, which no longer
    names the voice server, refuses nothing.
  - On chat.gocosmos.org, after the deploy: the 39 files served are byte for
    byte those of a build here, `voice.js` and LiveKit's client are gone
    (404), and the live server holds no setting of LiveKit's. What members
    had built is as it was. The chat site answered 502 for some 8 seconds,
    Matrix never failed. As a guest, in Chromium: the walk's 481 results on
    the world as built, and nothing refused. Not tried there: a member's page.
- **The arcade cabinets**, on 28 December 2026, in the local copy of the stack,
  with the real wasm4.org.
  - The 151 games run one by one in its player, in Chromium: each draws
    something but `text-input`, which ends the tab. What is a game, and for one
    player, was told from its author's page and from what it showed.
  - In Chromium, as two members: a click on a cabinet, **Play**, a game in the
    Studio; the other reads it above her head; the arrows, X, C and Escape reach
    the game and nobody walks, the sound is on, the window changes size and the
    game goes on; **Quit**, a click beside, and Escape once the keys are out of
    the game; another game the next time; a list of games that does not come.
    wasm4.org is asked nothing before, and nobody else is after. On a phone of
    390, by touch. Drawn in windows from 700 by 480 to 1920 by 960, on phones of
    390 and 375 upright and of 844 lying, and on a tablet.
  - In LibreWolf, as a member: the first game does not show and the cabinet
    says why; once allowed, it shows, with its sound and its keys.
  - Found on the way: whoever had just come into a house, and stood on its mat,
    was told of every piece "You cannot get to it from here" until they took a
    few steps. They walk up to it now (`web/objects.js`).
  - On chat.gocosmos.org, after the deploy: the 66 files served are byte for
    byte those of a build here, and what members had built is as it was. The
    chat site answered 502 to 3 of 79 requests, Matrix to none. In Chromium, at
    a desk and as a phone, the page's own script asked for a cabinet, since a
    guest is not offered one: a game of wasm4.org shows in it, **Quit** leaves
    it, and the policy refuses nothing. The page opens in LibreWolf.
  - Not tried: a member's page on the site, a real phone, a pad plugged in, and
    the games to their end.
- **Choosing the game**, later on 28 December 2026, in the local copy of the
  stack, with the real wasm4.org.
  - In Chromium, as two members: the games and their pictures, the arrows, what
    is typed, Enter and a click; **Games**, then another game, in the same
    cabinet; Escape from a game to the games, then out; a mouse let go beside
    the cabinet, which does not leave it; pictures that do not come. The other
    member still reads that she plays. wasm4.org is asked nothing before
    **Play**, then the pictures in sight and those near them. On a phone of 390,
    by touch, where the keyboard does not come by itself, and with **Games** and
    **Quit** beside the name down to 320.
  - In LibreWolf, as a member: the same way, once WebGL is allowed.
  - On chat.gocosmos.org, after the deploy: the 69 files served are byte for
    byte those of a build here, and what members had built is as it was. The
    chat site answered 502 to 3 of 109 requests, Matrix to none. In Chromium, at
    a desk and as a phone, the page's own script asked for a cabinet, since a
    guest is not offered one: the games with their pictures, one played,
    **Games**, another, **Quit**, and the policy refuses nothing. The page opens
    in LibreWolf.
  - Not tried: a member's page on the site, and a real phone.
- The packing module, with its types stripped, lays the atlas out exactly as
  the manifest in Valour's repository says: 257 definitions and 6 wall sets.
- `build.py` refuses each of nineteen changed inputs (a rule that no longer
  fits, TypeScript that is not only types, another picture in the manifest,
  a door nobody can reach, an atlas for another commit, another manifest or
  of another size, another commit, an out directory that is not empty...)
  and leaves nothing behind. Its own check also stops a `scene.py` changed
  to hide a member on a porch, or to let one into a wall.
- `build.py` refuses each of six wrong `rooms.json` (a map the world does not
  have, an alias for a room id, a file that is not JSON, no file...).

Not tried: **a session WizardChat itself wrote**. That needs someone signed
in to the chat: until a member has walked in under their name, that
WizardChat writes the shape read here rests on its script and on the forum
view, which reads it so in production. Nor a real phone, nor a whole
walk in Firefox (one step was). Valour's handheld controls (a D-pad it can
show on phones) belong to its page, not to the engine, and are not here.

Of meeting and talking, not tried: **a member on chat.gocosmos.org**.
Everything a member does was tried in the local copy of the stack, and on
the site only what a guest and the server itself can show: the first member
who walks in there is the real test, of the rooms of `rooms.json` as of the
rest. Nor more than two members at once, nor a network that drops for longer
than the proxy took to come back.

Of the lines said aloud, not tried: **ears**. What a page plays was counted,
never heard: that a voice is pleasant, or understood, is for people to say,
and so is what several at once are like. Their sum passes full scale at
moments (1.12 for 1, measured with three voices of one writer), which a
browser cuts off.
Nor **a member's page on chat.gocosmos.org**: there the sounds handed to
pages were counted on the server, not what a page played of them. Nor a real
phone.

A tab the browser hides stops its frames, and the player with them, as in
Valour: the engine moves on `requestAnimationFrame`.
