"""The cats of the village: one of the commons, one of the Voice Lounge.

Its pictures are those of a cat of LimeZu's Modern Farm: it walks, sits down
beside whoever holds a fish, eats it, and sleeps rolled up. He drew it sitting
from the side alone: seen from before or behind it stays on its feet.

It is up from the afternoon to dawn, and sleeps the rest at home, where rain
sends it too: before the counter of the market stall, or on the rug of the
Lounge. One may pet it there, once it knows them. Only a fish gets it up, at
any hour and in any weather: it follows whoever holds one, around what stands
in its way (live.py, trail).

It is a tile and a half long: the places have room on both sides, and none is
behind a tree or a house. SPDX-License-Identifier: AGPL-3.0-or-later
"""

KIND = {
    "name": "Cat",
    # Which way it sits and eats, and how it waits when called: web/fauna-cat.js
    "poses": {"rest": "cat.sit.right", "sleep": "cat.sleep", "shelter": "cat.sleep", "go": "cat.walk.{way}", "called": "cat.walk.{way}", "fed": "cat.eat.right"},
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
