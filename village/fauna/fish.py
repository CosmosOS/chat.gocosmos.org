"""The fish of the pond, in the forest: shadows under the water.

LimeZu drew them from above, a shoal that crosses, one that turns, two that
turn. They wander, come to whoever holds bread or a worm, and dart off when
somebody walks along the edge, but for who fed them once. Feeding them gives
nothing. What they are good for was there before them: a fish does not get
away from who has a worm in the bag, and that is what one reads of them.

Their places are on open water: no lily, no bank and not the pier, nor on any
way between two of them, or the shadow would be drawn over it. The home of
each is further out: that is where it dives to.
"""

KIND = {
    "name": "Fish",
    "poses": {"rest": "fish.{look}.swim"},
    "on": "water",
    "speed": 0.35,
    "dash": 3.0,
    "slot": 36,
    "roams": 0.7,
    # It fades on the way (web/fauna-fish.js), and is down there for a while
    "unseen": ("fled",),
    "shy": 2.25,
    "trust": 1,
    "stays": (10, 22),
    "likes": ("bread", "worm"),
    "hungry": 2.0,
    "comes": 8.0,
    # One throws it to them. Each of their spots is that near to where one can
    # stand, or the button would say that one cannot get there
    "reach": 4.0,
    "deeds": {"feed": {"label": "Feed"}},
    "words": {
        "rest": "Fish never let go of a worm: have one in your bag at the rods.",
        "hungry": "Looking for something to eat.",
        "fed": "Eating.",
    },
}

ANIMALS = [
    # by the pier, on its left and on its right
    {"look": "3", "map": 1, "spots": [(71, 65), (69, 64), (66, 65), (67, 64)], "home": (67, 63)},
    {"look": "1", "map": 1, "spots": [(74, 65), (77, 64), (77, 66), (75, 63)], "home": (76, 65)},
    # before the rods, where the lines land
    {"look": "2", "map": 1, "spots": [(72, 61), (73, 62), (74, 62), (75, 64)], "home": (73, 61)},
    # under the waterfall, along the north bank, and from one end to the other
    {"look": "1", "map": 1, "spots": [(70, 56), (68, 56), (69, 57), (70, 58)], "home": (68, 57)},
    {"look": "3", "map": 1, "spots": [(75, 59), (73, 59), (71, 59)], "home": (68, 59)},
    {"look": "2", "map": 1, "spots": [(62, 60), (64, 60), (72, 60)], "home": (67, 60)},
]
