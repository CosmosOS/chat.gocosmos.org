"""What members carry, drawn for this village: a letter is a pixel.

LimeZu draws hats, glasses and beards for his characters, whose heads are
sixteen pixels wide and seen whole. A member of the village is a round token
of twelve: on it a cap of his is a mushroom, and glasses are a stain. So what
one wears is drawn here at the size of the token, a cap from the side, for its
peak to show. So are the things of his packs that could not be told once held.

    DRAWINGS            name -> (its inks, its rows, "." for nothing)
    drawing(name, blank)
                        the picture, as small as what is drawn (art.py)

These are not LimeZu's: they are under the licence of this repository. A
source of items.py that begins with "drawn:" names one.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

# The inks every drawing has: LimeZu's outline, white and its two shades
INKS = {"k": "3a3a50", "w": "ffffff", "s": "d3d6e6", "t": "a9aec9"}
CAP = """
    ........kk......
    .....kkkdrkkk...
    ....krhhdrrrrk..
    ...krhhrdrrrrrk.
    ..krhrrrdrrrrrk.
    ..krrrrrdrrrrrrk
    kkkdrrrrdrrrrrrk
    kvvvkkdddddddddk
    knvvvvvkkddddkk.
    .kknnnnvkkkkk...
    ...kkkkkk.......
"""
GLASSES = """
    ..kkk...kkk..
    .kwwlk.kwwlk.
    kkwllkkkwllkk
    .klllk.klllk.
    ..kkk...kkk..
"""

DRAWINGS = {
    "apple": ({"r": "e2453c", "h": "ff9a80", "d": "a82c3c", "g": "6cc04a", "b": "7a4a30"}, """
        ....kkkk.
        ...kbkggk
        .kkkbkkk.
        krrrbrrrk
        krhrrrrrk
        krhrrrrdk
        krrrrrrdk
        .krrrrdk.
        ..kkkkk..
    """),
    "mushroom": ({"b": "a9683f", "h": "dba06a", "d": "7c4636", "c": "f3e6cf", "e": "cdb799"}, """
        ..kkkkkkk..
        .kbhhbbbbk.
        kbhhbbbbbdk
        kbbbbbbbddk
        kkkkkkkkkkk
        ..kccceek..
        ...kccek...
        ...kccek...
        ..kccceek..
        ...kkkkk...
    """),
    "mushrooms.red": ({"r": "e2453c", "d": "a82c3c", "c": "f3e6cf", "e": "cdb799"}, """
        ...kkkkkk...
        ..krrwwrrk..
        .krwrrrrrrk.
        krrrrrwwrrdk
        kwwrrrwwrddk
        .kkkkkkkkkk.
        ...kccek.kkk
        ...kccekkrwk
        ...kccekkkkk
        ...kccek.kck
        ....kkk..kkk
    """),
    "stick": ({"b": "9a6a42", "h": "c9965c", "d": "6d4632", "g": "6cc04a"}, """
        ......kk.
        .....kbk.
        kk..kbbk.
        kbkkbhk..
        .kbkbhk..
        ..kbbhk..
        ...kbdk..
        ...kbhkkk
        ...kbhkgk
        ...kbdkk.
        ..kbhk...
        ..kbhk...
        ..kbdk...
        ...kk....
    """),
    "rope": ({"r": "b98552", "h": "e6bd84"}, """
        ...kkkkkk...
        .kkhrrhrrkk.
        .krrkkkkhrk.
        khrk....krhk
        krhk....khrk
        krrk....krrk
        khrk....krhk
        .krhkkkkhrk.
        .kkrrhrrhkk.
        ...kkkkkrhk.
        .......kkrrk
        .........kk.
    """),
    "binoculars": ({"g": "5d6b8f", "h": "93a3c4", "b": "7fd0f5"}, """
        ..kkk..kkk..
        .khggkkhggk.
        .kkkkkkkkkk.
        .khggkkhggk.
        khhgggkhgggk
        khggggkggggk
        khggggkggggk
        kkkkkkkkkkkk
        kbbwbkkbbwbk
        .kkkk..kkkk.
    """),
    "flower.pink": ({"p": "f28fb8", "d": "cf5f95", "y": "ffd24a", "g": "4fae4a"}, """
        ...kkk...
        .kkpppkk.
        kppkpkppk
        kpppypppk
        .kkyyykk.
        kpppypppk
        kpdkpkdpk
        .kkpdpkk.
        ..kkgkk..
        .kkkgk...
        kggkgkkk.
        .kkggkggk
        ...kgkkk.
        ...kgk...
    """),
    "basketball": ({"o": "ee7f2d", "h": "ffb066", "d": "b9552a"}, """
        ...kkkkk...
        .kkhokookk.
        .khookoodk.
        khokokokodk
        kooookooook
        kkkkkkkkkkk
        kooookooook
        kookokokodk
        .kooookodk.
        .kkodkddkk.
        ...kkkkk...
    """),
    "shovel": ({"s": "c3c9dc", "b": "9a6a42", "r": "d8433f", "h": "f4f6ff", "d": "8d93b3"}, """
        .......kkkk..
        ......kshssk.
        .....kshsssk.
        .....khssssk.
        .....kssssk..
        ......kssdk..
        .....kbkkk...
        ....kbk......
        ...kbk.......
        ..kbk........
        .kbk.........
        krrk.........
        krk..........
        .k...........
    """),
    "bucket": ({"r": "e2453c", "h": "ff9a80", "d": "a82c3c"}, """
        ...kkkkkk...
        ..kt....tk..
        .kt......tk.
        .kt......tk.
        kkkkkkkkkkkk
        krhrrrrrrrdk
        kkkkkkkkkkkk
        .krhrrrrrdk.
        .krhrrrrrdk.
        .krhrrrrddk.
        ..krrrrrdk..
        ..krrrrddk..
        ...kkkkkk...
    """),
    "key": ({"g": "f0b83c", "h": "ffe08a", "d": "c08428"}, """
        .kkkk..........
        khhhgk.........
        kh..ggkkkkkkkkk
        kg..gghhhhhhhgk
        kg..ggddgddgddk
        kggggkkkgkkgkk.
        .kddk..kgkkgk..
        ..kk...kkkkkk..
    """),
    "coffee": ({"b": "7a4526"}, """
        ....w..w...
        .....w..w..
        ....w..w...
        ..kkkkkkkkk
        ..kbbbbbbbk
        .kkwwwwwwsk
        kwkwwwwwwsk
        kwkwwwwwwsk
        .kkwwwwwwsk
        ..kwwwwwssk
        ...kkkkkkk.
    """),
    "donut": ({"p": "f58fb5", "h": "ffd0e2", "y": "ffd24a", "b": "4fb4f0", "d": "dca05c", "e": "b3743c"}, """
        ...kkkkkk...
        .kkppphppkk.
        .kphpppyppk.
        kpppkkkkpppk
        kpbpk..kphpk
        kppykkkkpppk
        kdpppphpppdk
        kddpdppdppdk
        .kdddddddek.
        ..kkeeeekk..
        ....kkkk....
    """),
    "orange": ({"o": "f58a1f", "h": "ffc46b", "d": "c9602a", "g": "6cc04a"}, """
        ....kkkk.
        ..kkkgggk
        .kooogkk.
        koohooook
        kohoooodk
        kohoooodk
        koooooodk
        .koooddk.
        ..kkkkk..
    """),
    "book": ({"b": "a9543f", "h": "d17a5a", "d": "75362f", "y": "f0b83c"}, """
        .kkkkkkkk.
        kdbbbbbbbk
        kdbhhhhhbk
        kdbyyyyybk
        kdbbbbbbbk
        kdbbbybbbk
        kdbbyyybbk
        kdbbbybbbk
        kdbbbbbbbk
        kdbbbbbbbk
        kkwwwwwwwk
        .ksssssssk
        ..kkkkkkk.
    """),
    "cap.red": ({"r": "e8413c", "h": "ff8a75", "d": "b02a3c", "v": "f3efe6", "n": "c9c3cf"}, CAP),
    "cap.blue": ({"r": "3f86e0", "h": "8cc4ff", "d": "2c5bb4", "v": "f3efe6", "n": "c9c3cf"}, CAP),
    "beanie": ({"b": "3f8f9a", "h": "7cc6c4", "d": "2c6a7c", "c": "f0a63c", "o": "c9762c", "p": "fff3d6", "q": "e0c9a4"}, """
        .....kkkk.....
        ....kppppk....
        ....kpppqk....
        ....kkqqkk....
        ..kkbhbbdbkk..
        .kbbhbdbbdbbk.
        .kbhbbdbbdbbk.
        kbbhbbdbbdbbdk
        kkkkkkkkkkkkkk
        kcocococococok
        kcocococococok
        .kkcocococokk.
        ...kkkkkkkk...
    """),
    "hat.detective": ({"b": "a9683f", "h": "d3925c", "d": "7c4636", "o": "3f3550", "y": "f0b83c"}, """
        ....kkkk.kkk....
        ...kbhhbkbbbk...
        ...kbhbbbbbdk...
        ...kbhbbbbbdk...
        ..kbhbbbbbbddk..
        ..koooooooooook.
        kkkoooooooyookkk
        kbhhbbbbbbbbbbdk
        .kbbbbbbbbbbbdk.
        ..kkkddddddkkk..
        .....kkkkkk.....
    """),
    "hat.chef": ({}, """
        ....kkk.kkk.....
        ..kkwwwkwwwkkk..
        .kwwwwwwwwwwwsk.
        kwwwwwwwwwwwwwsk
        kwwwswwwwswwwwsk
        .kswwswwwswwssk.
        ..kksswwwsswkk..
        ...kwwwwwwwsk...
        ...kwswwswwsk...
        ...kwswwswwsk...
        ...ksssssssk....
        ....kkkkkkk.....
    """),
    "glasses": ({"l": "bfe6ff"}, GLASSES),
    "glasses.red": ({"k": "d42a44", "l": "bfe6ff"}, GLASSES),
    # What one makes, catches and fills
    "rod": ({"b": "9a6a42", "h": "d9a866", "d": "6d4632", "c": "f3e6cf", "r": "e2453c", "l": "eef2ff"}, """
        ............kkk.
        ...........khhk.
        ..........khkkl.
        .........khk..l.
        ........khk...l.
        .......kbk....l.
        ......kbk.....l.
        .....kbk......l.
        ....kbk.......l.
        ..kkbk........l.
        .kstbk.......krk
        .ktskk.......kwk
        kcck..........k.
        kcck............
        .kk.............
    """),
    "fish.raw": ({"b": "3f7fb8", "h": "8cc9ea", "d": "2c5b92", "s": "dbeaf5", "t": "a9c4dc"}, """
        .....kkkkk.....
        kk..kddbbbkk...
        kbkkdbhhhbbbkk.
        kdbkbhhhhhbkwbk
        .kddshhhhhbkkbk
        kdbksssssstbbtk
        kbkktssssssttk.
        kk..kttssttkk..
        .....kkkkkk....
    """),
    "fish.grilled": ({"b": "b56a34", "h": "e09a52", "d": "7d4326", "s": "f0b870", "t": "c98246", "m": "5a2f22"}, """
        .....kkkkk.....
        kk..kdmbbmkk...
        kbkkdbmhhbmbkk.
        kdbkbmhhmhbkwbk
        .kddsmhhmhbkkbk
        kdbkssmssmtbbtk
        kbkktsmssmsttk.
        kk..kttmstmkk..
        .....kkkkkk....
    """),
    "worm": ({"p": "e79aa0", "h": "ffc9c4", "d": "b8626e"}, """
        ..kkk......
        .kphpk.kk..
        kpkkhpkpdk.
        kdk.kphpdk.
        .k...kkkk..
    """),
    "bucket.full": ({"r": "e2453c", "h": "ff9a80", "d": "a82c3c", "b": "4aa8e8", "c": "a8e2ff"}, """
        ...kkkkkk...
        ..kt....tk..
        .kt......tk.
        .ktkkkkkktk.
        kkcbbcbbbbkk
        kbbbcccbbbbk
        kkkkkkkkkkkk
        .krhrrrrrdk.
        .krhrrrrrdk.
        .krhrrrrddk.
        ..krrrrrdk..
        ..krrrrddk..
        ...kkkkkk...
    """),
    # --- on the ground, of what one did there -----------------------------
    "hole": ({"a": "5b3f34", "b": "432d2b", "e": "8a5f42", "h": "b58659"}, """
        ....hhhhhh....
        ..hheeeeeehh..
        .heeaaaaaaeeh.
        heaabbbbbbaaeh
        heabbbbbbbbaeh
        eeaabbbbbbaaee
        .eeeaaaaaaeee.
        ..eeeeeeeeee..
    """),
    "sprout": ({"g": "5fb04a", "h": "9ad86a", "d": "3a7d44", "e": "a97a4f", "f": "8a5f42", "l": "c79a68"}, """
        ..kk...kk..
        .khgk.khgk.
        .kggdkdggk.
        ..kkdgdkk..
        ....kgk....
        ..llegell..
        .leeeeeeel.
        lefeeefeeee
        .eeffeeffe.
    """),
    "sprout.wet": ({"g": "5fb04a", "h": "9ad86a", "d": "3a7d44", "e": "6b4a3a", "f": "523730", "l": "86604a", "b": "6fc3f2", "p": "ffd24a"}, """
        .....k.....
        ....kpk....
        ...kgpgk...
        ...kgggk...
        .kk.kdk.kk.
        khgkkgkkhgk
        kggdkgkdggk
        .kkdgggdkk.
        ...kkgkk...
        ..lbegell..
        .leeeeeebl.
        lefbeefeeee
        .eeffeeffe.
    """),
    "buried": ({"r": "e2453c", "h": "ff9a80", "d": "a82c3c"}, """
        .kk....kk.
        krhk..khrk
        krrrkkrrdk
        .krrrrrdk.
        ..krrrdk..
        ..krrrrk..
        .krrddrrk.
        krrdkkdrrk
        krdk..kdrk
        .kk....kk.
    """),
}


def drawing(name, blank):
    """The picture of that name. `blank(w, h)` gives an empty one."""
    if name not in DRAWINGS:
        raise ValueError(f"nothing is drawn under the name {name}")
    own, text = DRAWINGS[name]
    inks, rows = {**INKS, **own}, text.split()
    if len({len(row) for row in rows}) != 1:
        raise ValueError(f"{name}: its rows are not all as long")
    picture = blank(len(rows[0]), len(rows))
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter == ".":
                continue
            if letter not in inks:
                raise ValueError(f"{name}: no ink is called {letter}")
            picture.putpixel((x, y), (*bytes.fromhex(inks[letter]), 255))
    return picture
