"""The frogs of the pond, on its lily pads and on its banks.

They are out from the end of the afternoon to the morning, and all day when it
rains. The rest of the time each one sleeps in the water with its eyes out. Whoever walks
up to one sends it into the water; whoever holds a worm has it come ashore.
A frog fed twice by the same member stays when they walk up, and lets itself be
kissed: they are as quick as it is, for a minute.

`home` is a tile of plain water, away from the pads and the ripples: this is
where a frog dives and where it sleeps (web/fauna-frog.js draws water over the
picture there). No two frogs share a pad.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

KIND = {
    "name": "Frog",
    "poses": {"rest": "frog.{look}.sit"},
    # Over the water, from pad to pad. By leaps and not by `lift`: one may feed a frog that is on its way
    "on": "air",
    "hop": 3.3,
    "speed": 2.6,
    "dash": 2.6,
    "slot": 22,
    "roams": 0.55,
    "hours": (17, 9),
    "rain": "wakes",
    "unseen": ("fled",),
    "shy": 1.5,
    "trust": 2,
    "likes": ("worm",),
    "comes": 5.0,
    # The pads by the bank are two tiles from who stands on it
    "reach": 2.25,
    "deeds": {
        "feed": {"label": "Feed"},
        "kiss": {"label": "Kiss", "every": 60, "feels": {"fast": 60}, "says": ("Still a frog.", "Croak. No prince in here.")},
    },
    "words": {
        "rest": "It sits, and waits for the rain.",
        "sleep": "Asleep in the water. It comes out in the evening, or for the rain.",
        "come": "It saw the worm.",
        "called": "It saw the worm.",
        "hungry": "It looks out for something that wriggles.",
    },
}

ANIMALS = [
    # The west bank
    {"look": "1", "map": 1, "spots": [(65, 58), (64, 59), (60.25, 59)], "home": (63, 61)},
    {"look": "2", "map": 1, "spots": [(65, 62), (63, 63), (61, 62)], "home": (65, 60)},
    {"look": "3", "map": 1, "spots": [(64, 64), (65, 67)], "home": (66, 65)},
    # The middle, and the pier
    {"look": "4", "map": 1, "spots": [(70, 62), (70, 63), (67, 61), (72, 66)], "home": (69, 65)},
    # The east bank
    {"look": "1", "map": 1, "spots": [(74, 60), (76, 61), (77, 58)], "home": (72, 59)},
    {"look": "3", "map": 1, "spots": [(77, 62), (79, 61)], "home": (75, 63)},
    {"look": "2", "map": 1, "spots": [(79, 65), (80, 67), (78, 68)], "home": (77, 66)},
]
