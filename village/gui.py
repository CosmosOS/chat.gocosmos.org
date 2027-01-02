#!/usr/bin/env python3
"""Cuts the frames, buttons and icons of the page out of LimeZu's pack.

    gui.py <Modern User Interface> <art dir>

The pack is the unzipped download of
https://limezu.itch.io/modernuserinterface (its 16x16 files are used), bought
for this site like the two of art.py, under the same terms: used in a
project, credited, never handed on. It stays out of the repository, and so
does what is made of it here, the directory `gui` of the art dir:

    gui/<name>.png    what village.css draws the page with: a frame cut to its
                      corners and one pixel of each side, which CSS stretches,
                      or the icons in one row. Twice as large as in the pack:
                      a pixel of the artwork is two of the page
    gui/gui.json      the sha256 of the sheet they were cut from, and of each

build.py takes them from there, and refuses an art dir where one is missing.
Needs Pillow.
"""
import hashlib
import io
import json
import pathlib
import sys

SHEET = "16x16/Modern_UI_Style_1.png"
# A pixel of the artwork, in pixels of the page
SCALE = 2
# Frames: where one is on the sheet (x, y, width, height), and how much of
# each side is its corners (top, right, bottom, left)
FRAMES = {
    # Logs around a sheet of paper: what opens over the map
    "frame": ((58, 169, 28, 29), (8, 8, 8, 8)),
    # The same on two posts: the name of the place
    "sign": ((8, 8, 32, 31), (8, 9, 7, 9)),
    # Paper with an edge of wood, and one whose edge is worn: what is small
    "card": ((60, 251, 24, 25), (4, 4, 4, 4)),
    "slot": ((12, 251, 24, 25), (4, 4, 4, 4)),
    # Hollow: what one writes in, or chooses from, inside a frame
    "field": ((60, 13, 24, 22), (2, 2, 2, 2)),
    # What the volume slides on
    "track": ((271, 86, 18, 5), (2, 2, 2, 2)),
}
# Buttons: the first of three pictures of one going down, 16 pixels apart.
# Each stands on the bottom of its cell, one pixel lower than the one before
BUTTONS = {"button": (641, 464), "main": (641, 624)}
BUTTON = (14, 16)
BUTTON_CORNERS = (5, 3, 5, 3)
STATES = ("", "-over", "-down")
KNOB = (273, 498, 13, 12)
# Each by itself, as it is on the sheet: what the two large buttons open
ALONE = {"bag": (201, 102, 18, 18), "chair": (211, 16, 10, 16)}
# The icons, in the order of the row they are put in, each in the middle of a
# cell: village.css counts them from the left
ICON = 16
ICONS = {
    "close": (400, 304), "plus": (416, 304), "minus": (432, 304), "send": (448, 304),
    "down": (480, 320), "note": (336, 16), "sound": (336, 0), "mute": (352, 0),
}

# The one a list to choose from has on its right, by itself: a ground shows a
# whole picture
ARROW = "down"

NAMES = tuple(FRAMES) + tuple(name + state for name in BUTTONS for state in STATES) + tuple(ALONE) + ("knob", "icons", "arrow")


def most(lines):
    """The line met most often: a side drawn with a knot or a stain is stretched without it."""
    return max(lines, key=lines.count)


def nine(picture, corners):
    """A frame cut to its corners and one pixel of each side, the middle one pixel too."""
    from PIL import Image
    top, right, bottom, left = corners
    picture = picture.convert("RGBA")
    width, height = picture.size
    column = most([picture.crop((x, 0, x + 1, height)).tobytes() for x in range(left, width - right)])
    row = most([picture.crop((0, y, width, y + 1)).tobytes() for y in range(top, height - bottom)])
    across = next(x for x in range(left, width - right) if picture.crop((x, 0, x + 1, height)).tobytes() == column)
    down = next(y for y in range(top, height - bottom) if picture.crop((0, y, width, y + 1)).tobytes() == row)
    made = Image.new("RGBA", (left + 1 + right, top + 1 + bottom))
    for x, from_x, w in ((0, 0, left), (left, across, 1), (left + 1, width - right, right)):
        for y, from_y, h in ((0, 0, top), (top, down, 1), (top + 1, height - bottom, bottom)):
            made.paste(picture.crop((from_x, from_y, from_x + w, from_y + h)), (x, y))
    return made


def cut(sheet):
    """The pictures, by name, at the size of the sheet."""
    from PIL import Image
    crop = lambda x, y, w, h: sheet.crop((x, y, x + w, y + h))
    made = {name: nine(crop(*box), corners) for name, (box, corners) in FRAMES.items()}
    for name, (x, y) in BUTTONS.items():
        for n, state in enumerate(STATES):
            made[name + state] = nine(crop(x + 16 * n, y, *BUTTON), BUTTON_CORNERS)
    made["knob"] = crop(*KNOB)
    for name, box in ALONE.items():
        made[name] = crop(*box)
        if not made[name].getbbox():
            raise ValueError(f"nothing is drawn where the {name} is read, at {box[:2]}")
    row = made["icons"] = Image.new("RGBA", (ICON * len(ICONS), ICON))
    for n, (name, (x, y)) in enumerate(ICONS.items()):
        icon = crop(x, y, ICON, ICON)
        if not icon.getbbox():
            raise ValueError(f"nothing is drawn where the icon {name} is read, at ({x}, {y})")
        icon = icon.crop(icon.getbbox())
        row.paste(icon, (ICON * n + (ICON - icon.width) // 2, (ICON - icon.height) // 2))
    at = ICON * list(ICONS).index(ARROW)
    made["arrow"] = row.crop((at, 0, at + ICON, ICON))
    return made


def refused(directory):
    """Why the page cannot be drawn with what an art dir holds, or nothing."""
    try:
        said = json.loads((directory / "gui.json").read_text(encoding="utf-8"))["files"]
        wrong = sorted(set(NAMES) ^ set(said))
        wrong += [name for name in NAMES if name in said
                  and hashlib.sha256((directory / f"{name}.png").read_bytes()).hexdigest() != said[name]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return f"{type(error).__name__}: {error}"
    return ", ".join(wrong)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        from PIL import Image
    except ImportError:
        sys.exit("gui.py needs Pillow")
    pack, art = map(pathlib.Path, sys.argv[1:])
    if not (pack / SHEET).is_file():
        sys.exit(f"{pack} is not the unzipped Modern User Interface, it has no {SHEET}")
    if not (art / "village-atlas.json").is_file():
        sys.exit(f"{art} is not an art dir: pack it with art.py first")
    data = (pack / SHEET).read_bytes()
    try:
        made, files = cut(Image.open(io.BytesIO(data)).convert("RGBA")), {}
    except ValueError as error:
        sys.exit(f"{pack} is another version of the pack: {error}")
    (art / "gui").mkdir(exist_ok=True)
    for name in NAMES:
        picture = made[name].resize((made[name].width * SCALE, made[name].height * SCALE), Image.NEAREST)
        out = io.BytesIO()
        picture.save(out, "PNG", optimize=True)
        (art / "gui" / f"{name}.png").write_bytes(out.getvalue())
        files[name] = hashlib.sha256(out.getvalue()).hexdigest()
        print(f"  {name}: {picture.width} x {picture.height}")
    note = {"sheet": SHEET, "sha256": hashlib.sha256(data).hexdigest(), "files": files}
    (art / "gui" / "gui.json").write_text(json.dumps(note, indent=1) + "\n", encoding="utf-8")
    print(f"{len(files)} pictures in {art / 'gui'}")


if __name__ == "__main__":
    main()
