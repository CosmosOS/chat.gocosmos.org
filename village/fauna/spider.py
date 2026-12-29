"""The spiders: one in a corner of each room, one on the lantern tree.

They come out at night, hang a few pixels down their thread, and climb out of
sight for the day, or when somebody walks into their corner. The rope of a
fishing rod is made of their silk: it is rare in the forest, and a spider
gives one, then stays up as long as it needs to spin another.

The spots of a spider are not where one sees it. They are the corner its
thread comes from, in the wall or in the tree, and what it fears is measured
from there. It is drawn at its home (web/fauna-spider.js). So whoever comes
for its silk, and is walked to a tile from what they see, stops just short of
frightening it: `shy` cannot be more than 1.5 without that being lost.

A thread starts 1.25 over the `high` of a home. That is where the top wall
ends, and a branch of the tree. The two spots are how high it stays awake.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
SPINS = 1200                # how long a new thread takes, in seconds

KIND = {
    "name": "Spider",
    "poses": {"rest": "spider.hang"},
    "on": "wall",
    "line": True,
    "speed": 0.25,          # it lets itself down slowly
    "dash": 2.5,            # and is up in half a second
    "hours": (20, 7),
    "unseen": ("sleep", "fled"),
    "shy": 1.5,
    "stays": (60, 120),
    "reach": 2.0,
    # As long away as before the next one: nobody is shown a button that refuses
    "deeds": {"silk": {"label": "Take its silk", "gives": {"rope": 1}, "every": SPINS, "away": SPINS}},
    "words": {"rest": "It climbs away from whoever comes too near. Its silk makes a rope.", "flee": "Climbing away."},
}

ANIMALS = [
    # Town Hall and Studio: left of the wall in the middle
    {"map": 2, "spots": [(11, 0, 0.475), (11, 0, 0.9125)], "home": (10.5, 0.75, 1.2875)},
    # Voice Lounge has no such wall: the corner on the right
    {"map": 3, "spots": [(21, 0, 0.475), (21, 0, 0.9125)], "home": (20.5, 0.75, 1.2875)},
    # Maker House: right of that wall
    {"map": 4, "spots": [(11, 0, 0.475), (11, 0, 0.9125)], "home": (11.75, 0.75, 1.2875)},
    {"map": 5, "spots": [(11, 0, 0.475), (11, 0, 0.9125)], "home": (10.5, 0.75, 1.2875)},
    # The lantern tree: from the bare branch on the right, between two lanterns
    {"map": 1, "spots": [(92, 55.5, 1.1), (92, 55.5, 1.2875)], "home": (92, 56.75, 1.6625)},
]
