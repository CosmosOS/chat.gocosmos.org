#!/usr/bin/env python3
"""What members pick up, carry, hold and wear.

Valour's village has furniture, and nothing one could put in a bag. These are
the things of ours: small, lying about the forest, the commons and the rooms,
where whoever comes first picks them up. One puts them in a bag, holds one,
wears one on the head and one on the face, and lays them down again for
anybody to take. None of them furnishes: a thing blocks nothing, and a piece
of furniture is not carried.

Each is good for something, or is worn: food is eaten, a shovel digs, a flower
is planted. A thing that would only lie there does not belong in this list.

    KINDS               the things there are, a line each: to add one, add it
                        there and pack the artwork again (art.py)
    MARKS               what is drawn on the ground of what one did with them
    picture(item, open_picture, blank)
                        its picture, one tile (art.py)
    refused(places)     what is wrong with that list, in words
    drawn(places)       the same for the page (web/items.js)
    walk(...)           and for the live server (live.py, Items)

Some pictures are LimeZu's, from the two packs the village is drawn with. The
others, nearly all that is worn among them, are drawn for the village
(drawings.py), at the size of a member's token. Nothing here opens a file.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

TILE = 16                               # a picture is a tile, in pixels
SLOTS = ("hand", "head", "face")        # where one wears a thing. Anything else is held
STACK = 99                              # the most of one thing in a bag, or in one heap
ROOM = 20                               # and how many different ones a bag holds
# Where things are found by themselves. What is buried lies where one can dig,
# in the forest and on the commons, and nobody sees it
PLACES = ("forest", "village", "rooms", "buried")
# Where a member's hand is, in pixels of the artwork from the middle of their
# token, across and down: on its edge, toward the lower right
HAND = (7.5, 3)

INTERIORS = "1_Interiors/16x16/Theme_Sorter_Shadowless_Singles"
EXTERIORS = "Modern_Exteriors_16x16/ME_Theme_Sorter_16x16"
# How a source is written -> (the pack, its file)
SOURCES = {
    "garden": ("exteriors", f"{EXTERIORS}/17_Garden_Singles_16x16/ME_Singles_Garden_16x16_%s.png"),
    "added": ("exteriors", "Modern_Exteriors_16x16/Character_Generator_Addons_16x16/Accessory_%s_16x16.png"),
    "kitchen": ("interiors", f"{INTERIORS}/12_Kitchen_Singles_Shadowless/Kitchen_Singles_Shadowless_%s.png"),
}
DRAWN = "drawn"                         # or this and a name of drawings.py, which no pack has


# The pieces of furniture one does something at, by how their key begins. Of
# the racks of fishing rods only the one the forest was made with is by a pond
POND = ("forest.fishing",)
WATER = ("decor.stone-fountain", "civic.stone-fountain", "bathroom.sink", "bathroom.vanity", *POND)
FIRE = ("forest.campfire",)
MUSHROOM = ("forest.house.mushroom",)
# What can be done with a thing -> (the pieces it is done at, None for
# anywhere, whether the thing is held for it, how long one stays there for it,
# in seconds, the shortest and the longest). live.py does them
DEEDS = {
    "eat": (None, False, None), "shrink": (None, False, None), "read": (None, False, None), "plant": (None, False, None),
    "dig": (None, True, None), "throw": (None, True, None), "water": (None, True, None),
    "fill": (WATER, True, None), "open": (MUSHROOM, False, None),
    "fish": (POND, True, (4, 9)), "grill": (FIRE, False, (3, 3)),
}
FAST, SMALL = 60, 60                    # how long one walks faster, and is small (seconds)
FEAST = 180                             # and after a grilled fish
# What two things make, one of each
MAKES = {"rod": ("stick", "rope")}
# What another becomes: a bucket full of water and empty again, a fish grilled
TURNS = {"bucket": "bucket.full", "bucket.full": "bucket", "fish.raw": "fish.grilled"}
CATCH = "fish.raw"
# What the fish never refuse, and what is only had from an animal (fauna/)
BAIT = "worm"
GIVEN = (BAIT,)
# What digging gives where nothing was buried, and how often each
LOOT = {"stick": 5, "mushroom": 4, "rope": 3, "key": 2, "book": 1}
# What a hat is good for: finding what is buried, digging, grilling two at once
POWERS = {"hat.detective": "find", "helmet": "dig", "hat.chef": "grill"}
# What one sees farther with
FAR = "binoculars"
# The list of sayings.py a book is read from
READ = "forest.tree.old"


def source(name):
    """(the pack, the file) of a source."""
    kind, _, what = name.partition(":")
    pack, file = SOURCES[kind]
    return pack, file % what


def thing(key, name, found, many, picture, grip, use=None, hint="", crop=None):
    """One that is held. `found`: where it lies about by itself, and `many` how
    many of it at once: None and 0 for one that is only made, caught or won.
    `grip`: where the hand is on its picture, across and down from the corner
    of the tile: three pixels at most from its left edge, or it hides the face
    of who holds it, and low enough not to hang over their name. `use`: what
    one does with it, (one of DEEDS, the words of the button, what is read over
    whoever does it, None for what shows by itself). `hint`: what it is for, as
    the bag says it. `crop`: the part of the picture that is it."""
    return {"key": key, "name": name, "slot": "hand", "found": found, "many": many, "source": picture, "crop": crop, "use": use, "hint": hint,
            "right": HAND[0] + TILE / 2 - grip[0], "low": HAND[1] + TILE - grip[1]}


def worn(key, name, slot, picture, right, low, hint="Just for style.", crop=None):
    """One that is worn. None lies about: they are behind the door of the
    mushroom house. `right` and `low`: where the middle of its picture is, and
    its bottom, on whoever wears it, in pixels of the artwork to the right of
    the middle of their token and under it."""
    return {"key": key, "name": name, "slot": slot, "found": None, "many": 0, "source": picture, "crop": crop, "use": None, "hint": hint,
            "right": right, "low": low}


def food(label="Eat", deed="eat"):
    return deed, label


FASTER = "it: it feeds you, and you walk faster for a minute."
FLOWER = "Plant it on grass and water it: five minutes later there are three."
PLANT = ("plant", "Plant")
KINDS = (
    # --- in the forest ---------------------------------------------------
    thing("apple", "Apple", "forest", 8, "drawn:apple", (6, 15), food(), "Eat " + FASTER),
    thing("mushroom", "Mushroom", "forest", 8, "drawn:mushroom", (5, 15), food(), "Eat " + FASTER),
    thing("mushrooms.red", "Red mushrooms", "forest", 6, "drawn:mushrooms.red", (5, 15), food(deed="shrink"),
          "Eat them: you are small for a minute."),
    thing("stick", "Stick", "forest", 8, "drawn:stick", (6, 14), None, "With a rope it makes a fishing rod."),
    thing("rope", "Rope", "forest", 2, "drawn:rope", (5, 13), None, "With a stick it makes a fishing rod."),
    thing("binoculars", "Binoculars", "forest", 1, "drawn:binoculars", (5, 13), None, "Hold them: outdoors you see farther."),
    # --- on the commons --------------------------------------------------
    thing("flower.pink", "Pink flower", "village", 4, "drawn:flower.pink", (6, 15), PLANT, FLOWER),
    thing("flower.red", "Red flower", "village", 4, "garden:Medium_Red_Flower", (7, 14), PLANT, FLOWER),
    thing("flower.white", "White flower", "village", 4, "garden:Medium_White_Flower", (5, 14), PLANT, FLOWER),
    thing("sunflower", "Sunflower", "village", 3, "garden:Small_Sunflower", (5, 14), PLANT, FLOWER),
    thing("basketball", "Basketball", "village", 1, "drawn:basketball", (5, 15), ("throw", "Throw"),
          "Hold it and throw it: who is there with a free hand catches it."),
    thing("shovel", "Shovel", "village", 2, "drawn:shovel", (3, 14), ("dig", "Dig"), "Hold it and dig, on grass or earth."),
    thing("bucket", "Red bucket", "village", 2, "drawn:bucket", (4, 13), ("fill", "Fill"),
          "Hold it and fill it: a fountain, a sink, the pond."),
    # --- in the rooms ----------------------------------------------------
    thing("coffee", "Mug of coffee", "rooms", 4, "drawn:coffee", (4, 13), food("Drink"), "Drink " + FASTER),
    thing("donut", "Donut", "rooms", 3, "drawn:donut", (5, 14), food(), "Eat " + FASTER),
    thing("bread", "Bread", "rooms", 2, "kitchen:214", (4, 14), food(), "Eat " + FASTER),
    thing("orange", "Orange", "rooms", 3, "drawn:orange", (6, 15), food(), "Eat " + FASTER),
    thing("book", "Old book", "rooms", 3, "drawn:book", (5, 14), ("read", "Read"), "Read it aloud: it knows about operating systems."),
    # --- in the ground, and what one makes, catches and fills ------------
    thing("key", "Big key", "buried", 3, "drawn:key", (3, 12), ("open", "Unlock the door"),
          "It opens the mushroom house, in the forest, once."),
    thing("rod", "Fishing rod", None, 0, "drawn:rod", (2, 14), ("fish", "Fish"), "Hold it and fish at the pond, in the forest."),
    thing("fish.raw", "Raw fish", None, 0, "drawn:fish.raw", (3, 13), ("grill", "Grill a fish"), "Grill it at a campfire."),
    thing("fish.grilled", "Grilled fish", None, 0, "drawn:fish.grilled", (3, 13), food(),
          "Eat it: a real meal, and you walk faster for three minutes."),
    thing("worm", "Worm", None, 0, "drawn:worm", (4, 13), None, "Have one on you when you fish: the fish does not get away."),
    thing("bucket.full", "Bucket of water", None, 0, "drawn:bucket.full", (4, 13), ("water", "Water"),
          "Hold it and water the flowers planted around you."),
    # --- worn on the head. A hat leaves the middle of the token to be seen,
    # and a peak is on the side where there is no hand
    worn("cap.red", "Red cap", "head", "drawn:cap.red", -1, -2),
    worn("cap.blue", "Blue cap", "head", "drawn:cap.blue", -1, -2),
    worn("beanie", "Beanie", "head", "drawn:beanie", 0, -2),
    worn("hat.detective", "Detective hat", "head", "drawn:hat.detective", 0, -2, "Wear it: you see where keys are buried."),
    worn("hat.chef", "Chef hat", "head", "drawn:hat.chef", 0, -2, "Wear it: you grill two fish at once."),
    worn("helmet", "Work helmet", "head", "added:20_Worker_Helmet", -1, -2, "Wear it: you find twice as much when you dig.", (32, 0, 48, 32)),
    # --- and on the face -------------------------------------------------
    worn("glasses", "Glasses", "face", "drawn:glasses", 0.5, 3),
    worn("glasses.red", "Red glasses", "face", "drawn:glasses.red", 0.5, 3),
)

# On the ground: a hole somebody dug, a flower that waits for water, one that
# has it, and where something is buried, for whoever can see that
MARKS = {"mark.hole": "drawn:hole", "mark.sprout": "drawn:sprout", "mark.wet": "drawn:sprout.wet", "mark.buried": "drawn:buried"}


def picture(item, open_picture, blank):
    """Its picture: a tile, the thing at its bottom, in the middle. What is
    see-through in the pack is a shadow, and is left out: the page draws its
    own. `open_picture(source)` gives the picture of a source, `blank(w, h)`
    an empty one."""
    sheet = open_picture(item["source"])
    left, top, right, bottom = item.get("crop") or (0, 0, *sheet.size)
    part = sheet.crop((left, top, min(right, sheet.width), min(bottom, sheet.height)))
    kept = blank(*part.size)
    for y in range(part.height):
        for x in range(part.width):
            red, green, blue, alpha = part.getpixel((x, y))
            if alpha == 255:
                kept.putpixel((x, y), (red, green, blue, alpha))
    box = kept.getbbox()
    if box is None:
        raise ValueError(f"{item['key']}: nothing is drawn where it is read")
    kept = kept.crop(box)
    if kept.width > TILE or kept.height > TILE:
        raise ValueError(f"{item['key']} is {kept.width} by {kept.height} pixels: more than a tile")
    tile = blank(TILE, TILE)
    tile.paste(kept, ((TILE - kept.width) // 2, TILE - kept.height))
    return tile


def pictures():
    """All that has a picture in the atlas: the things, then the marks."""
    return [*KINDS, *({"key": key, "source": source} for key, source in MARKS.items())]


def refused(places=None, taken=frozenset(), across=0, down=0):
    """What is wrong with the list, and with where an art dir has its pictures:
    `places`, key -> [x, y] in tiles of an atlas of `across` by `down`, whose
    cells `taken` something else is drawn from. None: there is no art."""
    wrong, keys = [], [item["key"] for item in pictures()]
    wrong += [f"twice {key}" for key in sorted({key for key in keys if keys.count(key) > 1})]
    for item in KINDS:
        if item["slot"] not in SLOTS or item["found"] not in (*PLACES, None) or item["source"].partition(":")[0] not in (*SOURCES, DRAWN):
            wrong.append(f"{item['key']}: a slot, a place or a source there is none of")
        if not (1 <= item["many"] <= STACK if item["found"] else item["many"] == 0) or not (item["name"].isascii() and 0 < len(item["name"]) <= 24):
            wrong.append(f"{item['key']}: how many, or its name")
        if item["use"] and item["use"][0] not in DEEDS:
            wrong.append(f"{item['key']}: nobody knows how to {item['use'][0]}")
        # Two lines of the bag (web/village.css)
        if not (item["hint"].isascii() and 0 < len(item["hint"]) <= 68):
            wrong.append(f"{item['key']}: what it is for, in a few words")
        if not all(-TILE <= item[way] <= TILE for way in ("right", "low")):
            wrong.append(f"{item['key']} is not on who wears it")
    known = {item["key"]: item for item in KINDS}
    strange = {FAR, *GIVEN, *MAKES, *(part for parts in MAKES.values() for part in parts), *TURNS, *TURNS.values(), *LOOT, *POWERS, CATCH} - set(known)
    wrong += [f"{key} is made, found or worn, and there is no such thing" for key in sorted(strange)]
    wrong += [f"{key} is no hat" for key in POWERS if key in known and known[key]["slot"] != "head"]
    # Whatever is neither found, dug up, made, caught nor turned into is behind the door of the mushroom
    wrong += [f"nobody ever has {key}" for key, item in known.items()
              if not item["found"] and item["slot"] == "hand" and key not in {*MAKES, *TURNS.values(), *LOOT, *GIVEN, CATCH}]
    if places is None:
        return wrong
    if not isinstance(places, dict) or set(places) != set(keys):
        return wrong + ["an art dir packed without them, or with others: pack it again (art.py)"]
    seen = set(taken)
    for key, at in places.items():
        if not (isinstance(at, list) and len(at) == 2 and all(type(n) is int for n in at)):
            wrong.append(f"{key}: a place that is not two whole numbers")
        elif not (0 <= at[0] < across and 0 <= at[1] < down):
            wrong.append(f"{key} is outside the atlas")
        elif tuple(at) in seen:
            wrong.append(f"{key} is over another picture")
        else:
            seen.add(tuple(at))
    return wrong


def drawn(places=None):
    """The things as the page wants them. `at`: where the picture is in the
    atlas, in tiles, or null without artwork. `right` and `low`: where it is
    on whoever has it on (worn), and `hand` where their hand is. `use`: what
    one does with it, or null."""
    places = places or {}
    return {"tile": TILE, "stack": STACK, "room": ROOM, "hand": HAND, "makes": {key: list(parts) for key, parts in MAKES.items()},
            "powers": POWERS, "far": FAR, "marks": {key: places.get(key) for key in MARKS}, "kinds": [
                {"key": item["key"], "name": item["name"], "slot": item["slot"], "right": item["right"], "low": item["low"], "hint": item["hint"],
                 "use": item["use"] and {"do": item["use"][0], "label": item["use"][1],
                                         "at": list(DEEDS[item["use"][0]][0] or ()), "held": DEEDS[item["use"][0]][1]},
                 "at": places.get(item["key"])}
                for item in KINDS]}


def is_earth(key):
    """Whether one can dig in a ground of that key, and plant in it: grass, a
    path, dead leaves. Not in paving, planks, water nor rock."""
    return not key.startswith(("floor.", "forest.floor.planks", "forest.floor.pond", "forest.floor.cliff", "forest.floor.ripple"))


def in_rows(tiles):
    """Tiles as short rows, [x, y, how many...]."""
    rows = []
    for x, y in sorted(tiles, key=lambda tile: (tile[1], tile[0])):
        if rows and rows[-2] == y and rows[-3] + rows[-1] == x:
            rows[-1] += 1
        else:
            rows += [x, y, 1]
    return rows


def by_doors(m):
    """The tiles by a door of that map, or by where one comes in."""
    doors = [m["spawnTile"]] + [door for b in m["buildings"] for door in b["entranceTiles"]]
    return {(door["x"] + dx, door["y"] + dy) for door in doors for dx in range(-1, 2) for dy in range(-1, 3)}


def earth(built):
    """Where the ground can be dug, as the world was built: map id -> tiles.
    What stands there is the live server's to say, and whose the land is."""
    soft = {}
    for m in built["maps"]:
        if m["mapKind"] != "Outdoor":
            continue
        hard = by_doors(m)
        hard |= {(d["x"] + dx, d["y"] + dy) for d in m["groundTiles"] if not is_earth(d["definitionKey"])
                 for dx in range(d["width"]) for dy in range(d["height"])}
        floor = (m.get("forest") or {}).get("floor") or {"keys": {}, "layers": []}
        for rows in floor["layers"]:
            hard |= {(x, y) for y, row in enumerate(rows) for x, mark in enumerate(row) if mark != "." and not is_earth(floor["keys"][mark])}
        soft[m["id"]] = {(x, y) for x in range(m["width"]) for y in range(m["height"])} - hard
    return soft


def spots(built, tileset, village, shut):
    """Where things lie about by themselves, in the world as built: place ->
    map id -> tiles as short rows, [x, y, how many...]. Never where a picture
    drawn after them would hide them, nor by a door, nor on a parcel. And
    where they are buried: there, outdoors, where one can dig. Then where a
    storm may leave them, map id -> tiles: outdoors, parcels included, and
    before the doors, or what is laid there would never go.
    `built`: the scene. `village`: how wide and how high the commons are.
    `shut(map id, x, y)`: whether one cannot walk to the middle of that tile."""
    found, soft, outside = {place: {} for place in PLACES}, earth(built), {}
    for m in built["maps"]:
        outdoors, hidden, near = m["mapKind"] == "Outdoor", set(), by_doors(m)
        stands = [(d["definitionKey"], d["x"], d["y"], d["width"], d["height"]) for d in m["decorations"]]
        stands += [(b["spriteKey"], b["x"], b["y"], b["width"], b["height"]) for b in m["buildings"]]
        if m.get("forest"):
            stands += [(key, x, y, *m["forest"]["sizes"][key]) for key, x, y in m["forest"]["standing"]]
        for key, x, y, width, height in stands:
            sprite = tileset.definitions.get(key)
            wide, high = (sprite.width, sprite.height) if sprite else (width, height + 1)
            # In the middle of its ground, up from the bottom of it
            left, foot = x + (width - wide) / 2, y + height
            hidden |= {(tx, ty) for tx in range(int(left // 1), int(-(-(left + wide) // 1))) for ty in range(int(foot - high), int(foot))}
        plots = {(plot["x"] + dx, plot["y"] + dy) for plot in m["plots"] for dx in range(plot["width"]) for dy in range(plot["height"])}
        clear = {(x, y) for x in range(m["width"]) for y in range(m["height"]) if (x, y) not in hidden and not shut(m["id"], x, y)}
        free = clear - near - plots
        if outdoors:
            outside[m["id"]] = in_rows(clear)
        commons = {(x, y) for x, y in free if x < village[0] and y < village[1]}
        there = {"village": commons, "forest": free - commons, "buried": free & soft[m["id"]]} if outdoors else {"rooms": free}
        # What lies in a room was left there by whoever lives in the village: nobody does in the dungeon of the castle
        if m.get("closed"):
            there = {}
        for place, tiles in there.items():
            if tiles:
                found[place][m["id"]] = in_rows(tiles)
    return found, outside


def walk(built, tileset, village, shut, grounds):
    """The things as the live server wants them: what each is worn on, how many
    of each lie about by themselves, and where, and what one does with them.
    `outside`: where a storm may leave them.
    `earth`: where the ground can be dug, and `paint` which of the `grounds`
    members paint can be. And `tall`: how large the pictures are of the pieces
    whose picture is larger than their ground, since a thing is not put behind
    one a member placed."""
    sizes = {item["key"]: (item["width"], item["height"], item["footprintWidth"], item["footprintHeight"]) for item in built["buildCatalog"]}
    long = {"fish.grilled": FEAST}
    found, outside = spots(built, tileset, village, shut)
    return {"stack": STACK, "room": ROOM, "kinds": {item["key"]: item["slot"] for item in KINDS},
            "found": {item["key"]: [item["found"], item["many"]] for item in KINDS if item["found"]}, "spots": found, "outside": outside,
            "uses": {item["key"]: item["use"][0] for item in KINDS if item["use"]},
            "deeds": {do: {"at": at and list(at), "held": held, "stay": stay} for do, (at, held, stay) in DEEDS.items()},
            "lasts": {item["key"]: long.get(item["key"], SMALL if item["use"][0] == "shrink" else FAST)
                      for item in KINDS if item["use"] and item["use"][0] in ("eat", "shrink")},
            "makes": MAKES, "turns": TURNS, "pond": list(POND), "catch": CATCH, "bait": BAIT, "loot": LOOT, "powers": POWERS, "read": READ,
            "earth": {map_id: in_rows(tiles) for map_id, tiles in earth(built).items()}, "paint": [key for key in grounds if is_earth(key)],
            "tall": {key: [wide, high] for key, (wide, high, w, h) in sizes.items() if (wide, high) != (w, h)}}
