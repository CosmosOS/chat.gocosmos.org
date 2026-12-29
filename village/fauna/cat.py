"""The cats of the village: one of the commons, one of the Voice Lounge.

The pack has a cat that lies on its side and wags its tail, and nothing of it
on its feet. So nobody ever sees one walk: it is gone, and lies somewhere else
later, or beside whoever holds a fish (web/fauna-cat.js has it come into sight).

It is up from the afternoon to dawn, and sleeps the rest at home, where rain
sends it too: before the counter of the market stall, or on the rug of the
Lounge. One may pet it there, once it knows them. Only a fish gets it up, at
any hour and in any weather.

The picture is nearly two tiles wide, and its shadow is that of a floor: the
places are on stone and on wood, with room on both sides, and none behind a
tree or a house. SPDX-License-Identifier: AGPL-3.0-or-later
"""

KIND = {
    "name": "Cat",
    "poses": {"rest": "cat.lie"},
    "on": "air",            # its places are not joined by a free way, and nobody sees how it goes
    "unseen": ("go", "come", "back", "flee"),
    "dash": 12,             # it is there soon after the fish is out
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

ANIMALS = [
    {"map": 1, "home": (28.5, 31.75), "spots": [
        (21.5, 19),         # before a bench
        (23.75, 21),        # by the fountain
        (27.5, 24.25),      # beside the other bench
        (8.5, 20),          # before the Town Hall, off its parcel
        (34.5, 29),         # before a planter
    ]},
    {"map": 3, "home": (4.5, 7), "spots": [
        (4.5, 7),           # on the rug, before the sofa
        (8.5, 5.25),        # under the lamp
        (2.25, 12.25),      # beside the other sofa
        (17.25, 12.75),     # by the plant
    ]},
]
