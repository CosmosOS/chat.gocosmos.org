#!/usr/bin/env python3
"""How a member is: what they have eaten, their hearts, and what they are good at.

Valour's village has nothing of it. Food goes down with what one does, never
with time: who stands there and talks is as fed an hour later. On an empty
stomach one no longer sprints and loses hearts. With none left one is a ghost,
until a meal: nothing one has is ever at stake. Fed enough, they come back.
What one does often, one does a little better.

    FEEDS               what each food is worth
    SKILLS              what one gets better at
    refused(kinds)      what is wrong with those lists, in words
    walk()              the rules as the live server wants them (live.py, Body)
    drawn()             and the page, which shows them (web/body.js)

The live server decides and counts. The page shows, and works out the level
of a skill from how often it was done, as `level_of` does here.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

FULL = 100                              # a full stomach
HEARTS = 10                             # and all of one's hearts, in halves: five
WAKES = 2                               # what a meal gives back to a ghost, who has none: one
TILES = 50                              # how far one walks for a point of food
# How often digging gives something where nothing was buried, and how often a
# fish does not get away, for whoever is no better at it than anybody
LUCK = {"dig": 1 / 3, "fish": 0.75}
EFFORTS = ("dig", "fish")               # the deeds (items.py) that cost one too, each time
WAITS = ("dig", "fish", "grill")        # and those a ghost does not do, before it has eaten
MENDS = 50                              # from how much food on the hearts come back
MEND_SECONDS = 30                       # a half of one each time

# What food is worth. A mushroom that makes one small feeds nobody
FEEDS = {"apple": 20, "orange": 20, "mushroom": 20, "bread": 30, "donut": 30, "coffee": 10, "fish.grilled": 50}

# How often something is done for each level of it, the first one for nothing
STEPS = tuple(5 * level * (level - 1) for level in range(1, 11))
# What one gets better at -> (its name, the thing shown for it, how much more
# each level gives, and the words for that, where {} is what it is by now).
# `dig` and `fish`: how often something is found, or lands. `cook`: how much
# a grilled fish feeds whoever grills well. `gather`: how many tiles further
# one walks for a point of food. Picking up counts for what lay there by
# itself: laying a thing down and picking it up again teaches nothing
SKILLS = {
    "dig": ("Digging", "shovel", 0.02, "Finds something {}% of the time"),
    "fish": ("Fishing", "rod", 0.02, "Lands {}% of the fish"),
    "cook": ("Cooking", "fish.grilled", 3, "A grilled fish feeds {}"),
    "gather": ("Gathering", "apple", 3, "Food lasts {}% longer on foot"),
}
# The skill each deed teaches, and picking up
TEACHES = {"dig": "dig", "fish": "fish", "grill": "cook", "take": "gather"}
COOKED = "fish.grilled"                 # what a cook makes better


def level_of(many):
    """The level of whoever did it that many times."""
    return sum(1 for step in STEPS if many >= step)


def refused(kinds, deeds):
    """What is wrong with these lists, held to the things there are (items.py,
    KINDS) and to what one does with them (DEEDS)."""
    eaten = {item["key"] for item in kinds if item["use"] and item["use"][0] == "eat"}
    known = {item["key"] for item in kinds}
    wrong = [f"nobody says how much {key} feeds" for key in sorted(eaten - set(FEEDS))]
    wrong += [f"{key} feeds and is not eaten" for key in sorted(set(FEEDS) - eaten)]
    wrong += [f"{key} feeds {many}" for key, many in FEEDS.items() if type(many) is not int or not 0 < many <= FULL]
    wrong += [f"{skill} is shown by {thing}, which there is none of" for skill, (_, thing, _, _) in SKILLS.items() if thing not in known]
    wrong += [f"nobody knows how to {deed}" for deed in dict.fromkeys((*EFFORTS, *WAITS, *TEACHES)) if deed not in deeds and deed != "take"]
    wrong += [f"{deed} teaches {skill}, which is no skill" for deed, skill in TEACHES.items() if skill not in SKILLS]
    wrong += [f"nothing teaches {skill}" for skill in SKILLS if skill not in TEACHES.values()]
    if STEPS[0] != 0 or any(a >= b for a, b in zip(STEPS, STEPS[1:])):
        wrong.append("the levels do not follow each other")
    # Or a ghost would never come back
    wrong += [f"a ghost cannot {deed}" for deed in WAITS if deed == "eat"]
    if not 0 < WAKES <= HEARTS or not 0 < MENDS <= FULL:
        wrong.append("the hearts, or when they come back")
    return wrong


def walk():
    return {"full": FULL, "hearts": HEARTS, "wakes": WAKES, "tiles": TILES, "efforts": list(EFFORTS), "waits": list(WAITS), "mends": MENDS, "mend": MEND_SECONDS,
            "luck": LUCK, "feeds": FEEDS, "steps": list(STEPS), "more": {skill: more for skill, (_, _, more, _) in SKILLS.items()}, "teaches": TEACHES,
            "cooked": COOKED}


def drawn():
    """`least`: what a skill gives at the first level, and `more` at each one
    after it, as its words count: in hundredths, but for what a meal is worth."""
    least = {**{deed: 100 * often for deed, often in LUCK.items()}, "cook": FEEDS[COOKED], "gather": 0}
    each = {skill: more * 100 if skill in LUCK else more * 100 / TILES if skill == "gather" else more for skill, (_, _, more, _) in SKILLS.items()}
    return {"full": FULL, "hearts": HEARTS, "mends": MENDS, "steps": list(STEPS), "skills": [
        {"key": skill, "name": name, "thing": thing, "least": least[skill], "more": each[skill], "says": says}
        for skill, (name, thing, _, says) in SKILLS.items()]}
