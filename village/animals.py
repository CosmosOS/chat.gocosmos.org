#!/usr/bin/env python3
"""The animals of the village: what there are, where each lives, what it needs
and what one does with it.

Valour's village has nobody but its members. LimeZu's packs have a dozen
animals, a picture for what each does and none for the rest: the gull stands
and never flies. So an animal does what it has a picture for. The cat is of
his Modern Farm, where it walks, sits, eats and sleeps.

An animal is not moved by anybody. Where it is follows from the time, as the
weather does (web/sky.js): the page and the live server work it out alike
(web/animals.js, `lifeAt`; live.py, `life_at`), everyone sees it at the same
place, guests too, and nothing is sent. The live server only says what
members change of that: one that fled, one that comes for what they hold,
one that was fed.

What an animal needs decides what it does:

    food      it is hungry so many hours after its last meal, by the village's
              clock. Hungry, it comes to whoever holds what it likes
    rest      it has hours of its own, by the village's clock, and spends the
              others at home
    shelter   rain sends it home, or brings it out
    safety    it leaves when somebody it does not know walks up to it. Whoever
              fed it often enough is known, and so is whoever stays still

    fauna/<animal>.py     one file each: KIND, what all of them are and do,
                          and ANIMALS, each one of them (see KIND below).
                          DRAWN, the pictures of it no pack has, if any
    web/fauna-<animal>.js what is drawn of it besides its picture
    SHEETS                their pictures, in the packs
    refused(...)          what is wrong with all that, in words
    drawn(places)         the same for the page
    walk()                and for the live server

Nothing here opens a picture. SPDX-License-Identifier: AGPL-3.0-or-later
"""
import importlib.util
import pathlib
import zlib

HERE = pathlib.Path(__file__).resolve().parent
TILE = 16                   # pixels of the artwork in a tile
QUARTERS = 4                # an animal stands by quarters of a tile, as a member does
MOST = 90                   # animals in the village
WAYS = ("left", "right", "up", "down")

INTERIORS = "3_Animated_objects/16x16/spritesheets/animated_%s.png"
EXTERIORS = "Modern_Exteriors_16x16/Animated_16x16/Animated_sheets_16x16/%s_16x16.png"
GIFS = "Modern_Exteriors_16x16/Animated_16x16/Animated_gifs_16x16/%s_16x16.gif"
FARM = "16x16/Animals_16x16/%s.png"


def sheet(pack, file, wide, high, count, ms, top=0, water=False, gif=False, first=0, low=0, turned=False):
    """A picture that moves: `count` frames of `wide` by `high` pixels side by
    side, `top` pixels down its file, each shown `ms`. `water`: the pack drew
    it on a square of water, which is left out. `gif`: its sheet is wrong, and
    the GIF beside it is not. `first`: how many frames of something else are
    before it on its row. `low`: the empty rows under its feet, left out.
    `turned`: seen in a mirror, where the pack has one side alone."""
    return {"pack": pack, "file": (GIFS if gif else {"interiors": INTERIORS, "exteriors": EXTERIORS, "farm": FARM}[pack]) % file, "wide": wide, "high": high,
            "count": count, "ms": ms, "top": top, "water": water, "first": first, "low": low, "turned": turned}


def cat(row, count, first=0, turned=False):
    """A picture of the grey cat of Modern Farm, Balù. All its frames are cut
    alike, the foot of the cat seen from the side three pixels over the last
    row: a paw or a tail goes lower when it is seen from before or behind, and
    the cat stays where it is when it turns."""
    return sheet("farm", "Cats/Cat_Balù_Both_Eyes", 32, 32, count, 100, 32 * row, first=first, low=6, turned=turned)


# Name -> its picture. A name ends with the way the animal looks where the
# pack has several
SHEETS = {
    **{f"cat.walk.{way}": cat(4, 6, 6 * n) for n, way in enumerate(("right", "up", "left", "down"))},
    # He drew it standing still from the sides too: it sits down there, and the atlas is nearly full
    "cat.idle.up": cat(2, 6, 6), "cat.idle.down": cat(2, 6, 18),
    "cat.eat.right": cat(6, 6), "cat.eat.left": cat(6, 6, 12),
    "cat.sit.right": cat(10, 8), "cat.sit.left": cat(10, 8, turned=True), "cat.sleep": cat(8, 8),
    **{f"butterfly.{n}.fly": sheet("interiors", "butterfly" + (f"_{n}" if n > 1 else ""), 16, 16, 4, 90) for n in range(1, 7)},
    # "butterfly_idle" is a red one, and the first that flies is blue
    **{f"butterfly.{n}.sit": sheet("interiors", f"butterfly_{n}_idle", 16, 16, 4, 220) for n in range(1, 7)},
    **{f"frog.{n}.sit": sheet("interiors", ("frog" + (f"_{n}" if n > 1 else "")) + "_idle", 16, 16, 6, 170) for n in range(1, 5)},
    "spider.hang": sheet("interiors", "spider", 16, 32, 8, 170),
    "pigeon.1.stand": sheet("exteriors", "Pigeon", 16, 16, 6, 140),
    "pigeon.2.stand": sheet("exteriors", "Pigeon_2", 16, 16, 6, 140),
    **{f"gull.stand.{way}": sheet("exteriors", f"Beach_Seagull_Idle_{way.title()}", 32 if way in ("left", "right") else 16, 32, 6, 150) for way in WAYS},
    **{f"crow.stand.{way}": sheet("exteriors", f"Crow_idle_{way.title()}", 32 if way in ("left", "right") else 16, 16 if way in ("left", "right") else 32, 6, 160) for way in WAYS},
    **{f"crow.{pose}.{way}": sheet("exteriors", f"Crow_{pose.title()}_{way.title()}", 32 if way in ("left", "right") else 48, 32, 6, ms,
                                    # The sheets of its flapping hold those of its hovering again, but for the left one
                                    gif=pose == "flap" and way != "left")
       for pose, ms in (("flap", 80), ("hover", 130)) for way in WAYS},
    **{f"worm.{n}.crawl.{way}": sheet("exteriors", f"Worm_{n}_{way}", 16, 16, 6, 150) for n in range(1, 5) for way in WAYS},
    **{f"fish.{n}.swim": sheet("exteriors", f"Fishes_{n}", 16, 16, count, 150, water=True) for n, count in ((1, 12), (2, 14), (3, 14))},
}

# What a file of fauna/ may say of its animal, and what holds when it does not
KIND = {
    "name": None,           # as members read it: "Cat"
    "poses": None,          # doing -> the picture, a name of SHEETS where {look} is the animal's own and {way} the one it goes or looks.
                            # "rest" is all it needs; "sleep", "shelter", "go", "flee", "come", "back", "fled" and "called" may each have theirs
    "ways": (),             # the ways its pictures look, of WAYS, the first when none fits. None: it has one picture
    "on": "ground",         # where it stands: "ground", "water", "air" (it goes over anything, and perches where nobody walks) or "wall"
    "finds": False,         # it walks around what stands in its way, as a member would: to who holds what it likes, after them, and back.
                            # From one of its places to another it goes by the "turns" its file gives
    "line": False,          # its two spots are the ends of a line it goes along, and it stops anywhere on it
    "speed": 1.0,           # tiles a second, by itself
    "dash": 2.5,            # and when it flees or comes to somebody
    "lift": 0.0,            # how high it goes on the way, in tiles: a bird
    "hop": 0.0,             # it goes by hops this long, in tiles, instead of gliding. Seen only
    "slot": 40,             # how long it keeps a place, in seconds, the way there included
    "roams": 0.6,           # how often it then goes to another one
    "hours": None,          # (from, to), the hours of the village it is awake. None: always
    "rain": "any",          # "in": rain sends it home. "out": it comes out for it, and is at home on a fine day. "wakes": it is up while it rains, whatever its hours
    "unseen": (),           # doing what it is not seen, of DOINGS: a frog dives ("fled")
    "shy": 0.0,             # from how near somebody who walks sends it away, in tiles. One that eats, or comes to somebody, minds nobody
    "trust": 0,             # after how many meals from a member it no longer minds them, and lets them do more than feed it. 0: never
    "stays": (12, 25),      # how long it is gone then, in seconds
    "likes": (),            # what it eats, of items.py
    "hungry": 4.0,          # hours of the village after a meal before it takes another: one is 250 seconds
    "comes": 0.0,           # from how far it comes to who holds what it likes, in tiles
    "tempted": False,       # what it likes gets it up: asleep, or out of the rain, it comes all the same
    "lands": False,         # it comes on them, and not beside them
    "steals": 0.0,          # from how near it takes it out of their hand by itself
    "reach": 1.75,          # from how far one feeds it, and all the rest, in tiles
    "deeds": {},            # what one does with it, below
    "words": {},            # what is read of it: doing -> a line. "hungry" comes before the others but "sleep"
}
# What one does with it: name -> this. "feed" takes what it likes out of the hand or the bag
DEED = {
    "label": None,          # the words of the button: "Pet"
    "every": 0,             # how long before anybody does it again, in seconds
    "asleep": False,        # whether it can be done while the animal sleeps or shelters
    "gives": {},            # thing -> how often: one of them goes in the bag
    "feels": {},            # {"fast": seconds}, as food does
    "says": (),             # lines, one of which everybody there reads over the animal
    "brings": {},           # thing -> how often: a while later it comes back with one, and lays it down before who did it. "": with nothing
    "after": (20, 60),      # how much later, in seconds
    "known": 0,             # only for who fed it that many times, for "brings"
    "away": 0,              # how long the animal is gone then, in seconds
}
DOINGS = ("rest", "sleep", "shelter", "go", "flee", "come", "back", "fled", "called", "hungry", "fed")


def _load():
    """The files of fauna/, by name: animal -> (KIND, ANIMALS). And the
    pictures they draw: name -> {ms, inks: letter -> colour, frames: [[row]]},
    a letter a pixel, "." for nothing."""
    found, pictures = {}, {}
    for path in sorted((HERE / "fauna").glob("*.py")):
        spec = importlib.util.spec_from_file_location("fauna_" + path.stem, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        found[path.stem] = (module.KIND, module.ANIMALS)
        pictures.update(getattr(module, "DRAWN", {}))
    return found, pictures


FAUNA, DRAWN = _load()


def kinds():
    """Every kind, whole: what its file does not say is what KIND does."""
    return {key: {**KIND, **said, "deeds": {do: {**DEED, **deed} for do, deed in said.get("deeds", {}).items()}} for key, (said, _) in FAUNA.items()}


def animals():
    """Every animal: {id, kind, look, map, spots: [[x, y, high]], home, seed}.
    A place is that of a member who stands there, `high` how far over the
    ground, in tiles, and its depth is that of the ground. `seed` makes it do
    what no other does. `turns`, for one that does not go straight: "a-b" ->
    the places it goes by from its spot a to its spot b, its home being the
    one after the last."""
    out = []
    for key, (_, those) in FAUNA.items():
        for n, one in enumerate(those):
            name = one.get("id", f"{key}-{n + 1}")
            whole = lambda spot: [*spot, 0][:3]
            spots = [whole(spot) for spot in one["spots"]]
            out.append({"id": name, "kind": key, "look": str(one.get("look", "")), "map": str(one["map"]), "spots": spots,
                        "home": whole(one.get("home", spots[0])), "seed": zlib.crc32(name.encode()) & 0x3FFFFFFF,
                        **({"turns": {f"{a}-{b}": [whole(at) for at in by] for (a, b), by in one["turns"].items()}} if "turns" in one else {})})
    return out


def way(one, a, b):
    """The places an animal goes by from one of its own to another, by their numbers, both included."""
    places, turns = [*one["spots"], one["home"]], one.get("turns", {})
    return [places[a], *(turns.get(f"{a}-{b}") or reversed(turns.get(f"{b}-{a}", []))), places[b]]


def poses_of(kind, look):
    """The pictures an animal of that kind and look may be drawn with."""
    return {pose.format(look=look, way=way) for pose in kind["poses"].values() for way in kind["ways"] or ("",)}


# --- what is wrong ----------------------------------------------------------

def _kind_wrong(key, said, things):
    wrong = [f"nobody knows what {name} is" for name in sorted(set(said) - set(KIND))]
    kind = kinds()[key]
    plain = lambda words, most: isinstance(words, str) and words.isascii() and 0 < len(words) <= most
    if not plain(kind["name"], 24):
        wrong.append("its name")
    if not isinstance(kind["poses"], dict) or "rest" not in kind["poses"] or set(kind["poses"]) - set(DOINGS):
        return wrong + ["its pictures: a \"rest\" at least, and nothing else than " + ", ".join(DOINGS)]
    if set(kind["ways"]) - set(WAYS) or kind["on"] not in ("ground", "water", "air", "wall") or kind["rain"] not in ("any", "in", "out", "wakes"):
        wrong.append("its ways, where it stands, or what it does in the rain")
    if not (0 < kind["speed"] <= 12 and 0 < kind["dash"] <= 12 and kind["slot"] >= 5 and 0 <= kind["roams"] <= 1 and kind["hungry"] > 0):
        wrong.append("how fast it goes, how long it stays or how often it eats")
    if set(kind["unseen"]) - set(DOINGS):
        wrong.append("what it does unseen")
    if kind["hours"] and not (len(kind["hours"]) == 2 and all(0 <= hour <= 24 for hour in kind["hours"])):
        wrong.append("its hours")
    if not 0.5 <= kind["reach"] <= 4 or not 0 <= kind["shy"] <= 6 or not 0 <= kind["comes"] <= 24 or not 0 <= kind["steals"] <= 2:
        wrong.append("a distance")
    if kind["finds"] and (kind["on"] != "ground" or kind["line"] or kind["lands"] or kind["lift"]):
        wrong.append("it finds its way: on the ground, and on nobody")
    wrong += [f"it likes {thing}, and there is no such thing" for thing in kind["likes"] if thing not in things]
    if ("feed" in kind["deeds"]) != bool(kind["likes"]) and not kind["lands"]:
        wrong.append("one feeds it what it likes: it needs both, or none")
    if kind["shy"] >= kind["reach"] - 0.25 and not kind["trust"] and set(kind["deeds"]) - {"feed"}:
        wrong.append("it leaves before anybody can do that with it: less shy, or trust")
    wrong += [f"its words for {doing}" for doing, line in kind["words"].items() if doing not in DOINGS or not plain(line, 90)]
    for do, deed in kind["deeds"].items():
        wrong += [f"{do}: nobody knows what {name} is" for name in sorted(set(deed) - set(DEED))]
        wrong += [f"{do}: there is no {thing}" for thing in (*deed["gives"], *deed["brings"]) if thing and thing not in things]
        if not plain(deed["label"], 20) or not all(plain(line, 120) for line in deed["says"]) or set(deed["feels"]) - {"fast"}:
            wrong.append(f"{do}: its words, or what one feels")
    return wrong


def _places_wrong(one, kind, m, water, shut, plots, doors):
    """Why an animal cannot live where its file says."""
    spots, wrong = one["spots"] + ([one["home"]] if one["home"] not in one["spots"] else []), []
    for x, y, high in spots:
        if (x * QUARTERS) % 1 or (y * QUARTERS) % 1 or not (0 <= x <= m["width"] - 1 and 0 <= y <= m["height"] - 1 and 0 <= high <= 14):
            return [f"({x}, {y}, {high}) is no place of its map"]
        tile = (int(x + 0.5), int(y + 0.5))
        if tile in plots and kind["on"] != "air":
            wrong.append(f"({x}, {y}) is on a parcel")
        if tile in doors and not high:
            wrong.append(f"({x}, {y}) is before a door")
        if kind["on"] == "water" and tile not in water:
            wrong.append(f"({x}, {y}) is not on the water")
        if kind["on"] == "ground" and (high or shut(one["map"], x, y)):
            wrong.append(f"one does not stand at ({x}, {y})")
    names = {f"{a}-{b}" for a in range(len(spots)) for b in range(a)} | {f"{b}-{a}" for a in range(len(spots)) for b in range(a)}
    if set(one.get("turns", {})) - names:
        wrong.append("it turns on a way that is not between two of its places")
    if kind["line"] and len(one["spots"]) != 2:
        wrong.append("a line has two ends")
    if wrong or kind["on"] not in ("ground", "water"):
        return wrong
    # It goes straight from one place to another, or to where it turns, and through nothing
    for n in range(len(spots)):
        for a, b in (leg for m in range(n) for leg in zip(way(one, n, m), way(one, n, m)[1:])):
            many = max(1, int(QUARTERS * max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
            for step in range(many + 1):
                x, y = (a[side] + (b[side] - a[side]) * step / many for side in (0, 1))
                x, y = round(x * QUARTERS) / QUARTERS, round(y * QUARTERS) / QUARTERS
                if (int(x + 0.5), int(y + 0.5)) not in water if kind["on"] == "water" else shut(one["map"], x, y):
                    wrong.append(f"the way from ({a[0]}, {a[1]}) to ({b[0]}, {b[1]}) is not free at ({x}, {y})")
                    break
    return wrong


def _drawn_wrong(name, picture):
    """What is wrong with a picture of fauna/."""
    frames = picture["frames"]
    if name in SHEETS or name.split(".")[0] not in FAUNA:
        return ["a name of the packs, or of no animal"]
    if not frames or not frames[0] or {len(frame) for frame in frames} != {len(frames[0])} or {len(row) for frame in frames for row in frame} != {len(frames[0][0])}:
        return ["its frames or its rows are not all as large"]
    if len(frames[0][0]) % 2:
        return ["its foot is no pixel: one column more, or less"]
    letters = {letter for frame in frames for row in frame for letter in row} - {"."}
    return [f"no ink is called {letter}" for letter in sorted(letters - set(picture["inks"]))] + ([] if letters else ["there is nothing on it"])


def refused(built, shut, things, places=None, taken=frozenset(), across=0, down=0):
    """What is wrong with the animals, in words. `built`: the scene.
    `shut(map id, x, y)`: whether one cannot stand there. `things`: the keys of
    items.py. `places`: where an art dir has their pictures, None without art."""
    every, all_of = kinds(), animals()
    wrong = [f"{key}: {why}" for key, (said, _) in FAUNA.items() for why in _kind_wrong(key, said, things)]
    wrong += [f"{name}: {why}" for name, picture in DRAWN.items() for why in _drawn_wrong(name, picture)]
    if wrong:
        return wrong
    ids = [one["id"] for one in all_of]
    wrong += [f"two of them are called {name}" for name in sorted({name for name in ids if ids.count(name) > 1})]
    if len(ids) > MOST:
        wrong.append(f"{len(ids)} animals, {MOST} at most")
    maps = {m["id"]: m for m in built["maps"]}
    wet = {map_id: water_of(m) for map_id, m in maps.items()}
    for one in all_of:
        kind, m = every[one["kind"]], maps.get(one["map"])
        wrong += [f"{one['id']}: there is no picture {pose}" for pose in sorted(poses_of(kind, one["look"]) - set(SHEETS) - set(DRAWN))]
        if m is None:
            wrong.append(f"{one['id']}: there is no map {one['map']}")
            continue
        plots = {(plot["x"] + dx, plot["y"] + dy) for plot in m["plots"] for dx in range(plot["width"]) for dy in range(plot["height"])}
        doors = {(door["x"], door["y"]) for b in m["buildings"] for door in b["entranceTiles"]} | {(m["spawnTile"]["x"], m["spawnTile"]["y"])}
        wrong += [f"{one['id']}: {why}" for why in _places_wrong(one, kind, m, wet[one["map"]], shut, plots, doors)]
    return wrong + (art_refused(places, taken, across, down) if places is not None else [])


def water_of(m):
    """The tiles of a map that are water, those with a lily pad too."""
    floor = (m.get("forest") or {}).get("floor")
    if not floor:
        return set()
    wet = set()
    for y in range(m["height"]):
        for x in range(m["width"]):
            over = [rows[y][x] for rows in floor["layers"] if rows[y][x] != "."]
            if over and floor["keys"][over[-1]].startswith(("forest.floor.pond.all", "forest.floor.ripple", "forest.floor.lily")):
                wet.add((x, y))
    return wet


# --- their pictures ---------------------------------------------------------

def cells(name, at):
    """The cells of the atlas a picture takes from there: its frames side by side, a free one between two."""
    one = SHEETS[name]
    wide, high = one["wide"] // TILE, one["high"] // TILE
    return {(at[0] + n * (wide + 1) + dx, at[1] + dy) for n in range(one["count"]) for dx in range(wide) for dy in range(high)}


def frames(name, open_picture):
    """The frames of a picture, as Pillow's. `open_picture(pack, file)`."""
    one = SHEETS[name]
    whole = open_picture(one["pack"], one["file"])
    wide, high, top, low = one["wide"], one["high"], one["top"], one["low"]
    if whole.width < (one["first"] + one["count"]) * wide or whole.height < top + high:
        raise ValueError(f"{one['file']} is {whole.width} by {whole.height}: not {one['count']} frames of {wide} by {high}")
    out = [whole.crop((n * wide, top, (n + 1) * wide, top + high)) for n in range(one["first"], one["first"] + one["count"])]
    if low:
        if any(frame.crop((0, high - low, wide, high)).getbbox() for frame in out):
            raise ValueError(f"{name}: there is something on the {low} rows under its feet")
        out = [frame.crop((0, -low, wide, high - low)) for frame in out]
    if one["turned"]:
        out = [frame.transpose(0) for frame in out]     # the left at the right: Image.Transpose.FLIP_LEFT_RIGHT
    if one["water"]:
        # The water is the colour there is most of
        most = max(whole.getcolors(1 << 16))[1]
        for frame in out:
            pixels = frame.load()
            for y in range(frame.height):
                for x in range(frame.width):
                    if pixels[x, y] == most:
                        pixels[x, y] = (0, 0, 0, 0)
    return out


def art_refused(places, taken, across, down):
    """What is wrong with where an art dir has them: name -> {at, box}."""
    if not isinstance(places, dict) or set(places) != set(SHEETS):
        return ["an art dir packed without the animals, or with others: pack it again (art.py)"]
    seen, wrong = set(taken), []
    for name, place in places.items():
        at, box = place.get("at"), place.get("box")
        if not all(isinstance(some, list) and len(some) == many and all(type(n) is int for n in some) for some, many in ((at, 2), (box, 4))):
            wrong.append(f"{name}: a place that is not whole numbers")
            continue
        own = cells(name, at)
        if any(not (0 <= x < across and 0 <= y < down) for x, y in own):
            wrong.append(f"{name} is outside the atlas")
        elif own & seen:
            wrong.append(f"{name} is over another picture")
        seen |= own
    return wrong


# --- what is handed over ----------------------------------------------------

def _by_hand(picture):
    """A picture of fauna/, for the page: its frames with it, and no place in the atlas."""
    frames, ms, inks = picture["frames"], picture["ms"], picture["inks"]
    full = [(x, y) for frame in frames for y, row in enumerate(frame) for x, letter in enumerate(row) if letter != "."]
    left, top, right, bottom = min(x for x, _ in full), min(y for _, y in full), max(x for x, _ in full) + 1, max(y for _, y in full) + 1
    return {"at": None, "size": [len(frames[0][0]), len(frames[0])], "box": [left, top, right, bottom], "count": len(frames), "ms": ms, "inks": inks, "frames": frames}


def drawn(places=None):
    """The animals as the page wants them (web/animals.js). `poses`: name ->
    {at: its first frame in the atlas, in tiles, or null without artwork, size:
    [wide, high] and box: where there is something on it, in pixels, count, ms},
    and for one drawn in fauna/ its `frames`, by rows of letters, with their
    `inks`."""
    used = {pose for one in animals() for pose in poses_of(kinds()[one["kind"]], one["look"])} | {name for name in SHEETS if name.split(".")[0] in FAUNA}
    return {"tile": TILE, "kinds": kinds(), "animals": animals(), "poses": {
        name: {"at": (places or {}).get(name, {}).get("at"), "size": [SHEETS[name]["wide"], SHEETS[name]["high"]],
               "box": (places or {}).get(name, {}).get("box") or [0, 0, SHEETS[name]["wide"], SHEETS[name]["high"]],
               "count": SHEETS[name]["count"], "ms": SHEETS[name]["ms"]} for name in sorted(used & set(SHEETS))}
        | {name: _by_hand(picture) for name, picture in sorted(DRAWN.items())}}


def walk():
    """And as the live server does (live.py, Animals): nothing of how they look."""
    unseen = ("poses", "ways", "words", "hop")
    return {"kinds": {key: {name: value for name, value in kind.items() if name not in unseen} for key, kind in kinds().items()}, "animals": animals()}
