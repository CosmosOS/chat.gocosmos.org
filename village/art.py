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

The art dir it writes (library-atlas.png and its note) is what build.py takes
as its third argument. Needs Pillow and Node.
"""
import hashlib
import importlib.util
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
        "credits": packed.get("credits", []),
    }, indent=2) + "\n", encoding="utf-8")
    print(f"atlas of {len(png):,} bytes in {art}"
          + ("" if exact else ": packed from other sheets than Valour's, look at the village before serving it"))


if __name__ == "__main__":
    main()
