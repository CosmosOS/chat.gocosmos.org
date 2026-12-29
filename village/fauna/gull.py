"""The gulls of the pond: thieves. One lives on the pier, where one fishes, one
on each side of it on the shore.

LimeZu's stands, looks four ways and never opens its wings. So it goes by
short hops, on the planks and the grass only, and nowhere it would have to fly.
What it carries off is drawn in its beak (web/fauna-gull.js).

SPDX-License-Identifier: AGPL-3.0-or-later
"""

KIND = {
    "name": "Gull",
    # Seen from behind it shows no eye: that is how it sleeps
    "poses": {"rest": "gull.stand.{way}", "sleep": "gull.stand.up"},
    "ways": ("left", "right", "up", "down"),
    "speed": 1.5,
    # Slower than a member who walks: whoever sees it come can still leave
    "dash": 3.0,
    "hop": 0.5,
    "slot": 35,
    "roams": 0.5,
    "hours": (5, 21),
    "likes": ("fish.raw", "fish.grilled", "bread"),
    # Far enough for the one of the pier to see all of it, and for those of the shore to see who walks on it
    "comes": 6.0,
    # Those that come together stand around who holds it, corners too
    "steals": 1.25,
    # Twelve minutes and a half
    "hungry": 3.0,
    # Whoever walks up to it with nothing for it is rid of it that long. No deed for it: it has left before one could ask
    "shy": 1.75,
    "stays": (30, 60),
    "deeds": {
        # Short, or the words would hide what it has in its beak
        "feed": {"label": "Feed", "says": ("Kyow.", "Kyaa.")},
    },
    "words": {
        "hungry": "Hungry. It takes fish and bread out of a hand. Walk up to it and it leaves.",
        "rest": "It has eaten, and looks around for more.",
        "fled": "It keeps away for now.",
        "fed": "It swallows it whole.",
    },
}

# The ways between the places of one are straight and dry: on the pier, or along
# the shore. The second has a place at the foot of the pier, from where it gets
# to the end of it. The third stays on its side: two are enough for who fishes
ANIMALS = [
    {"map": 1, "spots": [(73.25, 66.25), (71.75, 67.5), (73, 68.25), (72.5, 70.75)], "home": (73.25, 66.25)},
    {"map": 1, "spots": [(73.25, 69), (75.5, 69), (77.25, 69.25), (79.25, 69)], "home": (77.25, 69.25)},
    {"map": 1, "spots": [(69.5, 68.25), (68, 69.25), (66.5, 68), (62.75, 68.5)], "home": (66.5, 68)},
]
