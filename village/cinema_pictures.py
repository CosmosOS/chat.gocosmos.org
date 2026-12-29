#!/usr/bin/env python3
"""The pictures of the cinema (cinema.py), pixel by pixel.

LimeZu's packs, bought for this site, have no cinema. Some of it is theirs,
put together otherwise: the storeys, the roof and the pillars of the front,
its glass doors, the walls of the hall, the camera that stands for the
projector, the gold ropes. The rest is drawn here, in their colours: the sign
and its bulbs, the reel and its film, the canopy, the posters, the stage, the
curtains, the seats, the carpets, the popcorn cart.

    pictures(opened, blank)     key -> its frames
        opened(pack, file): that picture of a pack, as Pillow's
        blank(width, height): one with nothing on it

art.py packs them: build.py does not read this file.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import math

SORTED = "Modern_Exteriors_16x16/ME_Theme_Sorter_16x16"
FRONTS = ("exteriors", f"{SORTED}/5_Floor_Modular_Buildings_16x16.png")
THEMES = "1_Interiors/16x16/Theme_Sorter"
STUDIO, MUSEUM = ("interiors", f"{THEMES}/23_Television_and_Film_Studio.png"), ("interiors", f"{THEMES}/22_Museum.png")
ROOMS = ("interiors", "1_Interiors/16x16/Room_Builder_subfiles/Room_Builder_3d_walls_16x16.png")
# What each file must hold, for a stand-in of the packs: (width, height)
SOURCES = {FRONTS: (512, 4144), STUDIO: (256, 224), MUSEUM: (256, 1952), ROOMS: (384, 944)}

K, K2 = "3a3a50", "46465e"          # the line LimeZu draws around everything, and the one inside
# Velvet, from the light of a fold to its hollow
VELVET = ("d56868", "c25660", "a94559", "8c3650", "6f2a45", "55213b")


def rgb(ink, alpha=255):
    return tuple(int(ink[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


class Pic:
    """A picture one draws on by the pixel, with inks as six digits."""

    def __init__(self, blank, width, height):
        self.blank, self.w, self.h = blank, width, height
        self.im = blank(width, height)
        self.p = self.im.load()

    def dot(self, x, y, ink, alpha=255):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        new, was = rgb(ink), self.p[x, y]
        if alpha == 255:
            self.p[x, y] = new
        elif not was[3]:
            self.p[x, y] = new[:3] + (alpha,)
        else:
            self.p[x, y] = tuple(round(was[i] + (new[i] - was[i]) * alpha / 255) for i in range(3)) + (max(was[3], alpha),)

    def box(self, x, y, w, h, ink, alpha=255):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.dot(i, j, ink, alpha)

    def frame(self, x, y, w, h, ink):
        for box in ((x, y, w, 1), (x, y + h - 1, w, 1), (x, y, 1, h), (x + w - 1, y, 1, h)):
            self.box(*box, ink)

    def disc(self, cx, cy, r, ink, alpha=255):
        for j in range(int(cy - r) - 1, int(cy + r) + 2):
            for i in range(int(cx - r) - 1, int(cx + r) + 2):
                if (i - cx) ** 2 + (j - cy) ** 2 <= r * r + 0.4:
                    self.dot(i, j, ink, alpha)

    def rows(self, x, y, inks, text):
        for j, row in enumerate(line.strip() for line in text.strip().splitlines()):
            for i, mark in enumerate(row):
                if mark in inks:
                    self.dot(x + i, y + j, inks[mark])

    def put(self, picture, x, y):
        over = self.blank(self.w, self.h)
        over.paste(picture, (x, y))
        self.im.alpha_composite(over)
        self.p = self.im.load()


# The letters of the sign, 13 high
FAT = {letter: rows.split() for letter, rows in {
    "C": """..######.. .########. ####..#### ###....### ###....... ###....... ###....... ###....... ###....... ###....### ####..#### .########. ..######..""",
    "I": """###### ###### .####. .####. .####. .####. .####. .####. .####. .####. .####. ###### ######""",
    "N": """###....### ####...### ####...### #####..### #####..### ######.### ###.###### ###.###### ###..##### ###..##### ###...#### ###...#### ###....###""",
    "E": """######### ######### ###...... ###...... ###...... #######.. #######.. ###...... ###...... ###...... ###...... ######### #########""",
    "M": """###.....### ####...#### #####.##### ########### ########### ###.###.### ###..#..### ###.....### ###.....### ###.....### ###.....### ###.....### ###.....###""",
    "A": """...####... ..######.. ..######.. .###..###. .###..###. ###....### ###....### ########## ########## ###....### ###....### ###....### ###....###""",
}.items()}


def poster(blank, kind):
    p = Pic(blank, 20, 28)
    p.box(0, 0, 20, 28, K)
    p.box(1, 1, 18, 26, "ba8e38")
    p.box(1, 1, 18, 1, "e7d78c")
    p.box(1, 1, 1, 26, "dbae6c")
    p.box(2, 26, 17, 1, "8f6d42")
    p.box(18, 2, 1, 25, "8f6d42")
    p.box(3, 3, 14, 22, K)
    if kind == "space":
        p.box(4, 4, 12, 20, "2f2c5a")
        p.box(4, 14, 12, 10, "463a78")
        p.box(4, 20, 12, 4, "6b4a92")
        for x, y in ((5, 6), (9, 5), (13, 8), (6, 12), (14, 15), (12, 5)):
            p.dot(x, y, "fff6d8")
        p.disc(9, 12, 3.2, "e08a54")
        p.disc(8.4, 11.2, 1.8, "f4b678")
        p.dot(11, 14, "b5594d")
        p.dot(10, 15, "b5594d")
        for x, y in ((4, 14), (5, 13), (6, 13), (12, 11), (13, 10), (14, 10), (5, 14), (13, 11)):
            p.dot(x, y, "e7d78c")
        p.box(6, 20, 8, 1, "f8f8f8")
        p.box(7, 22, 6, 1, "bad2e0")
    else:
        p.box(4, 4, 12, 20, "7a2f4a")
        p.box(4, 4, 12, 8, "9b4a6b")
        p.disc(10, 8, 3, "f4b678")
        p.disc(9.5, 11.5, 3.6, "f8f8f8")
        p.box(6, 12, 8, 6, "f8f8f8")
        p.box(13, 11, 1, 7, "c9cede")
        for x in (6, 9, 12):
            p.dot(x, 18, "f8f8f8")
        p.box(8, 11, 1, 2, K)
        p.box(11, 11, 1, 2, K)
        p.box(9, 14, 2, 1, K)
        p.box(6, 21, 8, 1, "e7d78c")
        p.box(5, 23, 10, 1, "dbae6c")
    return p.im


def bulb(p, x, y, on):
    """Two pixels by two, and its shine."""
    p.box(x, y, 2, 2, "fff3b8" if on else "b98a45")
    p.dot(x + 1, y + 1, "ffd45e" if on else "8f6d42")
    if on:
        for dx, dy in ((-1, 0), (-1, 1), (2, 0), (2, 1), (0, -1), (1, -1), (0, 2), (1, 2)):
            p.dot(x + dx, y + dy, "ffd45e", 90)


def front(opened, blank, phase):
    """The building. `phase`: which third of its bulbs is off."""
    W, H = 192, 176
    p, sheet = Pic(blank, W, H), opened(*FRONTS)
    cut = lambda left, top, right, bottom: sheet.crop((left, top, right, bottom))

    def across(y, top, bottom):
        """A row of the roof: its left end, its middle again and again, its right end."""
        left, middle, right = (cut(a, top, b, bottom) for a, b in ((16, 40), (48, 96), (104, 128)))
        x = left.width
        while x < W - right.width:
            wide = min(middle.width, W - right.width - x)
            p.put(middle.crop((0, 0, wide, middle.height)), x, y)
            x += wide
        p.put(left, 0, y)
        p.put(right, W - right.width, y)

    # The roof, with less of its middle than LimeZu's
    across(2, 1472, 1494)
    for n in range(3):
        across(24 + n * 10, 1500 + n * 10, 1510 + n * 10)
    across(48, 1552, 1568)
    # The storey: a gold window on each side of the great arched one
    p.put(cut(16, 1856, 50, 1920), 0, 64)
    p.put(cut(94, 1856, 128, 1920), W - 34, 64)
    for x in (*range(34, 40), *range(152, 158)):
        p.put(cut(47, 1856, 48, 1920), x, 64)
    p.put(cut(160, 1856, 272, 1920), 40, 64)
    # The ground floor: its wall, the carved pillars, the glass doors
    for x in range(W):
        p.put(cut(331, 1872, 332, 1920), x, 128)
    for x in (0, 48, 136, W - 8):
        p.put(cut(321, 1872, 329, 1920), x, 128)
    p.box(0, 128, 1, 48, K)
    p.box(W - 1, 128, 1, 48, K)
    door = cut(382, 1692, 417, 1728)
    p.box(59, 139, 74, 37, K)
    p.put(door, 60, 140)
    p.put(door, 97, 140)
    p.box(95, 140, 2, 36, K2)
    # The light of the hall behind their glass
    for left in (60, 97):
        for y in range(140, 170):
            for x in range(left, left + 35):
                red, _, blue, alpha = p.p[x, y]
                if alpha and blue > 150 and blue > red:
                    p.dot(x, y, "ffd98a", 205)
    # The posters, a lamp over each
    for x, kind in ((18, "space"), (154, "ghost")):
        p.put(poster(blank, kind), x, 143)
        p.box(x + 5, 138, 10, 2, K)
        p.box(x + 6, 138, 8, 1, "c69b50")
        p.box(x + 6, 140, 8, 1, "ffe9a0")
        p.box(x + 4, 141, 12, 1, "ffe9a0", 120)
    # The canopy: its top, its lit face, where the page writes what plays, and
    # the bulbs under it
    x, y, wide = 34, 108, 124
    p.box(x, y, wide, 34, K)
    p.box(x + 1, y + 1, wide - 2, 6, "9da3b7")
    p.box(x + 1, y + 1, wide - 2, 1, "c9cede")
    p.box(x + 1, y + 6, wide - 2, 1, "6c6e85")
    p.box(x + 1, y + 8, wide - 2, 22, "c69b50")
    p.box(x + 1, y + 8, wide - 2, 1, "e7d78c")
    p.box(x + 1, y + 29, wide - 2, 1, "8f6d42")
    p.box(x + 4, y + 11, wide - 8, 16, K)
    p.box(x + 5, y + 12, wide - 10, 14, "fbf6e4")
    p.box(x + 5, y + 12, wide - 10, 1, "e0d0b2")
    for row in (y + 19, y + 25):
        p.box(x + 5, row, wide - 10, 1, "ece2c8")
    p.box(x + 1, y + 30, wide - 2, 3, "7e543a")
    for n, column in enumerate(range(x + 4, x + wide - 4, 6)):
        bulb(p, column, y + 31, (n + phase) % 3 != 0)
    for column in range(x + 3, x + wide - 3):
        for n, alpha in enumerate((130, 100, 70, 45, 20)):
            p.dot(column, 142 + n, K, alpha)
    # The sign, larger than what it is on, as LimeZu's shops have theirs
    x, y, wide, high = 36, 28, 126, 34
    p.box(x + 2, y + high, wide - 4, 3, K, 110)
    p.box(x, y, wide, high, K)
    p.box(x + 1, y + 1, wide - 2, high - 2, "c69b50")
    p.box(x + 1, y + 1, wide - 2, 1, "e7d78c")
    p.box(x + 1, y + high - 2, wide - 2, 1, "8f6d42")
    p.box(x + 5, y + 5, wide - 10, high - 10, K)
    p.box(x + 6, y + 6, wide - 12, high - 12, "a14f44")
    p.box(x + 6, y + 6, wide - 12, 3, "943c3f")
    p.box(x + 6, y + 6, wide - 12, 1, "7d3846")
    p.box(x + 6, y + high - 8, wide - 12, 2, "b15855")
    around = [(n, y + 2) for n in range(x + 4, x + wide - 4, 6)] + [(x + wide - 4, n) for n in range(y + 6, y + high - 5, 6)]
    around += [(n, y + high - 4) for n in range(x + wide - 8, x + 2, -6)] + [(x + 2, n) for n in range(y + high - 9, y + 4, -6)]
    for n, at in enumerate(around):
        bulb(p, *at, (n + phase) % 3 != 0)
    word = "CINEMA"
    left = x + 22 + (wide - 28 - sum(len(FAT[letter][0]) for letter in word) - 15) // 2 + 1
    for letter in word:
        ink = [(i, j) for j, row in enumerate(FAT[letter]) for i, mark in enumerate(row) if mark == "#"]
        for i, j in ink:
            p.box(left + i - 1, y + 10 + j - 1, 3, 4, "5a2436")
        for i, j in ink:
            p.dot(left + i, y + 10 + j, "fff3d6" if j < 6 else "f0d9a8" if j < 10 else "dbae6c")
        left += len(FAT[letter][0]) + 3
    # The reel before its left end, and the film that comes out of it
    film = [(column, round(22 + 3.2 * math.sin((column - 52) / 11))) for column in range(50, 176)]
    for column, row in film:
        p.dot(column, row - 1, K)
        p.box(column, row, 1, 9, K2)
        p.dot(column, row + 9, K)
        if column % 4 < 2:
            p.dot(column, row + 1, "c9cede")
            p.dot(column, row + 7, "c9cede")
        if column % 12 > 1:
            p.box(column, row + 3, 1, 3, ("e08a54", "bad2e0", "d56868", "8fbf7a")[column // 12 % 4])
    p.box(176, film[-1][1] - 1, 1, 11, K)
    cx, cy, r = 36.5, 40.5, 22
    p.disc(cx, cy + 2, r, K, 120)
    p.disc(cx, cy, r, K)
    p.disc(cx, cy, r - 1.2, "9da3b7")
    p.disc(cx - 1, cy - 1.5, r - 3, "c9cede")
    p.disc(cx, cy, r - 4, "9da3b7")
    for n in range(5):
        turn = n * 2 * math.pi / 5 - math.pi / 2
        hx, hy = cx + math.cos(turn) * 11.2, cy + math.sin(turn) * 11.2
        p.disc(hx, hy, 5.1, K)
        p.disc(hx + 0.5, hy + 0.8, 4, "565972")
        p.disc(hx + 0.8, hy + 1.2, 2.6, "6c6e85")
    p.disc(cx, cy, 4.4, K)
    p.disc(cx, cy, 3.2, "c69b50")
    p.disc(cx - 0.6, cy - 0.8, 1.4, "e7d78c")
    return p.im


# The stage, 23 tiles by 12 from the row above the hall. web/cinema.js knows
# where in it the film shows and where the curtain hangs
WIDE, HIGH = 23 * 16, 12 * 16
LEFT, RIGHT, BOARDS = 11, WIDE - 11, HIGH - 34
SCREEN = (72, 30, 224, 126)


def fold(n, wide):
    """The shade of a column of a curtain, for folds that wide."""
    return (1, 0, 1, 2, 3, 4, 5, 4, 2)[int((n % wide) / wide * 9)]


def screen(blank):
    p, (x, y, w, h) = Pic(blank, WIDE, 160), SCREEN
    p.box(LEFT - 1, 0, RIGHT - LEFT + 2, BOARDS, "2a2338")
    p.box(LEFT - 1, 0, RIGHT - LEFT + 2, 6, "4a3548")
    p.box(LEFT - 1, 0, RIGHT - LEFT + 2, 1, K)
    p.box(LEFT - 1, 5, RIGHT - LEFT + 2, 1, K)
    p.box(x - 9, y - 9, w + 18, h + 18, K)
    p.box(x - 8, y - 8, w + 16, h + 16, "c69b50")
    p.box(x - 8, y - 8, w + 16, 1, "e7d78c")
    p.box(x - 8, y + h + 7, w + 16, 1, "8f6d42")
    p.box(x - 6, y - 6, w + 12, h + 12, K)
    p.box(x - 5, y - 5, w + 10, h + 10, "16131f")
    p.box(x, y, w, h, "23202e")
    # Nothing under the boards, which are a picture of their own
    p.im.paste(blank(WIDE, 160 - BOARDS), (0, BOARDS))
    return p.im


def drapes(blank):
    """The two drawn aside, each held by a gold cord, and the pelmet over all."""
    p, high = Pic(blank, WIDE, 160), HIGH - 38
    cord = 8 + int(high * 0.66)
    for side in (0, 1):
        at = lambda n: LEFT + n if side == 0 else RIGHT - 1 - n
        for n in range(56):
            for y in range(8, BOARDS):
                pinch = 1 - 0.30 * math.exp(-(((y - 8) / high - 0.66) / 0.12) ** 2)     # narrower at the cord
                if n < 56 * pinch:
                    p.dot(at(n), y, K if n >= 56 * pinch - 1.5 else VELVET[min(5, fold(n / pinch + 2, 11) + (y > HIGH - 44))])
        for n in range(40):
            low = round(2.2 * math.sin(n / 39 * math.pi))
            for row, ink in enumerate((K, "e7d78c", "dbae6c", "8f6d42", K)):
                p.dot(at(n), cord + low + row - 2, ink)
        x = LEFT + 30 if side == 0 else RIGHT - 34
        for n in range(9):
            p.box(x, cord + 3 + n, 4, 1, "e7d78c" if n % 2 else "dbae6c")
        p.box(x - 1, cord + 2, 6, 2, "c69b50")
    # Scallops with a gold fringe
    wide = (RIGHT - LEFT) / 9
    for x in range(LEFT, RIGHT):
        k = ((x - LEFT) % wide) / wide
        drop = round(11 + 7 * math.sin(k * math.pi))
        for y in range(6, 6 + drop):
            p.dot(x, y, VELVET[min(5, fold(x - LEFT + (y - 6) * (0.5 - k) * 0.9, 13) + (y < 9))])
        for n, ink in enumerate(("8f6d42", "e7d78c", "dbae6c" if x % 2 else "c69b50", "dbae6c" if x % 2 else "8f6d42", K)):
            p.dot(x, 6 + drop + n, ink)
        for n, alpha in enumerate((90, 60, 30)):
            p.dot(x, 11 + drop + n, K, alpha)
    for n in range(1, 9):
        x = round(LEFT + n * wide)
        p.box(x - 3, 6, 6, 16, VELVET[2])
        p.box(x - 3, 6, 1, 16, VELVET[4])
        p.box(x + 2, 6, 1, 16, VELVET[4])
        p.box(x - 3, 21, 6, 3, "dbae6c")
        p.box(x - 2, 24, 4, 2, "8f6d42")
    return p.im


def boards(blank):
    """The floor of the stage, its front, its footlights and its steps."""
    p, top, wide = Pic(blank, WIDE, 48), BOARDS - 144, RIGHT - LEFT
    p.box(LEFT, top, wide, 12, "7e543a")
    p.box(LEFT, top, wide, 1, K)
    p.box(LEFT, top + 1, wide, 2, "5d3f35")
    for x in range(LEFT, RIGHT, 18):
        p.box(x, top + 1, 1, 11, "6a4634")
    for y in (top + 5, top + 9):
        p.box(LEFT, y, wide, 1, "8f6042")
    p.box(LEFT, top + 12, wide, 1, K)
    p.box(LEFT, top + 13, wide, 2, "e7d78c")
    p.box(LEFT, top + 15, wide, 1, "8f6d42")
    p.box(LEFT, top + 16, wide, 13, "4a2a44")
    p.box(LEFT, top + 28, wide, 1, K)
    for x in range(LEFT + 4, RIGHT - 10, 20):
        p.frame(x, top + 18, 16, 8, "7d3846")
        p.box(x + 1, top + 19, 14, 6, "5b3050")
    for x in range(LEFT + 10, RIGHT - 6, 20):
        p.box(x, top + 8, 9, 5, K)
        p.box(x + 1, top + 9, 7, 3, "c69b50")
        p.box(x + 1, top + 9, 7, 1, "e7d78c")
        p.box(x + 2, top + 7, 5, 2, "fff3b8")
    for n, alpha in enumerate((110, 70, 35, 15)):
        p.box(LEFT, top + 29 + n, wide, 1, K, alpha)
    for x in (LEFT + 6, RIGHT - 34):
        p.box(x, top + 10, 28, 22, K)
        for n, (ink, edge) in enumerate((("8f6042", "e7d78c"), ("7e543a", "96653f"), ("6a4634", "7e543a"))):
            p.box(x + 1, top + 11 + n * 7, 26, 6, ink)
            p.box(x + 1, top + 11 + n * 7, 26, 1, edge)
            p.box(x + 1, top + 16 + n * 7, 26, 1, "4a3548")
    return p.im


def seat(blank):
    """From behind: its back is drawn over whoever sits there."""
    p = Pic(blank, 16, 32)
    p.rows(0, 9, {"k": K, "a": VELVET[0], "b": VELVET[1], "c": VELVET[2], "d": VELVET[3], "e": VELVET[4], "f": VELVET[5], "g": "e7d78c", "h": "c69b50",
                  "w": "a86b45", "v": "7e543a", "s": K2, "t": "6c6e85"}, """
        ....kkkkkkkk....
        ..kkaaaaaaaakk..
        .kbaabbbbbbaabk.
        .kabbbbbbbbbbck.
        .kbbbcbbbbcbbck.
        .kbbbcbbbbcbbdk.
        .kbbbckggkcbbdk.
        .kbbcckhhkccbdk.
        .kbbcccccccccdk.
        kkkccccccccccdkk
        kwkccdccccdccdkw
        kwkccdccccdccekw
        kvkccdccccdccekv
        kvkcddddddddeekv
        kvkdddddddddeekv
        kvkeeeeeeeeeefkv
        kkkkkkkkkkkkkkkk
        .ktskkkkkkkkstk.
        ..kk........kk..
    """)
    p.box(1, 28, 14, 1, K, 70)
    return p.im


def popcorn(blank):
    p = Pic(blank, 32, 48)
    p.box(3, 44, 26, 3, K, 60)
    p.box(3, 27, 26, 16, K)
    p.box(4, 28, 24, 14, "a14f44")
    p.box(4, 28, 24, 2, "c25660")
    p.box(4, 40, 24, 2, "7d3846")
    p.box(4, 30, 24, 1, "dbae6c")
    p.box(9, 32, 14, 7, "f0d9a8")
    p.frame(8, 31, 16, 9, "8f6d42")
    for x in (11, 15, 19):
        p.box(x, 33, 2, 5, "943c3f")
    # The glass, what it holds and what still jumps
    p.box(4, 10, 24, 18, K)
    p.box(5, 11, 22, 16, "bcd5e2")
    p.box(5, 11, 22, 3, "8fb0c6")
    for n, top in enumerate((21, 20, 19, 18, 18, 17, 17, 18, 17, 16, 16, 17, 17, 16, 17, 17, 18, 18, 19, 19, 20, 21)):
        for y in range(top, 27):
            p.dot(5 + n, y, ("fff6d8", "f6e7a0", "fbeeb8", "e7c877")[(n * 3 + y * 5 + n * y) % 4])
    for x, y in ((9, 15), (14, 13), (19, 14), (23, 16), (12, 16), (17, 12)):
        p.box(x, y, 2, 1, "fff6d8")
        p.dot(x, y + 1, "f6e7a0")
    p.box(13, 9, 6, 4, K)
    p.box(14, 10, 4, 2, "c69b50")
    p.box(7, 12, 1, 7, "f8f8f8", 150)
    p.box(4, 10, 1, 18, "c69b50")
    p.box(27, 10, 1, 18, "c69b50")
    # The awning
    p.box(1, 2, 30, 8, K)
    for n in range(28):
        red = n // 4 % 2 == 0
        p.box(2 + n, 3, 1, 5, "d56868" if red else "fff3e0")
        p.dot(2 + n, 8, "a94559" if red else "e0d0b2")
        if n % 4 in (1, 2):
            p.dot(2 + n, 9, "a94559" if red else "e0d0b2")
            p.dot(2 + n, 10, K)
    p.box(2, 3, 28, 1, "f8f8f8", 90)
    for cx in (8.5, 22.5):
        for r, ink in ((4.6, K), (3.4, "c69b50"), (2, "7d3846"), (0.8, "e7d78c")):
            p.disc(cx, 42.5, r, ink)
    return p.im


def carpet(blank):
    """Two tiles by two, in the way of old picture houses."""
    p = Pic(blank, 32, 32)
    p.box(0, 0, 32, 32, "5a2b45")
    for y in range(32):
        for x in range(32):
            if (x * 7 + y * 13) % 11 == 0:
                p.dot(x, y, "54273f")
            if (x * 5 + y * 3) % 17 == 0:
                p.dot(x, y, "63304b")
    for cx, cy in ((8, 8), (24, 24)):
        for j in range(-5, 6):
            for i in range(-5, 6):
                ink = {5: "8a4a55", 2: "b98a55", 0: "e0bf78"}.get(abs(i) + abs(j))
                if ink:
                    p.dot(cx + i, cy + j, ink)
    for cx, cy in ((24, 8), (8, 24)):
        for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p.dot(cx + i, cy + j, "7a3f56")
    return p.im


def runner(blank):
    """The aisle: three tiles, with a small light on the floor at each side."""
    p = Pic(blank, 48, 16)
    p.box(0, 0, 48, 16, "a13f4e")
    for y in range(16):
        for x in range(48):
            if (x * 3 + y * 5) % 9 == 0:
                p.dot(x, y, "983a4b")
            if (x * 5 + y * 7) % 23 == 0:
                p.dot(x, y, "ad4954")
    for x, wide, ink in ((0, 1, "5a2436"), (47, 1, "5a2436"), (1, 2, "dbae6c"), (45, 2, "dbae6c"), (3, 1, "7d3846"), (44, 1, "7d3846")):
        p.box(x, 0, wide, 16, ink)
    for x in (0, 45):
        p.box(x, 6, 3, 4, K)
        p.box(x + 1, 7, 1, 2, "fff3b8")
    return p.im


def red(blank):
    """The carpet outside, four tiles, and the row it ends on."""
    p, end = Pic(blank, 64, 16), Pic(blank, 64, 16)
    p.box(2, 0, 60, 16, "b0404c")
    for y in range(16):
        for x in range(2, 62):
            if (x * 3 + y * 5) % 9 == 0:
                p.dot(x, y, "a63a48")
            if (x * 5 + y * 7) % 29 == 0:
                p.dot(x, y, "bf5058")
    for x, wide, ink in ((1, 1, K), (2, 1, "7d2f40"), (4, 2, "dbae6c"), (6, 1, "8a3044"), (57, 1, "8a3044"), (58, 2, "dbae6c"), (61, 1, "7d2f40"), (62, 1, K)):
        p.box(x, 0, wide, 16, ink)
    end.put(p.im.crop((0, 0, 64, 9)), 0, 0)
    end.box(1, 8, 62, 1, K)
    end.box(4, 6, 56, 1, "dbae6c")
    for x in range(2, 62, 2):
        end.box(x, 9, 1, 3, "dbae6c")
    return p.im, end.im


def pictures(opened, blank):
    tiles = lambda key, picture, across, down=1: {
        f"{key}.{x + y * across}": [picture.crop((x * 16, y * 16, x * 16 + 16, y * 16 + 16))] for y in range(down) for x in range(across)}
    walked, end = red(blank)
    ropes = blank(48, 32)
    ropes.paste(opened(*MUSEUM).crop((86, 272, 124, 304)), (5, 0))
    return {
        "buildings.cinema": [front(opened, blank, phase) for phase in range(3)],
        "cinema.screen": [screen(blank)], "cinema.drapes": [drapes(blank)], "cinema.boards": [boards(blank)],
        "cinema.seat": [seat(blank)], "cinema.popcorn": [popcorn(blank)], "cinema.ropes": [ropes],
        "cinema.projector": [opened(*STUDIO).crop((48, 32, 64, 64))],
        "cinema.velvet": [opened(*ROOMS).crop((128, 720, 256, 832))],
        **tiles("cinema.carpet", carpet(blank), 2, 2), **tiles("cinema.runner", runner(blank), 3),
        **tiles("cinema.red", walked, 4), **tiles("cinema.red.end", end, 4),
    }
