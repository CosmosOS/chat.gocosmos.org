#!/usr/bin/env python3
"""Gives forum-view.js its place in WizardChat's built web app.

    hooks.py <html dir> <prefix>        prefix like /v2, after subpath.py

WizardChat has no plugins. The forum view (forum-view.js, in the html dir
already) is a script of its own that the page loads before the app's, and
the app is told about it in six places: where it builds the room list of a
space, the one of Home and a space's overview page (posts are left out),
where it receives its rooms (the forum view reads them and can ask for a
redraw), where the room list learns which room is open (a post lights up its
forum's row), and where it works out a room's unread state (a forum carries
that of its followed posts).

Every call added to the app goes through `globalThis.cosmosForum?.`: without
forum-view.js the app behaves as published.

Like subpath.py, each rule states how many places it must change. When a new
version no longer matches, the build stops and nothing is written: read the
place in the new build, then fix the rule. README.md, "Upgrading".
"""
import pathlib
import re
import sys

SCRIPT = "forum-view.js"
HOOK = "globalThis.cosmosForum?."

# name -> (pattern, replacement), each on the app's main script
RULES = {
    # useSpaceHierarchy: the rooms of each section of a space's room list
    "room list of a space": (
        r"(?P<section>\w+)\.roomIds\.flatMap\(",
        rf"\g<section>.roomIds.filter(e=>!{HOOK}hides(e)).flatMap("),
    # useRooms: the rooms of Home, those in no space
    "room list of Home": (
        r"(?P<room>\w+)\.isInvite\|\|(?P=room)\.isTombstoned\|\|(?P<dm>\w+)\((?P=room)\)\?!1:",
        rf"\g<room>.isInvite||\g<room>.isTombstoned||\g<dm>(\g<room>)||{HOOK}hides(\g<room>.id)?!1:"),
    # buildRoomEntryFromSummary: the rooms a space's overview page lists, joined or not
    "rooms of a space's overview": (
        r"(?P<head>\{let \w+=\w+\.roomsById\.get\((?P<id>\w+)\);)if\(",
        rf"\g<head>if({HOOK}hides(\g<id>))return null;if("),
    # DataSync: the core sent rooms and they were stored (not drawn yet); the
    # forum view gets the function that stores them, which also reads them
    "rooms received": (
        r"\.watchRooms\(5e3,(?P<diffs>\w+)=>\{(?P<set>\w+)\((?P<update>\w+=>\w+\(\w+,(?P=diffs)\))\),",
        rf".watchRooms(5e3,\g<diffs>=>{{\g<set>(\g<update>),{HOOK}rooms(\g<set>),"),
    # RoomListPanel: the room whose row is drawn as the current one
    "current room of the room list": (
        r"(?P<head>\{roomRow:\w+,categoryHeader:\w+\}=\w+\(\),)\[(?P<room>\w+),(?P<set>\w+)\]=(?P<atom>\w+\(\w+\)),",
        rf"\g<head>[cosmosForumRoom,\g<set>]=\g<atom>,\g<room>={HOOK}shown(cosmosForumRoom)??cosmosForumRoom,"),
    # roomUnreadState: what the room list shows next to a room
    "unread state of a room": (
        r"function (?P<name>\w+)\((?P<room>\w+)\)\{return\{mentions:(?P=room)\.unreadMentions,"
        r"unread:(?P=room)\.unreadMentions>0\|\|(?P=room)\.unreadMessages>0\|\|(?P=room)\.markedUnread\}\}",
        rf"function \g<name>(\g<room>){{return {HOOK}unread(\g<room>)??{{mentions:\g<room>.unreadMentions,"
        r"unread:\g<room>.unreadMentions>0||\g<room>.unreadMessages>0||\g<room>.markedUnread}}"),
}

problems = []


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    root, prefix = pathlib.Path(sys.argv[1]), sys.argv[2]
    if not re.fullmatch(r"/[A-Za-z0-9_\-]+", prefix):
        sys.exit(f"prefix must look like /v2, got {prefix!r}")
    index = root / "index.html"
    if not index.is_file() or not (root / SCRIPT).is_file():
        sys.exit(f"{root} needs the built app and {SCRIPT}")
    page = index.read_text(encoding="utf-8")
    if SCRIPT in page:
        sys.exit(f"{root} already has its hooks")

    # The app's script, as index.html names it once subpath.py went over it
    entry = re.compile(rf'<script type="module"[^>]*\ssrc="{re.escape(prefix)}/assets/(?P<file>[^"/]+\.js)"[^>]*></script>')
    entries = entry.findall(page)
    print(f"  {'ok ' if len(entries) == 1 else 'BAD'} the app's script in index.html: {len(entries)}")
    if len(entries) != 1:
        sys.exit(f"\nNO hooks: index.html names {len(entries)} app scripts under {prefix}/assets/, not one "
                 "(did subpath.py run?)")
    # A plain script before the app's module: it has run by the time the app starts
    page = entry.sub(lambda m: f'<script src="{prefix}/{SCRIPT}"></script>\n    {m.group(0)}', page)

    bundle = root / "assets" / entries[0]
    text = bundle.read_text(encoding="utf-8")
    script = (root / SCRIPT).read_text(encoding="utf-8")
    for what, (pattern, replacement) in RULES.items():
        text, count = re.subn(pattern, replacement, text)
        print(f"  {'ok ' if count == 1 else 'BAD'} {what}: {count}")
        if count != 1:
            problems.append(f"rule '{what}' changed {count} places, not 1")
    # Each hook the rules call must be one forum-view.js answers
    for name in sorted(set(re.findall(re.escape(HOOK) + r"(\w+)\(", text))):
        if not re.search(rf"^\s+{name}\(\w*\) \{{$", script, re.M):
            problems.append(f"the app calls cosmosForum.{name}(), which {SCRIPT} does not define")
    if problems:
        print(f"\nNO hooks: {len(problems)} problem(s)", file=sys.stderr)
        for problem in problems:
            print("  - " + problem, file=sys.stderr)
        sys.exit(1)
    # Only now: a version the rules do not fit leaves the files untouched
    bundle.write_text(text, encoding="utf-8")
    index.write_text(page, encoding="utf-8")
    print(f"hooks in {bundle.name}, {SCRIPT} in index.html")


if __name__ == "__main__":
    main()
