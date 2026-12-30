#!/usr/bin/env python3
"""The pictures of the abandoned castle (castle.py), pixel by pixel.

LimeZu's packs, bought for this site, have a haunted manor and its door, a
graveyard, cells, coffins, traps that move and a few creatures. They have no
rampart, no tower and no large beast. Those are drawn here, in the colours of
the stone of his chapel: the walls and the towers around the manor, the wall
behind the last room, the gold, and the dragon, which is a skeleton of his
museum given wings, horns, an eye and an ember.

    pictures(opened, blank)     key -> its frames
        opened(pack, file): that picture of a pack, as Pillow's
        blank(width, height): one with nothing on it

art.py packs them: build.py does not read this file. What is drawn by chance
is drawn from a number of its own, so the same pictures come out each time.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import importlib.util
import math
import pathlib
import random

HERE = pathlib.Path(__file__).resolve().parent


def _beside(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Pic, rgb = (lambda drawn: (drawn.Pic, drawn.rgb))(_beside("cinema_pictures"))
_forest = _beside("forest_pictures")

PACK = "Modern_Exteriors_16x16"
SORTED, MOVING = f"{PACK}/ME_Theme_Sorter_16x16", f"{PACK}/Animated_16x16/Animated_sheets_16x16"
THEMES, TURNING = "1_Interiors/16x16/Theme_Sorter", "3_Animated_objects/16x16/spritesheets"
PEOPLE = "2_Characters/Old/Single_Characters_Legacy/16x16"
MANORS, GRAVES, LAND = (("exteriors", f"{SORTED}/{name}_16x16.png") for name in ("24_Additional_Houses", "19_Graveyard", "1_Terrains_and_Fences"))
HAUNTED, JAIL, LIVING, GENERIC = (("interiors", f"{THEMES}/{name}_16x16.png") for name in ("11_Halloween", "18_Jail", "2_LivingRoom", "1_Generic"))
MUSEUM = ("interiors", f"{THEMES}/22_Museum.png")
FLOORS = ("interiors", "1_Interiors/16x16/Room_Builder_subfiles/Room_Builder_Floors_16x16.png")
POSSESSED = ("exteriors", f"{MOVING}/The_Possessed_Complete_16x16.png")
CHIMNEY = ("interiors", f"{TURNING}/animated_Christmas_chimney.png")
_grave = lambda name: ("exteriors", f"{SORTED}/19_Graveyard_Singles_16x16/ME_Singles_Graveyard_16x16_{name}.png")
_garden = lambda name: ("exteriors", f"{SORTED}/17_Garden_Singles_16x16/ME_Singles_Garden_16x16_{name}.png")
_house = lambda name: ("exteriors", f"{SORTED}/24_Additional_Houses_Singles_16x16/24_Additional_Houses_{name}_16x16.png")
_moves = lambda name: ("exteriors", f"{MOVING}/{name}_16x16.png")
_turns = lambda name: ("interiors", f"{TURNING}/animated_{name}.png")
_who = lambda name: ("interiors", f"{PEOPLE}/{name}_16x16.png")

# Pictures of the pack as they are, each a file of its own
ALONE = {
    "castle.gate": _grave("Big_Gate_Red_Orb"), "castle.chapel": _grave("Grace_Chapel_With_Gate"),
    **{f"castle.deadtree.{n}": _grave(f"Medium_Tree_{n}") for n in (1, 2, 3)}, "castle.deadtree.big": _grave("Big_Tree_"),
    **{f"castle.tomb.{n}": _grave(f"Small_Black_Tombstone_{n}") for n in range(1, 7)},
    **{f"castle.tomb.cross.{n}": _grave(f"Black_Cross_{n}") for n in range(1, 5)},
    **{f"castle.tomb.marble.{n}": _grave(f"Marble_Grey_Tombstone_{n}") for n in (1, 2)},
    "castle.coffin.stone": _grave("Squared_Closed_Coffin_1"), "castle.coffin.skeleton": _grave("Squared_Skeleton_Coffin"),
    "castle.coffin.bones": _grave("Squared_Bones_And_Ribcage_Coffin"),
    **{f"castle.coffin.empty.{n}": _grave(f"Squared_Uncovered_Coffin_{n}") for n in (1, 2)},
    **{f"castle.coffin.marble.{n}": _grave(f"Marble_Grey_Coffin_{n}") for n in (1, 2)},
    "castle.grave.open": _grave("Dirt_Ditch_2"), "castle.grave.coffin": _grave("Dirt_Ditch_2_Silver_Skull_Coffin"),
    "castle.grave.wood": _grave("Dirt_Ditch_Wood_Grave"), "castle.grave.heap": _grave("Shovel_Big_Pile_Of_Dirt"),
    "castle.skeleton": _grave("Skeleton"), "castle.bones": _grave("Bones"), "castle.skull": _grave("Skull"),
    **{f"castle.ribcage.{n}": _grave(f"Ribcage_{n}") for n in (1, 2)},
    "castle.cross.wood": _grave("Wood_Cross_2"), "castle.cross.wood.large": _grave("Wood_Large_Cross_1"),
    **{f"castle.pebbles.{n}": _grave(f"Pebbles_{n}") for n in (1, 2, 3)},
    "castle.stone.1": _grave("Stone_3"), "castle.stone.2": _grave("Stone_7"),
    **{f"castle.sprout.{n}": _grave(f"Little_Sprout_{2 * n}") for n in (1, 2)},
    "castle.sign.out": _house("Haunted_House_Sign_4_Get_Out"), "castle.sign.danger": _house("Haunted_House_Sign_2_Danger"),
    "castle.sign.stop": _house("Haunted_House_Sign_3_Stop"),
}
# Those in the stone of the castle instead of the garden's: only their inks change
RESTONED = {
    "castle.fountain": _garden("Grey_Statue"), "castle.pillar": _garden("Pillar_Modular_16"),
    "castle.pillar.broken": _garden("Pillar_Broken_3"), "castle.pillar.fallen": _garden("Pillar_Broken_4"),
}
# Pieces of a sheet: (sheet, x, y, width, height), in tiles
CUT = {
    "castle.shelf": (HAUNTED, 0, 37, 3, 3), "castle.shelf.narrow": (HAUNTED, 6, 37, 2, 3), "castle.chains": (HAUNTED, 0, 55, 4, 2),
    "castle.web.left": (HAUNTED, 0, 2, 1, 2), "castle.web.right": (HAUNTED, 3, 2, 1, 2),
    "castle.circle": (HAUNTED, 9, 22, 2, 3), "castle.circle.large": (HAUNTED, 11, 22, 3, 3),
    "castle.bones.heap": (HAUNTED, 0, 6, 2, 2), "castle.blood": (HAUNTED, 7, 12, 2, 1),
    "castle.coffin.open": (HAUNTED, 2, 31, 2, 3), "castle.coffin.shut": (HAUNTED, 12, 4, 2, 3), "castle.coffin.ajar": (HAUNTED, 4, 31, 3, 3),
    "castle.pit": (HAUNTED, 5, 58, 1, 1), "castle.pit.edge": (HAUNTED, 5, 57, 1, 1),
    "castle.rail": (GRAVES, 18, 12, 1, 2),
    "castle.bars": (JAIL, 0, 5, 3, 2), "castle.bars.broken": (JAIL, 0, 3, 2, 2), "castle.jail-bed": (JAIL, 4, 5, 1, 3),
    "castle.table": (GENERIC, 1, 34, 3, 3), "castle.cage": (_turns("iron_cage"), 0, 0, 2, 2), "castle.cage.doll": (_turns("iron_cage_doll"), 0, 0, 2, 2),
    "castle.drawers.broken": (LIVING, 8, 12, 2, 2), "castle.shelf.broken": (LIVING, 7, 14, 3, 2), "castle.clock": (LIVING, 14, 15, 1, 3),
    "castle.floor.hall": (FLOORS, 9, 29, 1, 1), "castle.floor.crypt": (FLOORS, 13, 17, 1, 1), "castle.floor.crypt.worn": (FLOORS, 13, 19, 1, 1),
    "castle.floor.library": (FLOORS, 13, 27, 1, 1), "castle.floor.cells": (FLOORS, 13, 25, 1, 1), "castle.floor.mirrors": (FLOORS, 5, 33, 1, 1),
    "castle.floor.way": (FLOORS, 13, 23, 1, 1), "castle.floor.throne": (FLOORS, 9, 21, 1, 1),
    "castle.cobble.0": (LAND, 25, 9, 1, 1), "castle.cobble.1": (LAND, 26, 9, 1, 1),
}
# Those that move: (sheet, how many tiles wide a frame is, which frames)
SHEETS = {
    "castle.candles": (_moves("Graveyard_Candle_Standing"), 1, None),
    "castle.candle": (_turns("candle_wax"), 1, None), "castle.candle.wall": (_turns("wall_candle"), 1, None),
    "castle.shelf.haunted": (_turns("haunted_bookcase"), 5, range(3, 24)), "castle.book": (_turns("spell_book"), 2, None),
    "castle.cauldron": (_turns("cauldron"), 2, None), "castle.pentacle": (_turns("pentacle"), 1, None),
    "castle.mirror": (_turns("haunted_mirror_2"), 1, None), "castle.painting": (_turns("haunted_painting_doll_1"), 1, None),
    "castle.spider": (_turns("spider"), 1, None), "castle.incense": (_turns("incense_burner_4_10_loop"), 1, None),
    "castle.altar": (_turns("blood_altar"), 3, None),
    "castle.floating": (_turns("floating_floor_generic_middle"), 1, (4, 5, 6, 6, 5, 4, 4, 3, 3, 4)),
    "castle.floating.still": (_turns("floating_floor_generic_middle"), 1, (5,)),
    "castle.spikes": (_turns("trap_flipping_floor_generic_with_floor"), 1, (0,) * 10 + tuple(range(10))),
    "castle.blade": (_turns("trap_falling_blade"), 1, (0,) * 8 + tuple(range(12))),
    "castle.boss.witch": (_who("Witch_idle_anim"), 1, range(6)), "castle.boss.zombie": (_who("Zombie_idle_anim"), 1, range(6)),
    "castle.boss.bride": (_who("Ghosts/Ghost_2_angry_walk"), 1, range(24, 32)), "castle.ghost": (_who("Ghosts/Ghost_1_angry_walk"), 1, range(24, 32)),
    # Out of its grave, about, and back into it for a while
    **{f"castle.wisp.{n}": (_moves(f"Graveyard_Ghosts_{n}"), 2, (0,) * 9 + tuple(range(17)) + (16,) * 8) for n in (2, 3)},
    # A hand unlocks it, it opens, and what is behind it turns
    "castle.door.unlock": (_moves("Haunted_House_Door_Unlock"), 4, range(0, 31, 2)), "castle.door.open": (_moves("Haunted_House_Door_Open"), 4, range(24)),
    "castle.door.swirl": (_moves("Haunted_House_Door_Swirl"), 4, range(8, 23)), "castle.door.shut": (_moves("Haunted_House_Door_Close"), 4, range(13)),
}

# The stone of LimeZu's chapel: the line around it, then from its shade to its light
K, D, M, B, L = "3a3a50", "46465e", "4e506a", "565972", "5e617b"
H1, H2, H3, W = "6c6e85", "7d7f99", "8b8bab", "9da3b7"
DEEP, HOLLOW = "2f2f45", "2c2c40"
RUST, MOSS = ("5c4a44", "5e5051"), ("1a5249", "1f614f", "17704b")
IVY = ("1a5249", "1f614f", "2b7a4f", "4a8f58")
RAMP = (K, D, B, H1, H2, H3, W)


# --- stone ---

def near(c, other):
    return c[3] == 255 and c[:3] == rgb(other)[:3]

def ashlar(pic, x, y, w, h, base, joint, lit, worn, course=9, dark=None):
    """Blocks of stone, low in contrast as those of the chapel."""
    rnd = random.Random(x * 31 + y * 7 + w)
    pic.box(x, y, w, h, base)
    for top in range(y, y + h, course):
        for i in range(x, x + w):
            if top + course - 1 < y + h:
                pic.dot(i, top + course - 1, joint)
        at = x - rnd.randrange(2, 12)
        while at < x + w:
            wide = rnd.randrange(12, 21)
            roll = rnd.random()
            tone = lit if roll < 0.13 else joint if roll > 0.9 and dark is None else None
            for j in range(top, min(top + course - 1, y + h)):
                if x <= at + wide < x + w:
                    pic.dot(at + wide, j, joint)
                if tone:
                    for i in range(max(x, at + 1), min(x + w, at + wide)):
                        pic.dot(i, j, tone)
            if rnd.random() < 0.3:      # the light on the edge of a block
                for i in range(max(x, at + 2), min(x + w, at + rnd.randrange(5, wide))):
                    pic.dot(i, top, lit)
            at += wide + 1
    for _ in range(int(w * h * worn / 100)):
        i, j = x + rnd.randrange(w), y + rnd.randrange(h)
        ink = rnd.choice(RUST) if rnd.random() < 0.45 else joint
        for n in range(rnd.randrange(2, 6)):
            if x <= i + n < x + w:
                pic.dot(i + n, j, ink)
            if n < 2 and x <= i + n < x + w and j + 1 < y + h:
                pic.dot(i + n, j + 1, ink)

def moss(pic, x, y, w, rnd, high=5, many=0.7):
    """At the foot of a wall and on its ledges."""
    i = x
    while i < x + w:
        if rnd.random() < many:
            wide, tall = rnd.randrange(2, 7), rnd.randrange(1, high)
            for n in range(wide):
                up = max(1, tall - abs(n - wide // 2))
                for j in range(up):
                    if x <= i + n < x + w and pic.p[min(i + n, pic.w - 1), max(0, y - j)][3]:
                        pic.dot(i + n, y - j, MOSS[0] if j < up - 1 else rnd.choice(MOSS[1:]))
            i += wide
        i += rnd.randrange(1, 9)

def ivy(pic, x, y, w, h, seed, thick=0.55):
    """What climbs over the stone: leaves of three pixels, thicker at its root (the bottom)."""
    rnd = random.Random(seed)
    stems = [(x + rnd.randrange(w), 0.5 + 0.5 * rnd.random()) for _ in range(max(2, w // 7))]
    for sx, reach in stems:
        at = sx
        for j in range(int(h * reach)):
            at += rnd.choice((-1, 0, 0, 0, 1))
            yy = y + h - j
            if not (0 <= at < pic.w and 0 <= yy < pic.h) or not pic.p[at, yy][3]:
                continue
            pic.dot(at, yy, IVY[0])
            if rnd.random() < thick * (1.15 - j / (h * reach)):
                side = rnd.choice((-3, -2, 1, 2))
                light = rnd.random()
                for dx, dy, c in ((0, 0, 1), (1, 0, 2), (2, 0, 1), (0, 1, 0), (1, 1, 1), (1, -1, 3 if light > 0.6 else 2)):
                    X, Y = at + side + dx, yy + dy
                    if 0 <= X < pic.w and 0 <= Y < pic.h and pic.p[X, Y][3]:
                        pic.dot(X, Y, IVY[c])

def merlons(pic, x, y, w, wide=11, gap=7, tall=10, missing=(), base=B, joint=M):
    """The teeth of a wall whose top is at y: they stand above it."""
    n, at = 0, x
    while at + wide <= x + w + 1:
        if n not in missing:
            broken = (n * 7 + x) % 11 == 3
            high = tall - (4 if broken else 0)
            pic.box(at, y - high, wide, high, base)
            pic.box(at, y - high, wide, 1, K)
            pic.box(at, y - high, 1, high, K)
            pic.box(at + wide - 1, y - high, 1, high, K)
            pic.box(at + 1, y - high + 1, wide - 2, 2, H3 if not broken else H1)
            pic.box(at + 1, y - high + 3, wide - 2, 1, H1)
            pic.box(at + 1, y - high + 4, 1, high - 4, L)
            pic.box(at + wide - 2, y - high + 4, 1, high - 4, D)
            if high > 7:
                pic.box(at + 2, y - 4, wide - 4, 1, joint)
        n, at = n + 1, at + wide + gap

def slit(pic, x, y, tall=16):
    """A loophole."""
    pic.box(x - 2, y - 1, 7, tall + 3, H1)
    pic.box(x - 1, y, 5, tall + 1, K)
    pic.box(x - 2, y + tall + 1, 7, 1, H3)
    pic.box(x - 1, y + tall // 2 - 1, 5, 3, HOLLOW)
    pic.box(x + 1, y + 1, 1, tall - 1, HOLLOW)

def curtain(pic, x, y, w, h, missing=()):
    """A wall between two towers: from its walk, at y, to its foot."""
    ashlar(pic, x, y, w, h, B, M, L, 0.35)
    # the ledge under the teeth, on small corbels
    pic.box(x, y, w, 2, H2)
    pic.box(x, y + 2, w, 2, H1)
    pic.box(x, y + 4, w, 1, K)
    for i in range(x + 3, x + w - 4, 10):
        pic.box(i, y + 5, 5, 4, M)
        pic.box(i, y + 5, 1, 4, H1)
        pic.box(i, y + 9, 5, 1, K)
    # in the shade of the ledge
    for i in range(x, x + w):
        for j in (5, 6):
            if near(pic.p[i, y + j], B):
                pic.dot(i, y + j, D)
    merlons(pic, x + 2, y, w - 2, missing=missing)
    # the foot
    pic.box(x, y + h - 9, w, 1, H1)
    pic.box(x, y + h - 8, w, 7, M)
    pic.box(x, y + h - 1, w, 1, K)

def tower(pic, cx, y, h, half=38, side=13, ruined=False, seed=1):
    """A tower of eight sides, its parapet at y, its foot h lower. half: half of its width."""
    rnd = random.Random(seed)
    left, front = cx - half, 2 * half - 2 * side
    # three of its faces: the light comes from the left, as everywhere in the packs
    ashlar(pic, left, y, side, h - 7, M, D, B, 0.3)
    ashlar(pic, left + side, y, front, h, B, M, L, 0.4)
    ashlar(pic, left + side + front, y, side, h - 7, D, "3e3e55", M, 0.2)
    pic.box(left, y, 1, h - 7, K)
    pic.box(cx + half - 1, y, 1, h - 7, K)
    for i in (left + side, left + side + front):
        pic.box(i - 1, y, 1, h, D)
        pic.box(i, y, 1, h, H1 if i == left + side else H2)
    # its foot, slanted on the sides
    for n in range(side):
        low = y + h - 7 + round(n * 7 / side)
        for i in (left + n, cx + half - 1 - n):
            for j in range(y + h - 7, low):
                pic.dot(i, j, M if i < cx else D)
            pic.dot(i, low, K)
    pic.box(left + side, y + h - 1, front, 1, K)
    for i in range(left + side + 1, left + side + front):
        for j in range(8):
            pic.dot(i, y + h - 2 - j, H1 if j == 7 else M)
    # a course that sticks out, halfway
    middle = y + h // 2 + 8
    pic.box(left - 1, middle, 2 * half + 2, 1, H2)
    pic.box(left - 1, middle + 1, 2 * half + 2, 2, H1)
    pic.box(left - 1, middle + 3, 2 * half + 2, 1, K)
    if not ruined:
        # the parapet, wider than the tower
        a, wide = left - 5, 2 * half + 10
        for i in range(a, a + wide):
            shade = M if i < left + side - 4 else D if i > cx + half - side + 4 else B
            for j in range(y - 4, y + 9):
                pic.dot(i, j, shade)
        pic.box(a, y + 9, wide, 1, K)
        pic.box(a, y - 4, 1, 14, K)
        pic.box(a + wide - 1, y - 4, 1, 14, K)
        for i in range(a + 5, a + wide - 6, 10):    # corbels
            pic.box(i, y + 10, 5, 4, M)
            pic.box(i, y + 10, 1, 4, H1)
            pic.box(i, y + 14, 5, 1, K)
        pic.box(a + 1, y - 4, wide - 2, 2, H2)
        merlons(pic, a, y - 4, wide, wide=12, gap=8, tall=10)

def ruin(pic, x0, x1, y, seed, deep=40):
    """The top of a tower fell: everything above a broken line goes, stone by stone; one sees the far wall inside."""
    rnd = random.Random(seed)
    front, far, i = {}, {}, x0
    while i < x1:           # whole blocks: nine pixels high, as they are laid
        k, wide = (i - x0) / (x1 - x0), rnd.randrange(6, 12)
        step = round(deep * (0.15 + 0.85 * math.sin(k * 3.1) ** 1.4) * (0.75 + 0.5 * k) / 9 + rnd.choice((-0.4, 0, 0.4)))
        for n in range(i, min(x1, i + wide)):
            front[n] = y + 9 * max(0, step) - 1
        i += wide
    i = x0
    while i < x1:
        wide = rnd.randrange(7, 13)
        top = y - 1 + 9 * rnd.choice((0, 0, 1, 1, 2)) + (9 if i > x0 + 40 else 0)
        for n in range(i, min(x1, i + wide)):
            far[n] = top
        i += wide
    for i in range(x0, x1):
        for j in range(0, front[i]):
            pic.p[i, j] = (0, 0, 0, 0)
    for i in range(x0 + 4, x1 - 4):
        for j in range(far[i], front[i]):
            pic.dot(i, j, DEEP if j % 9 == 8 or (i + j // 9 * 7) % 15 == 0 else "393950")
        if far[i] < front[i]:
            for n, ink in enumerate((K, H1, D)):
                pic.dot(i, far[i] + n, ink)
            if far.get(i - 1, 0) != far[i]:
                for j in range(min(far[i], far.get(i - 1, far[i])), min(front[i], max(far[i], far.get(i - 1, far[i])))):
                    pic.dot(i, j, K)
    for i in range(x0, x1):
        for n, ink in enumerate((K, H3, H2, H1)):
            pic.dot(i, front[i] + n, ink)
        if i > x0 and front[i] != front[i - 1]:
            for j in range(min(front[i], front[i - 1]), max(front[i], front[i - 1]) + 1):
                pic.dot(i, j, K)
    pic.box(x0, front[x0], 1, 20, K)
    pic.box(x1 - 1, front[x1 - 1], 1, 20, K)

def stone(pic, x, y, w, h, ink, rnd):
    """One fallen block, its foot at y."""
    pic.box(x + 1, y - h, w - 2, h, ink)
    pic.box(x, y - h + 1, w, h - 2, ink)
    for i in range(1, w - 1):
        pic.dot(x + i, y - h, K)
        pic.dot(x + i, y - 1, K)
    for j in range(1, h - 1):
        pic.dot(x, y - h + j, K)
        pic.dot(x + w - 1, y - h + j, K)
    pic.box(x + 1, y - h + 1, w - 2, 1, W)
    pic.box(x + 1, y - h + 2, w - 2, 2, H3)
    pic.box(x + 1, y - h + 4, w - 2, 1, H1)
    pic.box(x + w - 2, y - h + 4, 1, h - 5, D)
    if rnd.random() < 0.5:
        pic.box(x + 1, y - 3, rnd.randrange(3, w - 1), 2, MOSS[rnd.randrange(3)])

def rubble(pic, x, y, w, seed, high=14):
    """Fallen blocks in a heap, those behind first."""
    rnd = random.Random(seed)
    for row in range(high // 7, -1, -1):
        inset = row * w // (2 * (high // 7 + 1))
        at = x + inset + rnd.randrange(4)
        while at < x + w - inset - 8:
            bw, bh = rnd.randrange(10, 18), rnd.randrange(9, 13)
            stone(pic, at, y - row * 7 + rnd.randrange(0, 2), min(bw, x + w - at), bh, B if rnd.random() < 0.7 else M, rnd)
            at += bw - rnd.randrange(-3, 3)

def banner(pic, x, y, tall, seed):
    """Torn cloth, with the moon of nobody one knows on it."""
    rnd = random.Random(seed)
    wide = 17
    pic.box(x - 2, y - 2, wide + 4, 1, K)
    pic.box(x - 2, y - 1, wide + 4, 1, H2)
    pic.box(x - 2, y, wide + 4, 1, K)
    ends = [tall - rnd.randrange(0, 13) if i % 5 else tall - rnd.randrange(8, 20) for i in range(wide)]
    for i in range(wide):
        for j in range(1, ends[i]):
            ink = "7d3b5b" if i in (1, 15) else "4f2946" if i in (0, 16) or j == ends[i] - 1 else ("5c2f50", "653355", "5c2f50", "552b4a")[(i + j // 9) % 4]
            pic.dot(x + i, y + j, ink)
    for i in range(-5, 6):
        for j in range(-5, 6):
            if i * i + j * j <= 26 and (i - 2.4) ** 2 + (j + 0.8) ** 2 > 14:
                if 12 + j + 4 < ends[8 + i]:
                    pic.dot(x + 8 + i, y + 16 + j, "c3ac90" if i + j < -1 else "b18a74")
    for hx, hy in ((4, 24), (12, 30), (6, 35)):     # holes
        if hy < min(ends[hx:hx + 3]):
            pic.box(x + hx, y + hy, 2, 3, B)


def front(opened, blank):
    """The castle from its yard. The house and the roofs are LimeZu's haunted
    manor; the keep, the walls and the towers are not."""
    pic = Pic(blank, 41 * 16, 27 * 16)
    a = opened(*MANORS)
    manor = a.crop((0, 280 * 16, 19 * 16, 302 * 16))
    roof = a.crop((13 * 16, 284 * 16, 19 * 16, 284 * 16 + 101))
    mid = 328                               # the middle of the door
    foot = 27 * 16 - 1
    mx, my = mid - 144, foot - 352

    # behind: the keep, and the narrow tower that leans on it
    keep = Pic(blank, pic.w, pic.h)
    kx, ky, kw = mid - 116, 64, 74
    ashlar(keep, kx, ky, kw, 250, M, D, B, 0.3)
    ashlar(keep, kx + kw - 14, ky, 14, 250, D, "3e3e55", M, 0.2)
    keep.box(kx, ky, 1, 250, K)
    keep.box(kx + kw - 1, ky, 1, 250, K)
    keep.box(kx + kw - 15, ky, 1, 250, H1)
    keep.box(kx - 4, ky - 6, kw + 8, 14, M)
    keep.box(kx - 4, ky - 6, kw + 8, 2, H1)
    keep.box(kx - 4, ky + 8, kw + 8, 1, K)
    keep.box(kx - 4, ky - 6, 1, 14, K)
    keep.box(kx + kw + 3, ky - 6, 1, 14, K)
    merlons(keep, kx - 4, ky - 6, kw + 8, wide=13, gap=9, tall=12, missing=(2,), base=M, joint=D)
    for i in range(kx + 4, kx + kw - 6, 12):
        keep.box(i, ky + 9, 6, 4, D)
        keep.box(i, ky + 9, 1, 4, H1)
        keep.box(i, ky + 13, 6, 1, K)
    slit(keep, kx + 16, ky + 30, 18)
    slit(keep, kx + 44, ky + 30, 18)
    ivy(keep, kx + 2, ky + 30, 26, 120, 5, 0.5)
    pic.put(keep.im, 0, 0)
    back = Pic(blank, pic.w, pic.h)
    tower(back, mid + 86, 116, 200, half=26, side=9, seed=9)
    back.put(roof, mid + 86 - 47, 22)
    slit(back, mid + 85, 142, 14)
    pic.put(back.im, 0, 0)

    # the walls on both sides
    walls = Pic(blank, pic.w, pic.h)
    curtain(walls, 66, foot - 122, mid - 120 - 66 + 20, 112, missing=(3,))
    curtain(walls, mid + 96, foot - 122, 150, 112, missing=(3, 6))
    for x in (106, 154):
        slit(walls, x, foot - 84)
    slit(walls, mid + 176, foot - 84)
    rnd = random.Random(4)
    ivy(walls, 80, foot - 118, 60, 104, 11, 0.6)
    ivy(walls, mid + 196, foot - 112, 44, 98, 12, 0.7)
    moss(walls, 66, foot - 12, 150, rnd)
    moss(walls, mid + 96, foot - 12, 150, rnd)
    pic.put(walls.im, 0, 0)

    # the house
    pic.put(manor, mx, my)

    # the towers at both ends: one has its roof, the other lost it
    right = Pic(blank, pic.w, pic.h)
    tower(right, 604, foot - 196, 196, seed=2)
    right.put(roof, 604 - 47, foot - 196 - 94)
    slit(right, 603, foot - 160, 18)
    slit(right, 603, foot - 62, 16)
    slit(right, 577, foot - 120, 12)
    ivy(right, 584, foot - 128, 42, 122, 21, 0.65)
    moss(right, 580, foot - 2, 50, rnd)
    pic.put(right.im, 0, 0)
    left = Pic(blank, pic.w, pic.h)
    tower(left, 48, foot - 176, 176, ruined=True, seed=3)
    slit(left, 47, foot - 108, 18)
    slit(left, 47, foot - 56, 16)
    ruin(left, 10, 86, foot - 176, 8)
    ivy(left, 14, foot - 110, 34, 104, 31, 0.7)
    moss(left, 24, foot - 2, 50, rnd)
    pic.put(left.im, 0, 0)
    banner(pic, 184, foot - 104, 52, 3)
    banner(pic, mid + 133, foot - 104, 46, 7)
    rubble(pic, 86, foot, 58, 5, 21)
    rubble(pic, 0, foot, 30, 6, 8)
    # Half a tile on each side: the middle of the door is then between two tiles
    whole = blank(pic.w + 16, pic.h)
    whole.paste(pic.im, (8, 0))
    return whole

def restoned(picture, grey=False):
    """A picture in the stone of the castle: its leaves stay green, and with
    `grey` whatever has a colour of its own keeps it."""
    picture = picture.copy()
    p = picture.load()
    for y in range(picture.height):
        for x in range(picture.width):
            r, g, b, a = p[x, y]
            if a == 255 and not (g > r + 25 and g > b + 10) and not (grey and max(r, g, b) - min(r, g, b) > 44):
                p[x, y] = rgb(RAMP[max(0, min(6, int((r * 0.3 + g * 0.59 + b * 0.11 - 55) / 175 * 6.4)))])
    return picture


def faces(blank):
    """The faces of the walls inside, sixteen pixels by twenty-six: plain, worn and mossy. Each is a
    style of wall as Valour's are, whose engine cuts a face at (64, 38) of its block."""
    out = []
    long = Pic(blank, 96, 32)
    ashlar(long, 0, 0, 96, 32, B, M, L, 0.5, course=8)
    for n in range(3):
        face = Pic(blank, 16, 26)
        face.put(long.im.crop((16 * n + 8, 0, 16 * n + 24, 26)), 0, 0)
        for y, ink in ((0, H1), (1, D), (23, H1), (24, M), (25, K)):
            face.box(0, y, 16, 1, ink)
        if n == 2:
            moss(face, 0, 24, 16, random.Random(3), 9, 0.9)
        block = blank(128, 112)
        block.paste(face.im, (64, 38))
        out.append(block)
    return out


def window(pic, cx, top, wide, tall):
    """A pointed window, the night behind it."""
    for y in range(-wide, tall):
        for x in range(-wide - 3, wide + 4):
            edge = abs(x) - (math.sqrt(max(0, (2 * wide) ** 2 - y * y)) - wide if y < 0 else wide)
            if edge <= 0:
                lead = x == 0 or y % 11 == 5 or (abs(x) == wide // 2 and y > 0)
                pic.dot(cx + x, top + y, K if lead or edge > -1 else "8fa6d6" if (x + y) % 7 == 0 else "6f86c0" if y < tall * 0.4 else "566aa4")
            elif edge <= 3:
                pic.dot(cx + x, top + y, H3 if edge <= 1.5 else K)
    pic.box(cx - wide - 4, top + tall, 2 * wide + 9, 2, H3)
    pic.box(cx - wide - 4, top + tall + 2, 2 * wide + 9, 1, K)


def great_wall(blank):
    """The wall behind the last of them: pillars, six windows, two torn cloths."""
    pic = Pic(blank, 36 * 16, 104)
    ashlar(pic, 0, 0, 576, 104, M, D, B, 0.4)
    for y, high, ink in ((0, 6, DEEP), (6, 1, K), (7, 2, H1), (9, 1, K), (94, 1, H1), (95, 8, D), (103, 1, K)):
        pic.box(0, y, 576, high, ink)
    for x in range(0, 577, 72):
        for dx, wide, ink in ((-7, 14, B), (-7, 1, K), (6, 1, K), (-6, 2, H1), (4, 2, D)):
            pic.box(x + dx, 10, wide, 94, ink)
        for dx, y, wide, high, ink in ((-9, 84, 18, 20, B), (-9, 84, 18, 2, H2), (-9, 84, 1, 20, K), (8, 84, 1, 20, K), (-9, 83, 18, 1, K),
                                       (-9, 12, 18, 6, B), (-9, 12, 18, 2, H2), (-9, 18, 18, 1, K)):
            pic.box(x + dx, y, wide, high, ink)
    for n in range(8):
        if n not in (3, 4):
            window(pic, 36 + 72 * n, 40, 11, 38)
    banner(pic, 36 + 72 * 3 - 9, 24, 56, 5)
    banner(pic, 36 + 72 * 4 - 9, 24, 50, 9)
    return pic.im


def post(opened, blank):
    """A pillar of the graveyard's chapel, alone: a lantern of stone between two railings."""
    part = opened(*GRAVES).crop((6 * 16, 25 * 16 + 6, 6 * 16 + 15, 30 * 16))
    p = part.load()
    for y in range(24):             # the spire alone above its base, not the roof of the chapel behind it
        for x in range(part.width):
            if x > 10 or x < 4 or p[x, y][0] > p[x, y][2] + 8:
                p[x, y] = (0, 0, 0, 0)
    out = blank(16, 80)
    out.paste(part, (0, 80 - part.height))
    return out


def carpet(blank):
    """Its left side, its middle and its right side, as long as one wants."""
    pic = Pic(blank, 48, 16)
    for y in range(16):
        for x in range(48):
            pic.dot(x, y, "c69b50" if x in (1, 46) else "521a36" if x in (0, 47) else "66203a" if x in (2, 45, 5, 42)
                    else "8b2c48" if (x % 16 + x // 16 * 16) * 7 % 23 == -y * 5 % 23 else "5c1c36" if (x * 3 + y * 11) % 67 == 0 else "7d2340")
    return {f"castle.carpet.{name}": pic.im.crop((16 * n, 0, 16 * n + 16, 16)) for n, name in enumerate(("left", "middle", "right"))}


def dead_grass(opened, blank):
    """The grass that died around it, whose edges are against the forest's: LimeZu's, in other inks."""
    light = lambda q: q[0] * 0.3 + q[1] * 0.59 + q[2] * 0.11
    floors = {item["key"]: item for item in _forest.FLOOR}
    open_land = lambda source: opened("exteriors", _forest.path(source))
    whole = _forest.compose(floors["forest.floor.wood.all"], open_land, blank)[0]
    inner = {whole.getpixel((x, y)) for x in range(16) for y in range(16)}
    brightest, out = max(map(light, inner)), {}
    for edge in _forest.EDGES:
        picture = _forest.compose(floors[f"forest.floor.wood.{edge}"], open_land, blank)[0]
        p = picture.load()
        for y in range(16):
            for x in range(16):
                if edge == "all" or p[x, y] in inner:
                    p[x, y] = rgb("607d65") if light(p[x, y]) >= brightest - 6 else rgb("54705c")
                else:
                    p[x, y] = rgb("479757") if light(p[x, y]) > 128 else rgb("427652")
        out[f"castle.dead.{edge}"] = picture
    return out


def shades(blank):
    """What a wall throws on the ground under it, and beside it."""
    out = {}
    for name, box in (("under", (0, 0, 16, 9)), ("beside", (0, 0, 6, 16))):
        pic = Pic(blank, 16, 16)
        pic.box(*box, "18142c", 96)
        out[f"castle.shade.{name}"] = pic.im
    return out


def hoard(blank, w, h, seed):
    """Gold: what a dragon sleeps on."""
    rnd, pic = random.Random(seed), Pic(blank, w, h)
    for x in range(w):
        k = 1 - abs(2 * x / (w - 1) - 1) ** 2.2
        top = h - 1 - int((h - 4) * k * (0.86 + 0.14 * math.sin(x * 0.37 + seed)))
        for y in range(top, h):
            v = rnd.random()
            pic.dot(x, y, K if y == h - 1 and k < 0.96 or y == top else "f4dc8c" if v < 0.16 else "e2b354" if v < 0.55 else "c08a3e" if v < 0.86 else "8a5c34")
    gold = lambda x, y: pic.p[min(w - 1, x), min(h - 1, y)][3]
    for _ in range(w * h // 60):    # coins
        x, y = rnd.randrange(4, w - 6), rnd.randrange(h // 3, h - 3)
        if gold(x, y):
            for dx, dy, ink in ((0, 0, "f9ecb4"), (1, 0, "f4dc8c"), (2, 0, "e2b354"), (0, 1, "c08a3e"), (1, 1, "c08a3e"), (2, 1, "8a5c34")):
                if gold(x + dx, y + dy):
                    pic.dot(x + dx, y + dy, ink)
    for ink, light in (("cf2266", "f65471"), ("2b7a4f", "7fd19a"), ("566aa4", "9db4ea")):       # and three stones
        x, y = rnd.randrange(w // 4, 3 * w // 4), rnd.randrange(h // 2, h - 4)
        if gold(x, y):
            pic.box(x, y, 3, 3, ink)
            pic.box(x, y, 2, 1, light)
    return pic.im


# --- the dragon ---

ACROSS, DOWN, BREATH = 176, 128, 6      # the size of its picture, and how many pictures a breath has
OUTLINE = rgb(K)
BONE = [rgb(ink) for ink in ("9d8373", "c3ac90", "e0d0b2")]
SKIN = [rgb(ink) for ink in ("2f223e", "402c4e", "543860")]


def line(a, b):
    (x0, y0), (x1, y1) = a, b
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    return [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]

def curve(a, c, b, n=40):
    return [(round((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0]), round((1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1])) for t in (i / n for i in range(n + 1))]

def inside(poly, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit

def bone(p, points, thick):
    """A bone along those points: outlined, lit from above."""
    body = set()
    for x, y in points:
        for i in range(-(thick // 2), thick - thick // 2):
            for j in range(-(thick // 2), thick - thick // 2):
                body.add((x + i, y + j))
    for x, y in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in body and 0 <= x + dx < ACROSS and 0 <= y + dy < DOWN:
                p[x + dx, y + dy] = OUTLINE
    for x, y in body:
        if 0 <= x < ACROSS and 0 <= y < DOWN:
            top = (x, y - 1) not in body
            low = (x, y + 1) not in body
            p[x, y] = BONE[2] if top else BONE[0] if low else BONE[1]

def wing(p, shoulder, way, lift, far):
    """One wing: way 1 to the right, -1 to the left; lift: how high it is held, in pixels."""
    sx, sy = shoulder
    at = lambda dx, dy: (sx + way * dx, sy + dy)
    elbow = at(16, -26 - lift * 0.5)
    wrist = at(30, -52 - lift)
    tips = [at(66, -46 - lift * 1.5), at(74, -20 - lift * 1.2), at(64, 4 - lift * 0.7), at(40, 14 - lift * 0.3)]
    bends = [at(52, -62 - lift * 1.3), at(62, -42 - lift * 1.2), at(56, -22 - lift * 0.8), at(40, -14 - lift * 0.4)]
    fingers = [curve(wrist, b, t) for b, t in zip(bends, tips)]
    # the skin between two fingers hangs, and is torn
    edges = [*fingers, line(shoulder, at(18, 10))]
    for n, (a, b) in enumerate(zip(edges, edges[1:])):
        ta, tb = a[-1], b[-1]
        middle = ((ta[0] + tb[0]) / 2 * 0.72 + wrist[0] * 0.28, (ta[1] + tb[1]) / 2 * 0.72 + wrist[1] * 0.28)
        hem = curve(ta, middle, tb, 24)
        poly = a + hem + (b[::-1] if n < 3 else [b[-1], b[0], elbow])
        xs, ys = [q[0] for q in poly], [q[1] for q in poly]
        for y in range(max(0, min(ys)), min(DOWN, max(ys) + 1)):
            for x in range(max(0, min(xs)), min(ACROSS, max(xs) + 1)):
                if not inside(poly, x + 0.5, y + 0.5):
                    continue
                tear = math.sin(x * 0.53 + n * 2 + (3 if far else 0)) * math.sin(y * 0.41 + n) > 0.93
                low = min(abs(x - hx) + abs(y - hy) for hx, hy in hem)
                if tear or (low < 7 and (x * 5 + y * 3 + n) % 11 < 3 and low < 3 + (x + y) % 5):
                    continue
                d = min(abs(x - ax) + abs(y - ay) for ax, ay in a)
                ink = SKIN[0] if low < 2 or d < 3 else SKIN[2] if (d > 9 and (x + y) % 2 == 0 and d < 14) else SKIN[1]
                p[x, y] = SKIN[0] if far and ink == SKIN[1] and (x + y) % 2 else ink
    for f in fingers:
        bone(p, f, 2)
    bone(p, line(shoulder, elbow), 4 if not far else 3)
    bone(p, line(elbow, wrist), 4 if not far else 3)
    bone(p, line(wrist, at(26, -62 - lift)), 2)     # its thumb, a claw


def dragon(opened, blank):
    """The skeleton with the long neck, and all a dragon has besides. One slow breath."""
    beast = opened(*MUSEUM).crop((0, 100 * 16, 80, 104 * 16 + 4))
    beast = beast.crop(beast.getbbox())
    # Its shadow apart, which does not breathe
    shadow, body = blank(*beast.size), beast.copy()
    b, s = body.load(), shadow.load()
    for y in range(beast.height):
        for x in range(beast.width):
            r, g, bl, a = b[x, y]
            if a and abs(r - 166) < 14 and abs(g - 147) < 14 and abs(bl - 146) < 16 or 0 < a < 255:
                s[x, y], b[x, y] = (30, 26, 44, 120), (0, 0, 0, 0)
    out = []
    left, top = 58, DOWN - beast.height - 2
    for n in range(BREATH):
        k = 0.5 - 0.5 * math.cos(n / BREATH * 2 * math.pi)
        up = round(2 * k)
        im = blank(ACROSS, DOWN)
        im.alpha_composite(shadow, (left, top))
        p = im.load()
        wing(p, (left + 34, top + 24 - up), -1, 7 * k, True)
        near = blank(ACROSS, DOWN)
        # What is above the knees rises with the breath, the feet stay
        knee = 44
        whole = blank(ACROSS, DOWN)
        whole.alpha_composite(body.crop((0, knee, beast.width, beast.height)), (left, top + knee))
        if up:
            whole.alpha_composite(body.crop((0, knee - 1, beast.width, knee)).resize((beast.width, up), 0), (left, top + knee - up))
        whole.alpha_composite(body.crop((0, 0, beast.width, knee)), (left, top - up))
        im.alpha_composite(whole)
        wing(near.load(), (left + 42, top + 22 - up), 1, 7 * k, False)
        im.alpha_composite(near)
        p = im.load()
        # Horns, an ember where its heart was, and its eye
        for a, c, b in (((left + 15, top + 3 - up), (left + 21, top + 1 - up), (left + 25, top - 7 - up)), ((left + 11, top + 1 - up), (left + 15, top - 3 - up), (left + 17, top - 10 - up))):
            bone(p, curve(a, c, b, 14), 2)
        cx, cy, r = left + 36, top + 34 - up, 5 + round(1.5 * k)
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r - 2, cx + r + 3):
                d = math.hypot((x - cx) / 1.3, y - cy)
                if d <= r and p[x, y][:3] == OUTLINE[:3] or d <= r * 0.45:
                    p[x, y] = (246, 84, 113, 255) if d > r * 0.45 else (255, 196, 170, 255)
        ex, ey = left + 8, top + 4 - up
        for dx, dy, ink in ((0, 0, (255, 120, 120, 255)), (1, 0, (246, 63, 90, 255)), (0, 1, (207, 34, 102, 255)), (1, 1, (246, 63, 90, 255))):
            p[ex + dx, ey + dy] = ink
        out.append(im)
    return out

# --- all of them ---

def framed(blank, picture):
    """In whole tiles: at the left of them, and down on the last one, as LimeZu's stand."""
    wide, high = -(-picture.width // 16) * 16, -(-picture.height // 16) * 16
    if picture.size == (wide, high):
        return picture
    out = blank(wide, high)
    out.paste(picture, (0, high - picture.height))
    return out


def possessed(opened):
    """It stands and shakes, then turns into the wind it came from."""
    sheet = opened(*POSSESSED)
    return [sheet.crop((x * 64 + 8, y * 48, x * 64 + 56, y * 48 + 48)) for y, columns in ((7, range(24, 32)), (10, range(16))) for x in columns]


def pictures(opened, blank):
    cut = lambda sheet, x, y, wide, high: opened(*sheet).crop((x * 16, y * 16, (x + wide) * 16, (y + high) * 16))
    side = blank(16, 16)
    side.paste(opened(*GRAVES).crop((17 * 16 + 5, 10 * 16 + 11, 17 * 16 + 15, 11 * 16 + 11)), (3, 0))
    void = blank(16, 16)
    void.paste(rgb("101a20"), (0, 0, 16, 16))
    chimney = restoned(opened(*CHIMNEY), True)
    still = {
        "buildings.castle": front(opened, blank), **{key: opened(*file) for key, file in ALONE.items()},
        **{key: restoned(opened(*file)) for key, file in RESTONED.items()}, **{key: cut(*piece) for key, piece in CUT.items()},
        # Two heaps of broken furniture, which are side by side on their sheet
        **{f"castle.wreck.{n + 1}": opened(*LIVING).crop(box) for n, box in enumerate(((0, 276, 57, 342), (57, 278, 112, 346)))},
        "castle.rail.side": side, "castle.post": post(opened, blank), "castle.wall": great_wall(blank), "castle.void": void,
        **dict(zip(("castle.plain", "castle.worn", "castle.mossy"), faces(blank))), **carpet(blank), **shades(blank), **dead_grass(opened, blank),
        **{f"castle.earth.{edge}": cut(LAND, dx, 50 + dy, 1, 1) for edge, (dx, dy) in _forest.EDGES.items()},
        "castle.gold": hoard(blank, 64, 22, 2), "castle.gold.small": hoard(blank, 30, 12, 5), "castle.gold.wide": hoard(blank, 176, 26, 1),
    }
    moving = {key: [opened(*file).crop((n * wide * 16, 0, (n + 1) * wide * 16, opened(*file).height)) for n in which or range(opened(*file).width // (wide * 16))]
              for key, (file, wide, which) in SHEETS.items()}
    moving |= {"castle.boss.dragon": dragon(opened, blank), "castle.boss.possessed": possessed(opened),
               "castle.fire": [chimney.crop((x, 0, x + 32, chimney.height)) for x in range(0, chimney.width, 32)]}
    return {key: [framed(blank, frame) for frame in frames] for key, frames in ({key: [picture] for key, picture in still.items()} | moving).items()}
