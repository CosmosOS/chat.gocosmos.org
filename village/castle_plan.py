#!/usr/bin/env python3
"""Makes the plan of the forest wider for the castle: the way that leaves the
ruins, the yard, its railings, and the wood around them.

    castle_plan.py <Modern Exteriors> <the plan as forest_plan.py draws it> <forest.json>

Run by hand after forest_plan.py, never by a build, and for the same reason:
members know what they put in the forest by its place. The map grows to the
right alone. What stands left of SEAM stays, but for a tree the new way goes
through, and every tile one walked on is still walked on: this checks both
before it writes anything.

The same numbers come out each time. Needs Pillow and the pack.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import importlib.util
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent


def _beside(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wood, castle = _beside("forest_plan"), _beside("castle")
off, inside, wave, tidy, edged, RIM = wood.off, wood.inside, wood.wave, wood.tidy, wood.edged, wood.RIM

WIDTH, HEIGHT = 220, wood.HEIGHT
SEAM, RUINS = 156, 146      # from which column the wood is planted again, and where the way leaves the ruins
SEED = 20261229
X, Y, ACROSS, DEEP = castle.GROUND
FOOT, DOOR, GATE = Y + DEEP, castle.DOOR, castle.FENCE + 1
WAY = (1.4, [(156, 13), (161, 14), (164, 19), (165, 26), (164, 33), (167, 41), (174, 47), (183, 49), (DOOR, 48.5)])
PLACE = (DOOR, 47.5, 8, 4.2)                # before the gate
PAVED = (DOOR, 47.5, 5.2, 2.6)
# The plan has more sorts of ground than ASCII has marks to spare
MARKS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+,-/:;<=>?@[]^_{|}~" + "".join(map(chr, range(0xC0, 0x180)))
LITTER = [f"forest.floor.tuft.{n}" for n in (1, 2, 3)] + ["forest.floor.stick.5", "forest.floor.stick.9", "forest.floor.cone", "forest.floor.pebbles"]


def ground_of_the_yard(chance):
    """The grass that died, the earth over it, and what is left of the paving."""
    dead = tidy({(x, y) for x in range(X - 6, X + 50) for y in range(12, castle.FENCE + 7)
                 if ((x - DOOR) / (23.5 + 1.6 * wave(x * 2, y * 2, 2))) ** 4 + ((y - 29.5) / (14.2 + 1.5 * wave(x * 2, y * 2, 5))) ** 4 < 1
                 and not (abs(x - DOOR) < 3 and y > castle.FENCE + 3)})
    bare = ((DOOR, FOOT + 1.5, 9, 2.6), (180, 33, 4.4, 1.4), (204, 39, 3.4, 1.3))      # before the steps, among the graves, before the chapel
    earth = tidy({(x, y) for x in range(X, X + 44) for y in range(FOOT - 1, castle.FENCE + 4)
                  if abs(x - DOOR) <= 2.1 + 0.9 * wave(x * 2, y * 3, 1) or any(inside(x, y, oval) for oval in bare)} & dead)
    paving = {}
    for y in range(FOOT, 50):
        for x in range(DOOR - 2, DOOR + 2):
            left = (0.9 if x in (DOOR - 1, DOOR) else 0.45) * (max(0, 1 - (y - castle.FENCE - 2) / 6) if y > castle.FENCE + 2 else 1)
            if chance.random() < left:
                paving[x, y] = f"castle.cobble.{chance.randrange(2)}"
    return [{at: f"castle.dead.{edge}" for at, edge in edged(dead).items()}, {at: f"castle.earth.{edge}" for at, edge in edged(earth).items()}, paving]


def draw(pack, old):
    shapes, chance = wood.Shapes(pack), random.Random(SEED)
    left, top, right, bottom = castle.YARD
    yard = {(x, y) for x in range(left, right) for y in range(top - 1, bottom)}
    gate = {(x, y) for x in (DOOR - 1, DOOR) for y in (GATE - 1, GATE, GATE + 1)}
    building = {(x, y) for x in range(X, X + ACROSS) for y in range(Y, FOOT)}
    steps = {(x, y) for x in (DOOR - 1, DOOR) for y in range(castle.DOOR_ROW, FOOT)}
    corners = [(x, y) for x in range(150, WIDTH + 2) for y in range(-1, HEIGHT + 2)]
    wide, line = WAY
    way = tidy({(x, y) for x, y in corners if off(x, y, line) <= wide + 0.3 * wave(x * 3, y * 3, 1) or inside(x, y, PAVED)}
               | {(x, y) for x in range(DOOR - 1, DOOR + 2) for y in range(GATE - 1, 48)})
    path = edged({(x, y) for x, y in way if y >= GATE or x < X - 2})
    was_open = {(x, y) for y, row in enumerate(old["open"]) for x, cell in enumerate(row) if cell == "."}
    walk = {(x, y) for x in range(150, WIDTH - 6) for y in range(2, HEIGHT - 5) if off(x + 0.5, y + 0.5, line) <= wide + 1.0 or inside(x + 0.5, y + 0.5, PLACE)}
    walk = ({(x, y) for x, y in walk if not (x >= X - 3 and y < GATE + 1)} | yard | gate) - building | steps

    # --- the wood --------------------------------------------------------
    # What must be seen whole: the way, the yard, the castle, and the clearing of the ruins as it was
    whole = set(path) | building | yard | gate | {(x, y) for x in range(left - 2, right + 2) for y in range(FOOT, GATE + 1)}
    every = walk | was_open

    def kind(x, y):
        if (x, y) in whole:
            return "way"
        if (x, y) in every:
            return "way" if all((x + dx, y + dy) in every for dx in (-1, 0, 1) for dy in (-1, 0, 1)) else "edge"
        return None

    def hides(name, x, y):
        return (any((x + dx, y + dy) in walk for dx, dy in shapes.solid[name])
                or any((x + dx, y + dy) in whole and share > 0.12 or (x + dx, y + dy) in walk and share > 0.5 for (dx, dy), share in shapes.cover[name].items()))

    trees = {*wood.BROAD, *wood.CONIFERS, *wood.BLUE.values(), "maple", "sapling", "bush", "bush.low", "fern", "elder", "oak.wide.orange"}
    kept = [(key.removeprefix("forest."), x, y) for key, x, y in old["standing"]]
    cut = [(name, x, y) for name, x, y in kept if name in trees and (x >= SEAM or x > RUINS and hides(name, x, y))]
    kept = [tree for tree in kept if tree not in set(cut)]
    planting = wood.Planting(shapes, chance, kind)
    near = [tree for tree in kept if tree[0] in shapes.solid and tree[1] > 130]
    for tree in near:
        planting.plant(*tree)
    around = [(x, y) for x in range(SEAM - 6, WIDTH + RIM) for y in range(-RIM, HEIGHT + RIM)]
    # On the edges, the trees of the square that is repeated past them
    square = [(key.removeprefix("forest."), x, y) for key, x, y in old["beyond"]["trees"]]
    for x, y in around:
        if y < 0 and x > SEAM or x >= WIDTH - 4 or y >= HEIGHT - 3 and x > SEAM:
            for name, tx, ty in square:
                if (x % wood.BEYOND[0], y % wood.BEYOND[1]) == (tx, ty) and planting.fits(name, x, y, 0.2, (1.0, 0.9)):
                    planting.plant(name, x, y)
    # Near the castle the wood is of dark pines and dead trees
    gloom = lambda x, y: ((x - DOOR) / 34) ** 2 + ((y - 27) / 30) ** 2 < 1 + 0.3 * wave(x, y, 3)
    dress = lambda name, x, y: wood.BLUE[name] if name in wood.BLUE and chance.random() < (0.75 if gloom(x, y) else 0.28 + 0.5 * wave(x * 1.6, y * 1.6, 7)) else name
    kinds = lambda x, y: [*wood.CONIFERS, "pine.tall", "pine.tall", "pine", "dead"] if gloom(x, y) else [*wood.BROAD, "pine.tall", "beech", "oak.round", "pine"]
    small = lambda x, y: ["bush.blue", "bush", "fern", "dead.small", "pine.small.blue"] if gloom(x, y) else ["bush", "bush", "bush.low", "fern", "sapling"]
    wood.planted(planting, around, kinds, small, dress)
    fresh = planting.trees[len(near):]
    # It goes on behind the castle, and nothing of it hides its walls
    front = lambda name, x, y: y + shapes.size[name][1] > Y and any(
        X <= x + dx < X + ACROSS and y + dy < FOOT and share > 0.05 for (dx, dy), share in shapes.cover[name].items())
    fresh = [tree for tree in fresh if not front(*tree)]
    # What nobody sees need not be drawn
    shown = set(wood.seen_of(near + fresh, shapes))
    standing = kept + [tree for tree in fresh if tree in shown]
    solid = {(x + dx, y + dy) for name, x, y in standing if name in shapes.solid for dx, dy in shapes.solid[name]}

    # --- the ground ------------------------------------------------------
    keys = old["floor"]["keys"]
    layers = [{(x, y): keys[mark] for y, row in enumerate(rows) for x, mark in enumerate(row) if mark != "."} for rows in old["floor"]["layers"]]
    for x in range(old["width"], WIDTH):
        for y in range(HEIGHT):
            layers[0][x, y] = "grass.flat-grass-dark" if chance.random() < 0.93 else "grass.flat-grass-dark.fluffy"
    for (x, y), edge in path.items():
        if 0 <= x < WIDTH and 0 <= y < HEIGHT and not (x < SEAM + 2 and (x, y) in layers[1]):
            worn = edge == "all" and chance.random() < 0.14
            layers[1][x, y] = f"forest.floor.path.worn.{chance.randrange(4)}" if worn else f"forest.floor.path.{edge}"
            layers[2].pop((x, y), None)
    for x, y in sorted(walk):
        if x >= SEAM + 2 and (x, y) not in path and (x, y) not in yard and (x, y) not in was_open and (x, y) not in solid and chance.random() < 0.16:
            layers[2][x, y] = chance.choice(LITTER)
    layers += ground_of_the_yard(chance)

    # --- written down ----------------------------------------------------
    marks = {key: mark for mark, key in keys.items()}
    spare = iter(mark for mark in MARKS if mark not in keys)
    for key in sorted({key for layer in layers for key in layer.values()} - set(marks)):
        marks[key] = next(spare)
    full = lambda items: [[name if name.startswith(("furniture.", "castle.")) else "forest." + name, x, y] for name, x, y in sorted(items, key=lambda item: (item[2], item[1], item[0]))]
    plan = {
        **old, "about": old["about"].replace("drawn by forest_plan.py", "drawn by forest_plan.py, then made wider by castle_plan.py"), "width": WIDTH, "height": HEIGHT,
        "open": ["".join("." if (x, y) in every and (x, y) not in solid else "#" for x in range(WIDTH)) for y in range(HEIGHT)],
        "floor": {"keys": {mark: key for key, mark in marks.items()}, "layers": [["".join(marks[layer[x, y]] if (x, y) in layer else "." for x in range(WIDTH)) for y in range(HEIGHT)] for layer in layers]},
        "standing": full(standing + castle.fence() + [(f"castle.wisp.{n}", x, y) for n, x, y in castle.WISPS]),
        "beyond": {**old["beyond"], "from": [-RIM, -RIM, WIDTH + RIM, HEIGHT + RIM]},
    }
    # Nothing of what there was may be lost
    shut = [(x, y) for x, y in was_open if plan["open"][y][x] != "."]
    if shut:
        raise SystemExit(f"{len(shut)} tiles one walked on are shut, the first at {min(shut)}")
    return plan, [tree for tree in cut if tree[1] < SEAM]


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    old = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    if old["width"] != wood.WIDTH:
        sys.exit(f"{sys.argv[2]} is {old['width']} tiles wide: this makes wider the plan forest_plan.py draws, of {wood.WIDTH}")
    plan, gone = draw(sys.argv[1], old)
    pathlib.Path(sys.argv[3]).write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{plan['width']} by {plan['height']}, {len(plan['standing'])} things that stand ({len(old['standing'])} before), "
          f"{len(plan['floor']['keys'])} sorts of ground; cut for the way: {gone}")


if __name__ == "__main__":
    main()
