"""The pigeons: seven around the fountain of the commons, eleven in the streets
where members have their houses.

LimeZu drew a pigeon that stands, seen from the front, and none that flies or
is seen from the side. So they never leave the ground and go by small hops,
not far, each on its own side of the fountain or before a house or two. Bread or a donut in somebody's
hand brings those that are hungry. At night and in the rain they are at the
foot of the nearest trees, against the planters.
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
    # The street between the parcels, from west to east. None is on a parcel, nor crosses one on its way
    {"look": "1", "map": 1, "spots": [(58, 21.25), (59.5, 22), (57, 22.5), (60.25, 21.75)], "home": (51.75, 18.25)},
    {"look": "2", "map": 1, "spots": [(63, 21.75), (64.25, 23), (62, 22.75), (65.5, 22.25)], "home": (50.25, 18.25)},
    {"look": "2", "map": 1, "spots": [(69.5, 21), (71, 20.5), (70.5, 22.25), (68.25, 22)], "home": (86.75, 28.25)},
    {"look": "1", "map": 1, "spots": [(76, 21.25), (77.5, 20.25), (78, 22.25), (75, 22.5)], "home": (88.5, 29.25)},
    {"look": "2", "map": 1, "spots": [(82, 20.5), (83.75, 21.5), (81.25, 22.25), (85, 20.25)], "home": (87.25, 29.25)},
    {"look": "1", "map": 1, "spots": [(98, 21), (99.5, 20.5), (101, 21.5), (102.25, 20.25)], "home": (95.5, 29.25)},
    # Around the bench in the middle of it
    {"look": "1", "map": 1, "spots": [(90, 20), (91.5, 19.25), (91.25, 21), (90.5, 22.25)], "home": (90.25, 28)},
    {"look": "2", "map": 1, "spots": [(92.5, 20.25), (93.75, 21.25), (92.25, 22.25), (94.25, 20)], "home": (93, 28)},
    {"look": "2", "map": 1, "spots": [(91, 23.5), (92, 24.5), (90.75, 24.75), (91.75, 26)], "home": (93, 29.25)},
    # The street south of the houses, before their doors
    {"look": "2", "map": 1, "spots": [(56, 37.25), (57.5, 38.25), (60.5, 37.25), (61.75, 38.25)], "home": (50.5, 36.5)},
    {"look": "1", "map": 1, "spots": [(64.75, 37), (68, 37.25), (71.5, 38), (63.25, 38.25)], "home": (51.75, 36.75)},
]
