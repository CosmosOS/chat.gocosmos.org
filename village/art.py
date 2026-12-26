#!/usr/bin/env python3
"""Packs the village's atlas from LimeZu's two packs, bought for this site.

    art.py <valour checkout> <Modern Interiors> <Modern Exteriors> <new art dir> [--other-sheets]

The two packs are the unzipped downloads of
https://limezu.itch.io/moderninteriors and
https://limezu.itch.io/modernexteriors (their 16x16 files are used). Their
licence allows using them in a project and forbids handing them on: the packs
and the art dir stay out of the repository.

The packing itself is Valour's (Tools/Villages/pack-library.py, at the commit
build.py names), run on a copy so that nothing is written into the checkout.
It picks 8 sheets and 167 single pictures out of the packs, checks every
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
  - last: the ghost (GHOST), which is no object of the world: whoever
    speaks in the room of a map without standing on it is drawn as one
    (web/ghosts.js). Modern Interiors has it among its older characters.
    Its frames go into free cells too, and the note says where

The art dir it writes (library-atlas.png and its note) is what build.py takes
as its third argument. Needs Pillow and Node.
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

TOOLS = "Tools/Villages"
TOOL_FILES = ("pack-library.py", "library_art.py", "curation.json", "curation.lock.json")
PACKING = f"{build.MODULES}/VillageTilesetPacking"
ATLAS = "Valour/Client/wwwroot/media/villages/library-atlas.png"      # where the packer writes it
EXTERIOR_SHEET = "Modern_Exteriors_16x16/Modern_Exteriors_Complete_Tileset.png"
# Pictures that move: an object of the manifest -> the sheet of Modern
# Exteriors that holds its frames, side by side, and how long each is shown.
# The pack's own GIF of the same sheet shows each for a tenth of a second
ANIMATED_SHEETS = "Modern_Exteriors_16x16/Animated_16x16/Animated_sheets_16x16"
ANIMATED = {
    "decor.stone-fountain": (f"{ANIMATED_SHEETS}/Fountain_16x16.png", 100),
}
# The ghost: a sheet of Modern Interiors, how many tiles one frame is wide and
# high, how many frames for each way it faces, how many ways, and how long
# each is shown. The frames lie side by side, the ways one after the other:
# to the right, up (its back), to the left, down (its face). The pack has no
# GIF of it: a tenth of a second is what its GIFs of other things show a frame
GHOST = ("2_Characters/Old/Single_Characters_Legacy/16x16/Ghosts/Ghost_1_walk_16x16.png", 1, 3, 8, 4, 100)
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


def animate(manifest, png, exteriors, interiors):
    """Adds the frames of the pictures that move, and the ghost's, to the
    packed atlas. Returns what the note says of the first, of the ghost, and
    the atlas, as PNG bytes."""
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
    # The ghost: its frames in a row, as on its sheet, with a free cell
    # between two of them
    path, wide, high, count, ways, ms = GHOST
    if not (interiors / path).is_file():
        raise Refused(f"Modern Interiors has no {path}: the ghost")
    sheet = Image.open(interiors / path).convert("RGBA")
    width, height = wide * tile, high * tile
    if sheet.size != (ways * count * width, height):
        raise Refused(f"{path} is {sheet.width}x{sheet.height}: not {ways} times {count} frames of "
                      f"{width}x{height}, side by side")
    frames = [sheet.crop((n * width, 0, (n + 1) * width, height)) for n in range(ways * count)]
    if not all(frame.getbbox() for frame in frames):
        raise Refused(f"{path} has an empty frame: not the {ways * count} frames of a ghost")
    still = [way for way in range(ways) if len({frame.tobytes() for frame in frames[way * count:(way + 1) * count]}) < 2]
    if still:
        raise Refused(f"the {count} frames of {path} for way {still[0]} are one picture: nothing moves")
    # The rows of a frame that are empty above the ghost's head, in all of them
    top = min(frame.getbbox()[1] for frame in frames)
    step = wide + 1
    spot = place(busy, across, down, (ways * count - 1) * step + wide, high)
    if spot is None:
        raise Refused(f"the atlas has no free place for the {ways * count} frames of the ghost")
    for n, frame in enumerate(frames):
        paste(atlas, frame, (spot[0] + n * step) * tile, spot[1] * tile)
    block = (spot[0] - 1, spot[1] - 1, spot[0] + (ways * count - 1) * step + wide + 1, spot[1] + high + 1)
    busy |= {(x, y) for y in range(block[1], block[3]) for x in range(block[0], block[2])}
    blocks.append(block)
    ghost = {"x": spot[0], "y": spot[1], "wide": wide, "high": high, "count": count, "step": step,
             "ways": ways, "ms": ms, "top": top,
             "sheet": {"fileName": pathlib.PurePosixPath(path).name,
                       "sha256": hashlib.sha256((interiors / path).read_bytes()).hexdigest()}}
    print(f"  ok  the ghost: {ways} ways of {count} frames in {pathlib.PurePosixPath(path).name}, put at "
          f"({spot[0]}, {spot[1]}) of the atlas, where nothing is drawn from")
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
        definition = next(d for d in manifest["definitions"] if d["Key"] == key)
        taken |= build.frame_cells(frames, max(1, definition["Width"]), max(1, definition["Height"]))
    reason = build.ghost_refused(manifest, ghost, taken)
    if reason:
        raise Refused(f"the frames of the ghost are {reason}")
    return noted, ghost, out.getvalue()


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
    if len(args) != 4:
        sys.exit(__doc__)
    checkout, interiors, exteriors, art = (pathlib.Path(a).resolve() for a in args)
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
        frames, ghost, png = animate(packed, png, exteriors, interiors)
    except Refused as refused:
        print(f"\nNO art: {refused}", file=sys.stderr)
        sys.exit(1)

    art.mkdir(parents=True)
    (art / "library-atlas.png").write_bytes(png)
    (art / "library-atlas.json").write_text(json.dumps({
        "commit": build.COMMIT,
        "sha256": hashlib.sha256(png).hexdigest(),
        "packedBy": f"{TOOLS}/pack-library.py of Valour",
        "asValour": exact,
        "sheets": listed,
        "frames": frames,
        "ghost": ghost,
        "credits": packed.get("credits", []),
    }, indent=2) + "\n", encoding="utf-8")
    print(f"atlas of {len(png):,} bytes in {art}"
          + ("" if exact else ": packed from other sheets than Valour's, look at the village before serving it"))


if __name__ == "__main__":
    main()
