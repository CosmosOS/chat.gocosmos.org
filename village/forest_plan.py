#!/usr/bin/env python3
"""Draws the plan of the forest around the village: forest.json.

    forest_plan.py <Modern Exteriors> <forest.json> [<picture.png>]

The plan is drawn once and kept in the repository, and the build only reads
it (forest.py). What members put in the forest is known by its place: a tree
that moved from one build to the next would end up on somebody's bench. So
run this again only to change the forest, and read "Before a change" in
README.md first.

Where one walks comes first: ways and clearings (WAYS, CLEARINGS), the pond,
and what stands in the clearings (LANDMARKS, PIECES). All the rest is
thicket: nobody walks there, and it is planted until no ground shows. A tree
is planted only where its leaves hide no way: LimeZu's are drawn up to six
tiles high, over what is behind them.

Around the map the wood goes on for ever: a square of it (BEYOND) is planted
so that its edges meet, and the page repeats it (web/forest.js).

It needs the pack, for how much of a tile each picture covers, and Pillow.
The same numbers come out each time: nothing here is left to chance.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import importlib.util
import json
import math
import pathlib
import random
import sys
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("forest_pictures", HERE / "forest_pictures.py")
pictures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pictures)

VILLAGE = (132, 40)         # the map as quarter.py leaves it
WIDTH, HEIGHT = 166, 82     # and with the forest: to the right and downward only
RIM = 10                    # how far around the map the plan itself plants
BEYOND = (46, 38)           # the square that is repeated further on
SEED = 20261227

# Each way: how wide on each side of its middle, then its turns. The first
# ones go on from the roads of the village
WAYS = [
    (2.05, [(26, 41), (26, 45), (24, 50), (26, 55), (27, 60)]),                                      # the south road
    (1.4, [(33, 61), (40, 63), (47, 60), (53, 61), (59, 64)]),                                      # camp to pond
    (1.4, [(83, 62), (87, 58), (92, 56)]),                                                          # pond to the lantern tree
    (2.05, [(92, 41), (92, 45), (92, 50), (92, 56)]),                                            # the quarter's square
    (1.4, [(92, 57), (98, 62), (104, 66), (110, 67)]),                                              # to the mushroom house
    (1.4, [(94, 54), (101, 51), (108, 51), (117, 51), (123, 54), (127, 59), (128, 65)]),                       # through the autumn wood
    (1.4, [(112, 68), (120, 69), (127, 66), (133, 65), (139, 64), (142, 58), (146, 51), (145, 44), (148, 38), (147, 31)]),     # by the tree house to the stones
    (2.05, [(133, 22), (136, 22), (141, 25), (146, 28)]),                                            # the east road
    (1.4, [(148, 30), (150, 25), (152, 19), (149, 14)]),                                                       # stones to the ruins
    (1.2, [(24, 50), (18, 48), (12, 50)]),                                                          # to the picnic
    (1.0, [(64, 71), (58, 74), (52, 72), (46, 74)]),                                                # and to the old one
]
# Each clearing: its middle, how far it goes on each side
CLEARINGS = {
    "camp": (26, 63, 11, 6.5), "pond": (71, 62, 14, 11), "lanterns": (92, 56, 6, 5), "mushrooms": (111, 66, 8, 5.5),
    "autumn": (113, 50, 7, 3.6), "treehouse": (136, 62, 9, 7), "stones": (147, 29, 9, 7.5), "ruins": (149, 11, 9, 5.5),
    "picnic": (11, 50, 6, 4), "old": (43, 74, 5, 3.6),
}
POND = [(70.5, 62.5, 8.5, 5.2), (76, 65, 5, 3.4), (66, 60, 4.5, 3.6)]    # its shape: ovals, one over the other
CLIFF = [(60, 63, 53), (64, 74, 51), (75, 79, 52)]     # the rock face behind it, in steps: first and last column, first row
FALL = (68, 51)             # the first tile of the waterfall
# Where the pavement of the village ends, and breaks up: first and last
# column, first and last row
PAVED = [(24, 27, 40, 43), (90, 93, 39, 43), (132, 135, 20, 23)]
PIER = (72, 74, 64, 71)     # the planks: first and last column, first and last row

# What stands there and stays there: key, x, y (the first tile of its ground)
LANDMARKS = [
    ("camp.sign", 28, 53), ("log.pile", 35, 59), ("lantern.stump", 16, 64), ("lantern.stump", 34, 65),
    ("waterfall", *FALL), ("boulder", 57, 58), ("log.mossy", 57, 68), ("lantern.stump", 81, 65),
    ("rock", 80, 59), ("rock.flat", 81, 60), ("menhir.broad", 83, 57), ("fern", 60, 69), ("fern", 81, 68),
    ("lantern.stump", 104, 64),
    ("log.mossy", 107, 53), ("lantern.stump", 121, 51), ("stump", 116, 48),
    ("lantern.stump", 142, 63), ("stump", 129, 65),
    ("arch.stone", 145, 36), ("menhir.tall", 142, 25), ("menhir.leaning", 151, 25), ("menhir.broad", 140, 29), ("menhir.split", 153, 29),
    ("menhir.leaning", 151, 33), ("menhir.tall", 141, 33), ("menhir.broad", 146, 22), ("boulder", 154, 24), ("lantern.stump", 142, 21),
    ("statue.angel", 147, 8), ("pillar.ivy", 143, 9), ("pillar.ivy", 154, 9), ("pillar.broken", 142, 13), ("pillar.leaning", 155, 13), ("fountain.dry", 146, 11),
    ("pillar.broken", 152, 15), ("menhir.split", 144, 16),
    ("dead.small", 39, 72), ("dead.small", 47, 71), ("crow", 46, 76), ("rock.flat", 40, 76),
    ("lantern.stump", 22, 45), ("lantern.stump", 95, 44), ("lantern.stump", 133, 18), ("lantern.stump", 52, 57),
    ("tree.birdhouse", 6, 47), ("rock", 7, 52), ("log.mossy", 149, 45), ("lantern.stump", 142, 47), ("fern", 142, 54),
    # past the edge, where the roads of the village end: what fell there
    ("log.mossy", 24, -1), ("rock", 27, -1), ("fern", 21, -1), ("boulder", -4, 21), ("rock.flat", -1, 20), ("fern", -3, 23),
]
# And what one does something with, which is furniture to the page
PIECES = [
    ("tent.blue", 17, 59), ("tent.green", 22, 57), ("tent.cream", 32, 57), ("campfire", 26, 64), ("log.bench.long", 25, 62), ("log.bench", 22, 64),
    ("log.bench", 29, 64), ("log.bench.long", 25, 67), ("campfire.pot", 30, 67), ("backpack.red", 21, 61), ("backpack.blue", 31, 61), ("board", 30, 55),
    ("picnic.table", 17, 67),
    ("fishing", 72, 64), ("crate.fish", 75, 70), ("log.bench", 64, 71), ("log.bench", 78, 70),
    ("tree.lanterns", 88, 55), ("furniture.park-bench", 87, 59), ("furniture.park-bench", 95, 59), ("signpost.crow", 96, 55),
    ("mushrooms.red", 107, 69), ("mushrooms.red", 106, 66), ("mushrooms.brown", 108, 64), ("mushrooms.red", 116, 66), ("mushrooms.brown", 115, 69), ("mushrooms.red", 114, 70), ("mushrooms.brown", 110, 70),
    ("house.mushroom", 108, 65), ("log.bench", 104, 68),
    ("furniture.park-bench", 110, 48), ("furniture.park-bench", 113, 48), ("signpost", 105, 48),
    ("treehouse", 131, 60), ("picnic.blanket", 137, 67), ("log.bench", 142, 67),
    ("campfire", 147, 29), ("log.bench", 144, 30), ("log.bench", 149, 30), ("signpost", 139, 24),
    ("statue.bear", 151, 11),
    ("picnic.table", 9, 50), ("picnic.blanket", 12, 48), ("log.bench", 13, 52),
    ("tree.old", 41, 73), ("signpost", 29, 43), ("signpost", 88, 43),
]

# What is planted: the ones that stand on a wide ground first, then what
# fills between them. Of each, how often it is tried
BROAD = ["oak.wide", "oak.low", "oak.round", "beech", "beech.tall", "elder", "hazel", "hawthorn"]
BLUE = {"oak.wide": "oak.wide.blue", "oak.low": "oak.low.blue", "oak.round": "oak.round.blue", "beech": "beech.blue", "beech.tall": "beech.tall.blue",
        "hazel": "hazel.blue", "elder": "elder.blue", "pine": "pine.blue", "pine.tall": "pine.tall.blue", "pine.small": "pine.small.blue", "bush": "bush.blue"}
AUTUMN = {"oak.wide": ("oak.wide.orange", "oak.wide.gold"), "oak.low": ("oak.low.orange", "oak.round.gold"), "oak.round": ("oak.round.orange", "oak.round.gold"),
          "beech": ("beech.orange", "beech.gold"), "beech.tall": ("beech.tall.orange", "beech.gold"), "elder": ("oak.wide.orange", "beech.gold"),
          "hazel": ("oak.low.orange", "maple.orange"), "hawthorn": ("oak.wide.gold", "oak.round.orange"), "maple": ("maple.orange", "maple.orange"),
          "sapling": ("sapling.orange", "sapling.orange"), "bush": ("bush.orange", "bush.orange"), "pine": ("sapling.orange", "maple.orange"),
          "pine.tall": ("beech.orange", "beech.gold"), "pine.small": ("sapling.orange", "bush.orange")}
CONIFERS = ["pine", "pine.tall", "pine.small"]


# Grounds that are Valour's own already
VALOUR = {"pavement": "floor.limestone", "wood.all": "grass.flat-grass-dark", "wood.tufted": "grass.flat-grass-dark.fluffy"}


def wave(x, y, seed=0):
    """A slow noise between -1 and 1, the same each time."""
    return (math.sin(x * 0.31 + seed) + math.sin(y * 0.27 + seed * 1.7) + math.sin((x + y) * 0.17 + seed * 0.6) + math.sin((x - y) * 0.23 - seed)) / 4


def off(x, y, line):
    """How far a point is from a line with turns."""
    best = 1e9
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def inside(x, y, oval, more=0.0):
    cx, cy, rx, ry = oval
    return ((x - cx) / (rx + more)) ** 2 + ((y - cy) / (ry + more)) ** 2 <= 1 + 0.16 * wave(x * 2.2, y * 2.2, cx)


def tidy(points):
    """Two corners of a tile that only meet across it have no picture: one
    more is taken in, until there is none left."""
    points = set(points)
    while True:
        more = set()
        for x, y in points:
            if (x + 1, y + 1) in points and (x + 1, y) not in points and (x, y + 1) not in points:
                more.add((x + 1, y))
            if (x - 1, y + 1) in points and (x - 1, y) not in points and (x, y + 1) not in points:
                more.add((x - 1, y))
        if not more:
            return points
        points |= more


BY_CORNERS = {  # which corners of a tile are in: top left, top right, bottom left, bottom right
    (0, 0, 0, 1): "nw", (0, 0, 1, 1): "n", (0, 0, 1, 0): "ne", (0, 1, 0, 1): "w", (1, 1, 1, 1): "all", (1, 0, 1, 0): "e", (0, 1, 0, 0): "sw",
    (1, 1, 0, 0): "s", (1, 0, 0, 0): "se", (1, 1, 1, 0): "but-se", (1, 1, 0, 1): "but-sw", (1, 0, 1, 1): "but-ne", (0, 1, 1, 1): "but-nw"}


def edged(points):
    """The tiles of a ground given by its corners: tile -> which of its pictures."""
    out = {}
    for x, y in {(px - dx, py - dy) for px, py in points for dx in (0, 1) for dy in (0, 1)}:
        corners = tuple(int(at in points) for at in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
        out[x, y] = BY_CORNERS[corners]
    return out


class Shapes:
    """How much of each tile a picture covers: {(dx, dy): share}, from the
    first tile of its ground, for the tiles it draws anything on."""

    def __init__(self, pack):
        from PIL import Image
        opened = {}

        def open_picture(source):
            if source not in opened:
                opened[source] = Image.open(pathlib.Path(pack) / pictures.path(source)).convert("RGBA")
            return opened[source]

        self.frames, self.cover, self.solid, self.size, self.mask = {}, {}, {}, {}, {}
        # Those of the rooms are of another pack
        own = [item for item in pictures.PICTURES if item["key"].startswith("forest.")]
        for item in own + pictures.FLOOR:
            self.frames[item["key"]] = pictures.compose(item, open_picture, lambda w, h: Image.new("RGBA", (w, h), (0, 0, 0, 0)))
        for item in own:
            key, foot = item["key"].removeprefix("forest."), item["foot"]
            alpha = self.frames[item["key"]][0].getchannel("A").point(lambda v: 255 if v > 200 else 0)
            self.mask[key] = alpha
            up = item["height"] - len(foot)
            self.cover[key] = {}
            for y in range(item["height"]):
                for x in range(item["width"]):
                    share = alpha.crop((x * 16, y * 16, x * 16 + 16, y * 16 + 16)).histogram()[255] / 256
                    if share > 0.02:
                        self.cover[key][x, y - up] = share
            self.solid[key] = [(x, y) for y, row in enumerate(foot) for x, cell in enumerate(row) if cell == "#"]
            self.size[key] = (item["width"], len(foot))
        # Valour's own bench, two tiles by two on one row
        self.cover["furniture.park-bench"] = {(x, y): 0.8 for x in (0, 1) for y in (-1, 0)}
        self.solid["furniture.park-bench"], self.size["furniture.park-bench"] = [(0, 0), (1, 0)], (2, 1)


class Planting:
    """A piece of wood being planted. walk(x, y): "way" where the ground must
    be seen, "edge" where a few leaves may hang, None for the thicket. With
    `wrap` it is a square whose edges meet."""

    def __init__(self, shapes, chance, walk, wrap=None):
        self.shapes, self.chance, self.walk, self.wrap = shapes, chance, walk, wrap
        self.trees, self.covered, self.trunks = [], {}, {}

    def at(self, x, y):
        return (x % self.wrap[0], y % self.wrap[1]) if self.wrap else (x, y)

    def fits(self, key, x, y, gain, apart):
        """Whether it hides no way, stands clear of the trunks around, and
        covers enough ground that nothing covered yet."""
        for dx, dy in self.shapes.solid[key] or [(0, 0)]:
            if self.walk(x + dx, y + dy):
                return False
        new = hidden = total = 0
        for (dx, dy), share in self.shapes.cover[key].items():
            kind = self.walk(x + dx, y + dy)
            if kind == "way" and share > 0.12 or kind == "edge" and share > 0.45:
                return False
            hidden += share if kind == "edge" else 0
            total += share
            if not kind:
                new += share * (1 - self.covered.get(self.at(x + dx, y + dy), 0))
        if hidden > 1.6 or new < gain * total:
            return False
        middle, base = x + self.shapes.size[key][0] / 2, y + self.shapes.size[key][1]
        for ox in range(-4, 5):
            for oy in range(-3, 4):
                for other_middle, other_base in self.trunks.get(self.at(int(middle) + ox, int(base) + oy), ()):
                    away_x, away_y = abs(middle - other_middle), abs(base - other_base)
                    if self.wrap:
                        away_x, away_y = min(away_x, self.wrap[0] - away_x), min(away_y, self.wrap[1] - away_y)
                    if away_x < apart[0] and away_y < apart[1]:
                        return False
        return True

    def plant(self, key, x, y):
        x, y = self.at(x, y)
        self.trees.append((key, x, y))
        middle, base = x + self.shapes.size[key][0] / 2, y + self.shapes.size[key][1]
        self.trunks.setdefault(self.at(int(middle), int(base)), []).append((middle, base))
        for (dx, dy), share in self.shapes.cover[key].items():
            at = self.at(x + dx, y + dy)
            self.covered[at] = 1 - (1 - self.covered.get(at, 0)) * (1 - share)

    def fill(self, places, kinds, gain, apart, dress=lambda key, x, y: key):
        """Tries each place once, with a tree the wood would have there."""
        places = list(places)
        self.chance.shuffle(places)
        for x, y in places:
            key = dress(self.chance.choice(kinds(x, y)), x, y)
            if self.fits(key, x, y, gain, apart):
                self.plant(key, x, y)


def planted(planting, places, kinds, small, dress):
    planting.fill(places, kinds, 0.62, (2.6, 1.6), dress)
    planting.fill(places, kinds, 0.42, (2.1, 1.1), dress)
    planting.fill(places, lambda x, y: ["maple", "sapling", "pine.small", "pine"], 0.42, (1.6, 0.9), dress)
    planting.fill(places, small, 0.4, (1.2, 0.9), dress)
    planting.fill(places, small, 0.3, (0.9, 0.9), dress)


def seen_of(items, shapes, least=0.14):
    """Those of which enough shows once all are drawn, each over the ones
    behind it. What nobody sees need not be drawn at each picture."""
    from PIL import Image, ImageChops
    x0, y0 = min(x for _, x, _ in items) - 2, min(y for _, _, y in items) - 12
    x1, y1 = max(x for _, x, _ in items) + 12, max(y for _, _, y in items) + 6
    hidden = Image.new("L", ((x1 - x0) * 16, (y1 - y0) * 16), 0)
    kept = []
    for key, x, y in sorted(items, key=lambda item: (item[2] + shapes.size[item[0]][1], item[1]), reverse=True):
        mask = shapes.mask[key]
        at = ((x - x0) * 16, (y - y0 + shapes.size[key][1]) * 16 - mask.height)
        area = (*at, at[0] + mask.width, at[1] + mask.height)
        shows = ImageChops.subtract(mask, hidden.crop(area))
        if shows.histogram()[255] >= least * mask.histogram()[255] or "." in key and key.split(".")[0] in ("mushrooms", "rock", "lantern"):
            kept.append((key, x, y))
            hidden.paste(255, area, mask)
    return kept


def draw(pack):
    shapes, chance = Shapes(pack), random.Random(SEED)
    village = lambda x, y: 0 <= x < VILLAGE[0] and 0 <= y < VILLAGE[1]
    on_map = lambda x, y: 0 <= x < WIDTH and 0 <= y < HEIGHT

    # --- the grounds, by their corners -----------------------------------
    corners = [(x, y) for x in range(-1, WIDTH + 2) for y in range(-1, HEIGHT + 2)]
    # Where the grass of the village turns to the wood's: at once beside a road
    from_road = lambda at, roads: min(1, max(0, min(max(first - 1 - at, at - last - 2) for first, last in roads) / 7))
    shore = lambda x: VILLAGE[1] - 0.1 + from_road(x, [(24, 27), (90, 93)]) * (2.1 + 1.4 * wave(x * 1.3, 0, 2) + 0.7 * math.sin(x * 0.9))
    bank = lambda y: VILLAGE[0] - 0.1 + from_road(y, [(20, 23)]) * (2.3 + 1.3 * wave(0, y * 1.4, 5) + 0.6 * math.sin(y * 0.8))
    wood = tidy({(x, y) for x, y in corners if x <= max(0, 0.7 + 1.5 * wave(0, y * 1.5, 8)) or y <= max(0, 0.7 + 1.5 * wave(x * 1.5, 0, 6)) or y > shore(x) or x > bank(y)})
    path = tidy({(x, y) for x, y in corners for wide, line in WAYS if off(x, y, line) <= wide + 0.35 * wave(x * 3, y * 3, 1) and y >= VILLAGE[1] + 1 or x > VILLAGE[0] and off(x, y, line) <= wide}
                | {(x, y) for x, y in corners if inside(x, y, (27, 64.5, 6.5, 3.4)) or inside(x, y, (148, 30.5, 4.2, 2.8)) or inside(x, y, (92, 57, 4.6, 3))})
    rock_top = {x: top for first, last, top in CLIFF for x in range(first, last + 1)}
    pond = {(x, y) for x, y in corners if any(inside(x, y, oval) for oval in POND) and y >= 56}
    # Under the fall the water starts at the foot of the rock
    pond = tidy(pond | {(x, y) for x in range(FALL[0], FALL[0] + 4) for y in range(FALL[1] + 3, 63)})
    floors = {name: edged(points) for name, points in (("wood", wood), ("path", path), ("pond", pond))}
    path_tiles, water = set(floors["path"]), set(floors["pond"])
    rocks = {(x, y) for x, top in rock_top.items() for y in range(top, top + 4)}
    planks = {(x, y) for x in range(PIER[0], PIER[1]) for y in range(PIER[2], PIER[3] + 1)}

    # --- where one walks -------------------------------------------------
    clear = lambda x, y: any(inside(x + 0.5, y + 0.5, oval) for oval in CLEARINGS.values())
    near = lambda x, y: any(off(x + 0.5, y + 0.5, line) <= wide + 0.9 for wide, line in WAYS)
    strip = lambda x, y: (y < shore(x) + 0.5 and x < VILLAGE[0] + 1 and y >= VILLAGE[1]) or (x < bank(y) + 0.5 and y < VILLAGE[1] + 2 and x >= VILLAGE[0])
    walk = {(x, y) for x in range(WIDTH) for y in range(HEIGHT) if not village(x, y) and (clear(x, y) or near(x, y) or strip(x, y))}
    walk = {(x, y) for x, y in walk if x < WIDTH - 6 and y < HEIGHT - 5}
    walk = (walk | planks) - (water - planks) - rocks - {(x, y) for x, y in walk if y > 45 and any(y < rock_top.get(x + dx, 0) + 4 for dx in (-1, 0, 1))}
    for key, x, y in LANDMARKS + PIECES:
        walk |= {(x + dx, y + dy) for dx in range(-1, shapes.size[key][0] + 1) for dy in range(-1, shapes.size[key][1] + 1)
                 if (x + dx, y + dy) not in water | rocks and not village(x + dx, y + dy)} if key != "waterfall" else set()
    stood = {(x + dx, y + dy) for key, x, y in LANDMARKS for dx, dy in shapes.solid[key]}
    held = {(x + dx, y + dy) for key, x, y in PIECES for dx, dy in shapes.solid[key]}
    # Only what one can walk to
    seen, queue = {(26, 40)}, deque([(26, 40)])
    while queue:
        x, y = queue.popleft()
        for step in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)):
            if step not in seen and step not in stood | held and (step in walk or village(*step)):
                seen.add(step)
                queue.append(step)
    lost = [name for name, (x, y, _, _) in CLEARINGS.items() if not any((x + dx, y + dy) in seen for dx in range(-3, 4) for dy in range(-3, 4))]
    if lost:
        sys.exit(f"nobody can walk to {', '.join(lost)}")
    open_ground = {tile for tile in walk if tile in seen or tile in held}

    # --- the trees -------------------------------------------------------
    # What must be seen whole: the ways, and what stands in the clearings
    shown = {}
    for key, x, y in LANDMARKS + PIECES:
        for (dx, dy), share in shapes.cover[key].items():
            shown[x + dx, y + dy] = max(shown.get((x + dx, y + dy), -99), y + shapes.size[key][1])

    def kind(x, y):
        if village(x, y) or (x, y) in path_tiles or (x, y) in planks or (x, y) in water or (x, y) in shown or (x, y) in rocks:
            return "way"
        if (x, y) in walk:
            return "way" if all((x + dx, y + dy) in walk for dx in (-1, 0, 1) for dy in (-1, 0)) and (x, y + 1) in walk else "edge"
        return None

    grove = lambda x, y: math.hypot((x - 113) / 1.7, y - 50) + 3 * wave(x * 2, y * 2, 3)
    pines = lambda x, y: x > 128 + 5 * wave(x, y, 9) and y < 56

    def dress(key, x, y):
        if grove(x, y) < 10.5 and key in AUTUMN:
            return chance.choice(AUTUMN[key])
        # The blue ones come in drifts
        return BLUE[key] if key in BLUE and chance.random() < 0.28 + 0.5 * wave(x * 1.6, y * 1.6, 7) else key

    small = lambda x, y: ["bush", "bush", "bush.low", "fern", "sapling"]
    kinds = lambda x, y: CONIFERS + ["pine.tall", "oak.round"] if pines(x, y) else BROAD + ["pine.tall", "beech", "oak.round"]

    square = Planting(shapes, chance, lambda x, y: None, wrap=BEYOND)
    planted(square, [(x, y) for x in range(BEYOND[0]) for y in range(BEYOND[1])], lambda x, y: BROAD + ["pine", "pine.tall", "pine.tall"], small,
            lambda key, x, y: BLUE[key] if key in BLUE and chance.random() < 0.28 else key)

    # Those no one would see, in the middle of nine such squares
    nine = [(key, x + n * BEYOND[0], y + m * BEYOND[1]) for key, x, y in square.trees for n in (0, 1, 2) for m in (0, 1, 2)]
    left = set(seen_of(nine, shapes))
    square.trees = repeated = [(key, x, y) for key, x, y in square.trees if (key, x + BEYOND[0], y + BEYOND[1]) in left]
    wood_here = Planting(shapes, chance, kind)
    around = [(x, y) for x in range(-RIM, WIDTH + RIM) for y in range(-RIM, HEIGHT + RIM) if not village(x, y)]
    # First the trees the wood beyond would have here, so that it goes on
    # without a seam where the plan ends
    for x, y in around:
        for key, tx, ty in square.trees:
            if (x % BEYOND[0], y % BEYOND[1]) == (tx, ty) and (x < 0 or y < 0 or x >= WIDTH - 4 or y >= HEIGHT - 3):
                if wood_here.fits(key, x, y, 0.2, (1.0, 0.9)):
                    wood_here.plant(key, x, y)
    planted(wood_here, around, kinds, small, dress)
    standing = seen_of(LANDMARKS + wood_here.trees, shapes)

    # --- what lies on the ground -----------------------------------------
    layers = [{at: f"wood.{edge}" if edge != "all" else "wood.all" if chance.random() < 0.93 else "wood.tufted" for at, edge in floors["wood"].items()}, {at: f"path.{edge}" for at, edge in floors["path"].items()}]
    for at, edge in floors["path"].items():
        if edge == "all" and chance.random() < 0.14:
            layers[1][at] = f"path.worn.{chance.randrange(4)}"
    layers[1].update({at: f"pond.{edge}" for at, edge in floors["pond"].items()})
    over = {}
    for x, y in water - planks:
        if floors["pond"][x, y] == "all" and not (abs(x - FALL[0] - 1) < 3 and y < 60):
            roll = chance.random()
            if roll < 0.10:
                over[x, y] = f"lily.{chance.randrange(1, 4)}"
            elif roll < 0.2:
                over[x, y] = f"ripple.{chance.randrange(1, 3)}"
    for x, top in rock_top.items():
        # A step has a side where the rock beside it is lower
        side = "w" if rock_top.get(x - 1, 99) > top else "e" if rock_top.get(x + 1, 99) > top else ""
        for row in range(3):
            over[x, top + 1 + row] = f"cliff.{side}{row}"
    for x, y in planks:
        over[x, y] = f"planks.{x - PIER[0]}"
    for n, (left, right, up, down) in enumerate(PAVED):
        for x in range(left, right + 1):
            for y in range(up, down + 1):
                gone = (y - up if n < 2 else x - left) / 4
                if chance.random() >= gone * 1.1:
                    over[x, y] = "pavement"
    solid_here = stood | held
    for x, y in sorted(open_ground):
        if (x, y) in over or (x, y) in solid_here or (x, y) in path_tiles or floors["wood"].get((x, y)) != "all":
            continue
        roll = chance.random()
        if grove(x, y) < 10 and roll < 0.3:
            over[x, y] = f"leaves.{chance.randrange(4)}"
        elif roll < 0.1:
            over[x, y] = chance.choice(["tuft.1", "tuft.2", "tuft.3"])
        elif roll < 0.14:
            over[x, y] = chance.choice(["stick.5", "stick.9", "stick.11", "cone", "pebbles"])
        elif roll < 0.2 and wave(x * 2, y * 2, 4) > 0.1:
            over[x, y] = chance.choice(["flowers.white", "flowers.white", "flowers.blue", "flowers.red"])
    layers.append(over)

    # --- written down ----------------------------------------------------
    names = sorted({name for item in layers for name in item.values()})
    marks = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+,-/:;<=>?@[]^_{|}~"
    mark = dict(zip(names, marks, strict=False))
    if len(names) > len(marks):
        sys.exit(f"{len(names)} sorts of ground, {len(marks)} marks for them")
    rows = [["".join(mark[item[x, y]] if (x, y) in item else "." for x in range(WIDTH)) for y in range(HEIGHT)] for item in layers]
    place = lambda items: [[key if "furniture." in key else "forest." + key, x, y] for key, x, y in sorted(items, key=lambda item: (item[2], item[1], item[0]))]
    return {
        "about": "The plan of the forest around the village, drawn by forest_plan.py: change it there",
        "width": WIDTH, "height": HEIGHT, "village": list(VILLAGE),
        "open": ["".join("." if (x, y) in open_ground and (x, y) not in stood else "#" for x in range(WIDTH)) for y in range(HEIGHT)],
        "floor": {"keys": {mark[name]: VALOUR.get(name, "forest.floor." + name) for name in names}, "layers": rows},
        "standing": place(standing),
        "pieces": place(PIECES),
        "beyond": {"from": [-RIM, -RIM, WIDTH + RIM, HEIGHT + RIM], "size": list(BEYOND), "trees": place(repeated)},
    }, shapes


def show(plan, shapes, out, scale=1):
    """The plan as a picture, near enough to judge it: the page draws the real one."""
    from PIL import Image
    x0, y0, x1, y1 = plan["beyond"]["from"]
    image = Image.new("RGBA", ((x1 - x0) * 16, (y1 - y0) * 16), (0x47, 0x97, 0x57, 255))
    image.paste((0x63, 0xa6, 0x50, 255), (-x0 * 16, -y0 * 16, (plan["village"][0] - x0) * 16 + 80, (plan["village"][1] - y0) * 16 + 80))
    for rows in plan["floor"]["layers"]:
        for y, row in enumerate(rows):
            for x, cell in enumerate(row):
                if cell != ".":
                    key = plan["floor"]["keys"][cell]
                    tile = shapes.frames[key][0] if key in shapes.frames else Image.new("RGBA", (16, 16), (0xa0, 0xa0, 0xa8, 255) if "floor" in key else (0x47, 0x97, 0x57, 255))
                    image.alpha_composite(tile, ((x - x0) * 16, (y - y0) * 16))
    for key, x, y in sorted(plan["standing"] + plan["pieces"], key=lambda item: item[2] + shapes.size.get(item[0].removeprefix("forest."), (1, 1))[1]):
        if key in shapes.frames:
            frame = shapes.frames[key][0]
            top = (y - y0 + shapes.size[key.removeprefix("forest.")][1]) * 16 - frame.height
            left = (x - x0) * 16
            part = frame.crop((max(0, -left), max(0, -top), frame.width, frame.height))
            image.alpha_composite(part, (max(0, left), max(0, top)))
    if scale != 1:
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    image.save(out)


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    plan, shapes = draw(sys.argv[1])
    lines = json.dumps(plan, indent=1, ensure_ascii=False)
    pathlib.Path(sys.argv[2]).write_text(lines + "\n", encoding="utf-8")
    open_tiles = sum(row.count(".") for row in plan["open"])
    print(f"{plan['width']} by {plan['height']}, {open_tiles} tiles of forest to walk on, {len(plan['standing'])} things that stand, "
          f"{len(plan['pieces'])} to do something with, {len(plan['beyond']['trees'])} trees repeated beyond")
    if len(sys.argv) == 4:
        show(plan, shapes, sys.argv[3])


if __name__ == "__main__":
    main()
