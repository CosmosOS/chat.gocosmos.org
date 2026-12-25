#!/usr/bin/env python3
"""Checks GET /link of the forum mirror (forum/forum.py), the lookup the
bridge's link conversion makes for forum posts (links.go), from the root of
the repository:

    python3 -I bridge/forum-link-test.py forum/forum.py [--serve]

Loads forum.py without starting the mirror, gives it a made-up state (the
guild of links_test.go: forum 400, post 401, messages 401 and 601) and asks
its real HTTP handler. Exit code 0 when every answer is the expected one.
With --serve it then keeps answering on the address it prints, so that the
bridge's own code can be run against the real handler (README.md, Tests).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

source_path = sys.argv[1]
serve = "--serve" in sys.argv[2:]

os.environ.update({"BRIDGE_AS_TOKEN": "as-token", "GUILD_ID": "100", "DISCORD_BOT_TOKEN": "x",
                   "ONBOARD_ADMIN_TOKEN": "x", "FORUM_CHANNELS": "400", "MATRIX_DOMAIN": "example.org"})
source = open(source_path, encoding="utf-8").read()
head, sep, tail = source.rpartition("\nmain()")
assert sep and not tail.strip(), "forum.py no longer ends with main()"
forum = {"__name__": "forum_under_test"}
exec(compile(head, source_path, "exec"), forum)

forum["S"].update({
    "forums": {"400": {"index": "!forumindex:example.org", "parent": "!space:example.org"},
               "450": {"parent": "!space:example.org"}},
    "posts": {"401": {"forum": "400", "room": "!post:example.org", "name": "DuckOS", "opening": "$opening"},
              "402": {"forum": "400", "room": "!bare:example.org", "name": "No opening yet"}},
    "d2e": {"401": "$opening", "601": "$reply"},
    "e2d": {"$opening": "401", "$reply": "601"},
})
forum["FORUM_INFO"]["400"] = {"name": "cosmos-help"}
# a free port instead of 8090
import socket
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    forum["API_PORT"] = probe.getsockname()[1]
forum["start_api"]()
base = f"http://127.0.0.1:{forum['API_PORT']}"
time.sleep(0.2)


def ask(path, token="as-token"):
    request = urllib.request.Request(base + path)
    if token is not None:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


post = {"guild": "100", "channel": "401", "room": "!post:example.org", "name": "📌 DuckOS"}
cases = [
    # the queries are the ones links.go sends (pinned in links_test.go)
    ("post", "/link?channel=401", 200, {**post, "event": "$opening"}),
    ("post, its own id as message", "/link?channel=401&message=401", 200, {**post, "event": "$opening"}),
    ("message of a post", "/link?channel=401&message=601", 200, {**post, "event": "$reply"}),
    ("unknown message of a post", "/link?channel=401&message=777", 404, None),
    ("post without an opening message", "/link?channel=402", 200,
     {"guild": "100", "channel": "402", "room": "!bare:example.org", "name": "📌 No opening yet"}),
    ("forum", "/link?channel=400", 200,
     {"guild": "100", "channel": "400", "room": "!forumindex:example.org", "name": "#cosmos-help"}),
    ("message of a forum channel", "/link?channel=400&message=601", 404, None),
    ("forum without an index room", "/link?channel=450", 404, None),
    ("unknown channel", "/link?channel=999", 404, None),
    ("nothing asked", "/link", 404, None),
    ("room of a post", "/link?room=%21post%3Aexample.org", 200, post),
    ("event of a post", "/link?event=%24reply&room=%21post%3Aexample.org", 200, {**post, "message": "601"}),
    ("unknown event of a post", "/link?event=%24other&room=%21post%3Aexample.org", 404, None),
    ("room of a forum", "/link?room=%21forumindex%3Aexample.org", 200,
     {"guild": "100", "channel": "400", "room": "!forumindex:example.org", "name": "#cosmos-help"}),
    ("event of a forum's room", "/link?event=%24reply&room=%21forumindex%3Aexample.org", 404, None),
    ("unknown room", "/link?room=%21nowhere%3Aexample.org", 404, None),
]
failed = 0
for name, path, code, expected in cases:
    got_code, got = ask(path)
    ok = got_code == code and (expected is None or got == expected)
    failed += not ok
    print("ok  " if ok else "FAIL", name, "" if ok else f"-> {got_code} {got}")
for name, token in (("no token", None), ("wrong token", "another"), ("empty token", ""),
                    ("token with a suffix", "as-token2")):
    got_code, got = ask("/link?channel=401", token)
    ok = got_code == 401 and "room" not in got
    failed += not ok
    print("ok  " if ok else "FAIL", "refused:", name, "" if ok else f"-> {got_code} {got}")
# The routes of the forum view still ask for a Matrix OpenID token, and
# /link is not one of them: Caddy sends /forum-api/ here, so from outside
# the stack the lookup does not exist, with the bridge's token or without.
# The path is compared as the server read it (Python's http.server itself
# turns slashes repeated at the start into one), and the bridge's token is
# never handed to Synapse as if it were a Matrix session.
shown_to_synapse = []
forum["openid_user"] = lambda token: shown_to_synapse.append(token)
outside = (("the bridge's token opens nothing else", "/forums"),
           ("no lookup through Caddy's prefix", "/forum-api/link?channel=401"),
           ("nor with a path parameter", "/link;x?channel=401"),
           ("nor with a trailing slash", "/link/?channel=401"),
           ("nor in upper case", "/LINK?channel=401"))
for name, path in outside:
    got_code, got = ask(path, "as-token")
    ok = got_code == 401 and "room" not in got
    failed += not ok
    print("ok  " if ok else "FAIL", name, "" if ok else f"-> {got_code} {got}")
ok = "as-token" not in shown_to_synapse
failed += not ok
print("ok  " if ok else "FAIL", "the bridge's token is not shown to Synapse")
ask("/forums", "a-matrix-openid-token")
ok = shown_to_synapse == ["a-matrix-openid-token"]
failed += not ok
print("ok  " if ok else "FAIL", "another token still is, for the forum view", "" if ok else f"-> {shown_to_synapse}")

print("FAILED" if failed else "ALL OK", f"({len(cases) + 4 + len(outside) + 2} checks)")
if failed:
    sys.exit(1)
if serve:
    print(f"SERVING {base}", flush=True)
    while True:
        time.sleep(60)
