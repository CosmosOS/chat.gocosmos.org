"""What the sky does to the pictures of the village: what the wind moves of
each, where its lamps and its windows are.

Read on LimeZu's pictures as the manifest cuts them, in their own pixels and
counted from their top left corner. A picture of another size is another
picture, and the build stops (build.py, `sky.refused`). The page moves and
lights them: web/wind.js, web/weather.js. SPDX-License-Identifier: AGPL-3.0-or-later
"""
import re

# What leans: picture -> (tiles wide, tiles high, top, rows, reach). The rows
# from `top`, the first that holds anything, to `rows` lean, the top one the
# most, by `reach` pixels when the wind pushes as hard as it does on a fine
# day, and row `rows` and what is under it stand (the trunk, the planter). A
# bush in a box leans from far above where it ends: the corners of the box
# begin at its row 12, and no row may move that holds a part of them.
# Those of the forest are said by forest_pictures.py
PLANTS = {
    "trees.large-tree": (3, 4, 9, 41, 2),
    "trees.large-tree.with-grass": (3, 4, 7, 39, 2),
    "trees.large-tree-planter": (3, 5, 9, 41, 2),
    "large-tree-planter.square": (3, 5, 9, 41, 2),
    "small-tree": (2, 3, 3, 31, 1.5),
    "small-tree.with-grass": (2, 3, 3, 30, 1.5),
    "small-tree-planter": (2, 4, 4, 32, 1.5),
    "small-tree-planter.square": (2, 4, 4, 32, 1.5),
    "garden.planter.white": (2, 2, 9, 14, 1.4),
    "garden.planter.yellow": (2, 2, 9, 14, 1.4),
    "garden.planter.pink": (2, 2, 9, 14, 1.4),
    "garden.flowers.white": (2, 2, 0, 24, 0.8),
    "garden.flowers.pink": (2, 2, 0, 24, 0.8),
    "garden.flowers.red": (2, 2, 0, 24, 0.8),
    "decor.indoor-plant": (1, 2, 9, 22, 0.9),
    "decor.indoor-palm": (2, 2, 1, 21, 1.2),
    "decor.plant.tall": (2, 2, 2, 22, 1.2),
    "decor.plant.vine": (1, 2, 2, 22, 1),
    "decor.indoor-tree": (2, 2, 1, 21, 1.2),
    "bushes.bush-arch-small": (3, 3, 0, 40, 0.8),
    "bushes.bush-arch-tall.tall": (3, 4, 3, 54, 0.8),
    "bushes.bush-arch-medium.medium": (4, 4, 0, 54, 0.8),
    "bushes.bush-arch-large.large": (5, 4, 0, 54, 0.8),
    "forest.tree.birdhouse": (4, 5, 0, 44, 2.0),
    "forest.tree.lanterns": (7, 7, 26, 97, 1.6),
}

# What else the wind moves, and only from `least` on, how hard it pushes: 1 is
# all it does on a fine day, a storm goes to 4. picture -> (tiles wide, tiles
# high, top, rows, reach, slide, least): what is planted leans as a plant
# does; what only stands there is also shoved whole, by `slide` pixels, and
# comes back. Nothing changes place: a piece is where its owner put it
OBJECTS = {
    "forest.campfire": (1, 2, 9, 26, 1.6, 0, 0.3),
    "forest.dead": (3, 3, 0, 30, 0.8, 0, 0.5),
    "forest.dead.small": (2, 3, 7, 32, 0.8, 0, 0.5),
    "forest.tree.old": (4, 4, 0, 38, 0.8, 0, 0.5),
    "forest.fishing": (2, 2, 0, 24, 1.6, 0, 0.3),
    "forest.lantern.stump": (3, 3, 0, 34, 1.4, 0, 0.6),
    "forest.mushrooms.brown": (1, 1, 1, 12, 0.6, 0, 0.7),
    "forest.mushrooms.red": (1, 1, 1, 12, 0.6, 0, 0.7),
    "forest.tent.blue": (4, 4, 5, 60, 1.4, 0, 0.8),
    "forest.tent.green": (4, 4, 5, 60, 1.4, 0, 0.8),
    "forest.tent.cream": (4, 4, 5, 60, 1.4, 0, 0.8),
    "forest.signpost": (1, 2, 5, 30, 1.2, 0, 0.9),
    "forest.camp.sign": (7, 4, 0, 60, 1.1, 0, 1.0),
    "forest.board": (2, 2, 0, 30, 1.0, 0, 1.0),
    "commerce.market-stall": (2, 3, 4, 46, 1.2, 0, 0.9),
    "forest.backpack.red": (1, 1, 0, 14, 0.5, 0.9, 1.1),
    "forest.backpack.blue": (1, 1, 0, 14, 0.5, 0.9, 1.1),
    "furniture.park-bench": (2, 2, 0, 0, 0, 0.6, 1.4),
}
# The light furniture members carry out of their rooms, by how its key begins:
# it leans on its feet and is shoved. The rest is too heavy, and holds
LIGHT = ("office.chair", "living.chair", "living.armchair", "kitchen.barstool", "studio.stool", "studio.easel", "studio.paint", "studio.plant",
         "decor.floor-lamp", "decor.table-lamp", "decor.fruit-basket", "music.guitar", "music.microphone", "bathroom.bin",
         "bathroom.laundry-basket", "kitchen.plate", "kitchen.glass", "kitchen.coffee-cup", "kitchen.cutting-board", "office.globe", "office.lectern", "office.ladder")

# What gives light at night: how its key begins -> [(x, y, reach, colour,
# flickers)], where the lamp is, and how far it is seen
AMBER, WARM, FIRE, SCREEN = "amber", "warm", "fire", "screen"
# Those of the castle: an orb, what haunts it, a spell, and the moon on its walls
ORB, GHOST, SPELL, MOON = "orb", "ghost", "spell", "moon"
LAMPS = {
    "forest.campfire": [(8, 24, 84, FIRE, True)],
    "forest.campfire.pot": [(24, 24, 84, FIRE, True)],
    "forest.lantern.stump": [(24, 24, 62, AMBER, False)],
    "forest.tree.lanterns": [(x, y, 46, AMBER, False) for x, y in ((35, 44), (71, 55), (29, 81), (56, 85), (86, 83))],
    "forest.tree.old": [(32, 53, 26, FIRE, True)],
    "decor.floor-lamp": [(8, 22, 52, WARM, False)],
    "decor.table-lamp": [(8, 22, 36, WARM, False)],
    "decor.table-lamp.cream": [(8, 8, 36, WARM, False)],
    "recreation.arcade": [(8, 26, 30, SCREEN, False)],
    # The bulbs of its sign and of its canopy, its doors, a lamp over each poster
    "buildings.cinema": [(x, y, reach, WARM, False) for x, y, reach in (
        (40, 42, 40), (64, 46, 40), (90, 46, 40), (116, 46, 40), (142, 46, 40), (60, 142, 48), (96, 150, 60), (132, 142, 48),
        (28, 152, 30), (164, 152, 30))],
    # No lamp: the moon, or its walls would not be seen at night
    "buildings.castle": [(x, y, reach, MOON, False) for x, y, reach in (
        (48, 344, 90), (138, 364, 100), (238, 294, 128), (248, 154, 120), (338, 184, 128), (428, 114, 120), (438, 284, 128), (528, 364, 100),
        (618, 324, 120), (328, 354, 110))],
    "castle.gate": [(32, 12, 46, ORB, True)],
    "castle.candles": [(8, 8, 54, FIRE, True)],
    "castle.candle": [(8, 18, 38, FIRE, True)],
    "castle.candle.wall": [(8, 12, 48, FIRE, True)],
    "castle.fire": [(16, 34, 70, FIRE, True)],
    "castle.altar": [(24, 10, 44, ORB, True)],
    "castle.book": [(16, 14, 26, SPELL, False)],
    "castle.cauldron": [(16, 10, 40, GHOST, True)],
    "castle.gold": [(32, 10, 26, WARM, False)],
    "castle.gold.small": [(15, 10, 14, WARM, False)],
    "castle.gold.wide": [(88, 14, 70, WARM, False)],
    "castle.wisp": [(16, 40, 22, GHOST, True)],
    "castle.ghost": [(8, 30, 24, GHOST, True)],
    "castle.boss.witch": [(8, 20, 30, SPELL, True)],
    "castle.boss.bride": [(8, 30, 34, GHOST, True)],
    "castle.boss.possessed": [(24, 28, 40, GHOST, True)],
    "castle.boss.dragon": [(94, 96, 60, ORB, True)],
}

# The windows of what one lives in: picture -> (tiles wide, tiles high,
# [window]), a window being the boxes of its glass: [(x, y, wide, high)], and
# last the colour one lights it in when that is not a lamp's
_HOUSE = (8, 13, [
    [(19, 101, 10, 11)], [(52, 101, 24, 11)], [(98, 96, 13, 19)], [(60, 77, 7, 11), (58, 79, 11, 7)],
    [(36, 151, 8, 12)], [(67, 151, 10, 9), (82, 151, 10, 9)],
])
_pair = lambda x, y, gap=13, high=12: [(x, y, 10, high), (x + gap, y, 10, high)]
PANES = {
    "buildings.house-medium": _HOUSE,
    "buildings.house-medium.brown": _HOUSE,
    "buildings.house-medium.blue": _HOUSE,
    "buildings.police-station.blue": (7, 13, [
        [(18, 118, 12, 25)], [(33, 118, 9, 9), (72, 118, 7, 9), (33, 127, 46, 16)], [(82, 118, 12, 25)],
        [(9, 183, 20, 17)], [(83, 183, 20, 17)], [(39, 191, 6, 11), (50, 191, 12, 6), (67, 191, 6, 11)],
    ]),
    "buildings.apartment-medium-brown": (6, 10, [_pair(16, 84), _pair(57, 84), _pair(60, 128, 14), [(12, 130, 8, 10)]]),
    "buildings.apartment-small-brown": (6, 7, [_pair(60, 80, 14), [(12, 82, 8, 10)]]),
    "buildings.apartment-tall-brown": (7, 18, [
        [(20, 112, 8, 10)], _pair(44, 109, 14), [(84, 112, 8, 10)], [(20, 160, 8, 10)], _pair(44, 157, 14), [(84, 160, 8, 10)],
        _pair(20, 205, 14), _pair(68, 205, 14), _pair(12, 253, 14), [(84, 256, 8, 10)],
    ]),
    "buildings.apartment-medium-grey": (6, 12, [
        [(6, 78, 10, 17)], [(21, 78, 10, 17)], [(36, 81, 40, 13)], [(80, 78, 10, 17)],
        [(6, 114, 10, 17)], [(21, 114, 10, 17)], [(36, 117, 40, 13)], [(80, 114, 10, 17)],
        [(49, 159, 12, 10)], [(72, 159, 12, 10)], [(16, 165, 8, 13), (26, 165, 8, 13)],
    ]),
    "forest.house.mushroom": (6, 7, [[(13, 71, 3, 13), (22, 75, 6, 17), (30, 79, 20, 13), (53, 75, 6, 17), (64, 71, 3, 13)]]),
    "forest.treehouse": (9, 11, [[(47, 111, 10, 6)]]),
    # Lit all together: its windows, its doors, and the canopy over them
    "buildings.cinema": (12, 11, [[
        (9, 87, 14, 28), (169, 87, 14, 28), (64, 92, 66, 15), (70, 87, 54, 5), (80, 82, 34, 5),
        (67, 150, 9, 17), (80, 150, 9, 17), (104, 150, 9, 17), (117, 150, 9, 17), (39, 120, 114, 14),
    ]]),
    # Nobody lives there, and nobody of this world lights them. The house
    # begins at (192, 79) of the picture; the last two are loopholes
    "buildings.castle": (42, 27, [[(*box, GHOST) for box in window] for window in (
        [(308, 245, 14, 34), (310, 242, 10, 3)], [(351, 245, 14, 34), (353, 242, 10, 3)], [(319, 217, 34, 8), (322, 210, 28, 7), (328, 205, 16, 5)],
        [(440, 257, 14, 24), (442, 253, 10, 4)], [(257, 381, 15, 28), (259, 378, 11, 3)], [(400, 381, 15, 28), (402, 378, 11, 3)],
        [(240, 163, 23, 15), (244, 157, 15, 6), (244, 178, 15, 6)], [(610, 270, 5, 18)], [(235, 94, 5, 19)])]),
}
COLOURS = (AMBER, WARM, FIRE, SCREEN, ORB, GHOST, SPELL, MOON)


def moved(definitions):
    """What the wind moves besides the plants, as the manifest says it:
    picture -> {top, rows, reach, slide, least}."""
    out = {key: {"top": top, "rows": rows, "reach": reach, "slide": slide, "least": least}
           for key, (_, _, top, rows, reach, slide, least) in OBJECTS.items()}
    for item in definitions:
        key = item.get("Key") or ""
        if item.get("Kind") == "Sprite" and key.startswith(LIGHT):
            out[key] = {"top": 0, "rows": item["Height"] * 16 - 3, "reach": 0.6, "slide": 0.9, "least": 1.0}
    return out


def lamps(definitions):
    """What gives light: picture -> {size: [tiles wide, tiles high], at: [[x, y,
    reach, colour, flickers]]}. The longest beginning of its key says which."""
    out = {}
    for item in definitions:
        starts = [start for start in LAMPS if (item.get("Key") or "") == start or (item.get("Key") or "").startswith(start + ".")]
        if starts:
            out[item["Key"]] = {"size": [item["Width"], item["Height"]],
                                "at": [[x, y, reach, colour, int(flickers)] for x, y, reach, colour, flickers in LAMPS[max(starts, key=len)]]}
    return out


def panes():
    """The windows, picture -> [window]."""
    return {key: [[list(box) for box in window] for window in windows] for key, (_, _, windows) in PANES.items()}


def refused(definitions):
    """Why these tables are not of those pictures, as a list of reasons."""
    every = {item.get("Key"): item for item in definitions}
    by_key = {key: item for key, item in every.items() if item.get("Kind") == "Sprite"}
    wrong = []
    for table, name in ((OBJECTS, "moves"), (PANES, "has windows")):
        for key, (wide, high, *_) in table.items():
            item = by_key.get(key)
            if item is None:
                wrong.append(f"{key} {name} and is not in this manifest")
            elif (item["Width"], item["Height"]) != (wide, high):
                wrong.append(f"{key} is {item['Width']} x {item['Height']} tiles, read on one of {wide} x {high}")
    for key, (_, high, top, rows, reach, slide, least) in OBJECTS.items():
        if not (0 <= top <= rows <= high * 16 and 0 <= reach <= 3 and 0 <= slide <= 2 and least > 0):
            wrong.append(f"{key} moves outside its picture, or on a fine day")
    for key, (wide, high, windows) in PANES.items():
        for x, y, w, h, *colour in (box for window in windows for box in window):
            if not set(colour) <= set(COLOURS):
                wrong.append(f"{key} has a window of no colour, at ({x}, {y})")
            if x < 0 or y < 0 or w < 1 or h < 1 or x + w > wide * 16 or y + h > high * 16:
                wrong.append(f"{key} has a window outside its picture, at ({x}, {y})")
    for start in LIGHT + tuple(LAMPS):
        if not any(re.match(re.escape(start) + r"(\.|-|$)", key) for key in every):
            wrong.append(f"nothing is called {start}")
    for key, lit in lamps(definitions).items():
        item = every[key]
        for x, y, reach, colour, _ in lit["at"]:
            if not (0 <= x <= item["Width"] * 16 and 0 <= y <= item["Height"] * 16 and 0 < reach <= 128 and colour in COLOURS):
                wrong.append(f"{key} has a lamp outside its picture, at ({x}, {y})")
    return wrong
