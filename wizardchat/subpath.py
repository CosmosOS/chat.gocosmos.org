#!/usr/bin/env python3
"""Moves WizardChat's built web app under a path prefix.

    subpath.py <html dir> <prefix>        prefix like /v2

WizardChat is built to sit at the root of a domain of its own: its files name
each other as /assets/..., its router reads the whole path, and a few places
send the browser straight to "/". On chat.gocosmos.org the root is Element's,
so this rewrites the built files of the official image where they stand.

Each rule states how many places it must change. When a new version no longer
matches, the build stops instead of producing an app that is half moved, and
the checks at the end catch what no rule knew about. README.md, "Upgrading".
"""
import pathlib
import re
import sys

Q = r"""["'`]"""  # the build quotes its strings with any of the three

# First path segment of the root paths that stay as they are: pages of the
# app's router (it is given the prefix as its base), chat commands, and paths
# on the Matrix server. A new one in a later version has to be sorted into
# this list or get a rule below.
KNOWN = {"dm", "r", "space", "welcome", "to", "hangup", "part", "_matrix"}

problems = []


def swap(text, what, pattern, replacement, places):
    """One rule: replaces, and adds how many places it changed to `places`."""
    text, count = re.subn(pattern, replacement, text)
    places[what] = places.get(what, 0) + count
    return text


def navigations(text, prefix, places):
    """location.assign("/") and location.replace("/"): the browser is sent
    somewhere without the router knowing."""
    literal = re.compile(rf"({Q})(/[A-Za-z0-9_/\-]*)\1")

    def call(match):
        argument = match.group(2)
        if not re.search(Q, argument):
            return match.group(0)  # a variable, built elsewhere
        # only plain paths, or a choice between two: `a ? "/" : "/welcome"`
        if not re.fullmatch(r"(\w+\?)?:?", literal.sub("", argument)):
            problems.append(f"a navigation this script cannot read: {match.group(0)[:120]}")
            return match.group(0)
        moved, count = literal.subn(lambda m: f"{m.group(1)}{prefix}{m.group(2)}{m.group(1)}", argument)
        places["direct navigations"] = places.get("direct navigations", 0) + count
        return match.group(1) + moved + ")"

    return re.sub(r"(location\.(?:assign|replace)\()([^()]*)\)", call, text)


def move(path, text, prefix, places):
    name = path.name
    # Files the build names from the root, in scripts, styles and pages
    text = swap(text, "files under /assets/",
                rf"(?P<open>{Q}|\()/assets/", rf"\g<open>{prefix}/assets/", places)
    if path.suffix != ".js":
        return text

    for file in ("config.json", "version.txt", "sw.js", "youtube-player.html"):
        text = swap(text, f"/{file}",
                    rf"(?P<q>{Q})/{re.escape(file)}(?P=q)", rf"\g<q>{prefix}/{file}\g<q>", places)
    # Where the sign-in page of a server sends the browser back to, and the
    # check that recognises that page: both outside the router
    text = swap(text, "/auth/callback",
                rf"(?P<q>{Q})/auth/callback(?P=q)", rf"\g<q>{prefix}/auth/callback\g<q>", places)
    # React Router: the base every route and link is relative to
    text = swap(text, "router base",
                rf"\{{basename:(?P<name>\w+)=(?P<q>{Q})/(?P=q),", rf"{{basename:\g<name>=\g<q>{prefix}\g<q>,", places)
    # A click on a notification shown without the service worker
    text = swap(text, "notification click",
                r"(?P<head>window\.focus\(\),window\.location\.href=)(?P<name>\w+)(?=\})",
                rf"\g<head>`{prefix}`+\g<name>", places)
    text = navigations(text, prefix, places)

    if name == "sw.js":
        # The service worker opens a window when none is left
        text = swap(text, "sw.js: window it opens",
                    rf"self\.clients\.openWindow\(targetUrl \?\? {Q}/{Q}\)",
                    f"self.clients.openWindow(roomUrl ? '{prefix}' + roomUrl : '{prefix}/')", places)
        # It asks for every window of the origin: Element's are not its own.
        # The app's home is at the prefix itself, without a slash after it
        text = swap(text, "sw.js: windows it talks to",
                    r"(?P<head>\.then\(\(clientList\) => \{)",
                    rf"\g<head>\n      clientList = clientList.filter((client) => "
                    rf"(new URL(client.url).pathname + '/').startsWith('{prefix}/'));", places)
    return text


# How many places each rule changes in the version the Dockerfile names
EXPECTED = {
    "files under /assets/": None,  # at least one; none may be left, checked below
    "/config.json": 1,
    "/version.txt": 1,
    "/sw.js": 1,
    "/youtube-player.html": 1,
    "/auth/callback": 2,
    "router base": 1,
    "notification click": 1,
    "direct navigations": None,  # each is read on its own, see navigations()
    "sw.js: window it opens": 1,
    "sw.js: windows it talks to": 1,
}


def check(path, text, prefix):
    """What must hold in a moved file, whatever the rules did."""
    where = path.name
    for match in re.finditer(r"/assets/", text):
        before = text[max(0, match.start() - len(prefix)):match.start()]
        # part of a longer address (https://wizardchat.org/assets/...) or moved
        if before.endswith(prefix) or re.search(r"[A-Za-z0-9_.\-}]$", before):
            continue
        problems.append(f"{where}: /assets/ still named from the root: "
                        f"{text[max(0, match.start() - 40):match.end() + 40]!r}")
    if path.suffix == ".css":
        for match in re.finditer(rf"url\(\s*{Q}?(/(?!/)[^)\s]*)", text):
            if not match.group(1).startswith(prefix + "/"):
                problems.append(f"{where}: style names {match.group(1)[:80]} from the root")
    if path.suffix == ".html":
        for match in re.finditer(rf"(?:href|src|action)\s*=\s*{Q}(/(?!/)[^\"'`\s>]*)", text):
            if not match.group(1).startswith(prefix + "/"):
                problems.append(f"{where}: page names {match.group(1)[:80]} from the root")
    if path.suffix != ".js":
        return
    # Quoted strings shaped like a path: /name, /name/..., /name?..., /name${...}
    for match in re.finditer(rf"({Q})(/([A-Za-z0-9_.\-]+)(?:[/?#$][^\"'`\s]{{0,160}}?)?)\1", text):
        value, first = match.group(2), match.group(3)
        if value == prefix or value.startswith(prefix + "/") or first in KNOWN:
            continue
        problems.append(f"{where}: a root path no rule knows: {value[:100]!r} "
                        "(a page of the router: add its first segment to KNOWN; a file: add a rule)")
    # A bare "/" handed to something that leaves the router
    for match in re.finditer(rf"(?:location\.href\s*=|location\s*=|window\.open\(|openWindow\(|"
                             rf"location\.(?:assign|replace)\()\s*{Q}/{Q}", text):
        problems.append(f"{where}: sends the browser to the root: {match.group(0)!r}")
    # Vite's loader of lazy chunks prepends the site root; this build has none
    if re.search(rf"return\s*{Q}/{Q}\s*\+", text):
        problems.append(f"{where}: something is loaded from the site root at run time "
                        "(lazy chunks?): look for `return\"/\"+`")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    root, prefix = pathlib.Path(sys.argv[1]), sys.argv[2]
    if not re.fullmatch(r"/[A-Za-z0-9_\-]+", prefix):
        sys.exit(f"prefix must look like /v2, got {prefix!r}")
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in {".js", ".css", ".html"})
    if not (root / "index.html").is_file() or not files:
        sys.exit(f"{root} does not hold a built app")
    if f"{prefix}/assets/" in (root / "index.html").read_text(encoding="utf-8"):
        sys.exit(f"{root} was already moved under {prefix}")

    places, moved = {}, {}
    for path in files:
        before = path.read_text(encoding="utf-8")
        after = move(path, before, prefix, places)
        check(path, after, prefix)
        if after != before:
            moved[path] = after

    for what, expected in EXPECTED.items():
        count = places.get(what, 0)
        good = count >= 1 if expected is None else count == expected
        print(f"  {'ok ' if good else 'BAD'} {what}: {count}"
              + ("" if good or expected is None else f" (this script expects {expected})"))
        if not good:
            problems.append(f"rule '{what}' changed {count} places, not "
                            f"{'at least one' if expected is None else expected}")
    if problems:
        print(f"\nNOT moved under {prefix}: {len(problems)} problem(s)", file=sys.stderr)
        for problem in dict.fromkeys(problems):
            print("  - " + problem, file=sys.stderr)
        sys.exit(1)
    # Only now: a version the rules do not fit leaves the files untouched
    for path, text in moved.items():
        path.write_text(text, encoding="utf-8")
    print(f"moved under {prefix}: {len(moved)} of {len(files)} files rewritten")


if __name__ == "__main__":
    main()
