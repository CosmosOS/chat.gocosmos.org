"""The crabs of the pond, in the forest.

There is no beach in the village, so they have the banks of the pond, each a
stretch of its own that it goes along sideways and never leaves: LimeZu drew
them from the front only. One that is hungry follows whoever holds a worm along
the bank, from its stretch (web/fauna-crab.js).

A stranger who walks up to one sends it to the other end of its stretch, which
is not far. Once fed, it lets that member see what it got out of the water: a
stick and a rope make a fishing rod, and the pond is right there. It pinches
whoever pets it, friends too.

Two of them wear a bucket.
"""
KIND = {
    "name": "Crab",
    "poses": {"rest": "crab.{look}.stand", "go": "crab.{look}.walk"},
    "line": True,
    # Four pixels at each step of its picture, and nine when it runs: what its legs can do
    "speed": 0.8,
    "dash": 1.7,
    # Often, and not far
    "slot": 14,
    "roams": 0.65,
    "shy": 2.0,
    "stays": (4, 8),
    "trust": 1,
    "likes": ("worm", "fish.raw"),
    "hungry": 5.0,
    "comes": 4.0,
    "deeds": {
        "feed": {"label": "Feed"},
        # For everybody together, so that nobody stands there waiting for keys
        "search": {"label": "What did it find?", "every": 40 * 60, "gives": {"stick": 8, "rope": 4, "key": 1}},
        "pet": {"label": "Pet", "every": 15, "says": ("Snip.", "Snip snip.", "Pinch."), "away": 6},
    },
    "words": {
        "rest": "Nobody knows where the buckets come from.",
        "go": "Sideways, as always.",
        "hungry": "It turns over every pebble.",
        "fed": "Do not disturb.",
        "fled": "Claws up. This is as far as it goes.",
    },
}
ANIMALS = [
    # Under the south bank, and onto the pier, among those who come to fish
    {"look": "red.bucket", "map": 1, "spots": [(68, 68), (73, 68)]},
    {"look": "blue", "map": 1, "spots": [(62.25, 67), (65.25, 67)]},
    # From the water to the sand of the path, on the west side and on the east one
    {"look": "red", "map": 1, "spots": [(57, 63), (61.25, 63)]},
    {"look": "blue.bucket", "map": 1, "spots": [(80, 62), (84.5, 62)]},
]
