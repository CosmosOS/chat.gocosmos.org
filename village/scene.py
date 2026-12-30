#!/usr/bin/env python3
"""Builds the scene the village engine draws, from a world and its tileset.

    scene.py <world.json> <tileset.json> [name]         the scene, on stdout

The engine (Valour's village runtime, see README.md) is given one "scene":
every map with its ground, objects, buildings, plots and portals, and the
local player. In Valour the server builds it from its database
(VillageWorldService.BuildSceneAsync). This is that function and the parts of
VillageCollisionService it needs, for a world kept as JSON in the shape of
Valour's bundled default (Database/Seeds/Villages/default-world-v1.json).

Kept apart from any server on purpose: the same functions answer "may this
member step on this tile" for the server positions go through (walk, at the
end, and live.py).

It also says what one may furnish with (catalog) and paint with (paint), and
what live.py needs to hold members to it (walk).

Not ported: brushes, and map chunks, which the bundled world does not use (a
world that has some is refused rather than walked through).

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import json
import sys
from collections import deque

TILESET = "exterior-tileset-0"     # the only tileset the collision rules know
WALL_FRAMES = 47
EMPTY, SOLID, DOOR = "empty", "solid", "door"
OUTDOOR, INTERIOR = 0, 1           # VillageMapType
AUTO_ROOM = 2                      # VillageVoiceMode: a room made on demand
# PlacementLayer: the depth a piece of furniture is drawn at. A rug lies under
# what stands, a surface piece on a desk or a table
LAYERS = {"Floor": -10, "Furniture": 0, "Surface": 5}

# VillageObjectGeometry: the ground an object stands on when its definition
# does not say. A tree is drawn upward from a small footprint.
FOOTPRINTS = {
    **dict.fromkeys(("small-tree", "small-tree.with-grass", "small-tree-planter",
                     "small-tree-planter.square"), (2, 1)),
    **dict.fromkeys(("trees.large-tree", "trees.large-tree.with-grass",
                     "trees.large-tree-planter", "large-tree-planter.square"), (3, 1)),
    "furniture.park-bench": (2, 1),
    "decor.stone-fountain": (2, 2),
    **dict.fromkeys(("garden.flowers.white", "garden.flowers.pink", "garden.flowers.red",
                     "garden.planter.white", "garden.planter.yellow", "garden.planter.pink"), (2, 1)),
    "commerce.market-stall": (2, 1),
    **dict.fromkeys(("buildings.house-medium", "buildings.house-medium.brown",
                     "buildings.house-medium.blue"), (8, 5)),
    "buildings.police-station.blue": (7, 5),
    "buildings.apartment-medium-brown": (6, 4),
    "buildings.apartment-small-brown": (6, 4),
    "buildings.apartment-tall-brown": (7, 5),
    "buildings.apartment-medium-grey": (6, 5),
}

# A member and a piece stand by quarters of a tile. A place is that of the
# first corner of a tile, as Valour's are, and may be 3.25
QUARTERS = 4
# The box a member stands on, in quarters from their place: under their token
FEET = (1, 1, 2, 2)

# What a piece that blocks stands on, which is all that blocks: key -> boxes
# of (x, y, width, height), in quarters of a tile from the first tile of its
# ground. Not Valour's, whose pieces block whole tiles. The widths were
# measured on LimeZu's pictures as Valour's manifest cuts them (the pixels
# drawn on the last rows, the trunk of a tree and not its grass), the depths
# read on them by eye: a picture does not say where the top of a desk ends. A
# base is within the tiles the piece blocked in Valour, so that what stood
# beside it still may, but for the amber sofa, drawn wider than its ground,
# and three bushes that blocked beside their picture
BASES = {
    **dict.fromkeys(("bathroom.cabinet.blue", "bathroom.cabinet.cream", "bathroom.laundry-basket", "bathroom.sink",
                     "bedroom.nightstand", "bedroom.nightstand.cream", "kitchen.fridge.cream", "kitchen.fridge.steel",
                     "living.cabinet.narrow", "living.chair.oak", "music.amplifier", "music.speaker", "office.bookcase.narrow",
                     "office.chair", "office.chair.blue.east", "office.chair.blue.north", "office.chair.blue.south",
                     "office.chair.blue.west", "office.chair.dark", "office.chair.gold", "office.chair.grey", "office.chair.light",
                     "office.chair.padded", "office.chair.rose", "office.chair.study", "office.desk.compact", "office.desk.left",
                     "office.ladder", "office.lectern", "office.lectern.badge", "office.locker", "studio.easel",
                     "studio.easel.landscape", "studio.easel.portrait", "studio.stool.linen", "studio.stool.oak"), ((0, 2, 4, 2),)),
    **dict.fromkeys(("bathroom.shelves", "bathroom.shelves.stocked", "bedroom.dresser", "kitchen.display", "living.bookcase",
                     "living.bookcase.wide", "living.console.birch", "living.console.oak", "living.sideboard",
                     "living.sideboard.oak", "music.keyboard", "office.bookcase.blue", "office.bookcase.red", "office.chalkboard"), ((0, 2, 8, 2),)),
    **dict.fromkeys(("bathroom.vanity", "bathroom.vanity.mirror", "bedroom.wardrobe.cream", "bedroom.wardrobe.open",
                     "commerce.market-stall", "decor.stove.oak", "kitchen.counter.birch", "kitchen.counter.oak",
                     "kitchen.counter.walnut", "living.coffee-table", "living.sofa.red", "studio.workbench.birch",
                     "studio.workbench.oak", "studio.workbench.paint"), ((0, 1, 8, 3),)),
    **dict.fromkeys(("bathroom.laundry", "kitchen.dishwasher", "living.ottoman.linen", "living.ottoman.oat", "living.vanity.birch",
                     "office.copier", "office.study-desk", "office.study-desk.books"), ((1, 1, 6, 3),)),
    **dict.fromkeys(("bathroom.toilet", "bathroom.washer", "kitchen.oven", "kitchen.oven.cooking", "living.armchair.linen",
                     "living.armchair.slate", "recreation.arcade.green", "recreation.arcade.red"), ((0, 1, 4, 3),)),
    **dict.fromkeys(("decor.floor-lamp.blue", "decor.floor-lamp.cream", "decor.floor-lamp.red", "decor.floor-lamp.tripod",
                     "music.guitar.acoustic", "music.guitar.electric", "music.microphone"), ((0, 3, 4, 1),)),
    **dict.fromkeys(("bathroom.bin", "decor.indoor-plant", "decor.plant.vine", "kitchen.barstool.blue", "kitchen.barstool.cream",
                     "kitchen.barstool.gold"), ((1, 2, 2, 2),)),
    **dict.fromkeys(("bedroom.bed.blue", "bedroom.bed.double.gold", "bedroom.bed.double.rose", "bedroom.bed.green",
                     "bedroom.bed.slate", "decor.stone-fountain"), ((0, 1, 8, 7),)),
    **dict.fromkeys(("living.table.birch", "living.table.oak", "office.desk.birch", "office.desk.oak", "office.desk.walnut"), ((1, 1, 10, 7),)),
    **dict.fromkeys(("living.cabinet.glass", "living.cabinet.oak", "office.bookcase.grey", "office.bookcase.tall"), ((0, 2, 7, 2),)),
    **dict.fromkeys(("decor.indoor-palm", "decor.indoor-tree", "music.piano-bench"), ((2, 2, 4, 2),)),
    **dict.fromkeys(("decor.plant.tall", "small-tree", "small-tree.with-grass"), ((3, 2, 2, 2),)),
    **dict.fromkeys(("garden.planter.pink", "garden.planter.white", "garden.planter.yellow"), ((0, 1, 8, 2),)),
    **dict.fromkeys(("living.armchair.gold", "living.armchair.padded.linen", "living.armchair.rose"), ((2, 1, 4, 3),)),
    **dict.fromkeys(("living.vanity.oak", "music.piano.cream", "music.piano.oak"), ((0, 1, 7, 3),)),
    **dict.fromkeys(("office.desk.right", "office.globe", "studio.plant.bonsai"), ((0, 2, 3, 2),)),
    **dict.fromkeys(("bedroom.bed.single.blue", "bedroom.bed.single.sage"), ((0, 5, 4, 7),)),
    **dict.fromkeys(("bushes.bush-arch-small", "bushes.bush-arch-tall.tall"), ((-4, 2, 4, 2), (4, 2, 4, 2))),
    **dict.fromkeys(("furniture.park-bench", "living.cabinet.display"), ((1, 2, 6, 2),)),
    **dict.fromkeys(("living.sofa.linen", "living.sofa.slate"), ((0, 1, 12, 3),)),
    **dict.fromkeys(("living.table.round.birch", "living.table.round.oak"), ((1, 0, 6, 4),)),
    **dict.fromkeys(("recreation.pool-table", "recreation.table-tennis"), ((2, 2, 8, 10),)),
    **dict.fromkeys(("trees.large-tree", "trees.large-tree.with-grass"), ((5, 2, 2, 2),)),
    "bedroom.bunk-bed": ((0, 7, 8, 5),),
    "bedroom.crib.oak": ((1, 4, 6, 4),),
    "bushes.bush-arch-medium.medium": ((-6, 2, 4, 2), (6, 2, 4, 2)),
    "large-tree-planter.square": ((2, -4, 8, 6),),
    "living.coffee-table.square": ((0, 0, 8, 4),),
    "living.sofa.amber": ((-2, 1, 12, 3),),
    "music.drums": ((1, 4, 9, 4),),
    "music.harp": ((1, 2, 5, 2),),
    "music.piano.grand": ((0, 2, 7, 6),),
    "office.fire-extinguisher": ((1, 3, 2, 1),),
    "office.presentation-screen": ((0, 3, 20, 1),),
    "office.table.conference": ((2, 2, 15, 6),),
    "small-tree-planter": ((1, -4, 6, 6),),
    "small-tree-planter.square": ((0, -4, 8, 6),),
    "trees.large-tree-planter": ((3, -4, 6, 6),),
    **dict.fromkeys(("decor.fishtank.orange", "decor.fishtank.red"), ((1, 2, 6, 2),)),
    # Those of the forest, read the same way (forest_pictures.py)
    **dict.fromkeys(("forest.oak.wide", "forest.oak.wide.blue", "forest.oak.wide.orange", "forest.oak.wide.gold", "forest.oak.low",
                     "forest.oak.low.blue", "forest.oak.low.orange", "forest.oak.round", "forest.oak.round.blue", "forest.oak.round.orange",
                     "forest.oak.round.gold", "forest.beech", "forest.beech.blue", "forest.beech.orange", "forest.beech.gold", "forest.beech.tall",
                     "forest.beech.tall.blue", "forest.beech.tall.orange", "forest.tree.birdhouse"), ((6, 1, 4, 2),)),
    **dict.fromkeys(("forest.hazel", "forest.hazel.blue"), ((7, 1, 2, 2),)),
    "forest.hawthorn": ((8, 1, 4, 2),),
    **dict.fromkeys(("forest.maple", "forest.maple.orange", "forest.dead"), ((4, 1, 3, 2),)),
    **dict.fromkeys(("forest.elder", "forest.elder.blue"), ((6, 1, 6, 2),)),
    **dict.fromkeys(("forest.pine", "forest.pine.blue", "forest.pine.tall", "forest.pine.tall.blue", "forest.pine.small",
                     "forest.pine.small.blue"), ((3, 1, 2, 2),)),
    **dict.fromkeys(("forest.sapling", "forest.sapling.orange"), ((3, 2, 2, 2),)),
    **dict.fromkeys(("forest.bush", "forest.bush.blue", "forest.bush.orange", "forest.bush.low", "forest.fishing"), ((2, 2, 4, 2),)),
    "forest.dead.small": ((3, 1, 3, 2),),
    **dict.fromkeys(("forest.mushrooms.brown", "forest.mushrooms.red"), ((1, 2, 3, 2),)),
    **dict.fromkeys(("forest.rock", "forest.rock.flat", "forest.backpack.red", "forest.backpack.blue"), ((0, 2, 4, 2),)),
    "forest.stump": ((2, 2, 5, 2),),
    "forest.log.pile": ((1, 1, 6, 2),),
    "forest.log.bench": ((1, 2, 6, 2),),
    "forest.log.bench.long": ((2, 2, 9, 2),),
    "forest.picnic.table": ((0, 2, 12, 6),),
    **dict.fromkeys(("forest.tent.blue", "forest.tent.green", "forest.tent.cream"), ((0, 2, 16, 6),)),
    "forest.board": ((1, 3, 6, 1),),
    "forest.camp.sign": ((5, 2, 2, 1), (20, 2, 2, 1)),
    "forest.crate.fish": ((0, 2, 7, 2),),
    "forest.treehouse": ((6, 1, 20, 5),),
    "forest.statue.angel": ((4, 1, 11, 7),),
    **dict.fromkeys(("forest.statue.bear", "forest.pillar.broken", "forest.menhir.tall", "forest.menhir.leaning", "forest.menhir.broad",
                     "forest.pillar.ivy"), ((1, 1, 6, 3),)),
    "forest.pillar.leaning": ((2, 1, 5, 3),),
    "forest.campfire": ((0, 1, 4, 3),),
    "forest.campfire.pot": ((2, 1, 8, 3),),
    "forest.lantern.stump": ((4, 2, 4, 2),),
    "forest.log.mossy": ((0, 2, 11, 2),),
    "forest.menhir.split": ((0, 1, 8, 3),),
    "forest.arch.stone": ((0, 1, 4, 3), (12, 1, 4, 3)),
    "forest.boulder": ((1, 1, 14, 7),),
    "forest.signpost": ((1, 2, 2, 2),),
    "forest.tree.lanterns": ((10, 5, 6, 2),),
    "forest.tree.old": ((6, 1, 5, 2),),
    "forest.house.mushroom": ((4, 1, 16, 6),),
    "forest.fountain.dry": ((1, 1, 14, 10),),
    # Those of the cinema (cinema_pictures.py)
    "cinema.seat": ((0, 2, 4, 2),),
    "cinema.projector": ((1, 2, 2, 2),),
    "cinema.popcorn": ((0, 1, 8, 3),),
    "cinema.ropes": ((0, 2, 12, 1),),
    # Those of the castle (castle_pictures.py)
    **dict.fromkeys(("castle.rail", "castle.post", "castle.tomb.1", "castle.tomb.2", "castle.tomb.3", "castle.tomb.4", "castle.tomb.5",
                     "castle.tomb.6", "castle.grave.heap"), ((0, 2, 4, 2),)),
    **dict.fromkeys(("castle.tomb.cross.2", "castle.tomb.cross.3", "castle.tomb.cross.4", "castle.tomb.marble.1", "castle.pillar.fallen"), ((2, 2, 4, 2),)),
    **dict.fromkeys(("castle.tomb.marble.2", "castle.pillar", "castle.cauldron", "castle.cage", "castle.cage.doll"), ((1, 2, 6, 2),)),
    **dict.fromkeys(("castle.coffin.stone", "castle.coffin.skeleton", "castle.coffin.bones", "castle.coffin.marble.1",
                     "castle.coffin.marble.2"), ((1, 2, 6, 6),)),
    **dict.fromkeys(("castle.rail.side", "castle.sign.danger", "castle.incense"), ((1, 2, 2, 2),)),
    **dict.fromkeys(("castle.fountain", "castle.coffin.empty.1", "castle.coffin.empty.2"), ((1, 2, 10, 6),)),
    **dict.fromkeys(("castle.deadtree.1", "castle.deadtree.2", "castle.deadtree.3"), ((2, 2, 3, 2),)),
    **dict.fromkeys(("castle.shelf.narrow", "castle.book", "castle.drawers.broken"), ((1, 1, 6, 2),)),
    **dict.fromkeys(("castle.cross.wood.large", "castle.sign.stop"), ((2, 2, 1, 2),)),
    **dict.fromkeys(("castle.shelf.broken", "castle.bars"), ((0, 2, 12, 2),)),
    **dict.fromkeys(("castle.coffin.open", "castle.coffin.shut"), ((2, 1, 5, 6),)),
    "castle.gate": ((0, 1, 3, 3), (13, 1, 3, 3)),
    "castle.chapel": ((0, 4, 20, 8),),
    "castle.candles": ((0, 2, 3, 2),),
    "castle.deadtree.big": ((5, 2, 7, 2),),
    "castle.tomb.cross.1": ((3, 2, 2, 2),),
    "castle.cross.wood": ((2, 1, 1, 2),),
    "castle.sign.out": ((3, 2, 2, 2), (12, 2, 2, 2)),
    "castle.pillar.broken": ((1, 2, 5, 2),),
    "castle.fire": ((1, -1, 7, 3),),
    "castle.shelf": ((0, 1, 12, 2),),
    "castle.shelf.haunted": ((1, 1, 18, 2),),
    "castle.table": ((0, 1, 9, 5),),
    "castle.clock": ((0, 0, 4, 2),),
    "castle.wreck.1": ((0, 0, 14, 2), (6, 2, 6, 6)),
    "castle.wreck.2": ((0, -1, 13, 3), (0, 2, 9, 4), (9, 2, 5, 2), (2, 6, 5, 2)),
    "castle.bars.broken": ((0, 2, 8, 2),),
    "castle.jail-bed": ((0, 0, 4, 7),),
    "castle.altar": ((1, 1, 11, 9),),
    "castle.coffin.ajar": ((2, 1, 7, 6),),
    "castle.gold": ((0, 2, 16, 2),),
}

# What one can sit on: key -> (lift, behind, places). Valour's manifest has
# nothing of the kind, so this was read on LimeZu's pictures as it cuts them,
# with a member's token drawn on each. `lift` is how far above the ground
# they sit, in tiles; `behind`, whether the seat is seen from its back and
# drawn over them; `places`, where on its ground, in tiles from its left, one
# for each tile when it is None
SEATS = {
    "furniture.park-bench": (0.2, False, None),
    **dict.fromkeys(("living.sofa.red", "living.sofa.amber", "living.sofa.linen", "living.sofa.slate",
                     "living.armchair.linen", "living.armchair.slate"), (0.2, False, None)),
    # Two tiles of ground for one person
    **dict.fromkeys(("living.armchair.gold", "living.armchair.padded.linen", "living.armchair.rose"), (0.25, False, (0.5,))),
    **dict.fromkeys(("living.chair.oak", "office.chair", "office.chair.light", "office.chair.dark", "office.chair.study",
                     "office.chair.padded", "office.chair.blue.south", "office.chair.blue.east",
                     "office.chair.blue.west"), (0.3, False, None)),
    "office.chair.grey": (0.35, True, None),
    **dict.fromkeys(("office.chair.blue.north", "office.chair.gold", "office.chair.rose"), (0.5, True, None)),
    **dict.fromkeys(("kitchen.barstool.blue", "kitchen.barstool.cream", "kitchen.barstool.gold"), (0.5, False, None)),
    **dict.fromkeys(("studio.stool.linen", "studio.stool.oak"), (0.35, False, None)),
    **dict.fromkeys(("music.piano-bench", "living.ottoman.linen", "living.ottoman.oat"), (0.35, False, (0.5,))),
    "forest.log.bench": (0.3, False, (0.5,)), "forest.log.bench.long": (0.3, False, (0.5, 1.5)),
    # Its back is high: any lower, only the top of who sits there shows
    "cinema.seat": (0.85, True, None),
}

# What one can do with the others: how a key begins -> (the button, what is
# then read above the member, None for nothing). The first that fits. A piece
# that is in neither list can only be moved and removed
ACTS = (
    ("music.piano", "Play", "plays the piano"), ("music.keyboard", "Play", "plays the keyboard"),
    ("music.guitar", "Play", "plays the guitar"), ("music.harp", "Play", "plays the harp"),
    ("music.drums", "Play", "plays the drums"), ("music.microphone", "Sing", "sings"),
    ("recreation.arcade", "Play", "plays the arcade machine"), ("recreation.pool-table", "Play", "plays pool"),
    ("recreation.table-tennis", "Play", "plays table tennis"),
    ("kitchen.coffee", "Have a coffee", "has a coffee"), ("kitchen.glass", "Drink", "has a drink"),
    ("kitchen.plate.salad", "Eat", "eats a salad"), ("kitchen.plate.sandwich", "Eat", "eats a sandwich"),
    ("kitchen.display", "Eat", "picks a pastry"), ("decor.fruit-basket", "Eat", "eats some fruit"),
    ("kitchen.fridge", "Open", "looks in the fridge"),
    *((key, "Cook", "is cooking") for key in ("kitchen.oven", "kitchen.microwave", "kitchen.rice-cooker", "kitchen.mixer",
                                              "kitchen.blender", "kitchen.cutting-board")),
    ("living.bookcase", "Read", "reads a book"), ("office.bookcase", "Read", "reads a book"),
    ("office.study-desk", "Read", "reads a book"), ("office.monitor", "Type", "types on the computer"),
    ("office.globe", "Spin", "spins the globe"), ("office.chalkboard", "Write", "writes on the board"),
    ("office.presentation-screen", "Watch", "watches the screen"), ("office.lectern", "Speak", "takes the floor"),
    ("office.copier", "Read", "reads the information kiosk"),
    ("studio.easel", "Paint", "is painting"), ("studio.workbench", "Work", "works at the bench"),
    ("bedroom.bed", "Rest", "takes a nap"), ("bedroom.bunk-bed", "Rest", "takes a nap"),
    ("bathroom.sink", "Wash", "washes their hands"), ("bathroom.vanity", "Wash", "washes their hands"),
    ("bathroom.laundry", "Wash", "does the laundry"), ("bathroom.washer", "Wash", "does the laundry"),
    ("decor.stone-fountain", "Toss a coin", "tosses a coin in the fountain"),
    ("civic.stone-fountain", "Toss a coin", "tosses a coin in the fountain"),
    ("decor.stove", "Warm up", "warms up by the stove"), ("decor.fishtank", "Watch", "watches the fish"),
    ("garden.flowers", "Smell", "smells the flowers"), ("garden.planter", "Smell", "smells the flowers"),
    ("commerce.market-stall", "Browse", "browses the stall"),
    ("forest.mushrooms.brown", "Pick one", "picks a mushroom"), ("forest.mushrooms.red", "Pick one", "picks a mushroom, a red one"),
    ("forest.picnic.table", "Have a bite", "has a picnic"), ("forest.tent", "Rest", "takes a nap in the tent"),
    ("forest.backpack", "Look inside", "looks for a snack in the backpack"), ("forest.board", "Read", "reads the notice board"),
    ("forest.signpost", "Read", "reads the signpost"), ("forest.treehouse", "Climb up", "climbs up to the tree house"),
    ("forest.statue.bear", "Pet", "pets the moss bear"), ("forest.campfire.pot", "Taste", "tastes the soup"),
    ("forest.campfire", "Warm up", "warms up by the fire"), ("forest.fishing", "Fish", "is fishing"),
    ("forest.tree.old", "Listen", None), ("forest.tree.lanterns", "Make a wish", "makes a wish under the lanterns"),
    ("forest.house.mushroom", "Knock", "knocks at the mushroom's door"),
    ("cinema.popcorn", "Have some popcorn", "has some popcorn"), ("cinema.projector", "Look", "looks into the projector"),
)


def field(item, name, default=None):
    """A field of the manifest, which is read in either capitalisation."""
    if name in item:
        return item[name]
    return item.get(name[0].lower() + name[1:], default)


def number(item, name, default=0):
    value = field(item, name)
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def state_of(cell):
    """VillageCollisionState: a cell of a definition's mask, as a state name."""
    if cell is True:
        return SOLID
    if cell is False or cell is None:
        return EMPTY
    if isinstance(cell, (int, float)):
        return EMPTY if cell == 0 else SOLID
    if not isinstance(cell, str):
        return SOLID
    name = cell.strip().lower()
    if name in ("", "false", "0", "none"):
        return EMPTY
    if name in ("true", "1", "blocked"):
        return SOLID
    return name


def blocks(state):
    """A state nobody defined blocks, so a new one cannot be walked through."""
    return state not in (EMPTY, DOOR)


class Definition:
    """What the manifest says of one sprite or tile."""

    def __init__(self, item):
        self.key = field(item, "Key")
        self.name = field(item, "Name") or self.key
        self.kind = field(item, "Kind") or "Tile"
        self.width = max(1, number(item, "Width"))
        self.height = max(1, number(item, "Height"))
        self.states = [state_of(cell) for cell in field(item, "Collision")]
        self.footprint_width = number(item, "FootprintWidth")
        self.footprint_height = number(item, "FootprintHeight")
        self.x, self.y = number(item, "X"), number(item, "Y")
        layer = field(item, "PlacementLayer")
        self.layer = layer if layer in LAYERS else "Furniture"
        self.supports_items = field(item, "SupportsItems") is True

    @property
    def blocks_movement(self):
        return any(blocks(state) for state in self.states)


class Tileset:
    def __init__(self, manifest):
        if manifest.get("format") != "valour.tileset" or manifest.get("version") != 1:
            raise ValueError("not a version 1 valour.tileset manifest")
        self.definitions = {}
        for item in manifest.get("definitions") or []:
            usable = (isinstance(field(item, "Key"), str) and field(item, "Key")
                      and isinstance(field(item, "Width"), int) and isinstance(field(item, "Height"), int)
                      and isinstance(field(item, "Collision"), list))
            if usable:
                self.definitions[field(item, "Key")] = Definition(item)
        self.wall_sets = [wall_set(item) for item in manifest.get("wallSets") or []
                          if valid_wall_key(field(item, "Key"))]
        self.wall_sets.sort(key=lambda w: w["name"])
        # The grounds one may paint, and the tiles each is drawn with: which
        # one where two grounds meet is the engine's to pick (web/paint.js)
        self.terrains = [{"key": field(item, "Key"), "name": field(item, "Name") or field(item, "Key"),
                          "priority": number(item, "Priority")}
                         for item in manifest.get("terrains") or [] if isinstance(field(item, "Key"), str) and field(item, "Key")]
        self.terrain_tiles = [
            {"key": field(item, "Key"), "x": number(item, "X"), "y": number(item, "Y"),
             **{name[0].lower() + name[1:]: field(item, name) or "" for name in ("TerrainKey", "TerrainRole", "TerrainDirection", "TerrainAgainst")},
             "terrainWeight": max(1, number(item, "TerrainWeight", 1))}
            for item in manifest.get("definitions") or [] if field(item, "TerrainKey") and field(item, "Key") in self.definitions]
        self.image = manifest.get("image") or ""
        self.tile_size = manifest.get("tileSize") or 16
        # Whose artwork the picture is. Only when there is a picture: a
        # village of plain shapes shows nobody's art
        self.credits = [{"name": c.get("name") or "", "author": c.get("author") or "", "url": c.get("url") or ""}
                        for c in manifest.get("credits") or [] if isinstance(c, dict)] if manifest.get("image") else []

    def get(self, tileset_key, key):
        """A definition, for a map that uses the tileset these rules are for."""
        return self.definitions.get(key) if tileset_key == TILESET and key else None

    def footprint(self, key):
        return footprint(key, self.definitions.get(key))


def footprint(key, definition):
    """The ground an object occupies, which can be less than its drawing."""
    if definition and definition.footprint_width > 0 and definition.footprint_height > 0:
        return (min(max(definition.footprint_width, 1), definition.width),
                min(max(definition.footprint_height, 1), definition.height))
    return FOOTPRINTS.get(key, (1, 1))


def solid_cells(key, definition):
    """The cells an object that blocks takes, counted from its place: those
    of its mask, drawn up from the bottom of its ground, or its whole ground
    when it has none. They can be above that ground: a tree in a planter
    blocks two rows and stands on one."""
    width, height = footprint(key, definition)
    if not (definition and definition.blocks_movement):
        return [(x, y) for y in range(height) for x in range(width)]
    top = max(1, height) - definition.height
    return [(index % definition.width, top + index // definition.width)
            for index in range(min(len(definition.states), definition.width * definition.height))
            if blocks(definition.states[index])]


def base(key, definition):
    """What a piece stands on, as boxes in quarters of a tile from the first
    tile of its ground: its base, or its whole ground for one that does not
    block (a rug, flowers, what goes on a desk)."""
    if key in BASES:
        return [list(box) for box in BASES[key]]
    width, height = footprint(key, definition)
    return [[0, 0, QUARTERS * width, QUARTERS * height]]


def solid(definition):
    """Whether a piece blocks, once it is placed."""
    return definition.layer == "Furniture" and definition.blocks_movement


def bases_refused(tileset):
    """What BASES says that this manifest does not bear out."""
    pieces = furniture(tileset)
    wrong = [f"{key} blocks and has no base" for key, d in pieces.items() if solid(d) and key not in BASES]
    for key, boxes in BASES.items():
        if key not in pieces or not solid(pieces[key]):
            wrong.append(f"{key} is no piece that blocks")
            continue
        d = pieces[key]
        width, height = footprint(key, d)
        # The picture is drawn on the middle of its ground, up from its bottom
        left, bottom = QUARTERS * (width - d.width) / 2, QUARTERS * height
        if not boxes or any(w < 1 or h < 1 or x < left or x + w > left + QUARTERS * d.width
                            or y < bottom - QUARTERS * d.height or y + h > bottom for x, y, w, h in boxes):
            wrong.append(f"the base of {key} is not under its picture")
    return sorted(wrong)


# GetCatalogCategory, by how a key begins. Bushes are Valour's "Decor"
CATEGORIES = (("office.", "Office"), ("living.", "Living room"), ("bedroom.", "Bedroom"), ("kitchen.", "Kitchen"),
              ("bathroom.", "Bathroom"), ("studio.", "Studio"), ("music.", "Music"), ("recreation.", "Recreation"),
              ("furniture.", "Furniture"), ("forest.", "Forest"), ("castle.", "Castle"), ("garden.", "Nature"), ("bushes.", "Nature"), ("commerce.", "Activities"))


def category(key):
    for start, name in CATEGORIES:
        if key.startswith(start):
            return name
    return "Nature" if "tree" in key else "Decor"


def seat(key, definition):
    """Where one sits on that piece, or None: how the page draws it."""
    if key not in SEATS:
        return None
    lift, behind, places = SEATS[key]
    return {"lift": lift, "behind": behind, "places": list(places or range(footprint(key, definition)[0]))}


def act(key):
    """What one does with that piece, or None. One sits on a seat."""
    if key in SEATS:
        return None
    return next(({"label": label, "said": said} for start, label, said in ACTS if key.startswith(start)), None)


def uses_refused(tileset):
    """What SEATS and ACTS say that this manifest does not bear out."""
    pieces = furniture(tileset)
    wrong = [f"{key} is no piece" for key in SEATS if key not in pieces]
    for key in SEATS.keys() & pieces.keys():
        width, height = footprint(key, pieces[key])
        if height != 1 or not all(0 <= place <= width - 1 for place in seat(key, pieces[key])["places"]):
            wrong.append(f"{key} has a ground of {width} x {height}")
        if pieces[key].layer != "Furniture":
            wrong.append(f"{key} does not stand on the floor")
    return sorted(wrong) + [f"nothing begins with {start}" for start, _, _ in ACTS if not any(key.startswith(start) for key in pieces)]


def furniture(tileset):
    """The pieces one may furnish with, by key: every sprite but the
    buildings, which are places and not pieces."""
    return {key: d for key, d in tileset.definitions.items()
            if d.kind == "Sprite" and not key.lower().startswith("buildings.") and DOOR not in d.states}


def is_furniture(item, pieces):
    """Whether an object of the world is a piece one may move or remove: not
    the ground (-100 and under), nor a wall, which is in no catalog."""
    return item["DefinitionKey"] in pieces and item["ZIndex"] in LAYERS.values()


def catalog(tileset):
    """The same for the page, as the engine reads them (buildCatalog)."""
    items = []
    for key, d in furniture(tileset).items():
        width, height = footprint(key, d)
        items.append({"kind": d.kind, "name": d.name, "key": key, "category": category(key),
                      "x": d.x, "y": d.y, "width": d.width, "height": d.height,
                      "placementLayer": d.layer, "supportsItems": d.supports_items,
                      "footprintWidth": width, "footprintHeight": height,
                      "blocksMovement": solid(d), "base": base(key, d) if key in BASES else None,
                      "seat": seat(key, d), "act": act(key)})
    return sorted(items, key=lambda item: (item["category"], item["name"], item["key"]))


def valid_wall_key(key):
    return (isinstance(key, str) and 0 < len(key) <= 64 and bool(key.strip())
            and all(c.isascii() and (c.isalnum() or c in ".-_") for c in key))


def wall_set(item):
    preview = number(item, "PreviewFrame", -1)
    return {
        "layout": "RoomBuilder" if field(item, "Layout") == "RoomBuilder" else "Blob47",
        "key": field(item, "Key"),
        "name": field(item, "Name") or field(item, "Key"),
        "imageUrl": field(item, "Image") or "",
        "tileSize": max(1, number(item, "TileSize")),
        "originX": max(0, number(item, "OriginX")),
        "originY": max(0, number(item, "OriginY")),
        "columns": max(1, number(item, "Columns")),
        "rows": max(1, number(item, "Rows")),
        "frameCount": WALL_FRAMES,
        "previewFrame": preview if 0 <= preview < WALL_FRAMES else 46,
        "topColor": field(item, "TopColor") or "#c9d5cf",
        "faceColor": field(item, "FaceColor") or "#758782",
    }


def wall_style(key):
    """The style of a wall, by its key ("wall:modern.cream:12"), or None for
    what is no wall."""
    start, _, rest = key.partition(":")
    style, _, frame = rest.rpartition(":")
    return style if start == "wall" and frame.isdigit() and valid_wall_key(style) else None


def paint(tileset):
    """What one may paint the ground with, for the page: `grounds`, each with
    the tile it is shown by, and what the engine's own rule picks the tiles
    from (`terrains`, `tiles`). The walls are the scene's buildWallSets."""
    shown = {}
    for tile in tileset.terrain_tiles:
        best = shown.get(tile["terrainKey"])
        if tile["terrainRole"] == "Base" and (best is None or tile["terrainWeight"] > best["terrainWeight"]):
            shown[tile["terrainKey"]] = tile
    return {"grounds": [{"key": t["key"], "name": t["name"], "tile": shown[t["key"]]["key"], "x": shown[t["key"]]["x"], "y": shown[t["key"]]["y"]}
                        for t in tileset.terrains if t["key"] in shown],
            "terrains": tileset.terrains, "tiles": tileset.terrain_tiles}


def paint_refused(tileset):
    """What would make a painted ground more than a picture, in words: live.py
    takes every ground for one that can be walked on."""
    known = {terrain["key"] for terrain in tileset.terrains}
    grounds = {ground["key"] for ground in paint(tileset)["grounds"]}
    wrong = [f"{key} has no tile of its own" for key in sorted(known - grounds)]
    for tile in tileset.terrain_tiles:
        d = tileset.definitions[tile["key"]]
        if d.blocks_movement or (d.width, d.height) != (1, 1):
            wrong.append(f"{tile['key']} is not one tile to walk on")
        if tile["terrainKey"] not in known:
            wrong.append(f"{tile['key']} is of no ground")
    return wrong


def building_cells(definition, width, height):
    """The cells of a building's footprint that block, from the bottom rows of
    its sprite's mask. A building without a known sprite blocks all of it."""
    cells = []
    for y in range(height):
        for x in range(width):
            row = y + (definition.height if definition else height) - height
            index = row * (definition.width if definition else width) + x
            if (definition is None or x >= definition.width or row < 0
                    or index >= len(definition.states) or blocks(definition.states[index])):
                cells.append((x, y))
    return cells


def door_offsets(definition, width, height):
    """Where the doors of a sprite fall inside a footprint of that size."""
    if definition is None:
        return []
    origin_y = max(1, height) - definition.height
    doors = []
    for index in range(min(len(definition.states), definition.width * definition.height)):
        if definition.states[index] != DOOR:
            continue
        x, y = index % definition.width, origin_y + index // definition.width
        if 0 <= x < width and 0 <= y < height:
            doors.append((x, y))
    return doors


def facade_cells(definition, width, height):
    """The cells of a building's ground that its mask leaves free on the rows
    of its doors, and above them. They block here.

    Not Valour's, which lets a member walk there. A door is drawn on the
    front wall, so its rows are that wall's: what the mask leaves free beside
    it is inside the wall, where the building's picture hides whoever stands.
    The medium house has ten such cells, around its door and under its
    windows. The ground in front of the wall, a porch and its steps, starts
    on the row below."""
    doors = set(door_offsets(definition, width, height))
    if not doors:
        return []
    blocked = set(building_cells(definition, width, height))
    return [(x, y) for y in range(max(y for _, y in doors) + 1) for x in range(width)
            if (x, y) not in blocked and (x, y) not in doors]


def front_row(definition, width, height):
    """The first row of a building's ground, counted from its top, that has a
    cell to stand on: a porch, a step. A door is not one, it leads in.
    `height` for a building whose ground all blocks.

    Not Valour's. The engine draws whatever stands in the order of the bottom
    of its ground, a building included, so a member on the porch of a house
    was drawn before the house and hidden by it. A building is given this row
    as its depth instead (build.py, "a building is drawn behind who stands on
    its ground")."""
    blocked = set(building_cells(definition, width, height)) | set(facade_cells(definition, width, height))
    doors = set(door_offsets(definition, width, height))
    for y in range(height):
        if any((x, y) not in blocked and (x, y) not in doors for x in range(width)):
            return y
    return height


def front_y(tileset, tileset_key, building):
    """The row of the map from which whoever stands is in front of a building
    (see front_row). Never its first row: a member on the row above the
    building is behind it."""
    sprite = tileset.get(tileset_key, building.get("SpriteKey") or "")
    return building["Y"] + max(1, front_row(sprite, building["Width"], building["Height"]))


class CollisionMap:
    """Where a member can stand on one map (VillageCollisionMap.Build): not
    on a tile that is `fixed` (a building, a wall), nor on the base of a piece
    (`bases`, in quarters of a tile)."""

    def __init__(self, tileset, world_map, objects, buildings):
        self.width, self.height = world_map["Width"], world_map["Height"]
        self.fixed, self.bases = set(), set()
        self.facades = set()    # among the fixed, the cells facade_cells adds to Valour's
        own = world_map.get("TilesetKey")
        # A map on another tileset has no masks: its objects block their footprint
        definitions = tileset.definitions if own == TILESET else {}
        for item in objects:
            if not item.get("BlocksMovement"):
                continue
            key = item["DefinitionKey"]
            definition = definitions.get(key)
            width, height = footprint(key, definition)
            if key.lower().startswith("buildings."):
                for x, y in building_cells(definition, width, height):
                    self.fixed.add((item["X"] + x, item["Y"] + y))
                self.facades.update((item["X"] + x, item["Y"] + y) for x, y in facade_cells(definition, width, height))
            elif definition and key in BASES:
                self.bases.update((QUARTERS * item["X"] + x + dx, QUARTERS * item["Y"] + y + dy)
                                  for x, y, w, h in BASES[key] for dx in range(w) for dy in range(h))
            else:
                self.fixed.update((item["X"] + x, item["Y"] + y) for x, y in solid_cells(key, definition))
        for building in buildings:
            definition = definitions.get(building.get("SpriteKey") or "")
            for x, y in building_cells(definition, building["Width"], building["Height"]):
                self.fixed.add((building["X"] + x, building["Y"] + y))
            self.facades.update((building["X"] + x, building["Y"] + y)
                                for x, y in facade_cells(definition, building["Width"], building["Height"]))
            for x, y in entrances(tileset, own, building)[0]:
                self.fixed.discard((x, y))
        # The thicket, the water and what stands in the forest (forest.py)
        self.fixed.update((x + dx, y) for x, y, many in shut_by_forest(world_map) for dx in range(many))
        # After the doors: a door of one building is never a wall of another
        doors = {door for b in buildings for door in entrances(tileset, own, b)[0]}
        self.facades -= doors
        self.fixed |= self.facades
        self.bases = {(x, y) for x, y in self.bases if (x // QUARTERS, y // QUARTERS) not in doors}

    def blocks(self, x, y):
        """Whether that quarter of a tile blocks, or is off the map."""
        return (not (0 <= x < QUARTERS * self.width and 0 <= y < QUARTERS * self.height)
                or (x, y) in self.bases or (x // QUARTERS, y // QUARTERS) in self.fixed)

    def walkable(self, x, y):
        """Whether one can stand at that place: nothing under their feet."""
        left, top, width, height = FEET
        return not any(self.blocks(round(QUARTERS * x) + left + dx, round(QUARTERS * y) + top + dy)
                       for dx in range(width) for dy in range(height))

    def way(self, x, y, dx, dy):
        """Whether one can walk from a place to the next tile, that way."""
        return all(self.walkable(x + dx * n / QUARTERS, y + dy * n / QUARTERS) for n in range(1, QUARTERS + 1))


def shut_by_forest(world_map):
    """Where nobody walks in the forest of a map, as [x, y, how many tiles].
    Or in one that says so itself: around the rooms of the castle, in its
    holes, and outside past its barrier."""
    return (world_map.get("Forest") or {}).get("shut", []) + world_map.get("Shut", [])


def entrances(tileset, tileset_key, building):
    """A building's door tiles on its map, and the one an exit leads back to:
    the lowest, then the nearest to the middle."""
    offsets = door_offsets(tileset.get(tileset_key, building.get("SpriteKey") or ""),
                           building["Width"], building["Height"])
    if not offsets:
        legacy = (building["DoorX"], building["DoorY"])
        return [legacy], legacy
    doors = [(building["X"] + x, building["Y"] + y) for x, y in offsets]
    primary = sorted(doors, key=lambda d: (-d[1], abs((d[0] - building["X"] + 0.5) - building["Width"] / 2)))[0]
    return doors, primary


def return_tile(tileset, world_map, collision, entrance, buildings):
    """Where someone who leaves a building arrives: the nearest walkable tile
    in front of its door that is not a door itself."""
    doors = {door for b in buildings for door in entrances(tileset, world_map.get("TilesetKey"), b)[0]}
    seen, queue = {entrance}, deque([entrance])
    while queue:
        x, y = queue.popleft()
        for step in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)):
            if not collision.walkable(*step) or step in seen:
                continue
            seen.add(step)
            if step not in doors:
                return step
            queue.append(step)
    return world_map["SpawnX"], world_map["SpawnY"]


def unreachable(world, tileset):
    """What a member could not walk to, map by map, from the tile where the
    map is entered: the door of each building, and for a map whose entry is
    walled in, anything at all. Empty for a world that holds together. The
    door of a barred map is not to be walked to: castle.py looks at it."""
    shut, barred = [], {m["Id"] for m in world["Maps"] if m.get("Barred")}
    for m in world["Maps"]:
        objects = [o for o in world["Objects"] if o["MapId"] == m["Id"]]
        buildings = [b for b in world["Buildings"] if b["MapId"] == m["Id"]]
        collision = CollisionMap(tileset, m, objects, buildings)
        spawn = (m["SpawnX"], m["SpawnY"])
        seen, queue = {spawn}, deque([spawn])
        while queue:
            x, y = queue.popleft()
            for step in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)):
                if step not in seen and collision.way(x, y, step[0] - x, step[1] - y):
                    seen.add(step)
                    queue.append(step)
        if not collision.walkable(*spawn) or len(seen) < 2:
            shut.append(f"{m['Name']}: nowhere to go from where it is entered")
        for building in buildings:
            if building.get("InteriorMapId") not in barred and entrances(tileset, m.get("TilesetKey"), building)[1] not in seen:
                shut.append(f"{m['Name']}: the door of {building['Name']}")
    return shut


def hidden_ground(world, tileset):
    """Where a member could stand on the ground of a building and not be
    seen: drawn behind it, or inside its front wall (on a row of its doors or
    above). Empty when front_y and facade_cells are right: this asks the
    collision map and the doors, which neither of them is given."""
    hidden = []
    for m in world["Maps"]:
        buildings = [b for b in world["Buildings"] if b["MapId"] == m["Id"]]
        if not buildings:
            continue
        collision = CollisionMap(tileset, m, [o for o in world["Objects"] if o["MapId"] == m["Id"]], buildings)
        doors = {door for b in buildings for door in entrances(tileset, m.get("TilesetKey"), b)[0]}
        for building in buildings:
            front = front_y(tileset, m.get("TilesetKey"), building)
            own = entrances(tileset, m.get("TilesetKey"), building)[0]
            sprite = tileset.get(m.get("TilesetKey"), building.get("SpriteKey") or "")
            # The rows of its wall: those of the doors its picture shows
            wall = max(y for _, y in own) if door_offsets(sprite, building["Width"], building["Height"]) else -1
            # Every place whose tile, the one under the middle of the feet, is
            # on that ground
            for across in range(QUARTERS * building["X"], QUARTERS * (building["X"] + building["Width"])):
                for down in range(QUARTERS * building["Y"], QUARTERS * (building["Y"] + building["Height"])):
                    x, y = across / QUARTERS - 0.5, down / QUARTERS - 0.5
                    tile = (across // QUARTERS, down // QUARTERS)
                    if tile in doors or not collision.walkable(x, y):
                        continue
                    # The engine gives a member at y the depth y + 1, and
                    # draws them after a building of that same depth
                    if y + 1 < front:
                        hidden.append(f"{building['Name']} ({x:g}, {y:g}) behind it")
                    elif tile[1] <= wall:
                        hidden.append(f"{building['Name']} ({x:g}, {y:g}) in its wall")
    return hidden


def ident(value):
    """Ids reach the engine as text: Valour's do not fit a JavaScript number."""
    return None if value is None else str(value)


def way_out(world, tileset, m, collisions):
    """Where the exit of an interior leads: the building it is in, and the
    tile in front of its door. None for a map that is no interior."""
    parent = next((b for b in world["Buildings"] if b["Id"] == m.get("ParentBuildingId")), None)
    if m["MapType"] == OUTDOOR or not parent:
        return None
    parent_map = next((x for x in world["Maps"] if x["Id"] == parent["MapId"]), None)
    if not parent_map:
        return parent, (parent["DoorX"], parent["DoorY"] + 1)
    door = entrances(tileset, parent_map.get("TilesetKey"), parent)[1]
    return parent, return_tile(tileset, parent_map, collisions[parent_map["Id"]], door,
                               [b for b in world["Buildings"] if b["MapId"] == parent_map["Id"]])


def walk(world, tileset):
    """Where one can stand, map by map, for the server that holds members to
    it (live.py): the rows of each map, "." for a tile one can stand in the
    middle of and "#" for the others.

    And what that server needs once members move the furniture:

        quarters  the same by quarters of a tile, "#" for one that blocks
        fixed     the rows of tiles with no furniture and no wall at all
        pieces    the furniture of the world: id -> [key, x, y, whether it blocks]
        taken     the ground of the buildings, as [x, y, width, height]
        walls     the walls, as [x, y, style]: a tile each, which blocks
        clear     the tiles no piece may block: where the engine puts a member
                  by itself (the entry, in front of the doors) and the doors
        doors     the doors one must be able to walk to from the entry, the
                  first of `clear`
        parcels   the parcels a member may claim: id -> [x, y, width, height]
        rooted    the pieces nobody moves nor removes, by their ids: those the
                  forest, the cinema and the castle were made with
        closed    whether nobody furnishes nor paints it at all: the dungeon
                  of the castle. Not there for any other
        past      those of the rooted that are past the barrier of the castle.
                  Not there when there is none
        barred    whether nobody goes there at all: the same, while there is a
                  barrier on the way to it

    with the catalog: key -> its ground (w, h), its depth (z), whether a
    surface piece may stand on it (holds), what it stands on (base, in
    quarters) and whether that blocks (solid), how many sit on it (seats) and
    whether one does something with it (act). And `paint`:
    the grounds and the styles of wall there are, by their keys."""
    pieces = furniture(tileset)
    objects = {m["Id"]: [o for o in world["Objects"] if o["MapId"] == m["Id"]] for m in world["Maps"]}
    buildings = {m["Id"]: [b for b in world["Buildings"] if b["MapId"] == m["Id"]] for m in world["Maps"]}
    collisions = {m["Id"]: CollisionMap(tileset, m, objects[m["Id"]], buildings[m["Id"]]) for m in world["Maps"]}
    exits = [out for out in (way_out(world, tileset, m, collisions) for m in world["Maps"]) if out]
    barred = {m["Id"] for m in world["Maps"] if m.get("Barred")}
    maps = {}
    for m in world["Maps"]:
        here = buildings[m["Id"]]
        moved = [o for o in objects[m["Id"]] if is_furniture(o, pieces)]
        walls = [o for o in objects[m["Id"]] if wall_style(o["DefinitionKey"])]
        fixed = [o for o in objects[m["Id"]] if not is_furniture(o, pieces) and not wall_style(o["DefinitionKey"])]
        rows = lambda collision: ["".join("." if collision.walkable(x, y) else "#" for x in range(m["Width"]))
                                  for y in range(m["Height"])]
        beyond = {(x + dx, y) for x, y, many in m.get("Shut", []) for dx in range(many)}
        past = [ident(o["Id"]) for o in moved if o.get("Rooted") and (int(o["X"]), int(o["Y"])) in beyond]
        # The door of a map nobody goes to is a wall like the others
        doors = [entrances(tileset, m.get("TilesetKey"), b) for b in here if b.get("InteriorMapId") not in barred]
        clear = ([(m["SpawnX"], m["SpawnY"])] + [back for parent, back in exits if parent["MapId"] == m["Id"]]
                 + [door for every, _ in doors for door in every])
        maps[ident(m["Id"])] = {
            "name": m["Name"], "width": m["Width"], "height": m["Height"],
            "rows": rows(collisions[m["Id"]]),
            "quarters": ["".join("#" if collisions[m["Id"]].blocks(x, y) else "." for x in range(QUARTERS * m["Width"]))
                         for y in range(QUARTERS * m["Height"])],
            "fixed": rows(CollisionMap(tileset, m, fixed, here)),
            "pieces": {ident(o["Id"]): [o["DefinitionKey"], o["X"], o["Y"], bool(o.get("BlocksMovement"))] for o in moved},
            "taken": [[b["X"], b["Y"], b["Width"], b["Height"]] for b in here]
            + [[o["X"], o["Y"], *tileset.footprint(o["DefinitionKey"])] for o in fixed if o["ZIndex"] > -100]
            + [[x, y, many, 1] for x, y, many in shut_by_forest(m)],
            "walls": [[o["X"], o["Y"], wall_style(o["DefinitionKey"])] for o in walls],
            "clear": [list(tile) for tile in dict.fromkeys(clear)],
            "doors": [list(primary) for _, primary in doors],
            "parcels": {ident(p["Id"]): [p["X"], p["Y"], p["Width"], p["Height"]]
                        for p in world["Plots"] if p["MapId"] == m["Id"] and p.get("ForSale")},
            "rooted": [ident(o["Id"]) for o in moved if o.get("Rooted")],
            **({"past": past} if past else {}), **({"closed": True} if m.get("Closed") else {}), **({"barred": True} if m.get("Barred") else {}),
        }
    return {"maps": maps, "paint": {"grounds": [ground["key"] for ground in paint(tileset)["grounds"]],
                                    "walls": [wall["key"] for wall in tileset.wall_sets]}, "catalog": {key: {
        "w": footprint(key, d)[0], "h": footprint(key, d)[1], "z": LAYERS[d.layer], "holds": d.supports_items,
        "base": base(key, d), "solid": solid(d),
        "seats": len((seat(key, d) or {"places": []})["places"]), "act": act(key) is not None,
    } for key, d in pieces.items()}}


def point(xy):
    return {"x": xy[0], "y": xy[1]}


def build_scene(world, tileset, member, title="Village", rooms=None):
    """The scene for one member.

    member: {"id", "name", "avatarUrl"}; the id is whatever names a person
    (a Matrix user id), the engine only compares it.
    rooms: world channel id -> {"id", "name", "type", "chatId", "chatName"},
    the room a linked building opens. A building without one gets a room made
    on demand, as upstream does.
    """
    if world.get("Chunks"):
        raise NotImplementedError("this world has map chunks, which are not ported")
    rooms = rooms or {}
    maps = world["Maps"]
    by_map = lambda items, m: [x for x in items if x["MapId"] == m["Id"]]
    collisions = {m["Id"]: CollisionMap(tileset, m, by_map(world["Objects"], m), by_map(world["Buildings"], m))
                  for m in maps}
    outdoor = next((m for m in maps if m["MapType"] == OUTDOOR), maps[0])
    scene = {
        "planetId": "0",
        "localMemberId": member["id"],
        "canManageVillage": False,
        "planetName": title,
        "title": title,
        "subtitle": "",
        "currencySymbol": "",
        "currencyShortCode": "",
        "currencyDecimalPlaces": 0,
        "defaultChatChannelId": None,
        "defaultChatChannelName": None,
        "startingMapId": ident(outdoor["Id"]),
        "maps": [],
        "characters": [{
            "userId": member["id"],
            "name": member.get("name") or "You",
            "mapId": ident(outdoor["Id"]),
            "x": outdoor["SpawnX"],
            "y": outdoor["SpawnY"],
            "isLocalPlayer": True,
            "avatarUrl": member.get("avatarUrl") or "",
            "accentColor": "#2d73d5",
        }],
        "buildCatalogImageUrl": tileset.image,
        "buildCatalogTileSize": tileset.tile_size,
        "buildCatalog": catalog(tileset),
        "buildTerrains": [],
        "buildBrushes": [],
        "buildWallSets": tileset.wall_sets,
        # Not the engine's: what the page paints the ground with (web/paint.js)
        "paint": paint(tileset),
        # Not the engine's: the page names the artist (web/host.js)
        "artCredits": tileset.credits,
    }
    for m in maps:
        is_outdoor = m["MapType"] == OUTDOOR
        out = {
            "id": ident(m["Id"]),
            "name": m["Name"],
            "mapKind": "Outdoor" if is_outdoor else "Interior",
            "width": m["Width"],
            "height": m["Height"],
            "tileSize": m["TileSize"],
            # Past the edge of a map there is this colour alone: with a forest,
            # that of the ground under its trees (grass.flat-grass-dark)
            "backgroundColor": "#479757" if m.get("Forest") else "#9fcf81" if is_outdoor else "#d8c9a8",
            "accentColor": "#5d8f4c",
            "baseTileTextureUrl": None,
            "baseTileDefinitionKey": m.get("Base") or ("grass.short-grass" if is_outdoor else "floor.oak"),
            "tilesetKey": m.get("TilesetKey"),
            "canEdit": False,
            "parentBuildingId": ident(m.get("ParentBuildingId")),
            "spawnTile": {"x": m["SpawnX"], "y": m["SpawnY"]},
            "plots": [],
            "groundTiles": [],
            "decorations": [],
            "buildings": [],
            # Not Valour's: the cells inside a front wall (facade_cells). The
            # engine blocks what a map lists here
            "blockedTiles": [{"x": x, "y": y, "width": 1, "height": 1}
                             for x, y in sorted(collisions[m["Id"]].facades, key=lambda c: (c[1], c[0]))]
            + [{"x": x, "y": y, "width": many, "height": 1} for x, y, many in shut_by_forest(m)],
            "portals": [],
            # Not Valour's either: the forest around it (web/forest.js), with
            # the ground each of its trees takes, and all that is shut there
            "forest": {**m["Forest"], "shut": shut_by_forest(m), "sizes": {key: list(tileset.footprint(key)) for key in sorted(
                {key for key, _, _ in m["Forest"]["standing"] + m["Forest"]["beyond"]["trees"]})}} if m.get("Forest") else None,
            # Nor these, of the castle alone: nobody furnishes nor paints its
            # dungeon (live.py), where one sees by its lamps (web/weather.js)
            **({"closed": True} if m.get("Closed") else {}), **({"light": m["Light"]} if m.get("Light") else {}),
        }
        for plot in by_map(world["Plots"], m):
            out["plots"].append({
                "id": ident(plot["Id"]),
                "name": plot["Name"],
                "ownerMemberId": None,
                "ownerName": None,
                "isOwnedByLocalMember": False,
                "canEdit": False,
                "editMode": plot.get("EditMode", 0),
                "forSale": bool(plot.get("ForSale")),
                # Not Valour's: that a member may claim it, whoever has it now
                "claimable": bool(plot.get("ForSale")),
                "price": plot.get("Price", 0),
                "x": plot["X"], "y": plot["Y"], "width": plot["Width"], "height": plot["Height"],
                "borderColor": "#5d8f4c",
                "fillColor": "#00000000",
            })
        for item in by_map(world["Objects"], m):
            width, height = tileset.footprint(item["DefinitionKey"])
            decoration = {
                "id": ident(item["Id"]),
                "kind": item["DefinitionKey"],
                "definitionKey": item["DefinitionKey"],
                "x": item["X"], "y": item["Y"], "width": width, "height": height,
                "zIndex": item["ZIndex"],
                "color": "#4e7a43",
                "textureUrl": None,
                "blocksMovement": bool(item.get("BlocksMovement")),
                "rotation": item.get("Rotation", 0),
                "ownerMemberId": None,
                "isOwnedByLocalMember": False,
                **({"rooted": True} if item.get("Rooted") else {}),
            }
            out["groundTiles" if item["ZIndex"] < 0 else "decorations"].append(decoration)
        for building in by_map(world["Buildings"], m):
            doors, primary = entrances(tileset, m.get("TilesetKey"), building)
            room = rooms.get(building.get("ChannelId"))
            sprite = tileset.get(m.get("TilesetKey"), building.get("SpriteKey") or "")
            out["buildings"].append({
                "id": ident(building["Id"]),
                "name": building["Name"],
                "x": building["X"], "y": building["Y"],
                "width": building["Width"], "height": building["Height"],
                # Not Valour's: from which row whoever stands is in front of it
                "frontY": front_y(tileset, m.get("TilesetKey"), building),
                "color": "#d7c29d",
                "roofColor": "#8d6049",
                "hint": building.get("Description") or "",
                "spriteKey": building.get("SpriteKey"),
                "interiorMapId": ident(building.get("InteriorMapId")),
                "channelId": room["id"] if room else None,
                "channelName": room.get("name") if room else None,
                "chatChannelId": room.get("chatId") if room else None,
                "chatChannelName": room.get("chatName") if room else None,
                "channelType": room.get("type") if room else None,
                "voiceMode": building.get("VoiceMode", 0) if room else AUTO_ROOM,
                "ownerMemberId": None,
                "ownerName": None,
                "isOwnedByLocalMember": False,
                "forSale": bool(building.get("ForSale")),
                "price": building.get("Price", 0),
                "entranceTile": point(primary),
                "entranceTiles": [point(d) for d in doors],
                "collisionRects": [{"x": building["X"] + x, "y": building["Y"] + y, "width": 1, "height": 1}
                                   for x, y in building_cells(sprite, building["Width"], building["Height"])],
            })
        # The way out of an interior: its spawn tile leads back to the door
        leads = way_out(world, tileset, m, collisions)
        if leads:
            parent, back = leads
            out["portals"].append({
                "kind": "Exit",
                "x": m["SpawnX"], "y": m["SpawnY"],
                "targetMapId": ident(parent["MapId"]),
                "targetX": back[0], "targetY": back[1],
                "buildingId": ident(parent["Id"]),
                "color": "#c9f0ff",
            })
        scene["maps"].append(out)
    return scene


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        world = json.load(f)
    with open(sys.argv[2], encoding="utf-8") as f:
        tileset = Tileset(json.load(f))
    member = {"id": "@guest:localhost", "name": sys.argv[3] if len(sys.argv) == 4 else "Guest"}
    json.dump(build_scene(world, tileset, member), sys.stdout, separators=(",", ":"))


if __name__ == "__main__":
    main()
