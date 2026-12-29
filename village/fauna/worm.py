"""The worms: what a fisher looks for when it rains.

Rain brings them out of the ground, by the flower beds, along the paths of the
forest and by the pond. On a fine day there is none to be seen, so one picks
them up while they are there: with one in the bag no fish gets away at the
pond (items.py, BAIT).

One that is trodden on goes back in, for a while. A member who walks up to one
stops a tile before it, so that does not keep anybody from picking it up:
`shy` stays well under that tile.

The pack has them going up and down too. From above they are four pixels wide
and look like a leaf, so each keeps to a line from left to right. Its home is a
hole half a tile above the middle of that line, never on it: what it takes to
go there is how long the earth is seen to close over it (web/fauna-worm.js).
SPDX-License-Identifier: AGPL-3.0-or-later
"""


def worm(look, x, y, long=2.5):
    """One that goes from (x, y) to the right, so many tiles."""
    return {"look": look, "map": 1, "spots": [(x, y), (x + long, y)], "home": (x + long / 2 // 0.25 * 0.25, y - 0.5)}


KIND = {
    "name": "Worm",
    "poses": {"rest": "worm.{look}.crawl.{way}"},
    "ways": ("left", "right"),
    "line": True,
    "speed": 0.1,
    "dash": 0.5,
    "slot": 16,
    "roams": 1.0,
    "rain": "out",
    "unseen": ("shelter", "fled"),
    "shy": 0.5,
    "stays": (30, 60),
    "deeds": {"take": {"label": "Pick up", "gives": {"worm": 1}, "away": 420}},
    "words": {"rest": "It came up with the rain. With one in your bag, no fish gets away.",
              "go": "It came up with the rain. With one in your bag, no fish gets away.",
              "flee": "Back into the ground."},
}

# Red, purple and ochre are seen on grass, purple and green on earth, red and
# purple on the dark grass of the forest: the others are lost there
ANIMALS = [
    # The commons: the grass by the flower beds and the planters
    worm("1", 13, 18), worm("2", 36.5, 24), worm("4", 18, 27),
    # The path into the forest, and the picnic
    worm("2", 24, 48), worm("3", 23.5, 55), worm("2", 11.5, 48.5),
    # The camp
    worm("3", 21, 62.5),
    # By the pond: the way there, and the bank on both sides of the pier
    worm("2", 52.5, 61.5), worm("1", 68.75, 69.5), worm("2", 78, 69),
]
