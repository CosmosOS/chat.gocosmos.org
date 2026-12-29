"""The crows. The one bird with a real flight: they go from the roofs of the
public houses to the paths and to the forest, and sleep there. They leave
long before anybody reaches them, and come down from a roof for bread. Who
fed one three times is known to it: it stays, and pays its meals back.

A place on a roof has its ground behind the house, and nobody scares it from
below (live.py, heed).
"""
FLIES = "crow.flap.{way}"       # web/fauna-crow.js glides in the middle of a long one

KIND = {
    "name": "Crow",
    # Asleep it turns its back: no beak, no eye, a ball of feathers
    "poses": {"rest": "crow.stand.{way}", "sleep": "crow.stand.up", "go": FLIES, "flee": FLIES, "come": FLIES, "back": FLIES},
    "ways": ("left", "right", "up", "down"),
    "on": "air",
    "speed": 4.5, "dash": 7.0, "lift": 4.0,
    "slot": 50, "roams": 0.8,
    "hours": (6, 20.5),         # it goes to its tree while there is light left
    "shy": 2.5, "trust": 3, "stays": (15, 35),
    "likes": ("bread", "apple", "donut", "fish.raw"), "hungry": 3.0, "comes": 9.0,
    "deeds": {
        # What it brings makes a fishing rod, or opens a door
        "feed": {"label": "Feed", "says": ("Caw.",), "brings": {"stick": 5, "rope": 4, "key": 1}, "after": (45, 120), "known": 3},
    },
    "words": {
        "rest": "It remembers who feeds it.",
        "hungry": "It looks at your hands.",
        "sleep": "Asleep until morning.",
        "go": "On its way somewhere.",
        "flee": "Somebody came too near.",
        "fled": "It waits until all is quiet.",
        "fed": "It eats and keeps an eye on you.",
        # Hungry, it reads as such: this is when it comes with something
        "called": "It brought something back.",
    },
}

# Where one sees them: (x, y) under it, and how high. All spots of one are
# near enough for the eight seconds it has at most to come back
TOWN_HALL, LOUNGE, MAKER, STUDIO = ((x, y, 8) for x, y in ((7.5, 12.5), (43.5, 12.5), (7.5, 29.5), (43.5, 29.5)))      # the back end of each ridge
FRONT = lambda roof: (*roof[:2], 4.25)      # and its front end: two of them never stand on one place
CAMPING, BESIDE = (31, 53, 3.5), (33, 53, 3.5)      # on the sign
OLD_TREE, DEAD_TREE = (42.5, 73, 3), (47.25, 71, 1.75)
STONE, ARCH = (142.75, 25, 1.75), (146.25, 36, 1.75)
ANGEL, PILLAR = (149, 8, 5.5), (154.5, 9, 3.5)

ANIMALS = [
    {"map": 1, "spots": [FRONT(TOWN_HALL), LOUNGE, (15, 21), (33, 21)], "home": (7.5, 47, 4.25)},
    {"map": 1, "spots": [MAKER, (11, 52.25), CAMPING, (25.5, 46)], "home": (11.5, 45, 3)},
    {"map": 1, "spots": [STUDIO, FRONT(LOUNGE), (37, 22), FRONT(MAKER)], "home": (50.5, 69, 2.75)},
    {"map": 1, "spots": [OLD_TREE, DEAD_TREE, (50, 73), BESIDE, (24, 66)], "home": (41.5, 69, 3.25)},
    {"map": 1, "spots": [STONE, ARCH, ANGEL, PILLAR, (144.5, 27), (150, 17)], "home": (143.5, 9, 3.5)},
]
