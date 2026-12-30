#!/usr/bin/env python3
"""The abandoned castle: its yard, at the end of the way that leaves the
ruins, and the dungeon behind its door.

Not Valour's. The house, the graves, the cells and the creatures are
LimeZu's, the walls, the towers and the dragon are drawn in his colours
(castle_pictures.py). The ground of the yard, the way to it and the wood
around are of the plan of the forest (castle_plan.py). The door that opens,
the mist and the moon are the page's (web/castle.js). Here is the place:

    extend(world, tileset, frame)   the world with the castle, the one given untouched
    barrier()                       what stands across the way while it is not OPEN
    refused(world, wider, scene, tileset)
                                    why a world so made cannot be used, line by line
    definitions(places)             its pictures as the tileset's manifest says them
    wall_sets(like, places)         and the styles of its walls
    frames(places)                  and those that move
    laid(busy, across, down, first) where each goes in the atlas (art.py)
    art_refused(places, taken, across, down)
                                    why they cannot be drawn from where an art dir has them

The dungeon is `Closed`: nobody furnishes nor paints it, so its rooms stay as
they are for whoever fights there. Nobody does yet: who waits in each room
breathes and does nothing, and the traps only move. In the yard one furnishes
as in the rest of the forest, around what is `Rooted` there: nobody moves that,
nor closes the way to it. In the dungeon nothing has to be, and some of it is
behind bars.

Nothing here opens a file. SPDX-License-Identifier: AGPL-3.0-or-later
"""
import copy
import random

COMMONS, DUNGEON, BUILDING = 1, 7, 11   # the map outside, and the ids of the dungeon and of the castle
FIRST_ID = 400001                       # above those of cinema.py
TILE = 16
# The rows of the atlas under those of the forest, the animals and the cinema
ROWS = 68

# Where it stands on the commons: its ground, its door between two columns,
# the railings around its yard and the rows one walks between them
GROUND = (170, 20, 42, 7)
DOOR, DOOR_ROW = 191, 24
LEFT, RIGHT, FENCE = 171, 210, 40
YARD = (LEFT + 1, GROUND[1] + GROUND[3], RIGHT, FENCE)     # left, top, right, bottom

# While OPEN is False nobody goes there. Railings stand across the way, on that
# row, from that column to that one; all that is past them is shut, and the live
# server lets nobody into the dungeon, whatever a page tells it. True takes all
# of it away, and nothing else has to change
OPEN = False
BARRIER = (22, 162, 166)
PAST = 160                              # past them from this column on: nothing else one walks on is there

# Depths. FLAT is for what moves and lies on the ground: drawn with what
# stands, and under all of it (web/bases.js)
FLOOR, FLAT = -10, 2


def _picture(name, wide, high, foot=None, solid=True, kind="Sprite", layer="Furniture", count=1, ms=0):
    """`foot`: the ground it takes, in tiles: its whole width on a row when it is None."""
    return {"name": name, "wide": wide, "high": high, "foot": foot or (wide, 1), "solid": solid, "kind": kind, "layer": layer, "count": count, "ms": ms}


_lies = lambda name, wide, high: _picture(name, wide, high, solid=False, layer="Floor")
_hangs = lambda name, wide, high, count=1, ms=0: _picture(name, wide, high, solid=False, count=count, ms=ms)
_coffin = lambda name, wide=2: _picture(name, wide, 3, (wide, 2))
# "Tile" for what members do not furnish with: the ground, the traps, and who lives there
_tile = lambda name: _picture(name, 1, 1, solid=False, kind="Tile")
_scenery = lambda name, wide, high, count=1, ms=0, foot=None: _picture(name, wide, high, foot, False, "Tile", count=count, ms=ms)
EDGES = ("nw", "n", "ne", "w", "all", "e", "sw", "s", "se", "but-se", "but-sw", "but-ne", "but-nw")
PICTURES = {
    "buildings.castle": _picture("Abandoned castle", GROUND[2], 27, (GROUND[2], GROUND[3])),
    # The yard
    "castle.gate": _picture("Castle gate", 4, 5), "castle.rail": _picture("Iron railing", 1, 2), "castle.rail.side": _picture("Iron railing, seen from its end", 1, 1),
    "castle.post": _picture("Stone lantern", 1, 5), "castle.chapel": _picture("Chapel", 5, 9, (5, 3)), "castle.fountain": _picture("Statue, grey", 3, 6, (3, 2)),
    "castle.candles": _picture("Candle stand", 1, 3, count=4, ms=140),
    **{f"castle.deadtree.{n}": _picture("Dead tree", 2, 3) for n in (1, 2, 3)}, "castle.deadtree.big": _picture("Dead tree, old", 4, 4),
    **{f"castle.tomb.{n}": _picture("Tombstone", 1, 1) for n in range(1, 7)}, **{f"castle.tomb.cross.{n}": _picture("Stone cross", 2, 2 if n < 3 else 3) for n in range(1, 5)},
    **{f"castle.tomb.marble.{n}": _picture("Marble tombstone", 2, 2) for n in (1, 2)},
    "castle.grave.open": _lies("Open grave", 2, 3), "castle.grave.coffin": _lies("Grave with its coffin", 2, 3), "castle.grave.wood": _lies("Grave, wooden", 3, 3),
    "castle.grave.heap": _picture("Shovel and earth", 1, 3), "castle.cross.wood": _picture("Wooden cross", 1, 2), "castle.cross.wood.large": _picture("Wooden cross, large", 1, 2),
    "castle.skeleton": _lies("Skeleton", 1, 2), "castle.bones": _lies("Bones", 1, 2), "castle.skull": _lies("Skull", 1, 1), "castle.bones.heap": _lies("Heap of bones", 2, 2),
    "castle.ribcage.1": _lies("Ribs", 1, 1), "castle.ribcage.2": _lies("Ribs, large", 1, 2), **{f"castle.pebbles.{n}": _lies("Pebbles", 1, 1) for n in (1, 2, 3)},
    **{f"castle.stone.{n}": _lies("Stone", 1, 1) for n in (1, 2)}, **{f"castle.sprout.{n}": _lies("Sprout", 1, 1) for n in (1, 2)},
    "castle.sign.out": _picture("Sign, get out", 4, 4), "castle.sign.danger": _picture("Sign, danger", 1, 2), "castle.sign.stop": _picture("Sign, stop", 2, 3),
    **{f"castle.wisp.{n}": _scenery("Wisp", 2, 4, 34, 130) for n in (2, 3)},
    # Its rooms
    "castle.pillar": _picture("Pillar", 2, 5), "castle.pillar.broken": _picture("Pillar, broken", 2, 3), "castle.pillar.fallen": _picture("Pillar, fallen", 2, 3),
    "castle.candle": _hangs("Candle", 1, 2, 3, 150), "castle.candle.wall": _hangs("Candle, on a wall", 1, 2, 3, 150), "castle.fire": _picture("Fireplace, stone", 2, 3, count=4, ms=130),
    "castle.mirror": _hangs("Haunted mirror", 1, 2, 18, 170), "castle.painting": _hangs("Haunted painting", 1, 2, 18, 240), "castle.chains": _hangs("Chains", 4, 2),
    "castle.web.left": _hangs("Cobweb, left corner", 1, 2), "castle.web.right": _hangs("Cobweb, right corner", 1, 2), "castle.spider": _hangs("Spider on its thread", 1, 2, 8, 160),
    "castle.shelf": _picture("Old bookcase", 3, 3), "castle.shelf.narrow": _picture("Old bookcase, narrow", 2, 3), "castle.shelf.haunted": _picture("Haunted bookcase", 5, 4, count=21, ms=130),
    "castle.book": _picture("Spell book", 2, 2, count=36, ms=150), "castle.cauldron": _picture("Cauldron", 2, 2, count=12, ms=130), "castle.incense": _picture("Incense burner", 1, 3, count=13, ms=140),
    "castle.table": {**_picture("Old table", 3, 3, (3, 2)), "holds": True}, "castle.clock": _picture("Grandfather clock, old", 1, 3),
    **{f"castle.wreck.{n}": _picture("Wrecked furniture", 4, 5, (4, 2)) for n in (1, 2)}, "castle.drawers.broken": _picture("Broken drawers", 2, 2), "castle.shelf.broken": _picture("Broken shelf", 3, 2),
    "castle.bars": _picture("Cell bars", 3, 2), "castle.bars.broken": _picture("Cell bars, broken", 2, 2), "castle.jail-bed": _picture("Cell bed", 1, 3, (1, 2)),
    "castle.cage": _picture("Iron cage", 2, 2), "castle.cage.doll": _picture("Iron cage and its doll", 2, 2), "castle.altar": _picture("Altar", 3, 4, (3, 3), count=6, ms=170),
    "castle.coffin.stone": _coffin("Stone coffin"), "castle.coffin.skeleton": _coffin("Stone coffin, a skeleton in it"), "castle.coffin.bones": _coffin("Stone coffin, bones in it"),
    **{f"castle.coffin.empty.{n}": _coffin("Stone coffin, open", 3) for n in (1, 2)}, **{f"castle.coffin.marble.{n}": _coffin("Marble coffin") for n in (1, 2)},
    "castle.coffin.open": _coffin("Coffin, open"), "castle.coffin.shut": _coffin("Coffin"), "castle.coffin.ajar": _coffin("Coffin, ajar", 3),
    "castle.circle": _lies("Drawn circle", 2, 3), "castle.circle.large": _lies("Drawn circle, large", 3, 3), "castle.blood": _lies("Red stain", 2, 1),
    "castle.gold": _picture("Gold", 4, 2), "castle.gold.small": _lies("Gold, a handful", 2, 1),
    "castle.gold.wide": _scenery("Hoard", 11, 2), "castle.wall": _scenery("Great wall", 36, 7),
    "castle.pentacle": _scenery("Pentacle", 1, 2, 12, 150), "castle.floating": _scenery("Floating floor", 1, 2, 10, 170), "castle.floating.still": _scenery("Floating floor", 1, 2),
    "castle.spikes": _scenery("Turning floor", 1, 1, 20, 140), "castle.blade": _scenery("Falling blade", 1, 2, 20, 90),
    "castle.pit": _tile("Pit"), "castle.pit.edge": _tile("Pit"),
    # Who waits there
    "castle.boss.witch": _scenery("Witch", 1, 2, 6, 170), "castle.boss.zombie": _scenery("Zombie", 1, 2, 6, 190), "castle.boss.bride": _scenery("Bride", 1, 3, 8, 150),
    "castle.boss.possessed": _scenery("Possessed", 3, 3, 24, 110, (1, 1)), "castle.boss.dragon": _scenery("Dragon", 11, 8, 6, 190, (5, 2)), "castle.ghost": _scenery("Ghost", 1, 3, 8, 170),
    # The door, drawn over the castle by the page
    "castle.door.unlock": _scenery("Door", 4, 4, 16, 170), "castle.door.open": _scenery("Door", 4, 4, 24, 85), "castle.door.swirl": _scenery("Door", 4, 4, 15, 120), "castle.door.shut": _scenery("Door", 4, 4, 13, 85),
    # The ground
    "castle.void": _tile("Dark"), "castle.shade.under": _tile("Shade"), "castle.shade.beside": _tile("Shade"),
    **{f"castle.carpet.{side}": _tile("Worn carpet") for side in ("left", "middle", "right")},
    **{f"castle.floor.{room}": _tile("Castle floor") for room in ("hall", "crypt", "crypt.worn", "library", "cells", "mirrors", "way", "throne")},
    **{f"castle.dead.{edge}": _tile("Dead grass") for edge in EDGES}, **{f"castle.earth.{edge}": _tile("Bare earth") for edge in EDGES}, "castle.cobble.0": _tile("Old paving"), "castle.cobble.1": _tile("Old paving"),
}
WALLS = {"castle.plain": "Castle", "castle.worn": "Castle, worn", "castle.mossy": "Castle, mossy"}
WALL_BLOCK = (8, 7)                     # the tiles a style of wall takes in the atlas
SIZES = {**{key: (item["wide"], item["high"]) for key, item in PICTURES.items()}, **dict.fromkeys(WALLS, WALL_BLOCK)}

# --- the yard ---

_tombs = ("1", "cross.1", "4", "cross.3", "marble.1", "2", "cross.2", "5", "cross.4", "3", "marble.2", "6")
_at = ((173, 30), (176, 30), (179.5, 30), (183, 30), (173.25, 33.75), (176.25, 33.75), (182.75, 33.75), (185.5, 33), (173, 37.25), (176, 37.5), (179, 37.5), (182.5, 37.25))
# What stands and lies there, by the first tile of its ground
YARD_PIECES = [
    ("gate", DOOR - 2, FENCE), *((f"tomb.{name}", x, y) for name, (x, y) in zip(_tombs, _at)),
    *(("candles", x, y) for y in (29.5, 33.5, 37.5) for x in (DOOR - 3.5, DOOR + 2.5)),
    ("grave.open", 179, 34), ("grave.heap", 181.25, 34), ("grave.coffin", 175.75, 35.75), ("grave.wood", 173, 31.75), ("skeleton", 184.75, 36), ("skull", 178, 31.75),
    ("bones", 181.75, 31.5), ("cross.wood.large", 185.25, 38.5), ("cross.wood", 174.75, 38.75), ("deadtree.2", 177.5, 28.25), ("deadtree.1", 172, 35.5), ("deadtree.3", 186, 30.25),
    # The chapel, and what was a garden
    ("chapel", 203, 36), ("fountain", 197, 33), ("deadtree.big", 205.5, 29.5), ("deadtree.2", 200.5, 38.25), ("deadtree.1", 196, 28.5), ("candles", 202, 38.5), ("candles", 208.25, 38.5),
    ("pebbles.1", 196, 37), ("pebbles.2", 199, 31), ("stone.1", 187.75, 28.25), ("stone.2", 201.25, 30.5), ("sprout.1", 195, 35), ("sprout.2", 201, 33), ("pebbles.3", 186, 35),
    ("ribcage.2", 197.5, 38), ("stone.1", 207.5, 33.25),
    # Before the gate, and on the way
    ("candles", DOOR - 4, 43.25), ("candles", DOOR + 3, 43.25), ("sign.out", 183, 46), ("sign.danger", 197, 45), ("deadtree.3", 198, 47), ("sign.stop", 163, 21),
]
POSTS = {(x, FENCE) for x in (LEFT, 177, 183, DOOR - 3, DOOR + 2, 198, 204, RIGHT)} | {(x, y) for x in (LEFT, RIGHT) for y in (YARD[1], 33)}
WISPS = [("2", 180, 31), ("3", 174, 34.75), ("2", 183, 38.25), ("3", 200, 34)]


def fence():
    """The railings, which stand on ground nobody walks on: they are of the
    plan of the forest, as its trees are (castle_plan.py)."""
    rails = {(x, FENCE): "rail" for x in range(LEFT, RIGHT + 1) if not DOOR - 2 <= x <= DOOR + 1}
    rails |= {(x, y): "rail.side" for x in (LEFT, RIGHT) for y in range(YARD[1], FENCE)} | dict.fromkeys(POSTS, "post")
    return [(f"castle.{key}", x, y) for (x, y), key in sorted(rails.items(), key=lambda item: (item[0][1], item[0][0]))]


def barrier():
    """The railings across the way, a stone lantern at both ends."""
    row, first, last = BARRIER
    return [("post" if x in (first, last) else "rail", x, row) for x in range(first, last + 1)]


def past(commons):
    """All that is past them, as [x, y, how many]."""
    return [[PAST, y, commons["Width"] - PAST] for y in range(BARRIER[0] + 1, commons["Height"])]


# --- the dungeon ---

WIDTH, HEIGHT = 48, 50
MAT = (23, 48)                          # where one comes in, and leaves
LIGHT = [66, 62, 108]                   # what one sees there without a lamp (web/weather.js)
# Its rooms, by the first and the last tile of each box
ROOMS = [
    ("throne", 6, 5, 41, 18), ("throne", 22, 19, 25, 20), ("way", 20, 21, 27, 34), ("way", 23, 35, 24, 35),
    ("crypt", 2, 21, 18, 32), ("way", 19, 26, 19, 29), ("mirrors", 29, 21, 45, 32), ("way", 28, 26, 28, 29),
    ("hall", 14, 36, 33, 48), ("hall", 23, 49, 24, 49), ("library", 2, 35, 12, 47), ("library", 13, 41, 13, 44),
    ("cells", 35, 35, 45, 47), ("cells", 34, 41, 34, 44),
]
BETWEEN_CELLS = {(x, y) for x in (38, 42) for y in range(35, 41)}
PITS = ((22, 24), (31, 33))             # the rows of the two holes across the way of the traps
STONES = (23, 24)                       # and the columns of what floats over them
# Who waits, in which room, and the tiles they take
WHO = [
    ("boss.witch", "library", 7, 40.75, (7, 41, 1)), ("boss.zombie", "cells", 40, 44, (40, 44, 1)), ("boss.bride", "crypt", 9.5, 27, (9, 27, 2)),
    ("boss.possessed", "mirrors", 37, 27, (37, 27, 1)), ("boss.dragon", "throne", 21.5, 9.5, (21, 9, 6), (21, 10, 6)),
]
CARPETS = ((36, 47), (12, 21))          # rows of it, from and to
FLATS = [*(("spikes", x, y) for x, y in ((21, 27), (26, 28), (22, 29), (25, 26))), ("pentacle", 33, 27), ("pentacle", 41, 27), ("pentacle", 37, 30.5)]
PIECES = [
    # The hall
    *(("pillar.broken" if (x, y) == (28, 43) else "pillar", x, y) for x in (18, 28) for y in (39, 43, 46.5)),
    ("fire", 15.5, 37), ("clock", 21, 37), ("painting", 26, 37), ("mirror", 27.5, 37), ("painting", 19.5, 37), ("wreck.1", 14.5, 41), ("wreck.2", 29.5, 45.5), ("drawers.broken", 31.5, 38),
    ("table", 14.5, 46), ("shelf.broken", 30, 41.5), ("candle.wall", 17.5, 37), ("candle.wall", 30, 37), ("web.left", 14, 37), ("web.right", 33, 37), ("skull", 27, 47),
    *(("candles", x, y) for x in (21.5, 26) for y in (40, 45)),
    # The library
    ("shelf", 2, 36), ("shelf.haunted", 5, 36), ("shelf", 10, 36), ("shelf.narrow", 2, 40), ("shelf.narrow", 2, 44), ("shelf", 9.5, 46.5), ("circle.large", 6, 40.5),
    *(("candle", x, y) for x in (5, 9) for y in (40, 43)), ("book", 10.5, 39.5), ("cauldron", 4.5, 46), ("web.right", 12, 36.25),
    # The cells
    ("bars", 35, 40), ("bars.broken", 39, 40), ("bars", 43, 40), ("jail-bed", 35, 37), ("skeleton", 36.5, 38.5), ("jail-bed", 41, 37), ("bones.heap", 39, 38), ("coffin.open", 43.5, 37),
    ("chains", 35.25, 36), ("chains", 38.75, 36), ("cage.doll", 43.75, 45), ("cage", 36, 45.5), ("blood", 39, 45.5), ("blood", 42, 42.5), ("candle.wall", 40, 36), ("ribcage.1", 37.5, 43), ("spider", 38, 44),
    *(("candle", x, y) for x, y in ((44.5, 42), (37, 39.5), (44.5, 39.5), (35, 41.25), (41.5, 46.5), (38.5, 44.5))),
    # The way of the traps
    *(("candles", x, y) for x in (20.25, 26.75) for y in (25.25, 30)), *(("candle", x, y) for x, y in ((20, 34), (27, 34), (22, 30), (25, 30))), ("bones", 21, 29.75), ("skull", 26.25, 29.5),
    ("candle.wall", 20.5, 22), ("candle.wall", 26.5, 22),
    # The crypt
    ("coffin.stone", 3, 24), ("coffin.skeleton", 6, 24), ("coffin.empty.1", 12, 24), ("coffin.marble.2", 16, 24), ("coffin.marble.1", 3, 29), ("coffin.bones", 6, 29.5), ("coffin.empty.2", 12, 29.5),
    ("coffin.stone", 16, 30), ("circle", 9, 26.5), ("web.left", 2, 22), ("web.right", 18, 22), ("skull", 8.5, 30), ("bones", 14.5, 31.5), ("candle.wall", 4, 22), ("candle.wall", 14.5, 22),
    *(("candle", x, y) for x, y in ((9, 23.5), (11, 23.5), (2.25, 27), (9, 31), (11, 31), (15, 26.5))),
    # The room of mirrors
    *(("mirror", x, 22) for x in (31, 34, 40, 43)), ("candle.wall", 32.5, 22), ("candle.wall", 41.5, 22), ("circle.large", 36, 26.5), ("cauldron", 30, 31), ("cauldron", 43, 31), ("book", 36.5, 23.25),
    ("coffin.ajar", 30, 24), ("coffin.shut", 43, 24), ("incense", 34, 24), ("incense", 40, 24), ("table", 39.5, 30.5), ("candle", 33, 31), ("web.right", 45, 22), ("cage.doll", 33.5, 30),
    # The last room
    *(({(14, 13): "pillar.broken", (37, 17): "pillar.fallen"}.get((x, y), "pillar"), x, y) for x in (9, 14, 32, 37) for y in (8.5, 13, 17)),
    ("gold", 17.25, 9), ("gold", 27.5, 9.25), ("gold.small", 20, 12.25), ("gold.small", 27.5, 12), ("gold.small", 18.5, 11.5), ("altar", 11, 12), ("circle.large", 34, 11),
    *(("candles", x, y) for x, y in ((21, 14), (26, 14), (21, 17.5), (26, 17.5), (17, 7), (30, 7), (7, 10), (40, 10), (7, 17), (40, 16))),
    ("skull", 20, 15.5), ("bones", 28.5, 15), ("ribcage.2", 18.5, 16.5), ("skeleton", 30, 17), ("skull", 34.5, 15.5), ("bones", 12.5, 17.5), ("web.left", 6, 6), ("web.right", 41, 6),
]
# What is neither a piece nor flat: the wall behind the last of them, its gold, the blades, the ghosts
SCENERY = [("wall", 6, 4.75), ("gold.wide", 18.5, 10.25), ("blade", 22, 20.75), ("blade", 25, 20.75), ("ghost", 5, 27.25), ("ghost", 35, 11), ("wisp.2", 13, 26), ("wisp.3", 3, 31)]


def floor():
    """The tiles of its rooms: (x, y) -> which room."""
    tiles = {(x, y): room for room, x0, y0, x1, y1 in ROOMS for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    return {tile: room for tile, room in tiles.items() if tile not in BETWEEN_CELLS}


def walls():
    """The tiles around them, and on both sides of the great wall."""
    rooms = floor()
    around = {(x + dx, y + dy) for x, y in rooms for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(rooms)
    return {(x, y) for x, y in around if 0 <= x < WIDTH and 0 <= y < HEIGHT} | {(x, y) for x in (5, 42) for y in range(5)}


def shut():
    """Where nobody walks there though no piece says so, as [x, y, how many]:
    the dark around the rooms, the holes, and who waits."""
    rooms, around = floor(), walls()
    holes = {(x, y) for first, last in PITS for y in range(first, last + 1) for x in range(20, 28) if x not in STONES}
    taken = holes | {(x + n, y) for _, _, _, _, *boxes in WHO for x, y, many in boxes for n in range(many)}
    rows = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if (x, y) in taken or ((x, y) not in rooms and (x, y) not in around):
                if rows and rows[-1][1] == y and rows[-1][0] + rows[-1][2] == x:
                    rows[-1][2] += 1
                else:
                    rows.append([x, y, 1])
    return rows


# --- its pictures ---

def definitions(places):
    """The pictures as the manifest says them. places: key -> [x, y], the
    first frame of one that moves; an art dir without them has none."""
    out = []
    for key, item in PICTURES.items():
        wide, high, (across, down) = item["wide"], item["high"], item["foot"]
        x, y = places.get(key, (0, 0))
        mask = ["solid" if item["solid"] and row >= high - down else "empty" for row in range(high) for _ in range(wide)]
        if key == "buildings.castle":
            # The door, two tiles wide, and the steps before it
            for row in range(DOOR_ROW, GROUND[1] + GROUND[3]):
                for column in (DOOR - 1 - GROUND[0], DOOR - GROUND[0]):
                    mask[row * wide + column] = "door" if row == DOOR_ROW else "empty"
        out.append({"Kind": item["kind"], "Name": item["name"], "Key": key, "GroupKey": "Castle", "X": x, "Y": y, "Width": wide, "Height": high,
                    "FootprintWidth": across, "FootprintHeight": down, "PlacementLayer": item["layer"], "SupportsItems": item.get("holds", False), "Collision": mask})
    return out


def wall_sets(like, places):
    """The styles of its walls, as the manifest says one: `like` is another."""
    return [{**like, "Key": key, "Name": name, "OriginX": x * TILE, "OriginY": y * TILE, "TopColor": "#2f2f45", "FaceColor": "#565972"}
            for key, name in WALLS.items() for x, y in [places.get(key, (0, 0))]]


def frames(places):
    """Those that move, as `frames` of the manifest."""
    return {key: {"x": places[key][0], "y": places[key][1], "count": item["count"], "step": item["wide"] + 1, "ms": item["ms"]}
            for key, item in PICTURES.items() if item["count"] > 1}


def _across(key):
    """How many tiles wide it is in the atlas, all its frames and a free tile between two."""
    return (PICTURES[key]["count"] if key in PICTURES else 1) * (SIZES[key][0] + 1) - 1


def cells_of(key, x, y):
    wide, high = SIZES[key]
    return {(x + dx, y + dy) for dx in range(_across(key)) if (dx + 1) % (wide + 1) for dy in range(high)}


def cells(places):
    """The cells of the atlas they are drawn from."""
    return {cell for key, (x, y) in places.items() for cell in cells_of(key, x, y)}


def laid(busy, across, down, first=1):
    """Where each picture goes in an atlas whose cells `busy` are taken, a
    free cell around each, none above the row `first`: the largest first, as
    high as there is room. None when one has no place left."""
    rows, places = [0] * down, {}       # a bit for each cell that is taken
    for x, y in busy:
        rows[y] |= 1 << x
    for key in sorted(SIZES, key=lambda key: (-SIZES[key][1], -_across(key), key)):
        wide, high = _across(key), SIZES[key][1]
        at = None
        for y in range(first, down - high):
            taken = 0
            for row in rows[y - 1:y + high + 1]:
                taken |= row
            at = next((x for x in range(1, across - wide) if not taken >> (x - 1) & ((1 << (wide + 2)) - 1)), None)
            if at is not None:
                break
        if at is None:
            return None
        places[key] = [at, y]
        for cell_x, cell_y in cells_of(key, at, y):
            rows[cell_y] |= 1 << cell_x
    return places


def art_refused(places, taken, across, down):
    if not isinstance(places, dict) or set(places) != set(SIZES):
        return "an art dir packed without them, or with others: pack it again (art.py)"
    seen = set(taken)
    for key, at in places.items():
        if not (isinstance(at, list) and len(at) == 2 and all(type(n) is int for n in at)):
            return f"{key}: a place that is not two whole numbers"
        own = cells_of(key, *at)
        if any(not (0 <= x < across and 0 <= y < down) for x, y in own):
            return f"{key} is outside the atlas of {across} x {down} tiles"
        if own & seen:
            return f"{key} is over another picture"
        seen |= own
    return ""


# --- the world ---

def extend(world, tileset, frame, is_open=None):
    """frame(walls, x, y): the picture of a wall among others (houses.py).
    is_open: whether one goes there, what OPEN says when it is None."""
    is_open = OPEN if is_open is None else is_open
    world, chance = copy.deepcopy(world), random.Random(20261229)
    ids = iter(range(FIRST_ID, FIRST_ID + 100000))

    def put(map_id, key, x, y, z=0, rooted=False):
        blocks = z >= 0 and (key.startswith("wall:") or tileset.definitions[key].blocks_movement)
        world["Objects"].append({"Id": next(ids), "MapId": map_id, "DefinitionKey": key, "X": x, "Y": y, "Rotation": 0, "ZIndex": z,
                                 "BlocksMovement": blocks, **({"Rooted": True} if rooted else {})})

    def place(map_id, pieces):
        for name, x, y in pieces:
            put(map_id, f"castle.{name}", x, y, FLOOR if PICTURES[f"castle.{name}"]["layer"] == "Floor" else 0, rooted=map_id == COMMONS)

    x, y, width, height = GROUND
    world["Buildings"].append({"Id": BUILDING, "MapId": COMMONS, "InteriorMapId": DUNGEON, "PlotId": None, "Name": "Abandoned castle",
                               "Description": "Nobody has lived here for a long time.", "X": x, "Y": y, "Width": width, "Height": height,
                               "DoorX": DOOR - 1, "DoorY": DOOR_ROW, "SpriteKey": "buildings.castle", "VoiceMode": 0, "ForSale": False, "Price": 0})
    place(COMMONS, YARD_PIECES)
    if not is_open:
        place(COMMONS, barrier())
        commons = next(m for m in world["Maps"] if m["Id"] == COMMONS)
        commons["Shut"] = past(commons)

    studio = next(m for m in world["Maps"] if m["Id"] == 5)
    world["Maps"].append({**studio, "Id": DUNGEON, "Name": "Abandoned castle", "ParentBuildingId": BUILDING, "Width": WIDTH, "Height": HEIGHT, "SpawnX": MAT[0], "SpawnY": MAT[1],
                          "Closed": True, "Shut": shut(), "Base": "castle.void", "Light": LIGHT, **({} if is_open else {"Barred": True})})
    rooms, around = floor(), walls()
    for (x, y), room in sorted(rooms.items(), key=lambda item: (item[0][1], item[0][0])):
        put(DUNGEON, f"castle.floor.{room}{'.worn' if room == 'crypt' and chance.random() < 0.33 else ''}", x, y, -100)
        if (x, y - 1) in around and (x, y + 1) in rooms:
            put(DUNGEON, "castle.shade.under", x, y + 1, -60)
        if (x - 1, y) in around:
            put(DUNGEON, "castle.shade.beside", x, y, -60)
    for first, last in CARPETS:
        for y in range(first, last):
            for n, side in enumerate(("left", "middle", "right")):
                put(DUNGEON, f"castle.carpet.{side}", STONES[0] - 0.5 + n, y, -70)
    for first, last in PITS:
        for y in range(first, last + 1):
            for x in range(20, 28):
                put(DUNGEON, "castle.pit.edge" if y == first else "castle.pit", x, y, -50)
            for x in STONES:
                put(DUNGEON, "castle.floating" if (x + y) % 2 else "castle.floating.still", x, y, FLAT)
    for x, y in sorted(around, key=lambda at: (at[1], at[0])):
        style = chance.choices(list(WALLS), (4, 4, 1))[0]
        put(DUNGEON, f"wall:{style}:{frame(around, x, y)}", x, y, 10)
    for name, x, y in FLATS:
        put(DUNGEON, f"castle.{name}", x, y, FLAT)
    for name, x, y in SCENERY + [(name, x, y) for name, _, x, y, *_ in WHO]:
        put(DUNGEON, f"castle.{name}", x, y)
    place(DUNGEON, PIECES)
    return world


def refused(world, wider, scene, tileset):
    """What is wrong with a world extend() made, in words. scene: scene.py."""
    wrong = []
    for name in ("Buildings", "Objects", "Plots", "Maps"):
        after = {item["Id"]: item for item in wider[name]}
        if len(after) != len(wider[name]):
            wrong.append(f"two of its {name} have the same id")
        # But for what is shut past the barrier, looked at below
        as_it_was = lambda item: {key: value for key, value in (item or {}).items() if key != "Shut"}
        wrong += [f"{name} {item['Id']} of the village is not as it was" for item in world[name] if as_it_was(after.get(item["Id"])) != as_it_was(item)]
    if wrong:
        return wrong

    # Its ground is free, its yard too: nothing of the village is moved for it
    x, y, width, height = GROUND
    commons = next(m for m in wider["Maps"] if m["Id"] == COMMONS)
    if x + width > commons["Width"] or y + height < PICTURES["buildings.castle"]["high"]:
        wrong.append("it is cut by the edge of the map")
    own = {(x + dx, y + dy) for dx in range(width) for dy in range(height)} | {(column, row) for column in range(LEFT, RIGHT + 1) for row in range(YARD[1], FENCE + 1)}
    for item in world["Objects"]:
        if item["MapId"] == COMMONS and item["ZIndex"] > -100:
            wide, high = tileset.footprint(item["DefinitionKey"])
            if any((item["X"] + dx, item["Y"] + dy) in own for dx in range(wide) for dy in range(high)):
                wrong.append(f"{item['DefinitionKey']} stands there, at ({item['X']}, {item['Y']})")
    for what in (*(b for b in world["Buildings"] if b["MapId"] == COMMONS), *(p for p in world["Plots"] if p["MapId"] == COMMONS)):
        if any((what["X"] + dx, what["Y"] + dy) in own for dx in range(what["Width"]) for dy in range(what["Height"])):
            wrong.append(f"{what['Name']} is there")
    # The plan of the forest has its railings, and opens its door and its yard
    standing = {tuple(item) for item in (commons.get("Forest") or {}).get("standing", [])}
    if not standing.issuperset(fence()):
        wrong.append("the plan of the forest is not the one that has its railings (castle_plan.py)")
    closed = {(column + n, row) for column, row, many in (commons.get("Forest") or {}).get("shut", []) for n in range(many)}
    if closed & {(column, row) for column in (DOOR - 1, DOOR) for row in range(DOOR_ROW, FENCE + 1)}:
        wrong.append("the forest shuts the way to its door")
    if wrong:
        return wrong

    def walked(map_id, start, within):
        """The places one walks to from there, by quarters of a tile, on those
        tiles. Outside, past the barrier too: it alone has to stop who comes."""
        m = next(m for m in wider["Maps"] if m["Id"] == map_id)
        m = {key: value for key, value in m.items() if key != "Shut" or map_id != COMMONS}
        objects, buildings = ([item for item in wider[name] if item["MapId"] == map_id] for name in ("Objects", "Buildings"))
        collision, step = scene.CollisionMap(tileset, m, objects, buildings), 1 / scene.QUARTERS
        seen, left = {start}, [start] if collision.walkable(*start) else []
        while left:
            at = left.pop()
            for near in ((at[0] + step, at[1]), (at[0] - step, at[1]), (at[0], at[1] + step), (at[0], at[1] - step)):
                if near not in seen and within(*near) and collision.walkable(*near):
                    seen.add(near)
                    left.append(near)
        return seen, objects

    def away(seen, x, y, wide, high):
        return min(max(x - px, px - (x + wide - 1), 0) + max(y - py, py - (y + high - 1), 0) for px, py in seen)

    # From the way one walks to its door, and to all that is in its yard
    outside, objects = walked(COMMONS, (DOOR - 0.5, FENCE + 4), lambda px, _: px > LEFT - 14)
    if (DOOR - 1, DOOR_ROW) not in outside or (DOOR, DOOR_ROW) not in outside:
        wrong.append("one cannot walk to its door")
    # Or from where one comes into the village, up to the barrier and not past it
    come = set()
    if next(m for m in wider["Maps"] if m["Id"] == DUNGEON).get("Barred"):
        row, first, last = BARRIER
        come, _ = walked(COMMONS, (commons["SpawnX"], commons["SpawnY"]), lambda *_: True)
        if not any(first <= px <= last and row - 2 <= py < row for px, py in come):
            wrong.append("one cannot walk up to the barrier")
        if gone := [(px, py) for px, py in come if px >= PAST and py >= row]:
            wrong.append(f"one walks past the barrier, at {min(gone)}")
        if commons.get("Shut") != past(commons):
            wrong.append("what is past the barrier is not shut")
    ours = lambda item: item["Id"] >= FIRST_ID and item.get("Rooted")
    for item in filter(ours, objects):
        if away(outside | come, item["X"], item["Y"], *tileset.footprint(item["DefinitionKey"])) > 1:
            wrong.append(f"one cannot walk to {item['DefinitionKey']} at ({item['X']}, {item['Y']})")
    # And inside, from the mat to each of its rooms and to who waits there, never off their floor
    inside, _ = walked(DUNGEON, MAT, lambda *_: True)
    rooms, holes = floor(), {(column + n, row) for column, row, many in shut() for n in range(many)}
    under = {(int(px + 0.5), int(py + 0.5)) for px, py in inside}
    if not under <= set(rooms) - holes:
        wrong.append(f"one walks off the floor of the dungeon, at {min(under - (set(rooms) - holes))}")
    for name, room, _, _, *boxes in WHO:
        if away(inside, boxes[-1][0], boxes[0][1], boxes[-1][2], len(boxes)) > 1:
            wrong.append(f"one cannot walk to {name}")
        if any(rooms.get((x + n, y)) != room for x, y, many in boxes for n in range(many)):
            wrong.append(f"{name} is not in its room, {room}")
    return wrong
