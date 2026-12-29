#!/usr/bin/env python3
"""The cinema: the building at the end of the north way, and its hall.

Not Valour's, whose village has none, nor LimeZu's, whose packs have none
either: the building and what stands in the hall are put together from pieces
of the packs and from drawings of ours (cinema_pictures.py). What plays there
is the live server's to say (live.py, "Film"), the dark and the curtain are
the page's (web/cinema.js). Here is the place itself:

    extend(world, tileset, frame)   the world with the cinema, the one given untouched
    refused(world, wider, scene, tileset)
                                    why a world so made cannot be used, line by line
    definitions(places)             its pictures as the tileset's manifest says them
    wall_set(like, places)          and the style of its walls
    laid(busy, across, down, first) where each goes in the atlas (art.py)
    art_refused(places, taken, across, down)
                                    why they cannot be drawn from where an art dir has them

Everything the hall was made with is `Rooted`, as what stands in the forest:
it stays where it is. Members furnish the rest of the hall as any room.

Nothing here opens a file. SPDX-License-Identifier: AGPL-3.0-or-later
"""
import copy

COMMONS, HALL, BUILDING = 1, 6, 10      # the map outside, and the ids of the hall and of the building
FIRST_ID = 300001                       # above those of forest.py
TILE = 16


def _picture(name, wide, high, foot, solid=True, kind="Sprite", count=1, ms=0):
    """`foot`: how many rows of ground it takes, its last ones."""
    return {"name": name, "wide": wide, "high": high, "foot": foot, "solid": solid, "kind": kind, "count": count, "ms": ms}


_tile = lambda name: _picture(name, 1, 1, 1, False, "Tile")
# "Tile" for what members do not furnish with (as the scenery of the forest)
PICTURES = {
    # Its bulbs go round in three pictures
    "buildings.cinema": _picture("Cinema", 12, 11, 5, count=3, ms=260),
    # The stage, in the order it is drawn: the curtain hangs between the first two
    "cinema.screen": _picture("Screen", 23, 10, 9, kind="Tile"),
    "cinema.drapes": _picture("Drapes", 23, 10, 9, False, "Tile"),
    "cinema.boards": _picture("Stage", 23, 3, 3, kind="Tile"),
    "cinema.seat": _picture("Cinema seat", 1, 2, 1),
    "cinema.projector": _picture("Projector", 1, 2, 1),
    "cinema.popcorn": _picture("Popcorn cart", 2, 3, 1),
    "cinema.ropes": _picture("Gold ropes", 3, 2, 1),
    **{f"cinema.carpet.{n}": _tile("Hall carpet") for n in range(4)},
    **{f"cinema.runner.{n}": _tile("Aisle") for n in range(3)},
    **{f"cinema.red.{n}": _tile("Red carpet") for n in range(4)},
    **{f"cinema.red.end.{n}": _tile("Red carpet") for n in range(4)},
}
WALLS = "cinema.velvet"
WALL_BLOCK = (8, 7)                     # the tiles a style of wall takes in the atlas
SIZES = {**{key: (item["wide"], item["high"]) for key, item in PICTURES.items()}, WALLS: WALL_BLOCK}
DOORS = range(4, 8)                     # of the 12 columns of the building, on its last row

# Where it stands: the way north of the fountain ends at its doors
GROUND = (20, 6, 12, 5)
WAY = range(24, 28)                     # the columns of that way, and the red carpet on it
CARPET = range(11, 14)
ROPES = ((20.5, 11), (28.5, 11))

WIDTH, HEIGHT = 23, 20
MAT = (11, 18)                          # where one comes in, and leaves
STAGE = 11                              # the rows the stage takes
AISLE = range(10, 13)
ROWS = (12.5, 14, 15.5)
# Of the seats of a row, from the aisle to the wall: how much further forward
# each stands, so that the row bends around the screen
BEND = (0, 0, 0, 0.25, 0.25, 0.5, 0.5)
PROJECTOR, POPCORN, TREE = (11, 15.5), (1, 16.25), (20, 16.25)


def seats():
    """The place of each seat, row by row, from the left."""
    out = []
    for y in ROWS:
        out += [(AISLE.start - 1 - n, y - BEND[n]) for n in reversed(range(len(BEND)))]
        out += [(AISLE.stop + n, y - BEND[n]) for n in range(len(BEND))]
    return out


def definitions(places):
    """The pictures as the manifest says them. places: key -> [x, y], the
    first frame of the one that moves; an art dir without them has none."""
    out = []
    for key, item in PICTURES.items():
        wide, high, foot = item["wide"], item["high"], item["foot"]
        x, y = places.get(key, (0, 0))
        mask = ["solid" if item["solid"] and row >= high - foot else "empty" for row in range(high) for _ in range(wide)]
        if key == "buildings.cinema":
            for column in DOORS:
                mask[(high - 1) * wide + column] = "door"
        out.append({"Kind": item["kind"], "Name": item["name"], "Key": key, "GroupKey": "Cinema", "X": x, "Y": y, "Width": wide, "Height": high,
                    "FootprintWidth": wide, "FootprintHeight": foot, "PlacementLayer": "Furniture", "SupportsItems": False, "Collision": mask})
    return out


def wall_set(like, places):
    """The style of its walls, as the manifest says one: `like` is another."""
    x, y = places.get(WALLS, (0, 0))
    return {**like, "Key": WALLS, "Name": "Velvet", "OriginX": x * TILE, "OriginY": y * TILE, "TopColor": "#54405a", "FaceColor": "#b15855"}


def frames(places):
    """Those that move, as `frames` of the manifest."""
    return {key: {"x": places[key][0], "y": places[key][1], "count": item["count"], "step": item["wide"] + 1, "ms": item["ms"]}
            for key, item in PICTURES.items() if item["count"] > 1}


def cells_of(key, x, y):
    wide, high = SIZES[key]
    count = PICTURES[key]["count"] if key in PICTURES else 1
    return {(x + n * (wide + 1) + dx, y + dy) for n in range(count) for dx in range(wide) for dy in range(high)}


def cells(places):
    """The cells of the atlas they are drawn from."""
    return {cell for key, (x, y) in places.items() for cell in cells_of(key, x, y)}


def laid(busy, across, down, first):
    """Where each picture goes in an atlas whose cells `busy` are taken, from
    row `first` down, a free cell around each: the highest first, each as far
    to the right as it goes. None when one has no place left."""
    busy, places = set(busy), {}
    for key in sorted(SIZES, key=lambda key: (-SIZES[key][1], -SIZES[key][0], key)):
        wide, high = SIZES[key]
        wide = (PICTURES[key]["count"] if key in PICTURES else 1) * (wide + 1) - 1
        at = next(((x, y) for y in range(max(1, first), down - high) for x in range(across - wide - 1, 0, -1)
                   if not any((cx, cy) in busy for cy in range(y - 1, y + high + 1) for cx in range(x - 1, x + wide + 1))), None)
        if at is None:
            return None
        places[key] = list(at)
        busy |= cells_of(key, *at)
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


def extend(world, tileset, frame):
    """frame(walls, x, y): the picture of a wall among others (houses.py)."""
    world = copy.deepcopy(world)
    ids = iter(range(FIRST_ID, FIRST_ID + 100000))

    def put(map_id, key, x, y, z=0, rooted=False):
        blocks = z >= 0 and (key.startswith("wall:") or tileset.definitions[key].blocks_movement)
        world["Objects"].append({"Id": next(ids), "MapId": map_id, "DefinitionKey": key, "X": x, "Y": y, "Rotation": 0, "ZIndex": z,
                                 "BlocksMovement": blocks, **({"Rooted": True} if rooted else {})})

    x, y, width, height = GROUND
    world["Buildings"].append({"Id": BUILDING, "MapId": COMMONS, "InteriorMapId": HALL, "PlotId": None, "Name": "Cinema",
                               "Description": "A film or a live, on the big screen, all together.", "X": x, "Y": y, "Width": width, "Height": height,
                               "DoorX": WAY.start + 1, "DoorY": y + height - 1, "SpriteKey": "buildings.cinema", "VoiceMode": 0, "ForSale": False, "Price": 0})
    # Over the way, which stays as it was, and under whatever stands
    for row in CARPET:
        for n, column in enumerate(WAY):
            put(COMMONS, f"cinema.red.{'end.' if row == CARPET[-1] else ''}{n}", column, row, -20)
    for at in ROPES:
        put(COMMONS, "cinema.ropes", *at, rooted=True)

    studio = next(m for m in world["Maps"] if m["Id"] == 5)
    world["Maps"].append({**studio, "Id": HALL, "Name": "Cinema", "ParentBuildingId": BUILDING, "Width": WIDTH, "Height": HEIGHT,
                          "SpawnX": MAT[0], "SpawnY": MAT[1]})
    for row in range(HEIGHT):
        for column in range(WIDTH):
            aisle = column in AISLE and row >= STAGE
            put(HALL, f"cinema.runner.{column - AISLE.start}" if aisle else f"cinema.carpet.{column % 2 + 2 * (row % 2)}", column, row, -100)
    walls = {(column, row) for column in range(WIDTH) for row in range(HEIGHT)
             if column in (0, WIDTH - 1) or row == 0 or (row == HEIGHT - 1 and abs(column - MAT[0]) > 1)}
    for column, row in sorted(walls, key=lambda at: (at[1], at[0])):
        put(HALL, f"wall:{WALLS}:{frame(walls, column, row)}", column, row, 10)
    for key, row in (("cinema.screen", 0), ("cinema.drapes", 0), ("cinema.boards", 8)):
        put(HALL, key, 0, row)
    for at in seats():
        put(HALL, "cinema.seat", *at, rooted=True)
    for key, at in (("cinema.projector", PROJECTOR), ("cinema.popcorn", POPCORN), ("decor.indoor-tree", TREE)):
        put(HALL, key, *at, rooted=True)
    return world


def refused(world, wider, scene, tileset):
    """What is wrong with a world extend() made, in words. scene: scene.py."""
    wrong = []
    for name in ("Buildings", "Objects", "Plots", "Maps"):
        after = {item["Id"]: item for item in wider[name]}
        if len(after) != len(wider[name]):
            wrong.append(f"two of its {name} have the same id")
        wrong += [f"{name} {item['Id']} of the village is not as it was" for item in world[name] if after.get(item["Id"]) != item]
    if wrong:
        return wrong

    # Its ground is free, and what is before it: nothing of the village is moved for it
    x, y, width, height = GROUND
    commons = next(m for m in wider["Maps"] if m["Id"] == COMMONS)
    if y + height - PICTURES["buildings.cinema"]["high"] < 0:
        wrong.append("its roof is cut by the edge of the map")
    own = {(x + dx, y + dy) for dx in range(width) for dy in range(height)} | {(column, row) for column in WAY for row in CARPET}
    own |= {(int(left) + n, row) for left, row in ROPES for n in range(4)}
    for item in world["Objects"]:
        if item["MapId"] == COMMONS and item["ZIndex"] > -100:
            wide, high = tileset.footprint(item["DefinitionKey"])
            if any((item["X"] + dx, item["Y"] + dy) in own for dx in range(wide) for dy in range(high)):
                wrong.append(f"{item['DefinitionKey']} stands there, at ({item['X']}, {item['Y']})")
    for what in (*(b for b in world["Buildings"] if b["MapId"] == COMMONS), *(p for p in world["Plots"] if p["MapId"] == COMMONS)):
        if any((what["X"] + dx, what["Y"] + dy) in own for dx in range(what["Width"]) for dy in range(what["Height"])):
            wrong.append(f"{what['Name']} is there")
    if any((column + n, row) in own for column, row, many in scene.shut_by_forest(commons) for n in range(many)):
        wrong.append("the forest is there")

    # From the mat of the hall one walks to every seat, and to the cart
    hall = next(m for m in wider["Maps"] if m["Id"] == HALL)
    objects = [o for o in wider["Objects"] if o["MapId"] == HALL]
    collision, step = scene.CollisionMap(tileset, hall, objects, []), 1 / scene.QUARTERS
    seen, left = {MAT}, [MAT]
    while left:
        at = left.pop()
        for near in ((at[0] + step, at[1]), (at[0] - step, at[1]), (at[0], at[1] + step), (at[0], at[1] - step)):
            if near not in seen and collision.walkable(*near):
                seen.add(near)
                left.append(near)
    for item in objects:
        if item.get("Rooted"):
            wide, high = tileset.footprint(item["DefinitionKey"])
            away = lambda place: max(item["X"] - place[0], place[0] - (item["X"] + wide - 1), 0) + max(item["Y"] - place[1], place[1] - (item["Y"] + high - 1), 0)
            if not any(away(place) <= 1 for place in seen):
                wrong.append(f"one cannot walk to {item['DefinitionKey']} at ({item['X']}, {item['Y']})")
    if any(place[1] < STAGE - 0.5 for place in seen):
        wrong.append("one walks on the stage")
    return wrong
