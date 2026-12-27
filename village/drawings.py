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
    "pine-cone": ({"b": "8a5a34", "h": "c08a52", "d": "5e3a2c"}, """
        ...kk....
        ..khbk...
        .khbhbk..
        .kbhbdk..
        khbhbhbk.
        kbhbhbdk.
        khbhbhdk.
        kbhbdbdk.
        .kbdbdk..
        ..kkkk...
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
    "skull": ({"w": "f6efe0", "s": "cdc0ae"}, """
        ..kkkkkkk..
        .kwwwwwwsk.
        kwwwwwwwwsk
        kwwwwwwwwsk
        kwkkwwwkksk
        kwkkwwwkksk
        kwwwwkwwwsk
        .kswwwwwsk.
        ..kwkwkwk..
        ..kwkwksk..
        ...kkkkk...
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
    "can": ({"r": "e2453c", "d": "a82c3c"}, """
        .kkkkk.
        kstkstk
        ktssstk
        krrrrdk
        krwwrdk
        krrwwdk
        krrrrdk
        krrrddk
        ksssttk
        .kkkkk.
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
    "candy-cane": ({"r": "e2453c"}, """
        ..kkkkk.
        .kwwrrwk
        krrkkkwk
        kwwk.krk
        kwrk.kkk
        krrk....
        krwk....
        kwwk....
        kwrk....
        krrk....
        krwk....
        kwwk....
        .kk.....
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
    "teapot": ({"t": "3f9a9a", "h": "86d2c8", "d": "2b6f7c", "o": "f0b83c"}, """
        ......kk......
        .....kook.....
        ...kkkkkkkk...
        kkkhhttttdk.kk
        ktkhttttttkkhk
        k.khtttttttthk
        k.kttwwwtttdk.
        ktkttttttttkk.
        kkkdtttttdk...
        ...kddddddk...
        ....kkkkkk....
    """),
    "robot": ({"r": "e2453c", "h": "ff9a80", "d": "a82c3c", "b": "37b6e6", "y": "ffd24a"}, """
        .....r.....
        .....k.....
        ..kkkkkkk..
        ..kwssstk..
        ..ksbsbsk..
        ..ksssstk..
        ...kkkkk...
        .kkrrrrrkk.
        kskrhrrdksk
        kskryyrdksk
        kkkrrrrdkkk
        ..kkkkkkk..
        ..kstkstk..
        ..kkk.kkk..
    """),
    "doll": ({"r": "d9542f", "f": "f7cfa8", "m": "c2243c", "b": "4a7fd0"}, """
        ...kkkkk...
        .kkrrrrrkk.
        krkrrrrrkrk
        krkfkfkfkrk
        .kkfffffkk.
        ...kfmfk...
        ..kkkkkkk..
        .kbbbwbbbk.
        kfkbbwbbkfk
        kkkbbbbbkkk
        ..kbbbbbk..
        .kbbbbbbbk.
        .kkkkkkkkk.
        ..kfk.kfk..
        ..kkk.kkk..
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
    "cap.dino": ({"g": "5fb04a", "h": "9ad86a", "d": "3a7d44", "y": "ffd75e"}, """
        ........k..k....
        ....kkkkykkyk...
        ...kkggghyhhykk.
        ..kgwwwgggghhkyk
        ..kgwkwwgggghkk.
        .kggwkwwggggggyk
        kkggwwgggggggkk.
        khhgggggggggdk..
        kggggggddddddk..
        .kwkwkwddkkkk...
        ..kkkkkkk.......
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
    "hat.top": ({"k": "23233a", "g": "4a4a6c", "h": "8484ac", "d": "36365a", "r": "d8433f", "e": "a02c3c"}, """
        ...kkkkkkkkkk...
        ..kghhggggggdk..
        ..kghggggggddk..
        ..kghggggggddk..
        ..kghggggggddk..
        ..kghggggggddk..
        ..krrrrrrrreek..
        kkkrrrrrrrreekkk
        kghhgggggggggddk
        .kkghgggggggdkk.
        ...kkkkkkkkkk...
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
    "hat.party": ({"r": "ef4f6a", "e": "b9305a", "y": "ffd24a", "b": "4fb4f0"}, """
        .....yb.....
        ....byyb....
        .....by.....
        .....kk.....
        ....krrk....
        ....kyrk....
        ...kryyek...
        ...krryyk...
        ..kyrrryek..
        ..kyyrrrek..
        .krryyrrryk.
        .krrryyreyk.
        krrrrryyrrek
        .kkrrrryykk.
        ...kkkkkk...
    """),
    "glasses": ({"l": "bfe6ff"}, GLASSES),
    "glasses.red": ({"k": "d42a44", "l": "bfe6ff"}, GLASSES),
    "monocle": ({"g": "f0b83c", "e": "a8642a", "l": "bfe6ff"}, """
        .ggg...
        gwwlg..
        gwllg..
        glllg..
        .gggee.
        .....g.
        ......e
        ......g
        .....e.
        ....g..
    """),
    "moustache": ({"b": "8a4a26", "h": "c07a44"}, """
        kk.........kk
        kbk.kkkkk.kbk
        kbbkhhkhhkbbk
        .kbbbbkbbbbk.
        ..kkkk.kkkk..
    """),
    "beard": ({"b": "c9762c", "h": "f0a650", "d": "94502a"}, """
        kk..........kk
        kbk........kbk
        khbkkkkkkkkbbk
        khbbhbbhbbbbdk
        kbhbbkkkkbbbdk
        .khbbbbbbbbdk.
        ..kbhbbhbdbk..
        ...kbbbbdbk...
        ....kkbdkk....
        ......kk......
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
