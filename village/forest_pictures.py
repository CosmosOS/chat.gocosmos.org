#!/usr/bin/env python3
"""The pictures of the forest: what they are made of, and the ground they take.

Valour's tileset has six trees and nothing of a wood. LimeZu's Modern
Exteriors, bought for this site, has one: these are the pictures the forest
(forest.py) takes from it. Some are the pack's as they are. Others are put
together here from several of its pictures, and are in no pack: a lantern on
a stump, a trunk grown over with moss and mushrooms, rocks of its seaside
stood up in the grass, a tree hung with lanterns.

    PICTURES                what stands: trees, stones, a tent
    FLOOR                   what lies on the ground, a tile each
    definitions(places)     both as the tileset's manifest says them
    compose(picture, open_picture)
                            the picture itself, frame by frame (art.py)

Nothing here opens a file: art.py is given the pack, and build.py only wants
the definitions, which hold without any artwork.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

SORTED = "Modern_Exteriors_16x16/ME_Theme_Sorter_16x16"
# How a source is written -> the file of the pack
SOURCES = {
    "camp": f"{SORTED}/11_Camping_Singles_16x16/ME_Singles_Camping_16x16_%s.png",
    "villa": f"{SORTED}/7_Villas_Singles_16x16/ME_Singles_Villas_16x16_%s.png",
    "garden": f"{SORTED}/17_Garden_Singles_16x16/ME_Singles_Garden_16x16_%s.png",
    "grave": f"{SORTED}/19_Graveyard_Singles_16x16/ME_Singles_Graveyard_16x16_%s.png",
    "city": f"{SORTED}/3_City_Props_Singles_16x16/ME_Singles_City_Props_16x16_%s.png",
    "beach": f"{SORTED}/21_Beach_Singles_16x16/21_Beach_16x16_%s.png",
    "land": f"{SORTED}/1_Terrains_and_Fences_Singles_16x16/ME_Singles_Terrains_and_Fences_16x16_%s.png",
    "sheet": f"{SORTED}/%s.png",
    "moving": "Modern_Exteriors_16x16/Animated_16x16/Animated_sheets_16x16/%s.png",
    # The one kind that is of the other pack, Modern Interiors
    "inner": "3_Animated_objects/16x16/spritesheets/animated_%s.png",
}
INNER = "inner:"
TILE = 16


def path(source):
    kind, _, name = source.partition(":")
    return SOURCES[kind] % name


def layer(source, x=0, y=0, crop=None, dry="", frame=None, flip=False):
    """One picture of the pack in another: from which file, how far from the
    top left corner, in pixels, and which part of it. `dry` leaves out the
    "water" around the foot of a rock, or the "sand" at that of a fern. `frame` is the width of a frame, for a
    sheet of them: each frame of the whole takes the next one."""
    return {"source": source, "x": x, "y": y, "crop": crop, "dry": dry, "frame": frame, "flip": flip}


def picture(key, name, width, height, foot, *layers, ms=0, count=1, play=None, sway=0, flat=False, scenery=False, of="forest."):
    """`foot` is the ground it takes, its last rows from the top down, "#" for
    a tile that blocks. A picture that moves has `count` frames of `ms` each,
    or shows them in the order of `play`. `sway` is how far its top leans with
    the wind, in pixels. One that is `flat` lies on the ground, as a rug does, and `scenery`
    is of the forest alone: members do not furnish with it. What one does with
    a piece, and where one sits, is in scene.py with the others. `of`: how its
    key begins, which says where it is in the members' panel."""
    foot = foot.split("/")
    if any(len(row) != width for row in foot):
        raise ValueError(f"{key}: a foot of {foot} under a picture {width} tiles wide")
    return {"key": of + key, "name": name, "width": width, "height": height, "foot": foot,
            "layers": [item if isinstance(item, dict) else layer(item) for item in layers],
            "ms": ms, "count": count, "play": play, "sway": sway, "flat": flat, "scenery": scenery}


def tree(key, name, number, width, height, foot, sway=2.0):
    return picture(key, name, width, height, foot, f"camp:Tree_{number}", sway=sway)


PICTURES = [
    # --- trees, as LimeZu drew them -------------------------------------
    tree("oak.wide", "Wide oak", 1, 4, 4, ".##."),
    tree("oak.wide.blue", "Wide oak, blue", 7, 4, 4, ".##."),
    tree("oak.wide.orange", "Wide oak, autumn", 4, 4, 4, ".##."),
    tree("oak.wide.gold", "Wide oak, gold", 10, 4, 4, ".##."),
    tree("oak.low", "Low oak", 37, 4, 4, ".##."),
    tree("oak.low.blue", "Low oak, blue", 43, 4, 4, ".##."),
    tree("oak.low.orange", "Low oak, autumn", 40, 4, 4, ".##."),
    tree("oak.round", "Round oak", 49, 4, 4, ".##."),
    tree("oak.round.blue", "Round oak, blue", 61, 4, 4, ".##."),
    tree("oak.round.orange", "Round oak, autumn", 55, 4, 4, ".##."),
    tree("oak.round.gold", "Round oak, gold", 67, 4, 4, ".##."),
    tree("beech", "Beech", 73, 4, 4, ".##."),
    tree("beech.blue", "Beech, blue", 85, 4, 4, ".##."),
    tree("beech.orange", "Beech, autumn", 79, 4, 4, ".##."),
    tree("beech.gold", "Beech, gold", 91, 4, 4, ".##."),
    tree("beech.tall", "Tall beech", 97, 4, 5, ".##."),
    tree("beech.tall.blue", "Tall beech, blue", 109, 4, 5, ".##."),
    tree("beech.tall.orange", "Tall beech, autumn", 103, 4, 5, ".##."),
    tree("hazel", "Hazel", 121, 4, 3, ".##.", 1.5),
    tree("hazel.blue", "Hazel, blue", 127, 4, 3, ".##.", 1.5),
    tree("hawthorn", "Hawthorn", 133, 5, 3, "..#..", 1.5),
    tree("maple", "Small maple", 145, 3, 3, ".#.", 1.5),
    tree("maple.orange", "Small maple, autumn", 148, 3, 3, ".#.", 1.5),
    tree("elder", "Old oak", 157, 5, 6, ".###."),
    tree("elder.blue", "Old oak, blue", 163, 5, 6, ".###."),
    tree("pine", "Pine", 206, 2, 4, "##", 1.5),
    tree("pine.blue", "Pine, blue", 230, 2, 4, "##", 1.5),
    tree("pine.tall", "Tall pine", 212, 2, 4, "##", 1.5),
    tree("pine.tall.blue", "Tall pine, blue", 236, 2, 4, "##", 1.5),
    tree("pine.small", "Small pine", 182, 2, 3, "##", 1),
    tree("pine.small.blue", "Small pine, blue", 194, 2, 3, "##", 1),
    tree("sapling", "Young tree", 170, 2, 3, "##", 1),
    tree("sapling.orange", "Young tree, autumn", 173, 2, 3, "##", 1),
    tree("bush", "Wild bush", 254, 2, 2, "##", 0.75),
    tree("bush.blue", "Wild bush, blue", 302, 2, 2, "##", 0.75),
    tree("bush.orange", "Wild bush, autumn", 278, 2, 2, "##", 0.75),
    tree("bush.low", "Low bush", 266, 2, 2, "##", 0.75),
    tree("dead", "Dead tree", "Dead_13", 3, 3, ".#.", 0),
    tree("dead.small", "Small dead tree", "Dead_27", 2, 3, "##", 0),
    picture("fern", "Fern", 3, 2, "...", layer("beach:Big_Sprout_Vers_1", dry="sand"), sway=0.75),

    # --- small things, as they are --------------------------------------
    picture("mushrooms.brown", "Brown mushrooms", 1, 1, "#", "camp:Mushrooms_1"),
    picture("mushrooms.red", "Red mushrooms", 1, 1, "#", "grave:Red_Mushrooms"),
    picture("rock", "Rock", 1, 1, "#", "camp:Rock_8"),
    picture("rock.flat", "Flat rock", 1, 1, "#", "camp:Rock_3"),
    picture("stump", "Stump", 2, 1, "##", "camp:Stump_2"),
    picture("log.pile", "Cut wood", 2, 2, "##", "camp:Cut_Wood_3"),
    picture("log.bench", "Log bench", 2, 1, "##", "camp:Cut_Wood_Bench_1"),
    picture("log.bench.long", "Long log bench", 3, 1, "###", "camp:Cut_Wood_Bench_2"),
    picture("picnic.table", "Picnic table", 3, 3, "###/###", layer("camp:Benched_Table_4")),
    picture("picnic.blanket", "Picnic blanket", 3, 2, "...", "villa:Picnic_8", flat=True),
    picture("tent.blue", "Blue tent", 4, 4, "####/####", "camp:Tent_1"),
    picture("tent.green", "Green tent", 4, 4, "####/####", "camp:Tent_2"),
    picture("tent.cream", "Cream tent", 4, 4, "####/####", "camp:Tent_3"),
    picture("backpack.red", "Red backpack", 1, 1, "#", "camp:Backpack_2"),
    picture("backpack.blue", "Blue backpack", 1, 1, "#", "camp:Backpack_3"),
    picture("board", "Notice board", 2, 2, "##", "camp:Wood_Board_3"),
    picture("camp.sign", "Camping sign", 7, 4, ".#...#.", "camp:Signboard_1"),
    picture("crate.fish", "Crate of fish", 2, 2, "##", "camp:Fish_Crate_1"),
    picture("treehouse", "Tree house", 9, 11, ".########/.########", "villa:Tree_House_1"),
    picture("statue.angel", "Overgrown angel", 5, 7, ".###./.###.", "garden:Angel_Statue_1"),
    picture("statue.bear", "Moss bear", 2, 2, "##", "garden:Grass_Statue_7"),
    picture("pillar.broken", "Broken pillar", 2, 3, "##", "garden:Pillar_Broken_1"),
    picture("pillar.leaning", "Fallen capital", 2, 3, "##", "garden:Pillar_Broken_2"),

    # --- what moves -----------------------------------------------------
    picture("campfire", "Campfire", 1, 2, "#", layer("moving:Campfire_16x16", frame=16), ms=100, count=6),
    picture("campfire.pot", "Pot on the fire", 3, 2, "###", layer("moving:Campfire_2_16x16", frame=48), ms=100, count=6),
    picture("waterfall", "Waterfall", 3, 4, "###/###/###/###", layer("moving:Waterfall_3_Tiles_Height_16x16", frame=48), ms=100, count=6, scenery=True),
    picture("crow", "Crow", 2, 1, "..", layer("moving:Crow_idle_Left_16x16", frame=32), ms=160, count=6),
    # Two shoals side by side: a frame of theirs is one tile
    picture("fish", "Shadows of fish", 2, 1, "..", layer("moving:Fishes_1_16x16", frame=16), layer("moving:Fishes_3_16x16", 16, 0, frame=16), ms=150, count=12, scenery=True),
    # And two in a tank, for the rooms: the only ones that are not of the forest
    picture("fishtank.orange", "Fish tank, goldfish", 2, 2, "##", layer("inner:fishtank_orange", frame=32), ms=180, count=8, of="decor."),
    picture("fishtank.red", "Fish tank, red fish", 2, 2, "##", layer("inner:fishtank_red", frame=32), ms=180, count=8, of="decor."),

    # --- put together here ----------------------------------------------
    picture("lantern.stump", "Lantern on a stump", 3, 3, ".#.",
            layer("camp:Stump_1", 8, 32), layer("camp:Moss_1", 6, 34, crop=(0, 6, 9, 16)),
            layer("moving:Camping_Lantern_1", 0, -1, frame=48), ms=220, count=4),
    picture("log.mossy", "Mossy trunk", 3, 2, "###",
            layer("camp:Floating_Wood_3", 0, 15, dry="water"), layer("camp:Moss_2", 14, 9, crop=(4, 1, 27, 9)), layer("camp:Mushrooms_5", 34, 6),
            layer("camp:Moss_1", -2, 15), layer("camp:Sprout_2", 30, 18), layer("camp:Mushrooms_6", 1, 7)),
    picture("menhir.tall", "Standing stone", 2, 3, "##",
            layer("beach:Broken_Arch_Sea_Rock_1_Vers_2", 0, 0, dry="water"), layer("camp:Moss_1", 1, 33), layer("camp:Sprout_4", 15, 32)),
    picture("menhir.leaning", "Leaning stone", 2, 3, "##",
            layer("beach:Broken_Arch_Sea_Rock_2_Vers_2", 0, 0, dry="water"), layer("camp:Sprout_2", 2, 33), layer("camp:Moss_1", 14, 33)),
    picture("menhir.broad", "Broad stone", 2, 2, "##",
            layer("beach:Medium_Sea_Rock_2_Vers_2", 0, 0, dry="water"), layer("camp:Sprout_3", 0, 17), layer("camp:Moss_1", 15, 17)),
    picture("menhir.split", "Split stone", 2, 2, "##",
            layer("beach:Medium_Sea_Rock_3_Vers_2", 0, 0, dry="water"), layer("camp:Moss_1", 0, 17), layer("camp:Sprout_1", 17, 17)),
    picture("arch.stone", "Stone arch", 4, 3, "#..#",
            layer("beach:Medium_Sea_Rock_4_Vers_2", -4, 16, dry="water"), layer("beach:Medium_Sea_Rock_4_Vers_2", 36, 16, dry="water", flip=True),
            layer("beach:Medium_Sea_Rock_4_Vers_1", 15, 13, dry="water", crop=(6, 9, 25, 27)),
            layer("beach:Medium_Sea_Rock_1_Vers_2", 0, 0, dry="water"), layer("beach:Medium_Sea_Rock_1_Vers_2", 14, -2, dry="water"),
            layer("beach:Medium_Sea_Rock_1_Vers_2", 28, 1, dry="water", flip=True), layer("camp:Moss_1", 0, 33), layer("camp:Sprout_4", 47, 32)),
    picture("boulder", "Mossy boulder", 4, 4, "####/####",
            layer("beach:Big_Sea_Rock_Vers_2", 0, 0, dry="water"), layer("camp:Moss_2", 2, 48), layer("camp:Sprout_4", 44, 47), layer("camp:Mushrooms_2", 30, 49)),
    picture("signpost.crow", "Signpost with a crow", 2, 3, "#.",
            layer("camp:Sign_7", 0, 16), layer("moving:Crow_idle_Left_16x16", -1, 7, frame=32), ms=160, count=6),
    picture("signpost", "Signpost", 1, 2, "#", "camp:Sign_7"),
    picture("tree.birdhouse", "Tree with a birdhouse", 4, 5, ".##.",
            layer("camp:Tree_97"), layer("garden:Red_Little_Bird_House", 24, 45, crop=(0, 0, 16, 15))),
    picture("tree.lanterns", "Lantern tree", 7, 7, "..###../..###..",
            layer("camp:Tree_157", 16, 16),
            *(layer("moving:Camping_Lantern_1", x, y, frame=48) for x, y in ((11, 19), (47, 30), (5, 56), (62, 58), (32, 60))), ms=220, count=4),
    picture("tree.old", "The old one", 4, 4, ".##.",
            layer("grave:Big_Tree_"), layer("moving:Graveyard_Haunted_Tree_Blink_16x16", frame=64), ms=140, count=4),
    picture("house.mushroom", "Mushroom house", 6, 7, ".####./.####.",
            layer("city:Kiosk_Mushroom_1"), layer("camp:Mushrooms_2", 2, 95), layer("camp:Sprout_4", 70, 96), layer("camp:Moss_1", 8, 97)),
    picture("pillar.ivy", "Pillar with ivy", 2, 5, "##",
            layer("garden:Pillar_Modular_5"), layer("garden:Liana_shelf_2", 5, 18, crop=(0, 18, 16, 64)), layer("camp:Sprout_2", 16, 65), layer("camp:Moss_1", 0, 65)),
    picture("fountain.dry", "Dry fountain", 4, 5, "####/####/####",
            layer("garden:Fountain_3_2"), layer("camp:Moss_1", 6, 62), layer("camp:Sprout_4", 40, 58), layer("camp:Sprout_2", 12, 44),
            layer("camp:Mushrooms_5", 45, 45), layer("camp:Moss_2", 22, 64), layer("camp:Sprout_3", 25, 18)),
    picture("fishing", "Fishing rods", 2, 2, "##", layer("camp:Fishing_Spot_3", 0, 0, crop=(0, 7, 32, 39))),
]

# --- the ground --------------------------------------------------------
# A ground that meets another, as LimeZu lays its sheets out: three tiles by
# three, then the inner corners. Name -> where the tile is, from the first
EDGES = {
    "nw": (0, 0), "n": (1, 0), "ne": (2, 0), "w": (0, 1), "all": (1, 1), "e": (2, 1), "sw": (0, 2), "s": (1, 2), "se": (2, 2),
    # those with one corner left out: named by that corner
    "but-se": (3, 0), "but-sw": (4, 0), "but-ne": (3, 1), "but-nw": (4, 1),
}
LAND = "sheet:1_Terrains_and_Fences_16x16"
GROUNDS = {"wood": (0, 11), "path": (8, 30), "pond": (0, 35)}     # the first tile of each, on that sheet


def floor(key, *layers):
    return {"key": "forest.floor." + key, "layers": [item if isinstance(item, dict) else layer(item) for item in layers]}


def cut(x, y, **more):
    return layer(LAND, crop=(x * TILE, y * TILE, (x + 1) * TILE, (y + 1) * TILE), **more)


FLOOR = [floor(f"{ground}.{edge}", cut(x + dx, y + dy)) for ground, (x, y) in GROUNDS.items() for edge, (dx, dy) in EDGES.items()] + [
    *(floor(f"path.worn.{n}", cut(9, 31), f"land:Props_Dirt_{number}") for n, number in enumerate((1, 5, 12, 20))),
    *(floor(f"cliff.{side}{row}", cut(x, 44 + row)) for side, x in (("w", 8), ("", 9), ("e", 10)) for row in range(3)),
    floor("lily.1", "land:Props_Water_11"), floor("lily.2", "land:Props_Water_12"), floor("lily.3", "land:Props_Water_13"),
    floor("ripple.1", "land:Props_Water_1"), floor("ripple.2", "land:Props_Water_9"),
    *(floor(f"planks.{n}", layer("camp:Pier_12", crop=(n * TILE, 0, (n + 1) * TILE, TILE))) for n in range(2)),
    # what lies about, over the ground
    *(floor(f"tuft.{n}", f"camp:Sprout_{n}") for n in (1, 2, 3)),
    *(floor(f"stick.{n}", f"camp:Tree_Dead_Stick_{n}") for n in (5, 9, 11)),
    floor("cone", "camp:Pine_Cone_1"), floor("pebbles", "grave:Pebbles_1"),
    *(floor(f"flowers.{colour}", f"grave:{colour.title()}_Flowers") for colour in ("white", "blue", "red")),
    *(floor(f"leaves.{n}", f"land:Props_Dirt_{number}") for n, number in enumerate((14, 15, 24, 30))),
]

SIZE = {item["key"]: (item["width"], item["height"]) for item in PICTURES}
SIZE.update({item["key"]: (1, 1) for item in FLOOR})


def definitions(places):
    """The pictures as the manifest says them. places: key -> (x, y), the
    tile of the atlas each is drawn from, the first frame of one that moves;
    an art dir packed without the forest has none."""
    out = []
    for item in PICTURES:
        width, height, foot = item["width"], item["height"], item["foot"]
        x, y = places.get(item["key"], (0, 0))
        out.append({
            "Kind": "Tile" if item["scenery"] else "Sprite", "Name": item["name"], "Key": item["key"], "GroupKey": "Forest" if item["key"].startswith("forest.") else "Decor", "X": x, "Y": y, "Width": width, "Height": height,
            "FootprintWidth": width, "FootprintHeight": len(foot), "PlacementLayer": "Floor" if item["flat"] else "Furniture", "SupportsItems": False,
            "Collision": ["empty"] * (width * (height - len(foot))) + ["solid" if cell == "#" else "empty" for row in foot for cell in row]})
    for item in FLOOR:
        x, y = places.get(item["key"], (0, 0))
        out.append({"Kind": "Tile", "Name": item["key"], "Key": item["key"], "GroupKey": "Forest", "X": x, "Y": y, "Width": 1, "Height": 1, "Collision": ["empty"]})
    return out


def compose(item, opened, blank):
    """The frames of a picture. opened(source): that picture of the pack, as
    Pillow's; blank(width, height): one with nothing on it."""
    width, height = (side * TILE for side in SIZE[item["key"]])
    frames = []
    for n in range(item.get("count", 1)):
        frame = blank(width, height)
        for one in item["layers"]:
            part = opened(one["source"])
            if one["frame"]:
                part = part.crop((n * one["frame"], 0, (n + 1) * one["frame"], part.height))
            if one["crop"]:
                part = part.crop(one["crop"])
            if one["flip"]:
                part = part.transpose(0)
            if one["dry"]:
                part = dried(part, one["dry"])
            # What goes over the left or the top edge is cut there
            x, y = one["x"], one["y"]
            if x < 0 or y < 0:
                part = part.crop((max(0, -x), max(0, -y), part.width, part.height))
            whole = blank(width, height)
            whole.paste(part, (max(0, x), max(0, y)))
            frame.alpha_composite(whole)
        frames.append(frame)
    return frames


def dried(part, what):
    """A picture of the seaside without it: the foam around a rock is the only
    blue of it, the sand at the foot of a fern the only orange."""
    part = part.copy()
    pixels = part.load()
    for y in range(part.height):
        for x in range(part.width):
            red, green, blue, alpha = pixels[x, y]
            if alpha and (blue > red + 40 and blue > 120 if what == "water" else red > blue + 70 and red > green + 25):
                pixels[x, y] = (0, 0, 0, 0)
    return part
