#!/usr/bin/env python3
"""The forest around the village.

The village stood on a map with an edge: past it, nothing. This makes the
map larger, to the right and downward only, so that every tile, object,
building and parcel keeps its place, and so does what members put there. All
that is new is a wood, with ways and clearings to walk to. Past its edge, on
the four sides, the page draws more of it for as far as one sees
(web/forest.js).

The plan is forest.json, drawn once by forest_plan.py: which ground each tile
has, where one walks, what stands. What it says of a tile holds for the page
and for the live server both, through the world:

    extend(world, plan, scene, tileset)
                            the world with the forest, the one given untouched
    refused(world, wider, plan, scene, tileset)
                            why a world so made cannot be used, line by line

Two kinds of things stand there. The trees and the stones are scenery: they
are in the map's own `Forest`, they block, and nobody moves them. What one
does something with (a tent, a fire, a bench) is an object of the world like
the furniture of the village, but `Rooted`: it stays where it is.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import copy
from collections import deque

COMMONS = 1                 # the map that is made larger
FIRST_ID = 200001           # above those of quarter.py


def rows_shut(plan):
    """The tiles of the forest nobody walks on, as [x, y, how many]."""
    across, down = plan["village"]
    rows = []
    for y, row in enumerate(plan["open"]):
        x = across if y < down else 0
        while x < len(row):
            many = len(row[x:]) - len(row[x:].lstrip("#"))
            if many:
                rows.append([x, y, many])
            x += many + 1
    return rows


def extend(world, plan, scene, tileset):
    world = copy.deepcopy(world)
    commons = next(m for m in world["Maps"] if m["Id"] == COMMONS)
    if [commons["Width"], commons["Height"]] != plan["village"]:
        raise ValueError(f"the village is {commons['Width']} by {commons['Height']}: "
                         f"the forest was drawn around one of {plan['village'][0]} by {plan['village'][1]}")
    commons["Width"], commons["Height"] = plan["width"], plan["height"]
    commons["Forest"] = {"shut": rows_shut(plan), "floor": plan["floor"], "standing": plan["standing"], "beyond": plan["beyond"]}
    for number, (key, x, y) in enumerate(plan["pieces"]):
        # A blanket lies on the ground and is walked on, as a rug
        what = tileset.definitions[key]
        world["Objects"].append({"Id": FIRST_ID + number, "MapId": COMMONS, "DefinitionKey": key, "X": x, "Y": y,
                                 "Rotation": 0, "ZIndex": scene.LAYERS[what.layer], "BlocksMovement": what.blocks_movement, "Rooted": True})
    return world


def refused(world, wider, plan, scene, tileset):
    """What is wrong with a world extend() made, in words. scene: scene.py."""
    wrong = []
    for name in ("Buildings", "Objects", "Plots", "Maps"):
        after = {item["Id"]: item for item in wider[name]}
        if len(after) != len(wider[name]):
            wrong.append(f"two of its {name} have the same id")
        for item in world[name]:
            left = dict(after.get(item["Id"], {}))
            if name == "Maps" and item["Id"] == COMMONS and left:
                left.pop("Forest")
                left["Width"], left["Height"] = item["Width"], item["Height"]
            if left != item:
                wrong.append(f"{name} {item['Id']} of the village is not as it was")
    across, down = plan["village"]
    width, height = plan["width"], plan["height"]
    in_village = lambda x, y: 0 <= x < across and 0 <= y < down
    if width < across or height < down or len(plan["open"]) != height or any(len(row) != width for row in plan["open"]):
        return wrong + [f"its rows are not {width} by {height}"]
    floor = plan["floor"]
    for rows in floor["layers"]:
        if len(rows) != height or any(len(row) != width for row in rows):
            wrong.append(f"a layer of its ground is not {width} by {height}")
        for mark in sorted(set("".join(rows)) - {"."} - set(floor["keys"])):
            wrong.append(f"its ground has {mark!r}, which names nothing")
    known = tileset.definitions
    for key in sorted({*floor["keys"].values(), *(key for key, _, _ in plan["standing"] + plan["pieces"] + plan["beyond"]["trees"])} - set(known)):
        wrong.append(f"{key} is no picture")
    if wrong:
        return wrong

    opened = {(x, y) for y, row in enumerate(plan["open"]) for x, cell in enumerate(row) if cell == "."}
    solid = lambda items: [(key, x + dx, y + dy) for key, x, y in items for dx, dy in (scene.solid_cells(key, known[key]) if known[key].blocks_movement else [])]
    for key, x, y in solid(plan["standing"]):
        if in_village(x, y):
            wrong.append(f"{key} stands in the village, at ({x}, {y})")
        elif (x, y) in opened:
            wrong.append(f"one walks through {key} at ({x}, {y})")
    ground = {}
    for key, x, y in plan["pieces"]:
        w, h = tileset.footprint(key)
        for tile in ((x + dx, y + dy) for dx in range(w) for dy in range(h)):
            if in_village(*tile) or not (0 <= tile[0] < width and 0 <= tile[1] < height):
                wrong.append(f"{key} at ({x}, {y}) is not in the forest")
            elif tile in ground:
                wrong.append(f"{key} at ({x}, {y}) stands on {ground[tile]}")
            ground[tile] = key

    # Nobody gets to the edge of the map, and from the village one walks to
    # every open tile of the forest, and to each thing one uses there. By
    # whole tiles, in the middle of each: by quarters one gets further still,
    # but on the open tiles alone, the thicket blocks whole ones
    commons = next(m for m in wider["Maps"] if m["Id"] == COMMONS)
    collision = scene.CollisionMap(tileset, commons, [o for o in wider["Objects"] if o["MapId"] == COMMONS],
                                   [b for b in wider["Buildings"] if b["MapId"] == COMMONS])
    start = (commons["SpawnX"], commons["SpawnY"])
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for step in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)):
            if step not in seen and collision.way(x, y, step[0] - x, step[1] - y):
                seen.add(step)
                queue.append(step)
    for x, y in sorted(seen | opened):
        if not in_village(x, y) and (x >= width - 4 or y >= height - 4):
            wrong.append(f"one walks to the edge of the map, at ({x}, {y})")
    lost = {tile for tile in opened if not in_village(*tile) and collision.walkable(*tile)} - seen
    if lost:
        wrong.append(f"{len(lost)} open tiles of the forest cannot be walked to, the first at {min(lost)}")
    for key, x, y in plan["pieces"]:
        w, h = tileset.footprint(key)
        if not any((x + dx, y + dy) in seen for dx in range(-1, w + 1) for dy in range(-1, h + 1)):
            wrong.append(f"one cannot walk to {key} at ({x}, {y})")

    # Beyond, no hole: the square that is repeated must join on to the plan
    x0, y0, x1, y1 = plan["beyond"]["from"]
    if x0 > 0 or y0 > 0 or x1 < width or y1 < height or min(plan["beyond"]["size"]) < 8 or not plan["beyond"]["trees"]:
        wrong.append("the wood beyond does not start past the edge of the map")
    return wrong
