#!/usr/bin/env python3
"""Lists the games of wasm4.org an arcade cabinet of the village may start.

    games.py <checkout of https://github.com/aduros/wasm4>

writes web/games.json: the commit it was read at, and for each game its name
in an address, its title and who made it. The games themselves stay where they
are: a page plays them in wasm4.org's own player (web/arcade.js). Their
licence, CC BY-NC-SA 4.0, asks that their authors are named.

wasm4.org calls what it shows "games and experiments", and a cabinet takes one
at random: what is no game, or none for somebody alone, is left out by name.
The new ones are taken as they come. Look at them before a push.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
CARTS = "site/static/carts"
# Each was run, and its page read, in December 2026
NO_GAME = """
    game-of-life game-of-life-zig-edition image-carousel iwas mandelbrot maze-wanderer mouse-demo nyancat
    palette-previewer particle-editor piano pid-controller plasma-cube platformer-test raw-assembly
    seed-creator-showcase sound-demo sound-test starfightercreator wasm4-gbvgm-player
""".split()
# It ends the browser's tab at the first key
CRASHES = ["text-input"]
# Nobody plays the other side
NOT_ALONE = """
    bombfighters pega-pega-the-game shieldshooter starfighterarena tankbattle tank-wars totally-not-sumo ur w4f
""".split()
LEFT_OUT = {*NO_GAME, *CRASHES, *NOT_ALONE}


def read(path):
    """[name, title, authors] of a game, from the page its author wrote."""
    text = path.read_text(encoding="utf-8").replace("\r", "")
    title = re.search(r"^# *(\S.*)$", text, re.M)
    author = re.search(r"^author: *(\S.*)$", text, re.M)
    if not title or not author:
        raise ValueError(f"{path.name} does not say its title or its author")
    # "Name <account>, Name <account>"
    authors = [name.strip() for name in re.sub(r"<[^>]*>", "", author[1]).split(",")]
    return [path.stem, title[1].strip(), ", ".join(filter(None, authors))]


def refused(listed):
    """What is wrong with the list, or nothing."""
    try:
        games = listed["games"]
        wrong = [str(game) for game in games
                 if not (len(game) == 3 and all(isinstance(word, str) and word for word in game) and re.fullmatch(r"[a-z0-9-]+", game[0]))]
        names = [game[0] for game in games]
        wrong += [f"{name} is left out" for name in sorted(LEFT_OUT & set(names))]
        wrong += [f"{name} is there twice" for name in sorted({name for name in names if names.count(name) > 1})]
        return wrong or ([] if len(games) > 1 else ["there is no choice of games"])
    except (KeyError, TypeError, IndexError) as error:
        return [f"{type(error).__name__}: {error}"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    checkout = pathlib.Path(sys.argv[1])
    carts = {path.stem for path in (checkout / CARTS).glob("*.wasm")}
    if not carts:
        sys.exit(f"{checkout} is no checkout of wasm4, it has no {CARTS}")
    gone = sorted(LEFT_OUT - carts)
    if gone:
        sys.exit("left out here and no longer there: " + ", ".join(gone))
    commit = subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    listed = {"commit": commit, "games": [read(checkout / CARTS / f"{name}.md") for name in sorted(carts - LEFT_OUT)]}
    wrong = refused(listed)
    if wrong:
        sys.exit("; ".join(wrong))
    # One game a line: a diff then says which came and which went
    lines = ",\n".join("  " + json.dumps(game, ensure_ascii=False) for game in listed["games"])
    (HERE / "web" / "games.json").write_text(f'{{"commit": "{commit}", "games": [\n{lines}\n]}}\n', encoding="utf-8")
    print(f"{len(listed['games'])} games, {len(LEFT_OUT)} left out")


if __name__ == "__main__":
    main()
