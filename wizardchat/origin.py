#!/usr/bin/env python3
"""Keeps WizardChat's service worker to WizardChat's own windows.

    origin.py <html dir> <path of another app>...        paths like /old /join

WizardChat is built to have a domain to itself. On chat.gocosmos.org it is at
the root of one it shares with Element (/old) and the join page (/join). One
place of the build takes the whole domain for its own: on a click on a
notification, the service worker hands the room to the first window of the
origin, whatever that window shows. It can be Element's.

The worker's scope is the whole origin too. That costs nothing as long as it
only shows notifications: the day it answers requests, it would answer those
of the other apps, so a worker that does is refused here.

Like hooks.py, the rule states how many places it must change. When a new
version no longer matches, the build stops and nothing is written: read sw.js
in the new build, then fix the rule. README.md, "Upgrading".
"""
import json
import pathlib
import re
import sys

WORKER = "sw.js"


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    root, others = pathlib.Path(sys.argv[1]), sys.argv[2:]
    for other in others:
        if not re.fullmatch(r"/[A-Za-z0-9_\-]+", other):
            sys.exit(f"a path must look like /old, got {other!r}")
    worker = root / WORKER
    if not worker.is_file():
        sys.exit(f"{root} needs the built app, with its {WORKER}")
    text = worker.read_text(encoding="utf-8")
    if "clientList = clientList.filter(" in text:
        sys.exit(f"{worker} already keeps to its own windows")

    problems = []
    # It asks for every window of the origin: those of the other apps are not
    # its own. A path matches as a whole segment: /old and /old/..., not /older
    text, count = re.subn(
        r"(?P<head>\.then\(\(clientList\) => \{)",
        rf"\g<head>\n      clientList = clientList.filter((client) => !{json.dumps(others)}.some("
        r"(other) => (new URL(client.url).pathname + '/').startsWith(other + '/')));",
        text)
    print(f"  {'ok ' if count == 1 else 'BAD'} {WORKER}: windows it talks to: {count}")
    if count != 1:
        problems.append(f"rule 'windows it talks to' changed {count} places, not 1")
    # Its scope covers the other apps: it may not answer requests or keep copies
    for what, pattern in (("answers requests (a fetch handler)", r"""addEventListener\(\s*["'`]fetch["'`]"""),
                          ("keeps copies of files (caches)", r"\bcaches\b")):
        found = len(re.findall(pattern, text))
        print(f"  {'ok ' if not found else 'BAD'} {WORKER}: {what}: {found}")
        if found:
            problems.append(f"{WORKER} {what}: at the root its scope covers {' and '.join(others)} too")
    if problems:
        print(f"\nNOT changed: {len(problems)} problem(s)", file=sys.stderr)
        for problem in problems:
            print("  - " + problem, file=sys.stderr)
        sys.exit(1)
    # Only now: a version the rule does not fit leaves the file untouched
    worker.write_text(text, encoding="utf-8")
    print(f"{WORKER} keeps to the windows outside {' '.join(others)}")


if __name__ == "__main__":
    main()
