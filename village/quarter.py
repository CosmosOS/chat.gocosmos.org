#!/usr/bin/env python3
"""The quarter east of Valour's village: parcels for members to live on.

Valour's bundled world has five parcels, and houses stand on four of them. This
adds a street of empty ones to its commons, on the right-hand side only: every
tile, object, building and parcel of Valour's keeps its place and its id, and
so does what members put there, which is kept by its place (live.py).

The new parcels are the ones a member may claim (`ForSale`, at no price), and
the only ones: Founder's Grove, which Valour offers, is narrower than a house
and stays everyone's.

    extend(world, blocks)   the world with the quarter, the one given untouched
    refused(world, wider, tileset)
                            why a world so made cannot be used, line by line

The commons' main road (rows 20 to 23) goes on eastward, a parcel on each side
of it. The ones on its south side open on a lane of their own, further south:
LimeZu's houses only have a front, and it looks south.

What decides the distances is how tall a house is drawn: 8 rows higher than
the 5 rows it stands on. Whatever lies behind it there is hidden, so parcels
are side by side along the road and never one behind the other.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import copy
from collections import deque

COMMONS = 1                 # the map of Valour's world that is made wider
FROM = 52                   # its width as Valour has it: where the quarter starts
ROAD = range(20, 24)        # the rows of its main road
FIRST_ID = 100001           # far above Valour's own, which a newer world adds to

PARCEL = (10, 7)            # a house (8 by 5) and a tile around it, as Valour's parcels
HOUSE = (8, 5, 13)          # LimeZu's house: its ground, then the rows it is drawn on
NORTH, SOUTH = 12, 30       # the first row of the parcels on each side of the road
LANE = range(37, 39)        # the lane the south side opens on
GAP = 2                     # between two parcels
SQUARE = 8                  # the width of the square halfway, benches and trees
PAVED, GROUND = "floor.limestone", -100


def columns(blocks):
    """The first column of each pair of parcels, that of the square, and the
    width of the map: `blocks` pairs on each side of the square."""
    wide = PARCEL[0] + GAP
    first = [FROM + GAP + n * wide for n in range(blocks)]
    square = first[-1] + PARCEL[0]
    second = [square + SQUARE + n * wide for n in range(blocks)]
    return first + second, square, second[-1] + PARCEL[0] + GAP


def extend(world, blocks=3):
    world = copy.deepcopy(world)
    commons = next(m for m in world["Maps"] if m["Id"] == COMMONS)
    if commons["Width"] != FROM or commons["Height"] != 40:
        raise ValueError(f"the commons are {commons['Width']} by {commons['Height']}: "
                         f"the quarter was drawn beside a map of {FROM} by 40")
    xs, square, width = columns(blocks)
    commons["Width"] = width
    for plot in world["Plots"]:
        plot["ForSale"] = False
    ids = iter(range(FIRST_ID, FIRST_ID + 100000))

    paved = {(x, y) for x in range(FROM, width) for y in ROAD}
    for x in xs:
        # from the door of a house in the middle of its parcel to the road
        paved |= {(x + 3, NORTH + PARCEL[1]), (x + 4, NORTH + PARCEL[1])}
    paved |= {(x, y) for x in range(xs[0], xs[-1] + PARCEL[0]) for y in LANE}
    for x in xs[:-1]:       # the ways to that lane, between the parcels
        if x + PARCEL[0] != square:
            paved |= {(x + PARCEL[0] + n, y) for n in range(GAP) for y in range(ROAD.stop, LANE.start)}
    paved |= {(square + x, y) for x in range(1, SQUARE - 1) for y in range(17, 27)}
    paved |= {(square + x, y) for x in range(2, SQUARE - 2) for y in range(27, LANE.start)}

    def put(key, x, y, z=0, blocks_movement=True):
        world["Objects"].append({"Id": next(ids), "MapId": COMMONS, "DefinitionKey": key, "X": x, "Y": y,
                                 "Rotation": 0, "ZIndex": z, "BlocksMovement": blocks_movement})

    for y, x in sorted((y, x) for x, y in paved):
        put(PAVED, x, y, GROUND, False)
    # The hedge of the commons goes on, every five columns: trees at the
    # north, and flowers at the south, where a tree would hide the lane
    for n, x in enumerate(range(FROM + 1, width - 2, 5)):
        put(("trees.large-tree.with-grass", "trees.large-tree")[n % 2], x, 5)
        put(("garden.flowers.white", "garden.flowers.pink", "garden.flowers.red")[n % 3], x + 1, 39, 0, False)
    for y in (10, 16, 28, 34):
        put("small-tree-planter.square", width - 2, y)
    for x in xs[:-1]:
        if x + PARCEL[0] != square:
            put("small-tree.with-grass", x + PARCEL[0], 15)
    for x in (square, square + SQUARE - 2):
        put("small-tree-planter.square", x, 16)
        put("small-tree-planter.square", x, 28)
    put("furniture.park-bench", square + 3, 17)
    put("garden.planter.white", square + 1, 18, 0, False)
    put("garden.planter.yellow", square + 5, 18, 0, False)
    put("garden.planter.pink", square + 1, 25, 0, False)
    put("garden.planter.white", square + 5, 25, 0, False)

    for number, (y, x) in enumerate(((y, x) for y in (NORTH, SOUTH) for x in xs), 1):
        # `HouseTop`, not Valour's: the first row a house may be drawn on
        # there. South of the road, one drawn higher hides who walks on it
        world["Plots"].append({"Id": next(ids), "MapId": COMMONS, "Name": f"Parcel {number}", "X": x, "Y": y,
                               "Width": PARCEL[0], "Height": PARCEL[1], "EditMode": 1, "ForSale": True, "Price": 0,
                               "HouseTop": ROAD.stop if y > ROAD.start else 0})
    return world


def refused(world, wider, scene, tileset):
    """What is wrong with a world extend() made, in words. scene: scene.py."""
    wrong = []
    for name in ("Buildings", "Objects", "Plots", "Maps"):
        after = {item["Id"]: item for item in wider[name]}
        if len(after) != len(wider[name]):
            wrong.append(f"two of its {name} have the same id")
        for item in world[name]:
            left = dict(after.get(item["Id"], {}))
            if name == "Maps" and item["Id"] == COMMONS and left:
                left["Width"] = item["Width"]
            if name == "Plots" and left:
                left["ForSale"] = item["ForSale"]
            if left != item:
                wrong.append(f"{name} {item['Id']} of Valour's is not as it was")
    commons = next(m for m in wider["Maps"] if m["Id"] == COMMONS)
    objects = [o for o in wider["Objects"] if o["MapId"] == COMMONS]
    buildings = [b for b in wider["Buildings"] if b["MapId"] == COMMONS]
    ours = [p for p in wider["Plots"] if p["Id"] >= FIRST_ID]
    if [p["Id"] for p in wider["Plots"] if p.get("ForSale")] != [p["Id"] for p in ours]:
        wrong.append("the parcels one may claim are not those of the quarter")
    inside = lambda x, y, p: p["X"] <= x < p["X"] + p["Width"] and p["Y"] <= y < p["Y"] + p["Height"]

    for o in objects:
        if o["Id"] < FIRST_ID:
            continue
        w, h = tileset.footprint(o["DefinitionKey"])
        if o["X"] < FROM or o["X"] + w > commons["Width"] or o["Y"] < 0 or o["Y"] + h > commons["Height"]:
            wrong.append(f"{o['DefinitionKey']} at ({o['X']}, {o['Y']}) is not in the quarter")
        for p in ours:
            if any(inside(o["X"] + dx, o["Y"] + dy, p) for dx in range(w) for dy in range(h)):
                wrong.append(f"{o['DefinitionKey']} stands on {p['Name']}")

    # With a house on each parcel, wherever its owner puts it there: none is
    # hidden by the next, and from its porch one walks to the commons
    taken = []
    for p in ours:
        spots = [(p["X"] + dx, p["Y"] + dy) for dx in range(p["Width"] - HOUSE[0] + 1)
                 for dy in range(p["Height"] - HOUSE[1] + 1)]
        if not spots:
            wrong.append(f"{p['Name']} is too small for a house")
            continue
        top = min(y for _, y in spots) + HOUSE[1] - HOUSE[2]
        if top < 0:
            wrong.append(f"a house on {p['Name']} is drawn over the edge of the map")
        for other in ours:
            if other is not p and other["X"] < p["X"] + p["Width"] and p["X"] < other["X"] + other["Width"] \
                    and other["Y"] + other["Height"] > top and other["Y"] < p["Y"] + p["Height"]:
                wrong.append(f"a house on {p['Name']} hides {other['Name']}")
        taken.append((p["X"] + 1, p["Y"] + 1))
    collision = scene.CollisionMap(tileset, commons, objects, buildings)
    walls = {(x + dx, y + dy) for x, y in taken for dx in range(HOUSE[0]) for dy in range(HOUSE[1])}
    free = lambda x, y: (0 <= x < commons["Width"] and 0 <= y < commons["Height"]
                         and collision.walkable(x, y) and (x, y) not in walls)
    start = (commons["SpawnX"], commons["SpawnY"])
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for step in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)):
            if step not in seen and free(*step) and collision.way(x, y, step[0] - x, step[1] - y):
                seen.add(step)
                queue.append(step)
    for p, (x, y) in zip(ours, taken):
        if (x + 2, y + HOUSE[1]) not in seen:
            wrong.append(f"one cannot walk from the commons to the front of a house on {p['Name']}")
    return wrong
