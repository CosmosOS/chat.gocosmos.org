#!/usr/bin/env python3
"""Packs the village's atlas from LimeZu's packs, bought for this site.

    art.py <valour checkout> <Modern Interiors> <Modern Exteriors> <Modern Farm> <new art dir> [--other-sheets]

The packs are the unzipped downloads of
https://limezu.itch.io/moderninteriors,
https://limezu.itch.io/modernexteriors and
https://limezu.itch.io/modernfarm (their 16x16 files are used). Their
licence allows using them in a project and forbids handing them on: the packs
and the art dir stay out of the repository.

The packing itself is Valour's (Tools/Villages/pack-library.py, at the commit
build.py names), run on a copy so that nothing is written into the checkout.
It picks 8 sheets and 167 single pictures out of the first two, checks every
curated object against the pixels Valour reviewed (curation.lock.json), and
lays them out in one atlas. What is added here:

  - before: the eight sheets are compared with the ones Valour packed, whose
    sha256 its manifest keeps. A pack of another version is refused, unless
    --other-sheets: tiles read from a sheet by their position (the ground,
    the walls, everything outdoors) are then not proven to be the same
    pictures, and the village has to be looked at
  - after: the layout the packer arrived at must be the one of the manifest
    in the checkout, which is the one build.py serves. Otherwise the atlas
    and the manifest would disagree on where each picture is
  - then: the frames of the pictures that move (ANIMATED), which Valour's
    village does not have. Modern Exteriors sells them as sheets of their
    own. Each sheet must be the picture Valour packed, moving, and its
    frames go into cells of the atlas nothing is drawn from. The note says
    where, and the engine is given a rule to draw from them (build.py)

  - last: the pictures of the forest (forest_pictures.py), which are of Modern
    Exteriors too, as they are or put together. They go under the atlas, on
    a second half as large as the first: village-atlas.png, whose first half
    is the atlas pixel for pixel, and its note, which says where each is
  - and under those, what members pick up and carry (items.py), a tile each,
    of the two packs or drawn for the village (drawings.py)
  - and the animals (animals.py), frame by frame, of the three packs: all
    that is taken of Modern Farm
  - and last the cinema and the abandoned castle (cinema_pictures.py,
    castle_pictures.py), wherever there is room left on that half. The castle
    does not fit in it: castle-atlas.png is that one with some rows more

The art dir it writes is what build.py takes as its third argument. Its
castle-atlas.png is what the village is built from. library-atlas.png is what
it was built from before the forest, and village-atlas.png before the castle: a
build of that time still finds its own. Needs Pillow and Node.
"""
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent

# build.py, by its path (see there): the commit, the paths, the type stripper
_spec = importlib.util.spec_from_file_location("build", HERE / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)
forest_pictures, items, animals, cinema, castle = build.forest_pictures, build.items, build.animals, build.cinema, build.castle
# Those of them drawn here: only the packing needs that file, so build.py does not read it
_spec = importlib.util.spec_from_file_location("drawings", HERE / "drawings.py")
drawings = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drawings)
_spec = importlib.util.spec_from_file_location("cinema_pictures", HERE / "cinema_pictures.py")
cinema_pictures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cinema_pictures)
_spec = importlib.util.spec_from_file_location("castle_pictures", HERE / "castle_pictures.py")
castle_pictures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(castle_pictures)

TOOLS = "Tools/Villages"
TOOL_FILES = ("pack-library.py", "library_art.py", "curation.json", "curation.lock.json")
PACKING = f"{build.MODULES}/VillageTilesetPacking"
ATLAS = "Valour/Client/wwwroot/media/villages/library-atlas.png"      # where the packer writes it
EXTERIOR_SHEET = "Modern_Exteriors_16x16/Modern_Exteriors_Complete_Tileset.png"
FARM_SHEET = "16x16/0_Complete_Tileset_16x16.png"                   # what tells Modern Farm from another folder
# Pictures that move: an object of the manifest -> the sheet of Modern
# Exteriors that holds its frames, side by side, and how long each is shown.
# The pack's own GIF of the same sheet shows each for a tenth of a second
ANIMATED_SHEETS = "Modern_Exteriors_16x16/Animated_16x16/Animated_sheets_16x16"
ANIMATED = {
    "decor.stone-fountain": (f"{ANIMATED_SHEETS}/Fountain_16x16.png", 100),
}
# Of the pixels of such a sheet that stay as they are from frame to frame, the
# share that may differ from the still picture Valour packed. LimeZu drew the
# fountain's frames again: 3 of those 1,298 pixels are not the still one's
REDRAWN = 0.01

# Runs the packer with its own directory on the path and nothing else added:
# under -I neither the current directory nor the script's is searched
LAUNCH = ("import runpy, sys; sys.path.insert(0, sys.argv[1]); sys.argv = sys.argv[2:]; "
          "runpy.run_path(sys.argv[0], run_name='__main__')")


class Refused(Exception):
    pass


def pack_root(given, marker, name):
    """The directory of a pack: the one given, or the one inside it (a zip
    often unpacks into a folder of its own) that holds the marker file."""
    found = []
    for base, dirs, _ in os.walk(given):
        depth = len(pathlib.Path(base).relative_to(given).parts)
        if (pathlib.Path(base) / marker).is_file():
            found.append(pathlib.Path(base))
            dirs[:] = []
        elif depth >= 3:
            dirs[:] = []
    if len(found) != 1:
        raise Refused(f"{given} is not {name}: {'no' if not found else 'more than one'} {marker} in it")
    return found[0]


def sheets_of(curation, interiors, exteriors):
    """The eight sheets the packer stacks, in its order."""
    return [exteriors / EXTERIOR_SHEET] + [interiors / path for path in curation["sources"].values()]


def pack(checkout, interiors, exteriors):
    """Runs Valour's packer on a copy of what it needs. Returns the manifest
    it wrote and the atlas, as PNG bytes."""
    with tempfile.TemporaryDirectory() as work:
        work = pathlib.Path(work)
        (work / TOOLS).mkdir(parents=True)
        for name in TOOL_FILES:
            shutil.copyfile(checkout / TOOLS / name, work / TOOLS / name)
        manifest = work / build.TILESET
        manifest.parent.mkdir(parents=True)
        shutil.copyfile(checkout / build.TILESET, manifest)
        # The packer plans the atlas with the module the browser uses, which
        # Valour's build compiles from TypeScript: here its types are stripped
        module, error = build.strip_types(checkout / (PACKING + ".ts"), work)
        if module is None:
            raise Refused(f"VillageTilesetPacking.ts without its types: {error}")
        (work / build.MODULES).mkdir(parents=True)
        (work / (PACKING + ".js")).write_text(module, encoding="utf-8")
        (work / build.MODULES / "package.json").write_text('{"type": "module"}\n')
        done = subprocess.run(
            [sys.executable, "-I", "-c", LAUNCH, str(work / TOOLS), str(work / TOOLS / "pack-library.py"),
             "--exteriors", str(exteriors), "--interiors", str(interiors)],
            cwd=work, capture_output=True, text=True)
        if done.returncode != 0 or not (work / ATLAS).is_file():
            said = [line.strip() for line in done.stderr.splitlines() if line.strip()]
            raise Refused("Valour's packer refused: " + (said[-1] if said else "no word of why"))
        print("  " + done.stdout.strip())
        return json.loads(manifest.read_text(encoding="utf-8")), (work / ATLAS).read_bytes()


def pixels(picture):
    """A picture as a list of its pixels, each four bytes. One that cannot be
    seen is the same whatever colour it would have had."""
    raw = picture.tobytes()
    return [raw[i:i + 4] if raw[i + 3] else bytes(4) for i in range(0, len(raw), 4)]


def place(busy, across, down, width, height):
    """The first place, row by row, where `width` x `height` cells of the
    atlas are free with a free cell all around, as the packer leaves around
    each picture. `busy` is the cells that are not free."""
    for y in range(1, down - height):
        for x in range(1, across - width):
            if not any((cx, cy) in busy for cy in range(y - 1, y + height + 1)
                       for cx in range(x - 1, x + width + 1)):
                return x, y
    return None


def paste(atlas, picture, x, y):
    """A picture into the atlas the way Valour's packer puts one: with its
    edge repeated one pixel out, into the empty cells around it."""
    w, h = picture.size
    atlas.paste(picture, (x, y))
    atlas.paste(picture.crop((0, 0, w, 1)), (x, y - 1))
    atlas.paste(picture.crop((0, h - 1, w, h)), (x, y + h))
    atlas.paste(picture.crop((0, 0, 1, h)), (x - 1, y))
    atlas.paste(picture.crop((w - 1, 0, w, h)), (x + w, y))
    for dx, sx in ((-1, 0), (w, w - 1)):
        for dy, sy in ((-1, 0), (h, h - 1)):
            atlas.putpixel((x + dx, y + dy), picture.getpixel((sx, sy)))


def animate(manifest, png, exteriors):
    """Adds the frames of the pictures that move to the packed atlas.
    Returns what the note says of them and the atlas, as PNG bytes."""
    from PIL import Image
    packed = Image.open(io.BytesIO(png))
    if packed.mode != "RGBA":
        raise Refused(f"the packer's atlas is {packed.mode}, not RGBA")
    atlas = packed.copy()
    tile = manifest["tileSize"]
    across, down = atlas.width // tile, atlas.height // tile
    alpha = atlas.getchannel("A")
    # Free: a cell the manifest draws nothing from and the packer left empty
    # (it paints one pixel around each picture, in the cell beside it)
    busy = build.drawn_from(manifest) | {
        (x, y) for y in range(down) for x in range(across)
        if alpha.crop((x * tile, y * tile, (x + 1) * tile, (y + 1) * tile)).getbbox()}
    noted, blocks = {}, []
    for key, (path, ms) in ANIMATED.items():
        definition = next((d for d in manifest["definitions"] if d["Key"] == key), None)
        if definition is None:
            raise Refused(f"the manifest has no {key}, whose frames {path} holds")
        if not (exteriors / path).is_file():
            raise Refused(f"Modern Exteriors has no {path}: the frames of {key}")
        sheet = Image.open(exteriors / path).convert("RGBA")
        wide, high = definition["Width"], definition["Height"]
        width, height = wide * tile, high * tile
        count = sheet.width // width
        if sheet.height != height or sheet.width % width or count < 2:
            raise Refused(f"{path} is {sheet.width}x{sheet.height}: not frames of {width}x{height}, "
                          f"the size of {key}, side by side")
        frames = [sheet.crop((n * width, 0, (n + 1) * width, height)) for n in range(count)]
        # The sheet must be the picture Valour packed, moving: where its
        # frames do not differ from each other, they are that picture
        shown = [pixels(frame) for frame in frames]
        stay = [i for i in range(width * height) if len({one[i] for one in shown}) == 1]
        if len(stay) == width * height:
            raise Refused(f"the {count} frames of {path} are one picture: nothing moves")
        still = pixels(atlas.crop((definition["X"] * tile, definition["Y"] * tile,
                                   definition["X"] * tile + width, definition["Y"] * tile + height)))
        redrawn = sum(1 for i in stay if shown[0][i] != still[i])
        if redrawn > REDRAWN * len(stay):
            raise Refused(f"{path} is not {key} moving: of the {len(stay)} pixels that stay from frame "
                          f"to frame, {redrawn} are not those of the picture Valour packed")
        print(f"  ok  {key}: {count} frames in {pathlib.PurePosixPath(path).name}, the picture Valour packed "
              f"but for {redrawn} of the {len(stay)} pixels that stay")
        # One free cell between two frames, as between two pictures
        step = wide + 1
        spot = place(busy, across, down, (count - 1) * step + wide, high)
        if spot is None:
            raise Refused(f"the atlas has no free place for the {count} frames of {key}")
        for n, frame in enumerate(frames):
            paste(atlas, frame, (spot[0] + n * step) * tile, spot[1] * tile)
        block = (spot[0] - 1, spot[1] - 1, spot[0] + (count - 1) * step + wide + 1, spot[1] + high + 1)
        busy |= {(x, y) for y in range(block[1], block[3]) for x in range(block[0], block[2])}
        blocks.append(block)
        noted[key] = {"x": spot[0], "y": spot[1], "count": count, "step": step, "ms": ms,
                      "sheet": {"fileName": pathlib.PurePosixPath(path).name,
                                "sha256": hashlib.sha256((exteriors / path).read_bytes()).hexdigest()}}
        print(f"  ok  put at ({spot[0]}, {spot[1]}) of the atlas, {step} tiles apart, where nothing is drawn from")
    out = io.BytesIO()
    atlas.save(out, "PNG", optimize=True)
    # Read back as a browser will: around the frames it is the packer's atlas
    # still, and what build.py asks of the frames holds
    written = Image.open(io.BytesIO(out.getvalue())).convert("RGBA")
    before = packed.copy()
    for block in blocks:
        area = tuple(v * tile for v in block)
        for picture in (written, before):
            picture.paste((0, 0, 0, 0), area)
    same = written.tobytes() == before.tobytes()
    print(f"  {'ok ' if same else 'BAD'} around the frames, the atlas is the packer's pixel for pixel")
    if not same:
        raise Refused("adding the frames changed the atlas elsewhere")
    taken = build.drawn_from(manifest)
    for key, frames in noted.items():
        reason = build.frames_refused(manifest, key, frames, taken)
        if reason:
            raise Refused(f"the frames of {key} are {reason}")
    return noted, out.getvalue()


def add_forest(png, interiors, exteriors):
    """The atlas with the pictures of the forest under it. Returns where each
    is, in tiles (the first frame of one that moves), and the picture."""
    from PIL import Image
    atlas = Image.open(io.BytesIO(png)).convert("RGBA")
    tile, across = forest_pictures.TILE, atlas.width // forest_pictures.TILE
    half = atlas.height // tile
    whole = Image.new("RGBA", (atlas.width, atlas.height * 2), (0, 0, 0, 0))
    whole.paste(atlas, (0, 0))
    opened = {}

    def open_picture(source):
        if source not in opened:
            path = (interiors if source.startswith(forest_pictures.INNER) else exteriors) / forest_pictures.path(source)
            if not path.is_file():
                raise Refused(f"the packs have no {forest_pictures.path(source)}, which the forest is made of")
            opened[source] = Image.open(path).convert("RGBA")
        return opened[source]

    # On shelves, the highest first, a free cell around each
    places, x, y, shelf = {}, 1, half + 1, 0
    every = forest_pictures.PICTURES + forest_pictures.FLOOR
    size = lambda item: forest_pictures.SIZE[item["key"]]
    for item in sorted(every, key=lambda item: (-size(item)[1], -size(item)[0], item["key"])):
        width, height = size(item)
        frames = forest_pictures.compose(item, open_picture, lambda w, h: Image.new("RGBA", (w, h), (0, 0, 0, 0)))
        if not all(frame.getchannel("A").getbbox() for frame in frames):
            raise Refused(f"{item['key']} has nothing on it")
        wide = len(frames) * (width + 1)
        if x + wide > across:
            x, y, shelf = 1, y + shelf + 1, 0
        if x + wide > across or y + height >= 2 * half:
            raise Refused(f"the second half of the atlas has no place left for {item['key']}")
        places[item["key"]] = [x, y]
        for n, frame in enumerate(frames):
            paste(whole, frame, (x + n * (width + 1)) * tile, y * tile)
        x, shelf = x + wide, max(shelf, height)
    if whole.crop((0, 0, atlas.width, atlas.height)).tobytes() != atlas.tobytes():
        raise Refused("adding the forest changed the atlas above it")
    print(f"  ok  {len(places)} pictures of the forest under the atlas, down to row {y + shelf} of {2 * half}")
    out = io.BytesIO()
    whole.save(out, "PNG", optimize=True)
    return places, out.getvalue()


def add_items(manifest, png, places, interiors, exteriors):
    """The atlas with the things one carries under the pictures of the forest,
    whose `places` these are. Returns where each is, in tiles, and the picture."""
    from PIL import Image
    before = Image.open(io.BytesIO(png)).convert("RGBA")
    whole, tile = before.copy(), items.TILE
    across, down = whole.width // tile, whole.height // tile
    packs, opened = {"interiors": interiors, "exteriors": exteriors}, {}
    blank = lambda w, h: Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def open_picture(source):
        kind, _, name = source.partition(":")
        if kind == items.DRAWN:
            return drawings.drawing(name, blank)
        if source not in opened:
            pack, file = items.source(source)
            if not (packs[pack] / file).is_file():
                raise Refused(f"the pack of the {pack} has no {file}, which is something one carries")
            opened[source] = Image.open(packs[pack] / file).convert("RGBA")
        return opened[source]

    taken = build.drawn_from(manifest) | build.forest_cells(places)
    # In rows, a free cell around each
    x, y, put = 1, max(cy for _, cy in taken) + 2, {}
    for item in items.pictures():
        if x + 1 > across - 1:
            x, y = 1, y + 2
        if y + 1 > down - 1:
            raise Refused(f"the atlas has no place left for {item['key']}")
        try:
            picture = items.picture(item, open_picture, blank)
        except ValueError as error:
            raise Refused(str(error)) from None
        paste(whole, picture, x * tile, y * tile)
        put[item["key"]] = [x, y]
        x += 2
    wrong = items.refused(put, taken, across, down)
    if wrong:
        raise Refused(wrong[0])
    first = (min(cy for _, cy in put.values()) - 1) * tile
    if whole.crop((0, 0, whole.width, first)).tobytes() != before.crop((0, 0, whole.width, first)).tobytes():
        raise Refused("adding what one carries changed the atlas above it")
    print(f"  ok  {len(put)} pictures of what one carries under the forest, down to row {y + 1} of {down}")
    out = io.BytesIO()
    whole.save(out, "PNG", optimize=True)
    return put, out.getvalue()


def add_animals(manifest, png, places, things, interiors, exteriors, farm):
    """The atlas with the animals under what one carries. Returns where each of
    their pictures is, in tiles, with the box of its pixels that hold anything
    in one frame at least, and the picture."""
    from PIL import Image
    before = Image.open(io.BytesIO(png)).convert("RGBA")
    whole, tile = before.copy(), animals.TILE
    across, down = whole.width // tile, whole.height // tile
    packs, opened = {"interiors": interiors, "exteriors": exteriors, "farm": farm}, {}

    def open_picture(pack, file):
        if (pack, file) not in opened:
            if not (packs[pack] / file).is_file():
                raise Refused(f"the pack of the {pack} has no {file}, which is an animal")
            picture = Image.open(packs[pack] / file)
            count, (wide, high) = getattr(picture, "n_frames", 1), picture.size
            # A GIF is read as the sheets are: its frames side by side
            opened[pack, file] = Image.new("RGBA", (count * wide, high))
            for n in range(count):
                picture.seek(n)
                opened[pack, file].paste(picture.convert("RGBA"), (n * wide, 0))
        return opened[pack, file]

    taken = build.drawn_from(manifest) | build.forest_cells(places) | {tuple(at) for at in things.values()}
    first = max(cy for _, cy in taken) + 2
    # On shelves, the highest first, a free cell around each frame
    x, y, shelf, put = 1, first, 0, {}
    for name, one in sorted(animals.SHEETS.items(), key=lambda entry: (-entry[1]["high"], -entry[1]["wide"] * entry[1]["count"], entry[0])):
        try:
            frames = animals.frames(name, open_picture)
        except ValueError as error:
            raise Refused(str(error)) from None
        boxes = [frame.getchannel("A").getbbox() for frame in frames]
        if not any(boxes):
            raise Refused(f"{name} has nothing on it")
        wide, high = one["wide"] // tile, one["high"] // tile
        if x + len(frames) * (wide + 1) > across:
            x, y, shelf = 1, y + shelf + 1, 0
        if x + len(frames) * (wide + 1) > across or y + high >= down:
            raise Refused(f"the atlas has no place left for {name}")
        for n, frame in enumerate(frames):
            paste(whole, frame, (x + n * (wide + 1)) * tile, y * tile)
        seen = [box for box in boxes if box]
        put[name] = {"at": [x, y], "box": [min(b[0] for b in seen), min(b[1] for b in seen), max(b[2] for b in seen), max(b[3] for b in seen)]}
        x, shelf = x + len(frames) * (wide + 1), max(shelf, high)
    wrong = animals.art_refused(put, taken, across, down)
    if wrong:
        raise Refused(wrong[0])
    rows = (0, 0, whole.width, (first - 1) * tile)
    if whole.crop(rows).tobytes() != before.crop(rows).tobytes():
        raise Refused("adding the animals changed the atlas above them")
    print(f"  ok  {len(put)} pictures of the animals under them, down to row {y + shelf} of {down}")
    out = io.BytesIO()
    whole.save(out, "PNG", optimize=True)
    return put, out.getvalue()


def add_place(name, place, drawn_by, png, taken, interiors, exteriors, first, more=0):
    """The atlas with the pictures of a place that is not Valour's, where
    there is room left: the cinema, then the castle. `place` says which and
    where they go (cinema.py), `drawn_by` draws them, `taken` is what the
    others are drawn from, `first` the row they may start on, and `more` how
    many rows are added under the atlas for them. Returns where each is, in
    tiles, and the picture."""
    from PIL import Image
    tile = place.TILE
    was = Image.open(io.BytesIO(png)).convert("RGBA")
    before = Image.new("RGBA", (was.width, was.height + more * tile), (0, 0, 0, 0))
    before.paste(was, (0, 0))
    whole = before.copy()
    across, down = whole.width // tile, whole.height // tile
    packs, opened = {"interiors": interiors, "exteriors": exteriors}, {}

    def open_picture(pack, file):
        if (pack, file) not in opened:
            if not (packs[pack] / file).is_file():
                raise Refused(f"the pack of the {pack} has no {file}, which the {name} is made of")
            opened[pack, file] = Image.open(packs[pack] / file).convert("RGBA")
        return opened[pack, file]

    # Whatever is drawn from, and whatever is drawn on: the edge repeated around each picture too
    drawn = whole.getchannel("A")
    busy = taken | {(x, y) for y in range(down) for x in range(across)
                    if drawn.crop((x * tile, y * tile, (x + 1) * tile, (y + 1) * tile)).getbbox()}
    put = place.laid(busy, across, down, first)
    if put is None:
        raise Refused(f"the atlas has no place left for the {name}")
    made = drawn_by.pictures(open_picture, lambda width, height: Image.new("RGBA", (width, height), (0, 0, 0, 0)))
    if set(made) != set(place.SIZES):
        raise Refused(f"the {name} is not drawn as it is said: {', '.join(sorted(set(made) ^ set(place.SIZES)))}")
    for key, frames in made.items():
        wide, high = place.SIZES[key]
        count = place.PICTURES[key]["count"] if key in place.PICTURES else 1
        if len(frames) != count or any(frame.size != (wide * tile, high * tile) for frame in frames):
            raise Refused(f"{key} is {len(frames)} of {frames[0].size} pixels, not {count} of {wide * tile} x {high * tile}")
        for n, frame in enumerate(frames):
            paste(whole, frame, (put[key][0] + n * (wide + 1)) * tile, put[key][1] * tile)
    wrong = place.art_refused(put, taken, across, down)
    if wrong:
        raise Refused(wrong)
    for x, y in taken:
        box = (x * tile, y * tile, (x + 1) * tile, (y + 1) * tile)
        if whole.crop(box).tobytes() != before.crop(box).tobytes():
            raise Refused(f"adding the {name} changed the atlas around it")
    print(f"  ok  {len(put)} pictures of the {name} where there was room, down to row {max(y for _, y in place.cells(put)) + 1} of {down}")
    out = io.BytesIO()
    whole.save(out, "PNG", optimize=True)
    return put, out.getvalue()


def without_pictures(manifest, hashes=True):
    """A manifest without what names or fingerprints its pictures. With
    hashes=False, also without the fingerprints of the sheets it was packed
    from: what is left is where everything is."""
    out = {k: v for k, v in manifest.items() if k not in ("image", "imageSha256")}
    out["wallSets"] = [{k: v for k, v in w.items() if k != "Image"} for w in manifest.get("wallSets", [])]
    if not hashes:
        source = dict(manifest.get("source", {}))
        source.pop("sha256", None)
        source["sheets"] = [{k: v for k, v in s.items() if k != "sha256"} for s in source.get("sheets", [])]
        out["source"] = source
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--other-sheets"]
    other_sheets = len(args) != len(sys.argv) - 1
    if len(args) != 5:
        sys.exit(__doc__)
    checkout, interiors, exteriors, farm, art = (pathlib.Path(a).resolve() for a in args)
    try:
        import PIL  # noqa: F401  (the packer's, asked for here to say so plainly)
    except ImportError:
        sys.exit("the packer needs Pillow: run this with a Python that has it "
                 "(uv run --no-project --with pillow python -I art.py ...)")
    if art.exists():
        sys.exit(f"{art} already exists: the art dir is written new")
    needed = [f"{TOOLS}/{name}" for name in TOOL_FILES] + [build.TILESET, PACKING + ".ts"]
    missing = [path for path in needed if not (checkout / path).is_file()]
    if missing:
        sys.exit(f"{checkout} has no {missing[0]}: fetch it with upstream.sh")
    head = subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.stdout.strip() != build.COMMIT:
        sys.exit(f"{checkout} is at {head.stdout.strip() or 'no commit'}, build.py is for {build.COMMIT}")

    try:
        curation = json.loads((checkout / TOOLS / "curation.json").read_text(encoding="utf-8"))
        committed = json.loads((checkout / build.TILESET).read_text(encoding="utf-8"))
        first = next(iter(curation["sources"].values()))
        interiors = pack_root(interiors, first, "Modern Interiors")
        exteriors = pack_root(exteriors, EXTERIOR_SHEET, "Modern Exteriors")
        farm = pack_root(farm, FARM_SHEET, "Modern Farm")

        print("packs")
        singles = sorted({part["file"] for entry in curation["objects"]
                          for part in ([entry] if "file" in entry else entry.get("parts", []))})
        sheets = sheets_of(curation, interiors, exteriors)
        absent = [str(p) for p in sheets if not p.is_file()] + [f for f in singles if not (interiors / f).is_file()]
        print(f"  {'ok ' if not absent else 'BAD'} {len(sheets)} sheets and {len(singles)} single pictures "
              f"are in the packs{': ' + str(len(absent)) + ' missing' if absent else ''}")
        if absent:
            raise Refused(f"{len(absent)} file(s) of the packs are missing, the first: {absent[0]}")
        known = committed.get("source", {}).get("sheets", [])[:len(sheets)]
        listed = []
        for path, was in zip(sheets, known):
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            same = was.get("fileName") == path.name and was.get("sha256") == sha
            listed.append({"fileName": path.name, "sha256": sha, "asValour": same})
            print(f"  {'ok ' if same else 'OTHER'} {path.name}: {'the sheet Valour packed' if same else 'not the sheet Valour packed'}")
        others = [s["fileName"] for s in listed if not s["asValour"]]
        if len(known) != len(sheets):
            raise Refused(f"the manifest lists {len(known)} sheets, the packer stacks {len(sheets)}")
        if others and not other_sheets:
            raise Refused(f"{len(others)} sheet(s) are another version than the one Valour packed "
                          f"({', '.join(others)}): --other-sheets packs them anyway, see the top of art.py")

        print("packing")
        packed, png = pack(checkout, interiors, exteriors)
        where = without_pictures(packed, hashes=False) == without_pictures(committed, hashes=False)
        print(f"  {'ok ' if where else 'BAD'} every picture is where the manifest of the checkout says")
        if not where:
            raise Refused("the packer laid the atlas out otherwise than the manifest of the checkout: "
                          "build.py would draw from the wrong places")
        exact = without_pictures(packed) == without_pictures(committed)
        print(f"  {'ok ' if exact else 'OTHER'} the sheets and boards are "
              f"{'pixel for pixel those Valour packed' if exact else 'not all those Valour packed'}")
        if not exact and not other_sheets:
            raise Refused("the boards of single pictures differ from Valour's although its lock accepted them")

        print("frames")
        frames, png = animate(packed, png, exteriors)

        print("forest")
        places, village = add_forest(png, interiors, exteriors)

        print("things")
        things, village = add_items(packed, village, places, interiors, exteriors)

        print("animals")
        living, village = add_animals(packed, village, places, things, interiors, exteriors, farm)

        print("cinema")
        taken = build.drawn_from(packed) | build.forest_cells(places) | {tuple(at) for at in things.values()}
        taken |= {cell for name, one in living.items() for cell in animals.cells(name, one["at"])}
        half = packed["atlas"]["height"] // packed["tileSize"]     # on the second half, as the forest
        hall, village = add_place("cinema", cinema, cinema_pictures, village, taken, interiors, exteriors, half + 1)

        print("castle")
        ruin, whole = add_place("castle", castle, castle_pictures, village, taken | cinema.cells(hall), interiors, exteriors, half + 1, castle.ROWS)
    except Refused as refused:
        print(f"\nNO art: {refused}", file=sys.stderr)
        sys.exit(1)

    art.mkdir(parents=True)
    (art / "library-atlas.png").write_bytes(png)
    note = {
        "commit": build.COMMIT,
        "sha256": hashlib.sha256(png).hexdigest(),
        "packedBy": f"{TOOLS}/pack-library.py of Valour",
        "asValour": exact,
        "sheets": listed,
        "frames": frames,
        "credits": packed.get("credits", []),
    }
    (art / "library-atlas.json").write_text(json.dumps(note, indent=2) + "\n", encoding="utf-8")
    # A build of before the castle asks for an atlas of that size, and finds it
    note |= {"forest": places, "items": things, "animals": living, "cinema": hall}
    for name, picture, more in (("village-atlas", village, {}), ("castle-atlas", whole, {"castle": ruin})):
        (art / f"{name}.png").write_bytes(picture)
        (art / f"{name}.json").write_text(json.dumps({**note, "sha256": hashlib.sha256(picture).hexdigest(), **more}, indent=1) + "\n", encoding="utf-8")
    print(f"atlas of {len(whole):,} bytes in {art}, {len(png):,} without the forest"
          + ("" if exact else ": packed from other sheets than Valour's, look at the village before serving it"))


if __name__ == "__main__":
    main()
