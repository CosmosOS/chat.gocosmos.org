#!/usr/bin/env python3
"""The houses members build on the parcels of the quarter (quarter.py), and the
room inside each.

The world is built without any: members build and take down theirs in the live
server (live.py). What it needs for that, and what the page needs to draw them,
is worked out here once, from the same masks as the buildings of Valour's world:

    walk(scene, tileset, world)     for the live server (walk.json, "houses")
    drawn(scene, tileset, world)    for the page (scene.json, "houses")
    refused(scene, tileset, world)  why houses cannot be used there, line by line

A look is one of LOOKS. All its cells are counted from the first tile of its
ground, so a house is a look and a place. The room inside is one, the same for
all, and each parcel has its own, by an id that never changes (inside_id):
what members furnish there is kept under that id, whatever house stands.

The room is the one Valour gives a member's home (SeedInterior in
VillageWorldService.cs), and its walls are joined as Valour joins them
(VillageWallTopology.cs).

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import copy
from collections import deque

# Picture -> what it is called. Not the tallest of LimeZu's, 18 rows, whose roof
# would be cut by the edge of the map, nor the police station
LOOKS = {
    "buildings.house-medium": "Red house",
    "buildings.house-medium.brown": "Brown house",
    "buildings.house-medium.blue": "Blue house",
    "buildings.apartment-small-brown": "Small building",
    "buildings.apartment-medium-brown": "Brown building",
    "buildings.apartment-medium-grey": "Grey building",
}
ROOM = (18, 13)             # as Valour makes it
MAT = (9, 11)               # where one comes in, and leaves
WALL, OAK, PARQUET = "modern.cream", "floor.oak", "floor.parquet"
MIDDLE = ROOM[0] // 2       # the column of the wall between the two halves
# What it is furnished with: each piece is known by its rank (i1, i2...), which
# is kept once a member moved it. Add at the end, and take nothing out
PIECES = (
    ("decor.indoor-tree", 1, 3, 0), ("decor.indoor-plant", 15, 10, 0), ("decor.rug.blue", 3, 5, -10),
    ("living.sofa.linen", 3, 4, 0), ("living.coffee-table", 4, 7, 0), ("living.armchair.slate", 2, 7, 0),
    ("living.bookcase", 5, 2, 0), ("decor.floor-lamp.blue", 7, 4, 0), ("bedroom.bed.blue", 11, 5, 0),
    ("bedroom.nightstand", 13, 5, 0), ("bedroom.dresser", 11, 9, 0), ("living.cabinet.oak", 14, 2, 0),
)

# Which walls touch a wall -> the frame of its picture. A corner counts only
# between two sides that do
FRAMES = {255: 0, 127: 1, 253: 2, 125: 3, 247: 4, 119: 5, 245: 6, 117: 7, 223: 8, 95: 9, 221: 10, 93: 11,
          215: 12, 87: 13, 213: 14, 85: 15, 31: 16, 29: 17, 23: 18, 21: 19, 124: 20, 116: 21, 92: 22, 84: 23,
          241: 24, 209: 25, 113: 26, 81: 27, 199: 28, 71: 29, 197: 30, 69: 31, 17: 32, 68: 33, 28: 34, 20: 35,
          112: 36, 80: 37, 193: 38, 65: 39, 7: 40, 5: 41, 16: 42, 4: 43, 1: 44, 64: 45, 0: 46}
AROUND = ((0, -1, 1), (1, -1, 2), (1, 0, 4), (1, 1, 8), (0, 1, 16), (-1, 1, 32), (-1, 0, 64), (-1, -1, 128))
CORNERS = {2: 1 | 4, 8: 4 | 16, 32: 16 | 64, 128: 64 | 1}


def frame(walls, x, y):
    mask = sum(bit for dx, dy, bit in AROUND if (x + dx, y + dy) in walls)
    for corner, sides in CORNERS.items():
        if mask & sides != sides:
            mask &= ~corner
    return FRAMES[mask]


def inside_id(plot_id):
    return f"h{plot_id}"


def room(scene, tileset):
    """The room, as a world of one map (the shape scene.py takes)."""
    width, height = ROOM
    walls = {(x, 0) for x in range(width)} | {(x, height - 1) for x in range(width) if abs(x - MAT[0]) > 1}
    walls |= {(x, y) for x in (0, width - 1) for y in range(1, height - 1)}
    walls |= {(MIDDLE, y) for y in range(1, 6)}
    objects = []

    def put(name, key, x, y, z, blocks_movement):
        objects.append({"Id": name, "MapId": "inside", "DefinitionKey": key, "X": x, "Y": y, "Rotation": 0, "ZIndex": z,
                        "BlocksMovement": blocks_movement})
    for y in range(height):
        for x in range(width):
            put(f"g{x}.{y}", PARQUET if x > MIDDLE and y < height - 4 else OAK, x, y, -100, False)
    for x, y in sorted(walls):
        put(f"w{x}.{y}", f"wall:{WALL}:{frame(walls, x, y)}", x, y, 10, True)
    for n, (key, x, y, z) in enumerate(PIECES, 1):
        put(f"i{n}", key, x, y, z, z == 0 and tileset.definitions[key].blocks_movement)
    return {"Maps": [{"Id": "inside", "MapType": scene.INTERIOR, "Name": "House", "ParentBuildingId": None, "Width": width,
                      "Height": height, "TileSize": 32, "SpawnX": MAT[0], "SpawnY": MAT[1], "TilesetKey": scene.TILESET}],
            "Objects": objects, "Buildings": [], "Plots": []}


def look(scene, tileset, key):
    """One look, its cells counted from the first tile of its ground:

        w, h      its ground, and `tall`, the rows it is drawn on
        solid     the cells that block
        doors     those one goes in by, and `door`, the one an exit leads back to
        back      where one stands then: in front of that door
        front     the row from which whoever stands is in front of it"""
    definition = tileset.definitions[key]
    width, height = tileset.footprint(key)
    # Alone on a map with room around it
    left, top = 2, definition.height
    building = {"Id": "house", "MapId": "alone", "X": left, "Y": top, "Width": width, "Height": height,
                "DoorX": left, "DoorY": top + height - 1, "SpriteKey": key}
    alone = {"Id": "alone", "Width": width + 4, "Height": top + height + 3, "SpawnX": 0, "SpawnY": 0, "TilesetKey": scene.TILESET}
    collision = scene.CollisionMap(tileset, alone, [], [building])
    doors, door = scene.entrances(tileset, scene.TILESET, building)
    back = scene.return_tile(tileset, alone, collision, door, [building])
    near = lambda cell: [cell[0] - left, cell[1] - top]
    return {"w": width, "h": height, "tall": definition.height,
            "solid": [near(cell) for cell in sorted(collision.fixed, key=lambda c: (c[1], c[0]))],
            "doors": [near(cell) for cell in doors], "door": near(door), "back": near(back),
            "front": scene.front_y(tileset, scene.TILESET, building) - top}


def parcels(world):
    """Parcel id -> the id of the room inside its house, and the first row a
    house there may be drawn on: one that hides the road hides who walks it."""
    return {str(p["Id"]): {"inside": inside_id(p["Id"]), "top": p["HouseTop"]} for p in world["Plots"] if p.get("ForSale")}


def rows(rect, top, kind):
    """The first and the last row a house may stand on, on that parcel."""
    return max(rect[1], top + kind["tall"] - kind["h"]), rect[1] + rect[3] - kind["h"]


def walk(scene, tileset, world):
    return {"looks": {key: look(scene, tileset, key) for key in LOOKS},
            "inside": scene.walk(room(scene, tileset), tileset)["maps"]["inside"],
            "parcels": parcels(world)}


def drawn(scene, tileset, world):
    """The looks as the pieces one furnishes with (scene.catalog), so that the
    panel and the engine take them as such, and what live.py knows of them."""
    looks = []
    for key, name in LOOKS.items():
        d, said = tileset.definitions[key], look(scene, tileset, key)
        looks.append({"kind": d.kind, "name": name, "key": key, "category": "Houses", "x": d.x, "y": d.y, "width": d.width,
                      "height": d.height, "placementLayer": "Furniture", "supportsItems": False,
                      "footprintWidth": said["w"], "footprintHeight": said["h"], "blocksMovement": True, "seat": None, "act": None,
                      "house": said})
    inside = scene.build_scene(room(scene, tileset), tileset, {"id": "", "name": ""})["maps"][0]
    return {"looks": looks, "inside": inside, "parcels": parcels(world)}


def refused(scene, tileset, world):
    """What is wrong with these houses in that world, in words."""
    wrong = [f"{key} is no building of this manifest" for key in LOOKS
             if key not in tileset.definitions or not key.startswith("buildings.")]
    wrong += [f"{key} is no piece of this manifest" for key, *_ in PIECES if key not in tileset.definitions]
    if not any(wall_set["key"] == WALL for wall_set in tileset.wall_sets):
        wrong.append(f"there are no walls {WALL}")
    if wrong:
        return wrong
    # The walls of Valour's own rooms, joined by the rule above
    for m in world["Maps"]:
        walls = {(o["X"], o["Y"]): o["DefinitionKey"] for o in world["Objects"]
                 if o["MapId"] == m["Id"] and o["DefinitionKey"].startswith("wall:")}
        apart = sum(1 for (x, y), key in walls.items() if int(key.rsplit(":", 1)[1]) != frame(walls, x, y))
        if apart:
            wrong.append(f"{apart} walls of {m['Name']} are joined another way")

    home = room(scene, tileset)
    known = scene.walk(home, tileset)["maps"]["inside"]
    wrong += scene.unreachable(home, tileset)
    pieces = [(x, y, *tileset.footprint(key), z) for key, x, y, z in PIECES]
    solid = {(x, y) for x, y, _ in known["walls"]}
    for n, (x, y, w, h, z) in enumerate(pieces):
        key = PIECES[n][0]
        if {(x + dx, y + dy) for dx in range(w) for dy in range(h)} & solid:
            wrong.append(f"{key} stands in a wall of the room")
        if any(z == oz and x < ox + ow and ox < x + w and y < oy + oh and oy < y + h for ox, oy, ow, oh, oz in pieces[:n]):
            wrong.append(f"{key} stands on another piece of the room")

    # One on each parcel, wherever its member may put it: one walks from the
    # commons to its door, and it hides neither the road nor who goes in
    plots = [p for p in world["Plots"] if p.get("ForSale")]
    outdoors = next(m for m in world["Maps"] if m["MapType"] == scene.OUTDOOR)
    objects = [o for o in world["Objects"] if o["MapId"] == outdoors["Id"]]
    buildings = [b for b in world["Buildings"] if b["MapId"] == outdoors["Id"]]
    empty = scene.CollisionMap(tileset, outdoors, objects, buildings)
    free = {(x, y) for y in range(outdoors["Height"]) for x in range(outdoors["Width"]) if empty.walkable(x, y)}
    ways = {(x, y): [(x + dx, y + dy) for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)) if empty.way(x, y, dx, dy)] for x, y in free}
    for key in LOOKS:
        said = look(scene, tileset, key)
        if list(said["back"]) in said["solid"] + said["doors"] or said["back"][1] <= said["door"][1]:
            wrong.append(f"one does not come out in front of {key}")
        spots = {}
        for p in plots:
            first, last = rows((p["X"], p["Y"], p["Width"], p["Height"]), p["HouseTop"], said)
            spots[p["Id"]] = [(x, y) for y in range(first, last + 1) for x in range(p["X"], p["X"] + p["Width"] - said["w"] + 1)]
            if not spots[p["Id"]]:
                wrong.append(f"{key} has no place on {p['Name']}")
            elif first + said["h"] - said["tall"] < 0:
                wrong.append(f"{key} is drawn over the edge of the map on {p['Name']}")
        for n in range(max(map(len, spots.values()), default=0)):
            stand = {plot: places[n % len(places)] for plot, places in spots.items() if places}
            left = free - {(x + dx, y + dy) for x, y in stand.values() for dx, dy in said["solid"]}
            start = (outdoors["SpawnX"], outdoors["SpawnY"])
            seen, queue = {start}, deque([start])
            while queue:
                x, y = queue.popleft()
                for step in ways[x, y]:
                    if step in left and step not in seen:
                        seen.add(step)
                        queue.append(step)
            shut = [next(p["Name"] for p in plots if p["Id"] == plot) for plot, (x, y) in stand.items()
                    if not {(x + said["door"][0], y + said["door"][1]), (x + said["back"][0], y + said["back"][1])} <= seen]
            if shut:
                wrong.append(f"one cannot walk to the door of {key} on {shut[0]}")
                break

    # And the checks of Valour's own buildings (scene.py), with one of each
    full = copy.deepcopy(world)
    for n, p in enumerate(plots):
        key = list(LOOKS)[n % len(LOOKS)]
        said = look(scene, tileset, key)
        y = rows((p["X"], p["Y"], p["Width"], p["Height"]), p["HouseTop"], said)[1]
        full["Buildings"].append({"Id": f"b{p['Id']}", "MapId": outdoors["Id"], "InteriorMapId": None, "Name": f"{key} on {p['Name']}",
                                  "X": p["X"] + 1, "Y": y, "Width": said["w"], "Height": said["h"], "DoorX": p["X"], "DoorY": y, "SpriteKey": key})
    return wrong + scene.unreachable(full, tileset) + scene.hidden_ground(full, tileset)
