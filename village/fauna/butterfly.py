"""The butterflies: by day and by fine weather they go from flower to flower,
on the beds of the commons and of the lane and on the flowers of the forest.
At dusk, and when it rains, each goes up into a tree of its own.

There is nothing to do with one but to hold a flower: it comes and settles on
it, and follows whoever walks on with it.

A spot is a blossom, read on LimeZu's pictures: `high` is how far its foot,
the bottom of its picture, is over that of a member who would stand there.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
KIND = {
    "name": "Butterfly",
    "poses": {"rest": "butterfly.{look}.sit", "go": "butterfly.{look}.fly"},
    "on": "air",
    # From a bed to the next in three or four seconds, then some time on it
    "speed": 1.4, "slot": 7, "roams": 1, "lift": 0.8,
    "hours": (7, 19), "rain": "in", "unseen": ("sleep", "shelter"),
    # Over one tile: along a bed one walks a tile below what settled there
    "shy": 1.25, "stays": (5, 10),
    # A walk is 3.3 tiles a second: one that is slower loses whom it follows
    "dash": 4.0,
    "likes": ("flower.pink", "flower.red", "flower.white", "sunflower"), "comes": 7.0, "lands": True,
    # It never eats, so it always is what the system calls hungry, and that line is the one that is read
    "words": {"hungry": "It settles on whoever holds a flower."},
}

ANIMALS = [
    # The commons: the white bed and planter west of the fountain
    {"look": "3", "map": 1, "spots": [(15, 20, 1.1), (14.25, 20, 0.91), (15.25, 20, 0.48), (18.75, 16, 0.85)], "home": (16.5, 17, 2.4)},
    {"look": "1", "map": 1, "spots": [(18.25, 25, 0.66), (18.75, 25, 0.85), (19, 25, 0.41), (14, 20, 0.66)], "home": (16.5, 26, 2.4)},
    # East of it, the yellow planter, the pink bed and the red one
    {"look": "2", "map": 1, "spots": [(34, 20, 1.1), (35.25, 20, 0.48), (34.25, 23, 0.91), (35, 23, 1.1)], "home": (34.5, 17, 2.4)},
    {"look": "5", "map": 1, "spots": [(32.25, 16, 0.66), (32.75, 16, 0.85), (34.75, 20, 0.98), (34, 20, 0.66)], "home": (34.75, 17, 2.9)},
    {"look": "6", "map": 1, "spots": [(34.25, 28, 0.66), (35, 28, 0.41), (28.75, 34, 0.85), (29, 34, 0.41)], "home": (34.5, 26, 2.4)},
    # The square of the quarter
    {"look": "2", "map": 1, "spots": [(89.75, 18, 0.85), (90, 18, 0.41), (93.25, 18, 0.66), (89.75, 25, 0.85), (94, 25, 0.41)], "home": (88.5, 16, 2.4)},
    # The beds of its lane
    {"look": "3", "map": 1, "spots": [(54.25, 39, 0.91), (55, 39, 1.1), (59.75, 39, 0.98), (60.25, 39, 0.48)], "home": (55.5, 45, 2.5)},
    {"look": "1", "map": 1, "spots": [(74, 39, 1.1), (75.25, 39, 0.48), (79.75, 39, 0.98), (70, 39, 1.1)], "home": (71.5, 45, 2.5)},
    {"look": "4", "map": 1, "spots": [(89, 39, 0.66), (89.75, 39, 0.98), (94.25, 39, 0.91), (95, 39, 1.1)], "home": (96.5, 42, 0.5)},
    {"look": "6", "map": 1, "spots": [(114.75, 39, 0.98), (115.25, 39, 0.48), (119.25, 39, 0.91), (109, 39, 1.1)], "home": (116.5, 45, 2.5)},
    # The forest: by the pond, the ruins, the mushroom house and the camp
    {"look": "1", "map": 1, "spots": [(66.25, 70, 0.35), (67, 70, 0.1), (69.25, 70, 0.35), (69, 70, 0.1)], "home": (70.5, 75, 2.5)},
    {"look": "5", "map": 1, "spots": [(149.75, 12, 0.41), (150.25, 12, 0.35), (150, 12, 0.1)], "home": (154.5, 9, 1.5)},
    {"look": "6", "map": 1, "spots": [(106.25, 62, 0.35), (106, 62, 0.1), (114, 61, 0.1), (114.25, 61, 0.35)], "home": (107.5, 59, 2.5)},
    {"look": "3", "map": 1, "spots": [(18.25, 61, 0.35), (18, 61, 0.1), (25, 68, 0.1), (25.25, 68, 0.35)], "home": (18.5, 56, 2.5)},
]
