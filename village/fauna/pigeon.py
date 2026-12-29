"""The pigeons of the commons: seven of them, around the fountain.

LimeZu drew a pigeon that stands, seen from the front, and none that flies or
is seen from the side. So they never leave the ground and go by small hops,
not far, each on its own side of the fountain. Bread or a donut in somebody's
hand brings those that are hungry. At night and in the rain they are at the
foot of the four trees around, against the planters.
"""

KIND = {
    "name": "Pigeon",
    "poses": {"rest": "pigeon.{look}.stand"},
    "speed": 1.0, "dash": 3.0, "hop": 0.5,
    "slot": 18,
    "hours": (6, 20), "rain": "in",
    # Used to people: one has to walk right up to them
    "shy": 1.25, "trust": 3, "stays": (6, 14),
    "likes": ("bread", "donut"), "hungry": 2.5, "comes": 7.0,
    "deeds": {
        "feed": {"label": "Feed"},
        "pet": {"label": "Pet", "every": 15, "says": ("Coo.", "Coo, coo.")},
    },
    # Hungry and asleep are said of every animal (web/meet.js)
    "words": {"rest": "Looking for crumbs.", "called": "Waiting for a crumb.", "fed": "Pecking."},
}

# None is beside where one enters the commons (26, 25). Home is against the planter of a tree, two at most to each
ANIMALS = [
    # West of the fountain, and south of it
    {"look": "1", "map": 1, "spots": [(23, 21.5), (21.75, 22.5), (20.5, 21), (23.5, 23)], "home": (16.25, 17.25)},
    {"look": "2", "map": 1, "spots": [(24, 24), (22.25, 23.5), (21, 24.25), (24.25, 22.5)], "home": (17.75, 26.25)},
    # North of it
    {"look": "2", "map": 1, "spots": [(24, 17.75), (22.5, 16.5), (20, 17.5), (23.25, 17.5)], "home": (17, 17.25)},
    {"look": "1", "map": 1, "spots": [(25.5, 18.5), (27, 17.75), (26, 17), (28, 18.75)], "home": (34.25, 17.25)},
    # East of it
    {"look": "2", "map": 1, "spots": [(30.5, 19.25), (29, 17.5), (31.25, 20.5), (30, 18.25)], "home": (35, 17.25)},
    {"look": "2", "map": 1, "spots": [(28, 20.5), (29.25, 19.5), (30, 21), (28.25, 22)], "home": (33, 25.5)},
    {"look": "1", "map": 1, "spots": [(29.5, 22.5), (31, 22), (30.25, 22.5), (31.75, 22.75)], "home": (33.25, 26.25)},
]
