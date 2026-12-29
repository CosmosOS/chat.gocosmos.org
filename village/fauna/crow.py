"""The crows. The one bird with a real flight: they go from the roofs of the
public houses to the paths and to the forest, and sleep there. They leave
long before anybody reaches them, and come down from a roof for bread. Who
fed one three times is known to it: it stays, and pays its meals back.

There is one wherever the forest opens, and most of them are at the ruins:
five that never leave the stones there, and sleep on the angel and the pillars.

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
LEFT_WING, RIGHT_WING, FOUNTAIN = (147.5, 8, 5.25), (150.25, 8, 5.25), (147.5, 13, 3.75)
BROKEN, COLUMN, CAPITAL, SPLIT = (142.75, 13, 2.25), (152.75, 15, 2.25), (155.5, 13, 1.75), (144.5, 16, 1.5)
# All the others with a height are on top of a tree, a stone or a log

ANIMALS = [
    {"map": 1, "spots": [FRONT(TOWN_HALL), LOUNGE, (15, 21), (33, 21)], "home": (7.5, 47, 4.25)},
    {"map": 1, "spots": [MAKER, (11, 52.25), CAMPING, (25.5, 46)], "home": (11.5, 45, 3)},
    {"map": 1, "spots": [STUDIO, FRONT(LOUNGE), (37, 22), FRONT(MAKER)], "home": (50.5, 69, 2.75)},
    {"map": 1, "spots": [OLD_TREE, DEAD_TREE, (50, 73), BESIDE, (24, 66)], "home": (41.5, 69, 3.25)},
    {"map": 1, "spots": [STONE, ARCH, ANGEL, PILLAR, (144.5, 27), (150, 17)], "home": (143.5, 9, 3.5)},
    # The ruins
    {"map": 1, "spots": [LEFT_WING, (146.25, 14.5), (148.25, 14.75), (144.5, 4, 2.5)], "home": LEFT_WING},
    {"map": 1, "spots": [RIGHT_WING, (153.5, 11.5), (152, 9.5), (153.5, 4, 2)], "home": RIGHT_WING},
    {"map": 1, "spots": [BROKEN, (140.75, 12), (144.25, 12), (141.5, 6, 3)], "home": BROKEN},
    {"map": 1, "spots": [CAPITAL, (150.25, 14.5), (154, 16.25), (156.75, 7, 2)], "home": CAPITAL},
    {"map": 1, "spots": [COLUMN, FOUNTAIN, SPLIT, (151.75, 17.25)], "home": COLUMN},
    # The standing stones
    {"map": 1, "spots": [(155.5, 25, 3), (151.5, 25, 1.75), (153.5, 29, 1.5), (149.5, 27)], "home": (157.5, 31, 2.5)},
    {"map": 1, "spots": [(140.5, 29, 1.25), (141.5, 33, 1.75), (146.5, 22, 1.25), (144, 33)], "home": (136.5, 37, 3)},
    # The tree house, the autumn trees, the mushrooms
    {"map": 1, "spots": [(146.5, 59, 2.75), (129.5, 65, 0.5), (138.5, 63)], "home": (149.5, 63, 3.25)},
    {"map": 1, "spots": [(116.5, 48, 0.5), (111.75, 45, 2), (121.5, 49, 3.25), (112, 51)], "home": (120.5, 47, 2.75)},
    {"map": 1, "spots": [(109.25, 59, 4.5), (112.5, 59, 3.25), (112, 67), (120.5, 65, 2.5)], "home": (105.5, 61, 2.5)},
    # The lanterns, both ends of the pond, the camp
    {"map": 1, "spots": [(99.5, 57, 2.75), (101.5, 48, 3.25), (91, 58), (108, 53, 0.5)], "home": (103.5, 60, 4.25)},
    {"map": 1, "spots": [(83.5, 57, 1.25), (83.5, 55, 3.25), (84, 64)], "home": (87.5, 64, 3.25)},
    {"map": 1, "spots": [(58.5, 59, 3), (58, 68, 0.5), (61, 70)], "home": (54.5, 67, 2.75)},
    {"map": 1, "spots": [(35, 59, 0.25), (38.5, 58, 3.25), (28, 61), (14.5, 59, 3.25)], "home": (38.5, 55, 4.25)},
]
