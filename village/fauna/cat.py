"""The cats of the village: one of the commons, one of the Voice Lounge.

The pack has a cat that lies on its side and wags its tail, and nothing of it
on its feet. The rest is drawn here (DRAWN), with the inks of that one: it
walks, sits down beside whoever holds a fish, and eats it.

It is up from the afternoon to dawn, and sleeps the rest at home, where rain
sends it too: before the counter of the market stall, or on the rug of the
Lounge. One may pet it there, once it knows them. Only a fish gets it up, at
any hour and in any weather: it follows whoever holds one, around what stands
in its way (live.py, trail).

The picture of it lying is nearly two tiles wide, and its shadow is that of a
floor: the places are on stone and on wood, with room on both sides, and none
behind a tree or a house. SPDX-License-Identifier: AGPL-3.0-or-later
"""

KIND = {
    "name": "Cat",
    "poses": {"rest": "cat.lie", "go": "cat.walk.{way}", "called": "cat.sit.{way}", "fed": "cat.eat.right"},
    "ways": ("left", "right", "up", "down"),
    "finds": True,
    "speed": 1.5,
    "dash": 6.0,            # a member who sprints goes at 5.7
    "slot": 180,
    "roams": 0.5,
    "hours": (14, 6),
    "rain": "in",
    "trust": 2,
    "likes": ("fish.raw", "fish.grilled"),
    "comes": 12,
    "tempted": True,
    "deeds": {
        # What it brings is for a meal: petting costs nothing, and would never run dry
        "feed": {"label": "Feed", "asleep": True, "brings": {"": 30, "stick": 8, "rope": 6, "key": 1}, "known": 5, "after": (25, 70)},
        "pet": {"label": "Pet", "every": 5, "asleep": True, "says": ("Purr.", "Purrrr.", "Mrrp.")},
    },
    "words": {
        "rest": "Doing nothing, and good at it.",
        "sleep": "Fast asleep.",
        "shelter": "Waiting for the rain to end.",
        "hungry": "It would not say no to a fish.",
        "called": "It has brought something.",
        "fed": "Nothing left but the bones.",
    },
}

# Where it turns between two of its places, by their numbers, the home being the
# last: around what Valour's world has there, and what members had put down on
# 29 December 2026. A pair that is not here is a straight line
ANIMALS = [
    {"map": 1, "home": (28.5, 31.75), "spots": [
        (21.5, 19),         # before a bench
        (23.75, 21),        # by the fountain
        (27.5, 24.25),      # beside the other bench
        (8.5, 20),          # before the Town Hall, off its parcel
        (34.5, 29),         # before a planter
    ], "turns": {
        (0, 2): [(27, 24)], (0, 3): [(19.5, 19.75)], (0, 4): [(26.75, 23.75), (31, 27.5)], (0, 5): [(23.75, 28), (27.5, 31.75)],
        (1, 4): [(28, 24.75), (31.75, 26.5)], (1, 5): [(27.25, 31.5), (27.5, 31.75)],
        (2, 3): [(16, 23.5)], (2, 4): [(31, 27.5)], (2, 5): [(27, 25.25), (27.25, 31.5), (27.5, 31.75)],
        (3, 4): [(22.5, 23.5), (29, 26.5)], (3, 5): [(21.5, 26.25), (27.5, 31.75)],
        (4, 5): [(34.75, 30.25), (34.75, 30.5), (34.5, 30.75), (29, 31.75)],
    }},
    {"map": 3, "home": (4.5, 7), "spots": [
        (4.5, 7),           # on the rug, before the sofa
        (8.5, 5.25),        # under the lamp
        (2.25, 12.25),      # beside the other sofa
        (17.25, 12.75),     # by the plant
    ], "turns": {
        (0, 1): [(7.5, 5.75)], (0, 2): [(3.25, 7.75)], (0, 3): [(7.5, 7.5), (12.5, 10.75)],
        (1, 2): [(5.75, 8.25), (5.75, 8.5)], (1, 3): [(12.5, 10.75)], (2, 3): [(3.75, 12.75)],
    }},
]


# --- its pictures, a letter a pixel ----------------------------------------

INKS = {"k": "3a3a50", "b": "6c6e85", "c": "8b8bab", "e": "9da3b7", "w": "d3d6e6", "y": "f2c14e", "p": "c98a94"}


def drawn(ms, *frames):
    return {"ms": ms, "inks": INKS, "frames": [frame.split() for frame in frames]}


def turned(picture):
    """The same, looking the other way."""
    return {**picture, "frames": [[row[::-1] for row in frame] for frame in picture["frames"]]}


# These are not LimeZu's: they are under the licence of this repository. How
# fast its legs go follows from how fast it does (web/fauna-cat.js)
DRAWN = {
    "cat.walk.right": drawn(100, """
        ........................
        ................kk...kk.
        .kk.............kckkkck.
        kcek............kceceeck
        kck.............keceeyek
        kck............kkcecekek
        kcekkkkkkkkkkkkeceececpk
        .kececececececeeckeccwwk
        ..kcecececececececkkkkk.
        ..kecececececececek.....
        ..kbecececececececk.....
        ..kbbccecececccck.......
        ..kckbkkkkkkkbkck.......
        .kck.kbk...kbk.kck......
        .kck..kbk.kbk...kck.....
        .kwk..kkk.kkk...kwk.....
    """, """
        ................kk...kk.
        .kk.............kckkkck.
        kcek............kceceeck
        kck.............keceeyek
        kck............kkcecekek
        kcekkkkkkkkkkkkeceececpk
        .kececececececeeckeccwwk
        ..kcecececececececkkkkk.
        ..kecececececececek.....
        ..kbecececececececk.....
        ..kbbccecececccck.......
        ..kcckbkkkkkkckbk.......
        ..kcckbk...kckkbk.......
        ..kckkbk...kckkbk.......
        ..kck.kbk..kck.kbk......
        ..kwk.kkk..kwk.kkk......
    """, """
        ........................
        ................kk...kk.
        ................kckkkck.
        kkk.............kceceeck
        kcck............keceeyek
        .kck...........kkcecekek
        .kcekkkkkkkkkkkeceececpk
        .kececececececeeckeccwwk
        ..kcecececececececkkkkk.
        ..kecececececececek.....
        ..kbecececececececk.....
        ..kbbccecececccck.......
        ..kbkckkkkkkkckbk.......
        .kbk.kck...kck.kbk......
        .kbk..kck.kck...kbk.....
        .kkk..kwk.kwk...kkk.....
    """, """
        ................kk...kk.
        ................kckkkck.
        kkk.............kceceeck
        kcck............keceeyek
        .kck...........kkcecekek
        .kcekkkkkkkkkkkeceececpk
        .kececececececeeckeccwwk
        ..kcecececececececkkkkk.
        ..kecececececececek.....
        ..kbecececececececk.....
        ..kbbccecececccck.......
        ..kbbkckkkkkkbkck.......
        ..kbkkck...kbkkck.......
        ..kbkkck...kbkkck.......
        ..kbk.kck..kbk.kck......
        ..kkk.kwk..kkk.kwk......
    """),
    "cat.walk.down": drawn(100, """
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        keyeceyek.
        kekecekek.
        kcewpwcek.
        .kkwwwkk..
        .kcewcek..
        kcecwceck.
        kececeeek.
        kcecececk.
        kckkkkkbk.
        kck...kbk.
        kwk...kkk.
        kkk.......
    """, """
        ..........
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        keyeceyek.
        kekecekek.
        kcewpwcek.
        .kkwwwkk..
        .kcewcek..
        kcecwceck.
        kececeeek.
        kcecececk.
        kckkkkkck.
        kck...kck.
        kkk...kkk.
    """, """
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        keyeceyek.
        kekecekek.
        kcewpwcek.
        .kkwwwkk..
        .kcewcek..
        kcecwceck.
        kececeeek.
        kcecececk.
        kbkkkkkck.
        kbk...kck.
        kkk...kwk.
        ......kkk.
    """, """
        ..........
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        keyeceyek.
        kekecekek.
        kcewpwcek.
        .kkwwwkk..
        .kcewcek..
        kcecwceck.
        kececeeek.
        kcecececk.
        kckkkkkck.
        kck...kck.
        kkk...kkk.
    """),
    "cat.walk.up": drawn(100, """
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        kckkcecek.
        kekekceek.
        kcekckcek.
        .kkkekkk..
        .kekckck..
        kcekekcek.
        keckckeck.
        kcekekcek.
        kckkkkkbk.
        kck...kbk.
        kwk...kkk.
        kkk.......
    """, """
        ..........
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        kcekkkcek.
        kekcekeek.
        kcekckcek.
        .kkkekkk..
        .kekckck..
        kcekekcek.
        keckckeck.
        kcekekcek.
        kckkkkkck.
        kck...kck.
        kkk...kkk.
    """, """
        .k.....k..
        kck...kck.
        kcekkkeck.
        keeececek.
        kececkkck.
        keeckekek.
        keckckeck.
        .kkkekkk..
        .kckckek..
        keckekeck.
        kcekckcek.
        keckekeck.
        kbkkkkkck.
        kbk...kck.
        kkk...kwk.
        ......kkk.
    """, """
        ..........
        .k.....k..
        kck...kck.
        kcekkkeck.
        kececeeek.
        kcekkkcek.
        kekcekeek.
        kcekckcek.
        .kkkekkk..
        .kekckck..
        kcekekcek.
        keckckeck.
        kcekekcek.
        kckkkkkck.
        kck...kck.
        kkk...kkk.
    """),
    "cat.sit.right": drawn(700, """
        ........kk...kk...
        ........kckkkck...
        ........kceceeck..
        ........keceeyek..
        .......kkcecekek..
        ......kceceececpk.
        .....kcecekeccwwk.
        ....kcececekkkkk..
        ...kcecececewk....
        ...kececececwk....
        ..kcecececeeck....
        ..kececbbeceek....
        .kkcecbkkbckck....
        kckkecekkkckck....
        keccckwwkkwkwwk...
        .kkkkkkkkkkkkkk...
    """, """
        ........kk...kk...
        ........kckkkck...
        ........kceceeck..
        ........keceecek..
        .......kkcecekkk..
        ......kceceececpk.
        .....kcecekeccwwk.
        ....kcececekkkkk..
        ...kcecececewk....
        ...kececececwk....
        ..kcecececeeck....
        kkkececbbeceek....
        kekcecbkkbckck....
        kcekecekkkckck....
        .kecckwwkkwkwwk...
        ..kkkkkkkkkkkkk...
    """),
    "cat.sit.down": drawn(700, """
        ..k.....k.....
        .kck...kck....
        .kcekkkeck....
        .kececeeek....
        .keyeceyek....
        .kekecekek....
        .kcewpwcek....
        ..kkwwwkk.....
        ..kcewcek.....
        .kcecwceck....
        .kececeeek....
        kcecececeek...
        kecckckccekkk.
        kckckckckckeck
        kbkwkkwkbkkkk.
        .kkkkkkkkk....
    """, """
        ..k.....k.....
        .kck...kck....
        .kcekkkeck....
        .kececeeek....
        .keyeceyek....
        .kekecekek....
        .kcewpwcek....
        ..kkwwwkk.....
        ..kcewcek.....
        .kcecwceck....
        .kececeeek....
        kcecececeek.kk
        kecckckccekkek
        kckckckckckeck
        kbkwkkwkbkkk..
        .kkkkkkkkk....
    """),
    "cat.sit.up": drawn(700, """
        ..k.....k.....
        .kck...kck....
        .kcekkkeck....
        .kececeeek....
        .kcecececk....
        .kececeeek....
        .kcecececk....
        ..kkeeekk.....
        ..kcececk.....
        .kcecececk....
        .kececeeek....
        kcecececeek...
        kececececekkk.
        kcecececeekeck
        kbcececebkkkk.
        .kkkkkkkkk....
    """, """
        ..k.....k.....
        .kck...kck....
        .kcekkkeck....
        .kececeeek....
        .kcecececk....
        .kececeeek....
        .kcecececk....
        ..kkeeekk.....
        ..kcececk.....
        .kcecececk....
        .kececeeek....
        kcecececeek.kk
        kececececekkek
        kcecececeekeck
        kbcececebkkk..
        .kkkkkkkkk....
    """),
    "cat.eat.right": drawn(220, """
        ....kkkkkkk...............
        ..kkcececeekk.............
        .kcececececeek...kk...kk..
        .kecececececeekk.kckkkck..
        kcecececececececkkceceeck.
        kececececcececeekceceecek.
        kkcecebkkbcececekeceecekk.
        kekecbkcekbcckkcececececpk
        kecckkkcwkkkcwkkkececcwwk.
        .kkkk..kkk..kkk..kkkkkkk..
    """, """
        ....kkkkkkk......kk...kk..
        ..kkcececeekk....kckkkck..
        .kcececececeek...kceceeck.
        .kecececececeekkkceceecek.
        kcececececececeekeceecekk.
        kececececcecececekcececpk.
        kkcecebkkbcececececeecwwk.
        .kkecbkcekbcckkkkkkkkkkk..
        kcecckkcwkkkcwk...........
        kkkkk..kkk..kkk...........
    """),
}
DRAWN.update({name.replace(".right", ".left"): turned(picture) for name, picture in DRAWN.items() if name.endswith(".right")})
