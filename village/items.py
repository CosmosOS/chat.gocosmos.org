#!/usr/bin/env python3
"""What members pick up, carry, hold and wear.

Valour's village has furniture, and nothing one could put in a bag. These are
the things of ours: small, lying about the forest, the commons and the rooms,
where whoever comes first picks them up. One puts them in a bag, holds one,
wears one on the head and one on the face, and lays them down again for
anybody to take. None of them furnishes: a thing blocks nothing, and a piece
of furniture is not carried.

    KINDS               the things there are, a line each: to add one, add it
                        there and pack the artwork again (art.py)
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
PLACES = ("forest", "village", "rooms")
# Where a member's hand is, in pixels of the artwork from the middle of their
# token, across and down: on its edge, toward the lower right
HAND = (7.5, 3)

INTERIORS = "1_Interiors/16x16/Theme_Sorter_Shadowless_Singles"
EXTERIORS = "Modern_Exteriors_16x16/ME_Theme_Sorter_16x16"
# How a source is written -> (the pack, its file)
SOURCES = {
    "camp": ("exteriors", f"{EXTERIORS}/11_Camping_Singles_16x16/ME_Singles_Camping_16x16_%s.png"),
    "garden": ("exteriors", f"{EXTERIORS}/17_Garden_Singles_16x16/ME_Singles_Garden_16x16_%s.png"),
    "army": ("exteriors", f"{EXTERIORS}/23_MIlitary_Base_Singles_16x16/23_MIlitary_Base_16x16_%s.png"),
    "added": ("exteriors", "Modern_Exteriors_16x16/Character_Generator_Addons_16x16/Accessory_%s_16x16.png"),
    "sport": ("interiors", f"{INTERIORS}/6_Music_and_Sport_Shadowless/Music_and_Sport_Singles_Shadowless_%s.png"),
    "halloween": ("interiors", f"{INTERIORS}/11_Halloween_Singles_Shadowless/Halloween_Singles_Shadowless_%s.png"),
    "kitchen": ("interiors", f"{INTERIORS}/12_Kitchen_Singles_Shadowless/Kitchen_Singles_Shadowless_%s.png"),
    "winter": ("interiors", f"{INTERIORS}/15_Christmas_Singles_Shadowless/Christmas_SIngles_Shadowless_%s.png"),
}
DRAWN = "drawn"                         # or this and a name of drawings.py, which no pack has


def source(name):
    """(the pack, the file) of a source."""
    kind, _, what = name.partition(":")
    pack, file = SOURCES[kind]
    return pack, file % what


def thing(key, name, found, many, picture, grip, crop=None):
    """One that is held. `found`: where it lies about by itself, and `many` how
    many of it at once. `grip`: where the hand is on its picture, across and
    down from the corner of the tile: three pixels at most from its left edge,
    or it hides the face of who holds it, and low enough not to hang over their
    name. `crop`: the part of the picture that is it."""
    return {"key": key, "name": name, "slot": "hand", "found": found, "many": many, "source": picture, "crop": crop,
            "right": HAND[0] + TILE / 2 - grip[0], "low": HAND[1] + TILE - grip[1]}


def worn(key, name, slot, found, many, picture, right, low, crop=None):
    """One that is worn. `right` and `low`: where the middle of its picture is,
    and its bottom, on whoever wears it, in pixels of the artwork to the right
    of the middle of their token and under it."""
    return {"key": key, "name": name, "slot": slot, "found": found, "many": many, "source": picture, "crop": crop,
            "right": right, "low": low}


KINDS = (
    # --- in the forest ---------------------------------------------------
    thing("apple", "Apple", "forest", 8, "drawn:apple", (6, 15)),
    thing("mushroom", "Mushroom", "forest", 8, "drawn:mushroom", (5, 15)),
    thing("mushrooms.red", "Red mushrooms", "forest", 6, "drawn:mushrooms.red", (5, 15)),
    thing("pine-cone", "Pine cone", "forest", 8, "drawn:pine-cone", (7, 15)),
    thing("stick", "Stick", "forest", 8, "drawn:stick", (6, 14)),
    thing("rope", "Rope", "forest", 2, "drawn:rope", (5, 13)),
    thing("lantern", "Lantern", "forest", 3, "camp:Lantern_4", (4, 13)),
    thing("binoculars", "Binoculars", "forest", 1, "drawn:binoculars", (5, 13)),
    thing("skull", "Skull", "forest", 1, "drawn:skull", (5, 14)),
    thing("pumpkin", "Small pumpkin", "forest", 3, "halloween:4", (5, 14)),
    # --- on the commons --------------------------------------------------
    thing("flower.pink", "Pink flower", "village", 4, "drawn:flower.pink", (6, 15)),
    thing("flower.red", "Red flower", "village", 4, "garden:Medium_Red_Flower", (7, 14)),
    thing("flower.white", "White flower", "village", 4, "garden:Medium_White_Flower", (5, 14)),
    thing("sunflower", "Sunflower", "village", 3, "garden:Small_Sunflower", (5, 14)),
    thing("ball.beach", "Beach ball", "village", 1, "camp:Ball_1", (6, 15)),
    thing("basketball", "Basketball", "village", 1, "drawn:basketball", (5, 15)),
    thing("can", "Empty can", "village", 3, "drawn:can", (7, 14)),
    thing("shovel", "Shovel", "village", 2, "drawn:shovel", (3, 14)),
    thing("bucket", "Red bucket", "village", 2, "drawn:bucket", (4, 13)),
    thing("key", "Big key", "village", 1, "drawn:key", (3, 12)),
    thing("candy-cane", "Candy cane", "village", 3, "drawn:candy-cane", (6, 14)),
    # --- in the rooms ----------------------------------------------------
    thing("coffee", "Mug of coffee", "rooms", 4, "drawn:coffee", (4, 13)),
    thing("donut", "Donut", "rooms", 3, "drawn:donut", (5, 14)),
    thing("bread", "Bread", "rooms", 2, "kitchen:214", (4, 14)),
    thing("orange", "Orange", "rooms", 3, "drawn:orange", (6, 15)),
    thing("book", "Old book", "rooms", 3, "drawn:book", (5, 14)),
    thing("teapot", "Teapot", "rooms", 1, "drawn:teapot", (3, 13)),
    thing("robot", "Toy robot", "rooms", 1, "drawn:robot", (4, 13)),
    thing("doll", "Rag doll", "rooms", 1, "drawn:doll", (4, 13)),
    thing("snow-globe", "Snow globe", "rooms", 1, "winter:101", (5, 14)),
    thing("present", "Present", "rooms", 2, "winter:24", (5, 14)),
    thing("first-aid", "First aid kit", "rooms", 1, "army:Military_Tent_First_Aid_Kit_Red", (4, 14)),
    thing("trophy", "Golden trophy", "rooms", 1, "sport:138", (5, 14)),
    # --- worn on the head. A hat leaves the middle of the token to be seen,
    # and a peak is on the side where there is no hand
    worn("cap.red", "Red cap", "head", "village", 1, "drawn:cap.red", -1, -2),
    worn("cap.blue", "Blue cap", "head", "village", 1, "drawn:cap.blue", -1, -2),
    worn("beanie", "Beanie", "head", "village", 1, "drawn:beanie", 0, -2),
    worn("cap.dino", "Dinosaur cap", "head", "forest", 1, "drawn:cap.dino", -1, -2),
    worn("hat.detective", "Detective hat", "head", "forest", 1, "drawn:hat.detective", 0, -2),
    worn("hat.witch", "Witch hat", "head", "forest", 1, "halloween:72", 0, -2),
    worn("hat.top", "Top hat", "head", "rooms", 1, "drawn:hat.top", 0, -2),
    worn("hat.chef", "Chef hat", "head", "rooms", 1, "drawn:hat.chef", 0, -2),
    worn("hat.party", "Party hat", "head", "rooms", 1, "drawn:hat.party", 0, -2),
    worn("helmet", "Work helmet", "head", "village", 1, "added:20_Worker_Helmet", -1, -2, (32, 0, 48, 32)),
    # --- and on the face -------------------------------------------------
    worn("glasses", "Glasses", "face", "rooms", 1, "drawn:glasses", 0.5, 3),
    worn("glasses.red", "Red glasses", "face", "village", 1, "drawn:glasses.red", 0.5, 3),
    worn("monocle", "Monocle", "face", "rooms", 1, "drawn:monocle", 3.5, 8),
    worn("moustache", "Moustache", "face", "forest", 1, "drawn:moustache", 0.5, 4),
    worn("beard", "Beard", "face", "forest", 1, "drawn:beard", 0, 8),
)


def picture(item, open_picture, blank):
    """Its picture: a tile, the thing at its bottom, in the middle. What is
    see-through in the pack is a shadow, and is left out: the page draws its
    own. `open_picture(source)` gives the picture of a source, `blank(w, h)`
    an empty one."""
    sheet = open_picture(item["source"])
    left, top, right, bottom = item["crop"] or (0, 0, *sheet.size)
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


def refused(places=None, taken=frozenset(), across=0, down=0):
    """What is wrong with the list, and with where an art dir has its pictures:
    `places`, key -> [x, y] in tiles of an atlas of `across` by `down`, whose
    cells `taken` something else is drawn from. None: there is no art."""
    wrong, keys = [], [item["key"] for item in KINDS]
    wrong += [f"twice {key}" for key in sorted({key for key in keys if keys.count(key) > 1})]
    for item in KINDS:
        if item["slot"] not in SLOTS or item["found"] not in PLACES or item["source"].partition(":")[0] not in (*SOURCES, DRAWN):
            wrong.append(f"{item['key']}: a slot, a place or a source there is none of")
        if not 1 <= item["many"] <= STACK or not (item["name"].isascii() and 0 < len(item["name"]) <= 24):
            wrong.append(f"{item['key']}: how many, or its name")
        if not all(-TILE <= item[way] <= TILE for way in ("right", "low")):
            wrong.append(f"{item['key']} is not on who wears it")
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
    on whoever has it on (worn), and `hand` where their hand is."""
    return {"tile": TILE, "stack": STACK, "room": ROOM, "hand": HAND, "kinds": [
        {"key": item["key"], "name": item["name"], "slot": item["slot"], "right": item["right"], "low": item["low"],
         "at": (places or {}).get(item["key"])}
        for item in KINDS]}


def spots(built, tileset, village, shut):
    """Where things lie about by themselves, in the world as built: place ->
    map id -> tiles as short rows, [x, y, how many...]. Never where a picture
    drawn after them would hide them, nor by a door, nor on a parcel.
    `built`: the scene. `village`: how wide and how high the commons are.
    `shut(map id, x, y)`: whether one cannot walk to the middle of that tile."""
    found = {place: {} for place in PLACES}
    for m in built["maps"]:
        outdoors, hidden, near = m["mapKind"] == "Outdoor", set(), set()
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
        doors = [m["spawnTile"]] + [door for b in m["buildings"] for door in b["entranceTiles"]]
        for door in doors:
            near |= {(door["x"] + dx, door["y"] + dy) for dx in range(-1, 2) for dy in range(-1, 3)}
        for plot in m["plots"]:
            near |= {(plot["x"] + dx, plot["y"] + dy) for dx in range(plot["width"]) for dy in range(plot["height"])}
        rows = {}
        for y in range(m["height"]):
            for x in range(m["width"]):
                if (x, y) in hidden or (x, y) in near or shut(m["id"], x, y):
                    continue
                inside = x < village[0] and y < village[1]
                place = "rooms" if not outdoors else "village" if inside else "forest"
                row = rows.setdefault(place, [])
                if row and row[-2] == y and row[-3] + row[-1] == x:
                    row[-1] += 1
                else:
                    row += [x, y, 1]
        for place, row in rows.items():
            found[place][m["id"]] = row
    return found


def walk(built, tileset, village, shut):
    """The things as the live server wants them: what each is worn on, how many
    of each lie about by themselves, and where. And `tall`: how large the
    pictures are of the pieces whose picture is larger than their ground, since
    a thing is not put behind one a member placed."""
    sizes = {item["key"]: (item["width"], item["height"], item["footprintWidth"], item["footprintHeight"]) for item in built["buildCatalog"]}
    return {"stack": STACK, "room": ROOM, "kinds": {item["key"]: item["slot"] for item in KINDS},
            "found": {item["key"]: [item["found"], item["many"]] for item in KINDS}, "spots": spots(built, tileset, village, shut),
            "tall": {key: [wide, high] for key, (wide, high, w, h) in sizes.items() if (wide, high) != (w, h)}}
