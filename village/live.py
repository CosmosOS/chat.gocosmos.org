#!/usr/bin/env python3
"""The village's live server: where each member stands, told to the others.

    live.py             settings come from the environment (SETTINGS below)
    live.py --healthy   asks the server running with those settings whether
                        it is well: exit 0 when it is (the container's check)

The page (web/live.js) opens one WebSocket here. It says who it is with a
Matrix OpenID token, which the homeserver hands a member for exactly this:
to prove their name to another service, and nothing more. This server asks
the homeserver whose token it is and never sees the member's access token.

Then, in JSON, one object per message:

    page                                  server
    {t: hello, token, map, x, y, f}  ->
                                     <-   {t: welcome, you, rooms, speech, furniture, parcels, houses, paint}
                                     <-   {t: here, map, players: [{id, x, y, f}]}
    {t: move, x, y, f}               ->   others on the map: {t: move, id, x, y, f}
    {t: map, map, x, y, f}           ->   others: {t: leave, id} / {t: join, id, x, y, f}
                                     <-   {t: here, ...}, or {t: lost} when nobody stands there
                                     <-   {t: indoors, indoors: {map: [id]}}   outdoors: who is in the buildings, when
                                          they come if anybody is, and each time one of them goes in or out
    {t: said}                        ->   others on the map: {t: said, id}
    {t: speak, n, who, text}         ->
                                     <-   a binary message: n as four bytes, then a wav
                                     <-   or {t: spoken, n, error}
                                     <-   {t: manager}   this member may link rooms
    {t: choices, n}                  ->
                                     <-   {t: choices, n, rooms: [{room, name, under}]} or {t: choices, n, error}
    {t: link, n, map, room}          ->   everyone: {t: rooms, rooms}
                                     <-   {t: link, n} or {t: link, n, error}
    {t: furnish, n, map, do, ...}    ->   everyone: {t: furniture, map, put: [[id, key, x, y]], gone: [id]}
      do: place, key, x, y           <-   {t: furnish, n} or {t: furnish, n, error}
      do: move, id, x, y
      do: erase, id                       (furniture, in the welcome: all that was changed so far,
                                           {map: {put, gone}}, or null where nobody may furnish)
    {t: claim, n, id}                ->   everyone: {t: parcels, parcels: {id: whose}}
    {t: free, n, id}                      (the parcels somebody has, as in the welcome,
                                           where null stands for a village without any)
                                     <-   {t: claim, n} or {t: claim, n, error}, the same for free
    {t: build, n, id, look, x, y}    ->   everyone: {t: houses, houses: {parcel id: [look, x, y]}}
    {t: raze, n, id}                      (the houses that stand, as in the welcome, null as for the parcels)
                                     <-   {t: build, n} or {t: build, n, error}, the same for raze
      clear: true, once told         <-   {t: build, n, error: pieces, count, walls}
    {t: paint, n, map, do, key, at}  ->   everyone: {t: painted, map, ground: {key: at}, walls: {key: at}}
      do: ground, or walls                (what these tiles are now, "" for the ground as built and for
      key: which, null for the ground     no wall; in the welcome, all that was painted so far,
        as built, or for no wall          {map: {ground, walls}}, or null where nobody may paint)
      at: tiles, as short rows,      <-   {t: paint, n} or {t: paint, n, error}
        [x, y, how many, ...]
    {t: sit, n, map, id, at}         ->   others on the map: {t: move, id, x, y, f, s: [id, at]}
      id: a piece, or null to get up <-   {t: sit, n} or {t: sit, n, error}
                                     <-   {t: stand}     that seat is gone
    {t: use, map, id}                ->   others on the map: {t: used, id, piece}
      a piece that answers                everyone on the map: {t: says, map, piece, text, who}
                                          (who: in whose voice, for a piece that is heard too)
    {t: video, n, id}                ->
                                     <-   {t: video, n, title, picture} or {t: video, n, error}
    {t: music, n, do, ...}           ->   everyone: {t: music, music: {map, now, next}}
      do: add, id                    <-   {t: music, n} or {t: music, n, error}
      do: skip, k  /  do: drop, k         (now: {k, id, title, by, into, seconds} or null, next: [{k, id, title, by}],
    {t: music, do: length, k, seconds} ->  as in the welcome, where null stands for a village without music)
    {t: film, ...}                   ->   the same of the cinema: {t: film, film: {map, now, next, asked}}
                                          (asked: [how many of those who sit ask for the next one, how many it takes])
    {t: item, n, map, do, ...}       ->   everyone: {t: lying, map, put: [[id, thing, how many, x, y]], gone: [id], by, ms}
                                          ms: how long they slide there, blown by a storm
      do: take, id                   <-   {t: item, n} or {t: item, n, error}
      do: lay, key, many             <-   {t: bag, bag: {thing: how many}, on: {slot: thing}}
      do: lay, slot                       others on the map, when what they have on changed: {t: wears, id, on}
      do: wear, key                       (items, in the welcome: {lying: {map: [...]}, bag, on, soil, buried}, or null;
      do: bare, slot                       what somebody has on is also `w` where a player is told of by here and join)
      do: make, key                  <-   {t: item, n, got: {thing: how many}}, {} when nothing came of it
      do: use, key                        everyone: {t: soil, map, put: [[id, flower or null for a hole, x, y, watered]], gone}
      do: use, key, id: a piece           everyone there, them too: {t: did, id, do, key, piece, to: [[x, y]], got}, before all
                                          the rest, and for what takes a while when it begins, then {t: done, id, got}, no got
                                          when it came to nothing; {t: tells, id, text} for a book, {t: thrown, map, id: its
                                          heap, key, from, to, ms, by} for a ball
                                          for a while: `feels: {fast or small: seconds}` with the bag, {t: small, id, for}
                                          to the others there, `z` where a player is told of
                                     <-   {t: buried, at: [[map, x, y]]}   to whoever wears the hat that shows it
                                     <-   {t: body, food, hearts, done: {skill: how often}}   how they are, when it changed
                                          (body, in the welcome: the same, or null); everyone there, them too, when they
                                          get better at something: {t: level, id, skill, level}
                                          the others there, when they become a ghost or are no longer one: {t: ghost, id, is},
                                          and `g` where a player is told of
    {t: animal, n, map, id, do}      ->   others there, them too: {t: tended, id, animal, do, key, got, says}
      do: one of the deeds of its kind  <-   {t: animal, n, got} or {t: animal, n, error}
                                          everyone there: {t: animals, map, now, acts: {animal: [do, from, to, since, until]},
                                          fed: {animal: when}}   what they do instead of what the time says, in seconds
                                          (animals, in the welcome: the same for every map, or null)
                                     <-   {t: lost}      a move was not taken
                                     <-   {t: bye, why}  then the connection closes

A place, of a member or of a piece, is in tiles and by quarters of one: 26,
or 26.25. Houses, parcels, walls and the ground go by whole tiles.

Positions are kept in memory, per map, and nowhere else: a restart empties
the village until the pages come back, which they do by themselves. A page
that is left closes its connection, and its member is out at once. One that
goes silent without a word was put to sleep by a phone, or lost its network:
its member stays where they were for VILLAGE_AWAY seconds, then is out.

What a member may do is Valour's rule (VillagePresenceService), by quarters:
stand where nothing blocks under their feet, a box of half a tile (FEET), and
move up, down, left or right, a tile at a time at most, through places one can
stand on. What blocks is what scene.py works out (walk.json, written by
build.py): a wall or a building its whole tiles, a piece its base. A
move that is not taken is answered `lost`, and the page then says where it
is with `map`, which places a member anywhere one can stand. A hello
or a `map` may carry a number `n`, which its answer gives back: the page
then knows which of its questions an answer is to.

`said` carries no text: it tells the others that the member just wrote in
the map's room, so that their pages read it now. What is shown above a head
is always a message of the Matrix room, read from the homeserver.

Speech: a page asks for a line it shows to be said aloud, with the id of who
wrote it, and gets the sound: a wav the speech server makes (speech.py), in
the voice it gives that writer. The page reads the line in the room itself:
this server is only asked to say it, and says it to the page that asked. The
old tree speaks the same way, under the name its line came with. A sound is
kept for a while, since every page on a map asks for the same line.

Links: which Matrix room is said on a map. rooms.json says it for a village
nobody touched; a manager changes it from the page, and this server keeps
what they chose (VILLAGE_LINKS) and tells every page. A manager is whoever
may change what the community's space holds: the level `m.space.child` asks
for in the space's own power levels. An account of the village's own reads
them, a plain member of that space (VILLAGE_TOKEN): it is no server admin
and writes nothing. The rooms offered are those the homeserver shows that
account under the space, so one that is by invitation is never named to the
village, and an encrypted one, which the village cannot show, is left out.
Both are asked again at each link, never remembered from before.

Furniture: any member may place, move and remove it, on the map they stand
on. The rules are Valour's (VillageWorldService.EditMapAsync): a piece of the
catalog, on the map, over nothing that stands there, a lamp on a desk, a rug
under anything but another rug, and never where somebody is. It is held to
them by its base, what it stands on: its picture may hang over a wall or over
the next piece. What goes on a desk stays on the whole of the desk's ground. Two
are added, since anyone may: a piece blocks none of the tiles the engine
puts a member on, and the door of every house can still be walked to. What
members changed is kept over the world as built (VILLAGE_FURNITURE), written
before anybody is told, and each change is noted beside it with who made it
(the same name, .log). Who is banned from the community's space may walk and
not furnish: it is how a manager stops someone. A guest has no connection
here, and reads the same with a plain GET of this address and ?furniture.

Parcels: a member claims one that nobody has, one each, and gives it back
when they like. On a parcel only whoever has it places furniture, moves it or
removes it; on one nobody has, nothing is placed, and what was left there is
anyone's to take away. Around it everything is as elsewhere, but for a piece
that would leave no way to the front of a parcel, which is refused as one
before a door is. A manager (below) can free a parcel for its member. Whose
they are is kept as the furniture is (VILLAGE_PARCELS and its .log). A guest
reads which are taken, and not by whom.

Houses: whoever has a parcel builds one house on it, of those houses.py lists,
anywhere on it but where it would hide the road. The pieces on its ground, and
those of the parcel its picture would hide, go with it, once the member said
so. Nobody is built over: the one who builds is put before the door, for
anyone else it is refused, and so is a door one could not walk to. Whoever has
the parcel takes the house down, or a manager; those inside are then before
its door. The room inside is a map of its own, one to a parcel: only whoever
has the parcel furnishes it, on one nobody has nobody does, and everyone walks
in. It is there while a house stands, and what is in it is kept with the rest
of the furniture, whatever becomes of the house. A parcel given back keeps its
house, for whoever claims it next. Which stand is kept as the parcels are
(VILLAGE_HOUSES and its .log).

Paint: the ground of a tile, and its wall. Whoever has a parcel paints it and
the room inside its house; a manager everything else, the world's buildings
included, and nobody a parcel nobody has. Every ground can be walked on. A
wall blocks its tile and is held to what a piece is: none on somebody, on a
piece (a rug apart), on a building or before a door, and none that would leave
no way to one, shut whoever comes in near the entry, or shut somebody else in.
The outer walls of a room change their style and stay. A house
built over walls takes their place as it does for the pieces. Only what was
chosen is kept, over the world as built (VILLAGE_PAINT and its .log): which
picture that makes, where two grounds or two walls meet, is the page's to say.

Seats: a member sits on a piece that has room for one (scene.py, SEATS) from
a tile beside it, one member to a place. They keep that tile, and nobody is
stopped by them: a step from it takes them off the seat. Wherever a player
is told of, `s` is the piece they sit on and the place on it. A piece
somebody sits on is neither moved nor removed. What one does with the other
pieces (ACTS) is told to those on the map and kept nowhere: the page has the
words, the server only says who and with what.

Videos: for a YouTube link in a room, a page asks for the title of the video
and its small picture (a JPEG, in base64), by the video's id. This server
asks YouTube, so that YouTube learns that a video is shown here and not to
whom, and keeps the answer for a while. The two addresses it asks are those
of the settings, with nothing of a member's in them but that id.

Music: one map is a club (VILLAGE_MUSIC), where the same YouTube video plays
for everyone. This server plays nothing: it keeps which video it is, when it
began, and those that come after, and each page plays it from where it is by
now, `into` milliseconds. Any member who stands there adds one, goes on to
the next or takes one off, whoever added it; who is banned from the space
does not. How long a video is, YouTube tells whoever plays it and not this
server: the first page that hears says so (`length`, 0 for a live one), and
the next one begins when it is over. What a page says there could end a
video early, which anyone may do by going on to the next. When nobody says,
nobody listens, and it is given ten minutes. The list is kept in a file, so
that a restart does not stop the music, and losing it is no harm: a file that
cannot be read or written is said in the log and stops nothing. A guest
reads it with a plain GET of this address and ?music, without who added what.

Film: another map is a cinema (VILLAGE_FILM), with a list of its own, kept the
same way. People sit there for an hour or two, so that nobody ends a film for
the others by themselves: who added it goes on to the next, or a manager
(above), or half of those who sit there, each asking for it. Who stands does
not count, nor who got up after asking. One that waits is taken off by who
added it, or by a manager. How long it is counts once who added it said so, or
half of those who sit: until then a film has ten minutes at least, and the
longest that was said if that is more. None plays more than six hours.

Things: small ones lie about (items.py), which a member picks up from beside
them, into a bag that holds so many kinds and so many of each. From there they
hold one in the hand, wear one on the head and one on the face, or lay some
down before them, for anybody to pick up: what lies about is nobody's. Those
that lay there by themselves lie somewhere else ten minutes after they were
picked up. A thing blocks nobody and is no furniture. Whoever is banned from
the space picks up and lays down nothing. So that the ground stays clear, one
member has forty heaps lying about at most, and a map three hundred. What lay
where a house is built goes before its door. In a storm what lies outdoors
slides with the wind, a gust at a time, until something is in its way: the
weather is worked out from the time, as the pages do. The bags, what everyone has on,
what lies about and what is in the ground are kept in one file (VILLAGE_ITEMS), written before
anybody is told, so that a thing is never both in a bag and on the ground;
its .log has who picked up, laid down and used what. A guest sees what lies about.

What one does with them (items.py, DEEDS) is decided here, chance included:
the page asks, and is told what came of it. Food is used up and its member
walks faster for a minute, or is small. How fast one walks is the page's to
do, as it always was, within the budget of steps every page has. A shovel
opens a hole in soft ground, on one's own parcel or on none, where a third of
the time there is something, and always what is buried there: keys, which
only a hat shows. A key opens the mushroom house, for a hat or glasses. A
flower is planted, waits for water, and five minutes later lies there as
three. A fish or a grill takes a few seconds, which a step ends. A ball
flies before its member, to somebody who stands there when there is one, and
goes to whoever is where it lands with a free hand. Holes, and what one
feels, are kept nowhere: a restart ends them.

Body (body.py): a member walks, digs and fishes on what they ate. With
nothing left in their stomach each point of effort takes half a heart. With
none left they are a ghost: they walk, talk, pick up and eat, and neither dig,
fish nor grill until a meal, which gives them a heart. Half fed or more, the
hearts come back with time, whether they are there or not. What one does is
counted, and makes one a little better at it. All of it is said to its member
alone, but for a level somebody reaches, and that they are a ghost, which
whoever is there sees.
It is kept in a file of its own (VILLAGE_BODY), written a few seconds after a
change: a crash loses those seconds and nothing one carries. Without that file
the skills are counted from the journal of the things. As with how fast one
walks, that one no longer sprints is the page's to do.

Animals (animals.py): where each is follows from the time, and the pages work
it out as this server does, so that nothing is said of it. What is said is
what members change: one leaves when a stranger walks up to it, comes for what
somebody holds, eats, or is gone for a while. When each last ate and who fed
it is kept (VILLAGE_ANIMALS): one fed often enough by a member no longer minds
them. The rest is kept nowhere. One that finds its way (the cat) walks after
whoever holds what it likes, around what stands in between, and home after.

One member, one connection: a second one takes the place of the first.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import asyncio
import base64
import collections
import collections.abc
import hashlib
import heapq
import html
import http.client
import itertools
import json
import math
import os
import pathlib
import random
import re
import signal
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SETTINGS = {
    "VILLAGE_LISTEN": "0.0.0.0:8081",
    # The path Caddy sends here, as it is
    "VILLAGE_PATH": "/village/live",
    # The sites whose pages may connect, separated by commas
    "VILLAGE_ORIGINS": "https://chat.gocosmos.org",
    # The homeserver, by its name in the stack, and the accounts it answers for
    "VILLAGE_SYNAPSE": "http://synapse:8008",
    "VILLAGE_SERVER_NAME": "gocosmos.org",
    "VILLAGE_WALK": "/srv/village/walk.json",
    "VILLAGE_ROOMS": "/srv/village/rooms.json",
    "VILLAGE_ID": "/village.id",
    # The speech server (speech.py), by its name in the stack. Empty: no
    # line is said aloud
    "VILLAGE_SPEECH": "http://village-speech:8082",
    # Links. The space whose power levels say who may change them, the access
    # token of the account that reads it (scripts/setup-village.sh), and the
    # file they are kept in. Without the token nobody may change any
    "VILLAGE_SPACE": "!qBXLlZPmvJwemdrrBn:gocosmos.org",
    "VILLAGE_TOKEN": "",
    "VILLAGE_LINKS": "/data/links.json",
    # What members changed of the furniture
    "VILLAGE_FURNITURE": "/data/furniture.json",
    # Whose the parcels are
    "VILLAGE_PARCELS": "/data/parcels.json",
    # The houses they built there
    "VILLAGE_HOUSES": "/data/houses.json",
    # What they painted, the ground and the walls
    "VILLAGE_PAINT": "/data/paint.json",
    # What members carry, and what lies about
    "VILLAGE_ITEMS": "/data/items.json",
    # What they ate, their hearts, and what they are good at
    "VILLAGE_BODY": "/data/body.json",
    # When the animals ate, and who fed them
    "VILLAGE_ANIMALS": "/data/animals.json",
    # Where YouTube says the title of a video, and where its pictures are.
    # One of them empty: nothing is asked, and a video shows without either
    "VILLAGE_YOUTUBE": "https://www.youtube.com",
    "VILLAGE_YOUTUBE_PICTURES": "https://i.ytimg.com",
    # The map where music plays, the inside of the Studio, and the file its
    # list is kept in. No map: there is no music
    "VILLAGE_MUSIC": "5",
    "VILLAGE_MUSIC_KEPT": "/data/music.json",
    # The same for the film, inside the cinema (cinema.py)
    "VILLAGE_FILM": "6",
    "VILLAGE_FILM_KEPT": "/data/film.json",
    # How long a member whose page went silent is still where they were, in
    # seconds: a phone puts a page to sleep when another app is in front
    "VILLAGE_AWAY": "600",
}

GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"     # RFC 6455
TEXT, BINARY, CLOSE, PING, PONG = 1, 2, 8, 9, 10
FRAME_BYTES = 2048          # the longest message a page sends is a hello
HEAD_BYTES = 8192
HEAD_SECONDS = 10
HELLO_SECONDS = 10
PING_SECONDS = 25
SILENT_SECONDS = 70         # no frame for that long: the page is gone
BACKLOG_BYTES = 1 << 18     # a page that does not read is dropped
CONNECTIONS = 400
WAITING = 60                # connections that have not said who they are
ASKING = 8                  # questions to the homeserver at once
SOUND_BYTES = 1 << 20       # the longest sound taken from the speech server
SOUNDS_BYTES = 8 << 20      # sounds kept, the oldest dropped first
SOUNDS = 512
SOUND_SECONDS = 30          # for a page to take a sound it asked for
SAYING = 4                  # questions to the speech server at once
HANDING = 16                # sounds on their way to pages at once
WAITING_SOUNDS = 4          # lines one page may be waiting for
LEVELS_SECONDS = 60         # the space's levels, as told to a member who comes in
ANSWER_BYTES = 1 << 16      # the longest answer read from the homeserver
PAGE_BYTES = 1 << 20        # and the longest page of a space's rooms
SPACE_PAGES = 20            # pages of fifty rooms, the most the homeserver gives at once
SPACE_DEPTH = 4             # spaces inside spaces
PIECES = 400                # pieces of furniture on one map, those on parcels left out
PARCEL_PIECES = 100         # and on one parcel: what fills the rest takes no room from it
STROKE = 4096               # tiles painted at once
ROWS = 150                  # and the short rows they are told in: a message holds no more
JOURNAL_BYTES = 4 << 20     # then a new one is begun, and the one before is kept
BANNED_SECONDS = 60         # how long the space's word on one member is good for
STILL_BYTES = 1 << 16       # the largest picture of a video, 320 by 180: most have 10 to 25 kB
VIDEOS = 128                # videos kept, the oldest dropped first
VIDEO_SECONDS = 6 * 3600    # how long what YouTube said of one is good for
NO_VIDEO_SECONDS = 600      # that there is none to show
RETRY_SECONDS = 60          # and that it did not answer
TRACKS = 30                 # videos waiting for their turn in the club
UNSAID_SECONDS = 600        # how long one plays when no page said how long it is
TRACK_SECONDS = 6 * 3600    # and the longest, a live one too
TRACK_REST = 1.5            # after its end: the pages are a little behind
REACH = 1.5                 # how far one picks a thing up from, in tiles across and down together
LAID = 40                   # heaps one member may have lying about, with the flowers they planted
HEAPS = 300                 # and those of all members on one map
AGAIN_SECONDS = 600         # before what was picked up where it lay by itself lies somewhere again
GROW_SECONDS = 10           # how often that is looked at, and what grows
AT_HAND = 3                 # how far from a fire or a fountain one uses it, as any piece
HOLES = 20                  # holes one member may have open
HOLE_SECONDS = 600          # before a hole is filled up
TREASURE = 1.25             # how near one digs to find what is buried there
WATERED = 2                 # how far a bucket of water goes
RIPE_SECONDS = 300          # from the water to the flowers
BLOOM = 3                   # how many there are then
WITHER_SECONDS = 24 * 3600  # how long a flower waits for water
THROW, PASS = 6, 7          # how far a ball goes, and how far somebody may stand to have it thrown to them
FLIGHT_SECONDS = 0.7        # how long it flies
CATCH = 1.25                # how near where it lands one catches it
BODY_SECONDS = 5            # how often the hearts that came back are looked at, and how members are is written
GUST_SECONDS = 6            # between two gusts of a storm
BLOWN = 0.45                # how many of the things outdoors one gust moves
SLIDE = 0.5, 1.5            # how far, in tiles
SLIDE_SECONDS = 1.4         # how long a thing slides
SETTLED = 3                 # and how long one just laid down, or thrown, is left alone (seconds)
# The weather, which web/sky.js works out from the time as `weather_of` does here
SPELL_SECONDS, TURN_SECONDS, DAY_SPELLS, STORMS, RAINS = 15 * 60, 75, 96, 0.08, 0.17
FAIR, RAIN, STORM = 0, 1, 2
DAY_SECONDS = 100 * 60       # a day of the village
HEED_SECONDS = 0.25         # how often the animals look at who is there
FOLLOW_SECONDS = 0.6        # one that walks behind somebody is so long from where they stand: it runs when they are far, and walks up to them
STANDS_SECONDS = 2          # and it stays there so long after that, for the live server to say where it goes next
RUG, FLOOR, SURFACE = -10, 0, 5     # the depth of a piece: under all, standing, on a desk
QUARTERS = 4                # a member and a piece stand by quarters of a tile
STEPS = tuple((dx / 2, dy / 2) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)   # those of an animal that finds its way
FEET = 1                    # the feet of a member: two quarters by two, the first one from their place (scene.py)

TOKEN = re.compile(r"[A-Za-z0-9._~+/=-]{1,512}")
USER_ID = re.compile(r"@[^\s:]+:[^\s]+")
# From room version 12 on, a room's id names no server
ROOM_ID = re.compile(r"![^\s:]{1,200}(?::[^\s]{1,200})?")

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def chance(n, salt):
    """A number from 0 to 1, always the same for the same two (web/sky.js)."""
    every = 0xFFFFFFFF
    h = (n * 0x9E3779B1 ^ (salt + 1) * 0x85EBCA77) & every
    h = (h ^ h >> 15) * 0x2C1B3C6D & every
    h = (h ^ h >> 12) * 0x297A2D39 & every
    return (h ^ h >> 15) / 4294967296


def weather_of(spell):
    """The weather of a spell, by its number since 1970, as the pages have it:
    it rains before a storm, and after it."""
    def own(n):
        drawn = chance(n, 1)
        return STORM if drawn < STORMS else RAIN if drawn < STORMS + RAINS else FAIR
    return RAIN if own(spell) == FAIR and STORM in (own(spell - 1), own(spell + 1)) else own(spell)


def side_of(spell):
    """Where the wind goes during a spell, 1 to the right, -1 to the left: it
    does not turn while the bad weather lasts, and turns after each storm. The
    first of a day is drawn."""
    while weather_of(spell) != FAIR and weather_of(spell - 1) != FAIR:
        spell -= 1
    day = spell // DAY_SPELLS
    side, stormy = -1 if chance(day, 2) < 0.5 else 1, False
    for n in range(day * DAY_SPELLS, spell):
        weather = weather_of(n)
        stormy = stormy or weather == STORM
        if weather == FAIR and stormy:
            side, stormy = -side, False
    return side


def storm(now):
    """Where a storm blows at that moment (seconds), or 0 when there is none,
    or none yet: it takes a while to rise."""
    spell = int(now // SPELL_SECONDS)
    if weather_of(spell) != STORM or weather_of(spell - 1) != STORM and now % SPELL_SECONDS < TURN_SECONDS:
        return 0
    return side_of(spell)


class Gone(Exception):
    """The connection ends: a close code, and what the page is told first."""

    def __init__(self, code=1000, why=""):
        super().__init__(why)
        self.code, self.why = code, why


class Budget:
    """So many at once, then so many a second."""

    def __init__(self, burst, rate):
        self.burst, self.rate, self.left, self.at = burst, rate, float(burst), time.monotonic()

    def take(self, cost=1):
        now = time.monotonic()
        self.left = min(self.burst, self.left + (now - self.at) * self.rate)
        self.at = now
        if self.left < cost:
            return False
        self.left -= cost
        return True


class Voices:
    """What some pieces answer (sayings.py, in walk.json). Each list is gone
    through in an order drawn anew each time, so none of it is heard twice
    before all of it was. A piece that has just spoken is left alone for HOLD
    seconds: two who ask together read the same line, and have time to."""

    HOLD = 3

    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            said = json.load(f).get("sayings") or {"lines": {}, "pieces": {}}
        self.lines, self.pieces = said["lines"], said["pieces"]
        self.aloud = said.get("aloud", {})                  # the lists said aloud too -> who speaks
        self.left = {name: [] for name in self.lines}       # still to be said, the next one at the end
        self.told = {name: None for name in self.lines}     # the last one said
        self.spoke = {}                                     # (map id, piece id) -> when

    def line(self, map_id, piece_id, key):
        """What that piece says now, or None."""
        name, now = self.pieces.get(key), time.monotonic()
        self.spoke = {piece: at for piece, at in self.spoke.items() if now - at < self.HOLD}
        if name is None or (map_id, piece_id) in self.spoke:
            return None
        self.spoke[map_id, piece_id] = now
        return self.next(name)

    def who(self, key):
        """In whose voice that piece is heard, or None for one that is only read."""
        return self.aloud.get(self.pieces.get(key))

    def next(self, name):
        """The next line of a list, for a piece or for whoever reads it aloud."""
        left = self.left[name]
        if not left:
            left += random.sample(self.lines[name], len(self.lines[name]))
            if left[-1] == self.told[name]:
                left.reverse()
        self.told[name] = left.pop()
        return self.told[name]


def setting(name):
    return os.environ.get(name, SETTINGS[name])


def load_world(path):
    """walk.json: map id -> (width, height, the quarters of tiles that block):
    all of them on a barred one, where nobody goes."""
    with open(path, encoding="utf-8") as f:
        walk = json.load(f)
    world = {}
    for map_id, m in walk["maps"].items():
        rows = m["rows"]
        if len(rows) != m["height"] or any(len(row) != m["width"] for row in rows):
            raise ValueError(f"map {map_id}: its rows are not {m['width']} by {m['height']}")
        blocked = Blocked.tiles(["#" * m["width"]] * m["height"] if m.get("barred") is True else rows)
        world[str(map_id)] = (m["width"], m["height"], blocked)
    if not world:
        raise ValueError("no map")
    return world


def load_rooms(path, world):
    """rooms.json: map id -> the Matrix room said there. A file that is not
    there means no rooms; an entry for a map the world does not have, or
    that names no room, stops the server."""
    try:
        with open(path, encoding="utf-8") as f:
            listed = json.load(f)
    except FileNotFoundError:
        return {}
    rooms = {}
    for map_id, entry in listed.get("maps", {}).items():
        room = entry.get("room") if isinstance(entry, dict) else None
        if map_id not in world or not isinstance(room, str) or not ROOM_ID.fullmatch(room):
            raise ValueError(f"rooms: {map_id!r} is not a map with a room")
        rooms[map_id] = {"room": room, "name": str(entry.get("name") or "")[:80]}
    return rooms


def load_links(path, world):
    """What managers chose: map id -> {"room", "name"}, or None for no room.
    No file means nobody chose anything. A file that cannot be read stops the
    server, rather than start without what is in it and write over it. A map
    the world no longer has is left out, and forgotten at the next change."""
    try:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)["links"]
    except FileNotFoundError:
        return {}
    links = {}
    for map_id, entry in kept.items():
        room = entry["room"]
        if room is not None and (not isinstance(room, str) or not ROOM_ID.fullmatch(room)):
            raise ValueError(f"links: {map_id!r} is not a map with a room")
        if map_id in world:
            links[map_id] = {**entry, "name": str(entry.get("name") or "")[:80]}
    return links


def save(path, content):
    """Whole or not at all: written beside the file, then put in its place."""
    beside = path + ".new"
    with open(beside, "w", encoding="utf-8") as f:
        json.dump(content, f, indent=1, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(beside, path)


def save_links(path, links):
    save(path, {"about": "The rooms managers linked to the maps of the village, over rooms.json (live.py)", "links": links})


Piece = collections.namedtuple("Piece", "key x y solid")


class Ground:
    """What one map gives to furnishing (walk.json, written by scene.walk)."""

    def __init__(self, m):
        self.width, self.height = m["width"], m["height"]
        self.fixed = Blocked.tiles(m["fixed"])
        self.taken = [tuple(rect) for rect in m["taken"]]
        self.walls = {(x, y): style for x, y, style in m["walls"]}
        # Those around a room: outdoors none was built
        self.outer = frozenset((x, y) for x, y in self.walls if x in (0, self.width - 1) or y in (0, self.height - 1))
        self.clear = frozenset(tuple(tile) for tile in m["clear"])
        self.kept = quarters_of(self.clear)
        self.spawn = tuple(m["clear"][0])
        self.doors = [tuple(door) for door in m["doors"]]
        self.parcels = {parcel_id: tuple(rect) for parcel_id, rect in m.get("parcels", {}).items()}
        self.pieces = {piece_id: Piece(*piece) for piece_id, piece in m["pieces"].items()}
        self.rooted = frozenset(m.get("rooted", []))    # those nobody moves: the forest's
        self.closed = m.get("closed") is True            # nobody furnishes nor paints it: the dungeon of the castle
        self.barred = m.get("barred") is True            # nor goes there, while there is a barrier on the way to it
        self.past = frozenset(m.get("past", []))        # those of the rooted that are past that barrier: shut in by nobody


def overlap(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def quarter(value):
    """A place along one side of a map, by quarters of a tile, or None for
    what is not one. A whole number is given back as one."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not abs(value) <= 100000 or value * QUARTERS % 1:
        return None
    return value if value % 1 else int(value)


def quarters_of(tiles):
    """Those tiles, by their quarters."""
    return frozenset((QUARTERS * x + dx, QUARTERS * y + dy) for x, y in tiles for dx in range(QUARTERS) for dy in range(QUARTERS))


def quartered(x, y, w, h):
    """A box in tiles, in quarters."""
    return int(QUARTERS * x), int(QUARTERS * y), int(QUARTERS * w), int(QUARTERS * h)


def feet(x, y):
    """The quarters under the feet of whoever stands at that place."""
    left, top = int(QUARTERS * x) + FEET, int(QUARTERS * y) + FEET
    return {(left, top), (left + 1, top), (left, top + 1), (left + 1, top + 1)}


class Blocked(collections.abc.Set):
    """The quarters of a map that block, as (x, y): a whole number for each
    row, a bit for each quarter. The forest alone has 90,000 that never
    change, and each change of the furniture asks for the whole again: so
    kept, adding a chair to them does not go through them one by one."""

    def __init__(self, rows):
        self.rows = rows

    @classmethod
    def tiles(cls, rows):
        """Of the rows of a map by whole tiles, "." for one that is free."""
        return cls([sum((1 << QUARTERS) - 1 << QUARTERS * x for x, cell in enumerate(row) if cell != ".") for row in rows for _ in range(QUARTERS)])

    def but(self, more, less):
        """The same with those too, and then without those. What is off the map is left out."""
        rows = list(self.rows)
        for x, y in more:
            if x >= 0 and 0 <= y < len(rows):
                rows[y] |= 1 << x
        for x, y in less:
            rows[y] &= ~(1 << x)
        return Blocked(rows)

    @classmethod
    def _from_iterable(cls, quarters):
        """What is left when one takes some away, or keeps those of another set: a plain one."""
        return frozenset(quarters)

    def __contains__(self, quarter):
        x, y = quarter
        return x >= 0 and 0 <= y < len(self.rows) and bool(self.rows[y] >> x & 1)

    def __iter__(self):
        return ((x, y) for y, row in enumerate(self.rows) for x in range(row.bit_length()) if row >> x & 1)

    def __len__(self):
        return sum(row.bit_count() for row in self.rows)


class Places:
    """Places of a map, as those one can walk to: a whole number for each row
    of quarters, a bit for each place, that of the first quarter under the
    feet of whoever stands there. A map has up to 84,000 of them, gone through
    twice at each change of its furniture, while everybody waits: by rows it
    takes a few milliseconds, one place at a time a third of a second."""

    def __init__(self, rows):
        self.rows = rows

    @classmethod
    def free(cls, width, height, blocked):
        """Where one can stand."""
        full = (1 << QUARTERS * width) - 1
        # Two quarters side by side, then two rows of them
        pairs = [(full & ~row) & ((full & ~row) >> 1) for row in blocked.rows]
        return cls([a & b for a, b in zip(pairs, pairs[1:])] + [0])

    def reached(self, x, y):
        """Those one can walk to from there, up, down, left and right."""
        left, top = int(QUARTERS * x) + FEET, int(QUARTERS * y) + FEET
        seen = [0] * len(self.rows)
        seen[top] = along(self.rows[top] & 1 << left, self.rows[top])
        order, more = range(len(seen)), True
        while more:
            more = False
            for rows in (order, reversed(order)):
                before = 0
                for n in rows:
                    new = before & self.rows[n] & ~seen[n]
                    if new:
                        seen[n] = along(seen[n] | new, self.rows[n])
                        more = True
                    before = seen[n]
        return Places(seen)

    def has(self, x, y):
        left, top = int(QUARTERS * x) + FEET, int(QUARTERS * y) + FEET
        return bool(self.rows[top] >> left & 1)

    def near(self, x, y, w, h):
        """Whether there is one on those tiles: the middle of the feet is."""
        left, top, many, down = quartered(x, y, w, h)
        first = left - 1
        mask = (1 << many) - 1 << first if first >= 0 else (1 << many + first) - 1
        return any(row & mask for row in self.rows[max(0, top - 1):top + down - 1])

    def __len__(self):
        return sum(row.bit_count() for row in self.rows)


def along(some, row):
    """Those places, and all one walks to from them along their row."""
    # Added to the row, the first of a run carries to its end
    some |= (row + some ^ row) & row
    far, step = row, 1
    while step < row.bit_length():
        some |= far & some >> step
        far &= far >> step
        step *= 2
    return some


def note(journal, line):
    """Beside a file that is kept, one line a change: what to read, and to
    undo by hand. The change itself is kept already: a journal that cannot be
    written does not refuse it."""
    try:
        if os.path.exists(journal) and os.path.getsize(journal) > JOURNAL_BYTES:
            os.replace(journal, journal + ".1")
        with open(journal, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n")
    except OSError as error:
        print(f"{os.path.basename(journal)}: not noted: {type(error).__name__}: {error}", flush=True)


def rows_of(tiles):
    """Tiles as short rows, [x, y, how many, x, y, how many...]."""
    rows = []
    for x, y in sorted(tiles, key=lambda tile: (tile[1], tile[0])):
        if rows and rows[-2] == y and rows[-3] + rows[-1] == x:
            rows[-1] += 1
        else:
            rows += [x, y, 1]
    return rows


def tiles_of(rows):
    """The tiles of such rows, or None for what is not that."""
    if not isinstance(rows, list) or not rows or len(rows) % 3 or any(not isinstance(v, int) or isinstance(v, bool) for v in rows):
        return None
    if any(not 1 <= many <= 1000 for many in rows[2::3]):
        return None
    return {(x + dx, y) for x, y, many in zip(rows[::3], rows[1::3], rows[2::3]) for dx in range(many)}


class Paint:
    """What members painted over the world as built: map id -> tile -> a
    ground, and map id -> tile -> the style of a wall, None for one that was
    built and is gone. `said` is which there are (walk.json), `maps` the
    grounds of the maps (Ground), by their id."""

    def __init__(self, said, maps, kept_in):
        self.on = bool(said and kept_in)
        self.known = {"ground": frozenset(said["grounds"]), "walls": frozenset(said["walls"])} if said else {}
        self.maps, self.path = maps, kept_in
        self.changed = {"ground": {}, "walls": {}}

    def load(self):
        """As the parcels: no file means nobody painted, one that cannot be
        read stops the server, and a tile or a ground this world no longer
        has is left out, and forgotten at the next change."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)["maps"]
        except FileNotFoundError:
            return
        left = 0
        for map_id, painted in kept.items():
            for do in self.changed:
                for key, rows in painted[do].items():
                    tiles = tiles_of(rows)
                    if tiles is None:
                        raise ValueError(f"paint: map {map_id}: {key or 'nothing'} is on no tiles")
                    m = self.maps.get(map_id)
                    for x, y in tiles:
                        there = m and 0 <= x < m.width and 0 <= y < m.height
                        if there and (key in self.known[do] or (do == "walls" and not key and (x, y) in m.walls)):
                            self.changed[do].setdefault(map_id, {})[(x, y)] = key or None
                        else:
                            left += 1
        if left:
            print(f"paint: {left} tiles left out, this world has no place for them", flush=True)

    def walls(self, map_id):
        """The walls that stand on that map: tile -> style."""
        return {tile: style for tile, style in {**self.maps[map_id].walls, **self.changed["walls"].get(map_id, {})}.items() if style}

    def now(self, do, map_id, tiles):
        """What those tiles are: key -> rows, "" for the ground as built and
        for no wall."""
        there = self.walls(map_id) if do == "walls" else self.changed[do].get(map_id, {})
        return self.grouped({tile: there.get(tile) for tile in tiles})

    @staticmethod
    def grouped(tiles):
        by_key = {}
        for tile, key in tiles.items():
            by_key.setdefault(key or "", []).append(tile)
        return {key: rows_of(there) for key, there in sorted(by_key.items())}

    def keep(self, do, map_id, tiles, key, by, whatever=False):
        """Paints those tiles, or takes the paint away with None: OSError when
        it could not be written, and nothing changed. `whatever`: it is done
        all the same, for walls a house that is kept already stands on."""
        was, there = self.now(do, map_id, tiles), dict(self.changed[do].get(map_id, {}))
        for tile in tiles:
            # As it was built: nothing to keep
            if key == (self.maps[map_id].walls.get(tile) if do == "walls" else None):
                there.pop(tile, None)
            else:
                there[tile] = key
        changed = {**self.changed, do: {**self.changed[do], map_id: there}}
        try:
            save(self.path, {"about": "What members painted of the village, over the world as built (live.py)", "maps": self.told(changed)})
        except OSError as error:
            if not whatever:
                raise
            print(f"paint: not kept: {type(error).__name__}: {error}", flush=True)
        note(self.path.removesuffix(".json") + ".log", {
            "at": int(time.time()), "by": by, "map": map_id, "do": do, "key": key, "tiles": rows_of(tiles), "was": was})
        self.changed = changed

    def told(self, changed=None):
        """All that was painted, for a page that has the world as built."""
        changed = changed or self.changed
        return {map_id: {do: self.grouped(changed[do].get(map_id, {})) for do in changed}
                for map_id in sorted({map_id for there in changed.values() for map_id, tiles in there.items() if tiles})}

    @property
    def count(self):
        return sum(len(tiles) for there in self.changed.values() for tiles in there.values())


class Parcels:
    """Whose the parcels are: parcel id -> {"by", "at"}, for those somebody has."""

    def __init__(self, known, kept_in):
        self.known, self.path, self.whose = frozenset(known), kept_in, {}
        if self.known:
            self.load()

    def load(self):
        """As the links: no file means nobody claimed any, one that cannot be
        read stops the server, and a parcel the world no longer has is left
        out, and forgotten at the next change."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)["parcels"]
        except FileNotFoundError:
            return
        for parcel_id, entry in kept.items():
            if not isinstance(entry["by"], str) or not USER_ID.fullmatch(entry["by"]):
                raise ValueError(f"parcels: {parcel_id!r} is nobody's")
            if parcel_id in self.known:
                self.whose[parcel_id] = entry
        if len(self.whose) != len(kept):
            print(f"parcels: {len(kept) - len(self.whose)} left out, this world does not have them", flush=True)

    def owner(self, parcel_id):
        return self.whose[parcel_id]["by"] if parcel_id in self.whose else None

    def of(self, user):
        """The parcel that member has, or None."""
        return next((parcel_id for parcel_id, entry in self.whose.items() if entry["by"] == user), None)

    def keep(self, parcel_id, user, by):
        """Gives a parcel to that member, or to nobody with None, as `by`
        asked: OSError when it could not be written, and nothing changed."""
        was, now = self.owner(parcel_id), int(time.time())
        whose = {other: entry for other, entry in self.whose.items() if other != parcel_id}
        if user:
            whose[parcel_id] = {"by": user, "at": now}
        save(self.path, {"about": "Whose the parcels of the village are (live.py)", "parcels": whose})
        note(self.path.removesuffix(".json") + ".log", {"at": now, "by": by, "parcel": parcel_id, "was": was, "is": user})
        self.whose = whose

    def told(self):
        return {parcel_id: entry["by"] for parcel_id, entry in self.whose.items()}


class Houses:
    """The houses members built: parcel id -> {"look", "x", "y", "by", "at"},
    for the parcels that have one. `said` is what houses.py worked out of them
    (walk.json), `rects` the ground of each parcel."""

    def __init__(self, said, rects, kept_in):
        self.looks, self.parcels, self.rects = said["looks"], said["parcels"], rects
        self.rooms = {parcel["inside"]: parcel_id for parcel_id, parcel in self.parcels.items()}    # map id -> its parcel
        self.path, self.built = kept_in, {}

    def load(self):
        """As the parcels: no file means none was built, one that cannot be
        read stops the server, and a house this world has no place for is left
        out, and forgotten at the next change."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)["houses"]
        except FileNotFoundError:
            return
        for parcel_id, house in kept.items():
            if self.has_place(parcel_id, house["look"], int(house["x"]), int(house["y"])):
                self.built[parcel_id] = house
        if len(self.built) != len(kept):
            print(f"houses: {len(kept) - len(self.built)} left out, this world has no place for them", flush=True)

    def has_place(self, parcel_id, look, x, y):
        """Whether that house is whole on that parcel, and hides no road."""
        if parcel_id not in self.parcels or look not in self.looks:
            return False
        (px, py, pw, ph), size = self.rects[parcel_id], self.looks[look]
        first = max(py, self.parcels[parcel_id]["top"] + size["tall"] - size["h"])
        return x == int(x) and y == int(y) and px <= x <= px + pw - size["w"] and first <= y <= py + ph - size["h"]

    def cells(self, house, name):
        """Its tiles of that name ("solid", "doors"), on the map."""
        return {(house["x"] + dx, house["y"] + dy) for dx, dy in self.looks[house["look"]][name]}

    def tile(self, house, name):
        dx, dy = self.looks[house["look"]][name]
        return house["x"] + dx, house["y"] + dy

    def shut(self, map_id):
        """Whether that is the room of a house that does not stand."""
        return map_id in self.rooms and self.rooms[map_id] not in self.built

    def keep(self, parcel_id, house, by):
        """Puts a house on a parcel, or none with None, as `by` asked: OSError
        when it could not be written, and nothing changed."""
        was, now = self.built.get(parcel_id), int(time.time())
        built = {other: entry for other, entry in self.built.items() if other != parcel_id}
        if house:
            built[parcel_id] = {**house, "by": by, "at": now}
        save(self.path, {"about": "The houses members built on their parcels (live.py)", "houses": built})
        place = lambda entry: entry and [entry["look"], entry["x"], entry["y"]]
        note(self.path.removesuffix(".json") + ".log", {"at": now, "by": by, "parcel": parcel_id, "was": place(was), "is": place(house)})
        self.built = built

    def told(self):
        return {parcel_id: [house["look"], house["x"], house["y"]] for parcel_id, house in self.built.items()}


class Furniture:
    """The furniture of the village: as the world was built, then as members
    changed it. The rules, and of who asks only which parcel is theirs:
    `whose` says who has a parcel, None for nobody. And the houses, which take
    their place on the same ground (kept in `houses_in`, when it is given), and
    what is painted there (`paint_in`): a wall stands as a piece does."""

    def __init__(self, path, kept_in, whose=lambda parcel_id: None, houses_in=None, paint_in=None):
        with open(path, encoding="utf-8") as f:
            walk = json.load(f)
        self.catalog = walk.get("catalog") or {}
        self.on = bool(self.catalog)
        self.path, self.whose = kept_in, whose
        self.grounds = {map_id: Ground(m) for map_id, m in walk["maps"].items()} if self.on else {}
        self.stands_on = {parcel_id: map_id for map_id, ground in self.grounds.items() for parcel_id in ground.parcels}
        said = walk.get("houses") if self.on else None
        self.houses = Houses(said or {"looks": {}, "parcels": {}}, {
            parcel_id: self.grounds[map_id].parcels[parcel_id] for parcel_id, map_id in self.stands_on.items()}, houses_in)
        self.paint = Paint(walk.get("paint") if self.on else None, self.grounds, paint_in)
        # What blocks as built must be what the pieces make: a rule of this
        # server's that is not scene.py's would let members through a desk
        for map_id, ground in self.grounds.items():
            built = Blocked([int("0" + "".join("0" if cell == "." else "1" for cell in reversed(row)), 2) for row in walk["maps"][map_id]["quarters"]])
            if self.blocked(map_id, ground.pieces) != built:
                raise ValueError(f"map {map_id}: its furniture does not make its tiles")
        # Each house's room, whether it stands or not
        for map_id in self.houses.rooms:
            self.grounds[map_id] = Ground(said["inside"])
        self.next, self.changes = 1, {}         # map id -> piece id -> what a member did to it last
        self.pieces = {map_id: dict(ground.pieces) for map_id, ground in self.grounds.items()}
        if self.on:
            self.load()
        if self.paint.on:
            self.paint.load()
        if self.houses.parcels and houses_in:
            self.houses.load()
            # What a house took the place of, had that not been written then
            for parcel_id, house in self.houses.built.items():
                # But for what was placed since, behind it: that is no mistake
                since = {piece_id for piece_id, change in self.changes.get(self.stands_on[parcel_id], {}).items() if change["at"] > house["at"]}
                under = [piece_id for piece_id in self.under(parcel_id, house) if piece_id not in since]
                if under:
                    print(f"furniture: {len(under)} pieces left out, a house stands there", flush=True)
                    self.take_away(self.stands_on[parcel_id], under, house["by"])
                walls = self.walls_under(parcel_id, house)
                if walls:
                    print(f"paint: {len(walls)} walls left out, a house stands there", flush=True)
                    for tile in walls:
                        del self.paint.changed["walls"][self.stands_on[parcel_id]][tile]

    def load(self):
        """A file that cannot be read stops the server, as the links' does. A
        piece the catalog no longer has, or of a map the world no longer has,
        is left out, and forgotten at the next change."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)
        except FileNotFoundError:
            return
        self.next, left = int(kept["next"]), 0
        for map_id, changes in kept["maps"].items():
            for piece_id, change in changes.items():
                built = self.grounds[map_id].pieces.get(piece_id) if map_id in self.grounds else None
                gone = change.get("gone") is True
                if map_id not in self.grounds or (built is None if gone else change["key"] not in self.catalog):
                    left += 1
                    continue
                self.changes.setdefault(map_id, {})[piece_id] = change
                if gone:
                    self.pieces[map_id].pop(piece_id, None)
                else:
                    x, y = quarter(change["x"]), quarter(change["y"])
                    if x is None or y is None:
                        raise ValueError(f"{piece_id} of map {map_id} is at no place")
                    self.pieces[map_id][piece_id] = self.piece(change["key"], x, y, built)
        if left:
            print(f"furniture: {left} pieces left out, this world has no place for them", flush=True)

    def piece(self, key, x, y, before=None):
        """Whether it blocks is the catalog's to say, but for a piece of the
        world that did otherwise as built: moved, it stays as it was."""
        return Piece(key, x, y, before.solid if before else self.catalog[key]["solid"])

    def base(self, piece):
        """What it stands on, as boxes in quarters of a tile on the map."""
        x, y = int(QUARTERS * piece.x), int(QUARTERS * piece.y)
        return [(x + dx, y + dy, w, h) for dx, dy, w, h in self.catalog[piece.key]["base"]]

    def covers(self, piece, *rect):
        """Whether it stands on those tiles, in whole or in part."""
        return any(overlap(*box, *quartered(*rect)) for box in self.base(piece))

    def cells(self, piece):
        """The quarters it blocks."""
        return {(x + dx, y + dy) for x, y, w, h in self.base(piece) for dx in range(w) for dy in range(h)} if piece.solid else set()

    def holders(self, map_id, piece):
        """The desks and tables that hold what stands on one: those whose
        ground, and not their base alone, has all of its own."""
        size, found = self.catalog[piece.key], []
        for other_id, other in self.pieces[map_id].items():
            under = self.catalog[other.key]
            if (under["z"] == FLOOR and under["holds"] and other.x <= piece.x and other.y <= piece.y
                    and piece.x + size["w"] <= other.x + under["w"] and piece.y + size["h"] <= other.y + under["h"]):
                found.append(other_id)
        return found

    def standing(self, map_id, built=None):
        """The houses members built on that map, or those of `built`."""
        built = self.houses.built if built is None else built
        return [house for parcel_id, house in built.items() if self.stands_on[parcel_id] == map_id]

    def kept_clear(self, map_id, built=None):
        """The tiles no piece may block for them: their doors, and where one
        comes out."""
        return {tile for house in self.standing(map_id, built)
                for tile in self.houses.cells(house, "doors") | {self.houses.tile(house, "back")}}

    def blocked(self, map_id, pieces, built=None, walls=None):
        """What blocks on a map, by quarters of a tile, with those pieces on
        it, and those walls when they are not the ones that stand."""
        ground = self.grounds[map_id]
        blocked = set(quarters_of(self.paint.walls(map_id) if walls is None else walls))
        for piece in pieces.values():
            blocked |= self.cells(piece)
        for house in self.standing(map_id, built):
            blocked |= quarters_of(self.houses.cells(house, "solid"))
        return ground.fixed.but((cell for cell in blocked if cell[0] < QUARTERS * ground.width), ground.kept)

    def reach(self, map_id, blocked):
        """The places one can walk to from where a map is entered."""
        ground = self.grounds[map_id]
        return Places.free(ground.width, ground.height, blocked).reached(*ground.spawn)

    def beside(self, places, piece):
        """Whether one of those places is on the ground of a piece or along
        its sides. A piece nobody moves: of the forest or of the cinema."""
        x, y, w, h = piece.x, piece.y, self.catalog[piece.key]["w"], self.catalog[piece.key]["h"]
        return places.near(x - 1, y, w + 2, h) or places.near(x, y - 1, w, h + 2)

    def shut(self, map_id, blocked, built=None):
        """What one cannot walk to from where a map is entered: its doors, by
        their tile, its parcels, by their id, and what nobody moves, by its
        own: nobody closes the way to the camp, nor to a seat of the cinema. A
        parcel is walked to by its front, the row under it: that is where the
        houses look. "entry" when one is shut in there: most of the map is
        somewhere else."""
        ground = self.grounds[map_id]
        free = Places.free(ground.width, ground.height, blocked)
        seen = free.reached(*ground.spawn)
        doors = ground.doors + [self.houses.tile(house, "door") for house in self.standing(map_id, built)]
        return {door for door in doors if not seen.near(*door, 1, 1)} | {
            parcel_id for parcel_id, (x, y, w, h) in ground.parcels.items()
            if not seen.near(x, y + h, w, 1)} | {
            piece_id for piece_id in ground.rooted - ground.past if not self.beside(seen, ground.pieces[piece_id])} | (
            {"entry"} if 2 * len(seen) < len(free) else set())

    def built_on(self, map_id):
        """The ground of the buildings, the members' houses included."""
        return self.grounds[map_id].taken + [
            (house["x"], house["y"], self.houses.looks[house["look"]]["w"], self.houses.looks[house["look"]]["h"])
            for house in self.standing(map_id)]

    def on_parcels(self, map_id, piece):
        """The parcels a piece stands on, in whole or in part."""
        return {parcel_id for parcel_id, rect in self.grounds[map_id].parcels.items() if self.covers(piece, *rect)}

    def crowded(self, map_id, parcels):
        """Whether the parcels a new piece goes on hold no more, or the rest
        of the map when it goes on none."""
        # What the forest was made with takes no room from what members put there
        rooted = self.grounds[map_id].rooted
        on = [self.on_parcels(map_id, piece) for piece_id, piece in self.pieces[map_id].items() if piece_id not in rooted]
        if not parcels:
            return sum(1 for there in on if not there) >= PIECES
        return any(sum(1 for there in on if parcel_id in there) >= PARCEL_PIECES for parcel_id in parcels)

    def loaded(self, map_id, piece_id):
        """Whether something stands on that desk or table, and on no other."""
        return any(self.catalog[other.key]["z"] == SURFACE and self.holders(map_id, other) == [piece_id]
                   for other in self.pieces[map_id].values())

    def refused(self, map_id, piece, but, people):
        """Why that piece cannot stand there, or None. `but` is its id when it
        is one already on the map, `people` the quarters under somebody's
        feet. The page shows the same before it is asked (web/bases.js)."""
        ground, depth, boxes = self.grounds[map_id], self.catalog[piece.key]["z"], self.base(piece)
        if any(x < 0 or y < 0 or x + w > QUARTERS * ground.width or y + h > QUARTERS * ground.height for x, y, w, h in boxes):
            return "outside"
        cells = self.cells(piece)
        if self.covers(piece, *ground.spawn, 1, 1) or cells & ground.kept:
            return "way"
        if cells & people:
            return "people"
        # What goes on a desk is where the desk may be
        if depth != SURFACE and any(self.covers(piece, *rect) for rect in self.built_on(map_id)):
            return "taken"
        if depth == FLOOR and any(self.covers(piece, *tile, 1, 1) for tile in self.paint.walls(map_id)):
            return "taken"
        if cells & quarters_of(self.kept_clear(map_id)):
            return "way"
        # A rug is in the way of rugs alone, what stands of what stands, and
        # what is on a desk of what is on it too
        if any(other_id != but and self.catalog[other.key]["z"] == depth and any(overlap(*box, *its) for box in boxes for its in self.base(other))
               for other_id, other in self.pieces[map_id].items()):
            return "taken"
        if depth == SURFACE and not self.holders(map_id, piece):
            return "desk"
        if cells:
            now = {**self.pieces[map_id], but or "": piece}
            # Those that were shut before are not this piece's doing
            if self.shut(map_id, self.blocked(map_id, now)) - self.shut(map_id, self.blocked(map_id, self.pieces[map_id])):
                return "way"
        return None

    def ask(self, map_id, message, people, user=None):
        """What a member asks for: (why not, None, None), or (None, the id of
        the piece, the piece as it would stand, None for one removed)."""
        if self.grounds[map_id].closed:
            return "closed", None, None
        # In a house, whoever has its parcel, and nobody where nobody does:
        # who claims it next finds it as it was left
        home = self.houses.rooms.get(map_id)
        if home is not None and (user is None or self.whose(home) != user):
            return "home" if self.whose(home) else "empty", None, None
        # On a parcel that is somebody's, only they furnish
        others = lambda parcels: any(self.whose(parcel_id) not in (None, user) for parcel_id in parcels)
        do, pieces = message.get("do"), self.pieces[map_id]
        if do == "place":
            key, piece_id = message.get("key"), None
            if not isinstance(key, str) or key not in self.catalog:
                return "unknown", None, None
        elif do in ("move", "erase"):
            piece_id = message.get("id")
            if not isinstance(piece_id, str) or piece_id not in pieces:
                return "unknown", None, None
            if piece_id in self.grounds[map_id].rooted:
                return "rooted", None, None
            if others(self.on_parcels(map_id, pieces[piece_id])):
                return "parcel", None, None
            if self.loaded(map_id, piece_id):
                return "loaded", None, None
            if do == "erase":
                return None, piece_id, None
            key = pieces[piece_id].key
        else:
            return "unknown", None, None
        where = place_of({"x": message.get("x"), "y": message.get("y")})
        if not where:
            return "outside", None, None
        piece = self.piece(key, where[0], where[1], pieces.get(piece_id))
        parcels = self.on_parcels(map_id, piece)
        if others(parcels):
            return "parcel", None, None
        if any(self.whose(parcel_id) is None for parcel_id in parcels):
            return "free", None, None
        if parcels != (self.on_parcels(map_id, pieces[piece_id]) if piece_id else None) and self.crowded(map_id, parcels):
            return "full", None, None
        why = self.refused(map_id, piece, piece_id, people)
        return (why, None, None) if why else (None, piece_id or f"f{self.next}", piece)

    def keep(self, map_id, piece_id, piece, user):
        """Writes a change, then makes it: OSError when it could not be
        written, and nothing changed. Called one at a time, from a thread."""
        was, built = self.pieces[map_id].get(piece_id), piece_id in self.grounds[map_id].pieces
        now, changes = int(time.time()), dict(self.changes.get(map_id, {}))
        if piece:
            changes[piece_id] = {"key": piece.key, "x": piece.x, "y": piece.y, "by": user, "at": now}
        elif built:
            changes[piece_id] = {"gone": True, "by": user, "at": now}
        else:
            changes.pop(piece_id, None)
        every = {**self.changes, map_id: changes}
        following = self.next + (was is None)
        self.write(following, every)
        note(self.path.removesuffix(".json") + ".log", {
            "at": now, "by": user, "map": map_id, "id": piece_id,
            "was": was and [was.key, was.x, was.y], "is": piece and [piece.key, piece.x, piece.y]})
        self.changes, self.next = every, following
        pieces = dict(self.pieces[map_id])
        pieces.pop(piece_id, None)
        if piece:
            pieces[piece_id] = piece
        self.pieces[map_id] = pieces

    def write(self, following, every):
        save(self.path, {"about": "What members changed of the village's furniture, over the world as built (live.py)",
                         "next": following, "maps": every})

    def under(self, parcel_id, house):
        """The pieces of a parcel a house takes the place of, by their id: on
        its ground, or behind it, where its picture would hide them and no
        click find them. And what stood on a desk that goes."""
        map_id, size = self.stands_on[parcel_id], self.houses.looks[house["look"]]
        there = (house["x"], house["y"] + size["h"] - size["tall"], size["w"], size["tall"])
        here = {piece_id: piece for piece_id, piece in self.pieces[map_id].items() if parcel_id in self.on_parcels(map_id, piece)}
        gone = {piece_id for piece_id, piece in here.items() if self.covers(piece, *there)}
        return sorted(gone | {piece_id for piece_id, piece in self.pieces[map_id].items() if self.catalog[piece.key]["z"] == SURFACE
                              and (desks := self.holders(map_id, piece)) and gone.issuperset(desks)})

    def walls_under(self, parcel_id, house):
        """The walls of a parcel a house takes the place of, on its ground or
        behind it, by their tiles."""
        map_id, size = self.stands_on[parcel_id], self.houses.looks[house["look"]]
        there = (house["x"], house["y"] + size["h"] - size["tall"], size["w"], size["tall"])
        return {tile for tile in self.paint.walls(map_id) if overlap(*tile, 1, 1, *self.grounds[map_id].parcels[parcel_id])
                and overlap(*tile, 1, 1, *there)}

    def fits(self, parcel_id, look, x, y, people):
        """Whether that house can stand there: (why not, None), or (None, the
        ids of the pieces it takes the place of), walls_under saying which
        walls. `people`: the quarters under somebody's feet, but for whoever
        builds it."""
        if parcel_id in self.houses.built:
            return "house", None
        if not self.houses.has_place(parcel_id, look, x, y):
            return "outside", None
        map_id, house = self.stands_on[parcel_id], {"look": look, "x": x, "y": y}
        if quarters_of(self.houses.cells(house, "solid")) & people:
            return "people", None
        under = self.under(parcel_id, house)
        left = {piece_id: piece for piece_id, piece in self.pieces[map_id].items() if piece_id not in under}
        walls = self.paint.walls(map_id).keys() - self.walls_under(parcel_id, house)
        # A chair where one comes out: the door could still be walked to, from
        # beside it, and nobody could be put there
        clear = self.kept_clear(map_id, {parcel_id: house})
        if clear & walls or any(quarters_of(clear) & self.cells(piece) for piece in left.values()):
            return "way", None
        with_it = {**self.houses.built, parcel_id: house}
        # Those that were shut before are not this house's doing
        if (self.shut(map_id, self.blocked(map_id, left, with_it, walls), with_it)
                - self.shut(map_id, self.blocked(map_id, self.pieces[map_id]))):
            return "way", None
        return None, under

    def not_theirs(self, map_id, tiles, user, manages):
        """Why that member may not paint those tiles, or None. `manages`:
        whether they are a manager, who paints what is on no parcel."""
        if self.grounds[map_id].closed:
            return "closed"
        home = self.houses.rooms.get(map_id)
        if home is not None:
            whose = self.whose(home)
            return None if whose and whose == user else "home" if whose else "empty"
        parcels = {parcel_id: rect for parcel_id, rect in self.grounds[map_id].parcels.items()
                   if any(overlap(*tile, 1, 1, *rect) for tile in tiles)}
        if any(self.whose(parcel_id) is None for parcel_id in parcels):
            return "free"
        if any(self.whose(parcel_id) != user for parcel_id in parcels):
            return "parcel"
        if not manages and any(not any(overlap(*tile, 1, 1, *rect) for rect in parcels.values()) for tile in tiles):
            return "manager"
        return None

    def stroke(self, map_id, message, people, user, manages, others=frozenset()):
        """What a member asks to paint: (why not, None), or (None, the tiles).
        `people`: the quarters under somebody's feet, `others` the places of
        those who are not the one who asks."""
        do, key, rows, ground = message.get("do"), message.get("key"), message.get("at"), self.grounds[map_id]
        if do not in ("ground", "walls") or not (key is None or isinstance(key, str) and key in self.paint.known[do]):
            return "unknown", None
        if isinstance(rows, list) and len(rows) > 3 * ROWS:
            return "long", None
        tiles = tiles_of(rows)
        if tiles is None or any(not (0 <= x < ground.width and 0 <= y < ground.height) for x, y in tiles):
            return "outside", None
        if len(tiles) > STROKE:
            return "long", None
        why = self.not_theirs(map_id, tiles, user, manages)
        if why or do == "ground":
            return why, tiles
        walls = self.paint.walls(map_id)
        if key is None:
            if tiles & ground.outer:
                return "outer", None
            return (None, tiles) if tiles <= walls.keys() else ("unknown", None)
        # One that stands already only changes its style
        new = tiles - walls.keys()
        if quarters_of(new) & people:
            return "people", None
        if any(overlap(*tile, 1, 1, *rect) for rect in self.built_on(map_id) for tile in new):
            return "taken", None
        if new & (ground.clear | self.kept_clear(map_id)):
            return "way", None
        for piece in self.pieces[map_id].values():
            if self.catalog[piece.key]["z"] == FLOOR and any(self.covers(piece, *tile, 1, 1) for tile in new):
                return "taken", None
        if new:
            now, then = (self.blocked(map_id, self.pieces[map_id], walls=there) for there in (walls, walls.keys() | new))
            # Those that were shut before are not this wall's doing
            if self.shut(map_id, then) - self.shut(map_id, now):
                return "way", None
            # Nor is anybody else walled in: only who paints here could let them out
            before, after = self.reach(map_id, now), self.reach(map_id, then)
            if any(before.has(*place) and not after.has(*place) for place in others):
                return "people", None
        return None, tiles

    def take_away(self, map_id, piece_ids, user):
        """Those pieces are gone, in memory. What they were, for the journal."""
        now, was = int(time.time()), {piece_id: self.pieces[map_id][piece_id] for piece_id in piece_ids}
        changes = {piece_id: change for piece_id, change in self.changes.get(map_id, {}).items() if piece_id not in was}
        changes.update({piece_id: {"gone": True, "by": user, "at": now} for piece_id in was if piece_id in self.grounds[map_id].pieces})
        self.changes = {**self.changes, map_id: changes}
        self.pieces[map_id] = {piece_id: piece for piece_id, piece in self.pieces[map_id].items() if piece_id not in was}
        return was

    def make_room(self, map_id, piece_ids, user):
        """Those go for a house that is kept already. Were this not written, they
        would be found under it at the next start, and left out then."""
        for piece_id, piece in self.take_away(map_id, piece_ids, user).items():
            note(self.path.removesuffix(".json") + ".log", {"at": int(time.time()), "by": user, "map": map_id, "id": piece_id,
                                                            "was": [piece.key, piece.x, piece.y], "is": None})
        try:
            self.write(self.next, self.changes)
        except OSError as error:
            print(f"furniture: not kept: {type(error).__name__}: {error}", flush=True)

    def told(self):
        """All that members changed, for a page that has the world as built."""
        return {map_id: {"put": [[piece_id, c["key"], c["x"], c["y"]] for piece_id, c in changes.items() if not c.get("gone")],
                         "gone": [piece_id for piece_id, c in changes.items() if c.get("gone")]}
                for map_id, changes in self.changes.items() if changes}


Heap = collections.namedtuple("Heap", "map key many x y by at")     # by: who laid it down, None for one that lies there by itself
Plant = collections.namedtuple("Plant", "map key x y by at wet")    # a flower in the ground. wet: when it was watered, or None
Hole = collections.namedtuple("Hole", "map x y by at")
Buried = collections.namedtuple("Buried", "map key x y")


class Items:
    """What members pick up, carry, hold and wear, and what they do with it
    (items.py, in walk.json). `heaps`: what lies about, by its id. `bags`: user
    id -> thing -> how many. `worn`: user id -> slot (hand, head, face) ->
    thing, which is then out of the bag. `due`: those that will lie about
    again, as [thing, when]. `plants` and `buried`: what is in the ground, by
    its id, and `holes`, which are kept in no file, as `feels` is not: user id
    -> fast or small -> until when."""

    def __init__(self, path, kept_in):
        with open(path, encoding="utf-8") as f:
            world = json.load(f)
        said = world.get("items")
        # How often digging and fishing give something (body.py), and how much
        # more often for that member: Village says it
        self.often, self.better = (world.get("body") or {}).get("luck") or {"dig": 0, "fish": 0}, lambda user, deed: 0
        self.on, self.path = bool(said and kept_in), kept_in
        said = said or {**{name: {} for name in ("kinds", "found", "spots", "tall", "uses", "deeds", "lasts", "makes", "turns", "loot", "powers", "earth", "outside")},
                        "stack": 0, "room": 0, "paint": [], "pond": [], "catch": None, "bait": None, "read": None}
        self.kinds, self.found, self.tall = said["kinds"], said["found"], said["tall"]
        self.stack, self.room = said["stack"], said["room"]
        self.uses, self.deeds, self.lasts, self.makes = said["uses"], said["deeds"], said["lasts"], said["makes"]
        self.turns, self.catch, self.loot, self.powers = said["turns"], said["catch"], said["loot"], said["powers"]
        self.reads, self.pond, self.bait = said["read"], tuple(said["pond"]), said.get("bait")
        self.hats = [key for key, slot in self.kinds.items() if slot != "hand"]
        self.earth = {map_id: tiles_of(rows) or set() for map_id, rows in said["earth"].items()}
        self.earthy = frozenset(said["paint"])
        self.outside = {map_id: tiles_of(rows) or set() for map_id, rows in said["outside"].items()}
        self.spots = {place: [(map_id, x, y) for map_id, rows in maps.items() for x, y in sorted(tiles_of(rows) or ())]
                      for place, maps in said["spots"].items()}
        self.heaps, self.bags, self.worn, self.due, self.plants, self.buried, self.next = {}, {}, {}, [], {}, {}, 1
        self.holes, self.feels = {}, {}
        self.slid, self.slid_until = {}, 0.0        # what the last gust moved -> the places it went over, and until when it is seen to
        if self.on:
            self.load()

    def load(self):
        """As the furniture: no file means nobody picked anything up, one that
        cannot be read stops the server, and a thing there is no more is left
        out, and forgotten at the next change. So is one that no longer lies
        about by itself, where nobody picked it up."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)
        except FileNotFoundError:
            return
        number = lambda value: type(value) is int and value > 0
        left, self.next = 0, int(kept["next"])
        # The last two are of a later version than the first files
        for name, made in (("heaps", Heap), ("plants", Plant), ("buried", Buried)):
            there = getattr(self, name)
            for thing_id, entry in kept.get(name, {}).items():
                thing = made(**{**entry, "x": quarter(entry["x"]), "y": quarter(entry["y"])})
                if thing.x is None or thing.y is None or not number(getattr(thing, "many", 1)):
                    raise ValueError(f"items: {thing_id} is at no place, or is none")
                lost = made is Heap and thing.by is None and self.found.get(thing.key, ("buried",))[0] == "buried"
                if thing.key in self.kinds and not lost:
                    there[thing_id] = thing
                else:
                    left += 1
        for user, bag in kept["bags"].items():
            if not USER_ID.fullmatch(user) or not all(number(many) for many in bag.values()):
                raise ValueError(f"items: the bag of {user!r} is none")
            left += sum(1 for key in bag if key not in self.kinds)
            self.bags[user] = {key: many for key, many in bag.items() if key in self.kinds}
        for user, worn in kept["worn"].items():
            left += sum(1 for slot, key in worn.items() if self.kinds.get(key) != slot)
            self.worn[user] = {slot: key for slot, key in worn.items() if self.kinds.get(key) == slot}
        self.due = [[key, int(at)] for key, at in kept["due"] if key in self.found]
        if left:
            print(f"items: {left} left out, there are no such things any more", flush=True)

    def fits(self, bag, key, many):
        """How many of those that bag still takes."""
        if key not in bag and len(bag) >= self.room:
            return 0
        return min(many, self.stack - bag.get(key, 0))

    def put_in(self, bag, key, many=1):
        """Puts them in the bag, or says why not."""
        if self.fits(bag, key, many) < many:
            return "stack" if key in bag else "full"
        bag[key] = bag.get(key, 0) + many
        return None

    @staticmethod
    def take_out(bag, key, many=1):
        bag[key] -= many
        if not bag[key]:
            del bag[key]

    def power(self, user):
        """What the hat of that member is good for, or None."""
        return self.powers.get(self.worn.get(user, {}).get("head"))

    @staticmethod
    def ahead(f):
        return {0: (0, 1), 1: (-1, 0), 2: (1, 0), 3: (0, -1)}[f]

    @staticmethod
    def spot(map_id, x, y, ways, good, there):
        """The first place one of those ways from there that will do and where
        none of `there` is, or None. A whole tile away, or what they hold
        would hide what lies there: aslant that is further than one reaches."""
        there = [other for other in there if other.map == map_id and abs(other.x - x) <= 2 and abs(other.y - y) <= 2]
        for dx, dy in ways:
            far = 0.75 if dx and dy else 1
            place = quarter(x + far * dx), quarter(y + far * dy)
            if good(*place) and not any(abs(other.x - place[0]) < 0.5 and abs(other.y - place[1]) < 0.5 for other in there):
                return place
        return None

    @staticmethod
    def way(x, y, to_x, to_y):
        """The places from there to there, by quarters, the first left out."""
        many = int(QUARTERS * max(abs(to_x - x), abs(to_y - y)))
        for n in range(1, many + 1):
            yield tuple(round(QUARTERS * (start + (end - start) * n / many)) / QUARTERS for start, end in ((x, to_x), (y, to_y)))

    def around(self, f):
        """Before them, then the seven other ways."""
        ahead = self.ahead(f)
        return [ahead] + [way for way in ((0, 1), (1, 0), (-1, 0), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)) if way != ahead]

    def beside(self, map_id, x, y, f, free, heaps):
        """Where a thing goes when somebody at that place, who looks that way,
        lays it down: before them, or around them, beside what lies there
        already. `free` says whether one can stand at a place."""
        return self.spot(map_id, x, y, self.around(f), free, heaps.values()) or (x, y)

    @staticmethod
    def fresh(change):
        """The id of something new."""
        change["next"] += 1
        return f"h{change['next'] - 1}"

    def crowded(self, change):
        """Why a member may leave nothing more on that map, or None."""
        lies = [*change["heaps"].values(), *change["plants"].values()]
        if sum(1 for thing in lies if thing.by == change["user"]) >= LAID:
            return "laid"
        return "crowded" if sum(1 for thing in lies if thing.by and thing.map == change["map"]) >= HEAPS else None

    def change(self, user, map_id):
        """What a member may change, as it is: their bag, what they have on,
        what lies about and what is in the ground. And what to tell of it:
        the ids of the heaps, those of the plants and the holes, a line of the
        journal, and what they `got`, {} for nothing."""
        return {"user": user, "map": map_id, "bag": dict(self.bags.get(user, {})), "worn": dict(self.worn.get(user, {})), "heaps": dict(self.heaps),
                "due": self.due, "plants": dict(self.plants), "holes": dict(self.holes), "buried": dict(self.buried), "next": self.next,
                "told": [], "soil": [], "line": None, "got": None, "feels": {}}

    def ask(self, user, map_id, x, y, f, message, free, soil=lambda x, y: None, piece=None, people=()):
        """What a member at that place asks for: (why not, None), or (None,
        what changes). `free` says whether one can stand at a place, `soil`
        why one cannot dig there, or None, `piece` is the key of the piece of
        furniture they do it at, and `people` who else is there: [x, y]."""
        do, now = message.get("do"), int(time.time())
        change = self.change(user, map_id)
        bag, worn, heaps = change["bag"], change["worn"], change["heaps"]
        if do == "take":
            heap_id = message.get("id")
            heap = heaps.get(heap_id) if isinstance(heap_id, str) else None
            if heap is None or heap.map != map_id:
                return "gone", None
            # One that slides is taken from where it is seen to be, on its way
            over = self.slid.get(heap_id, []) if time.monotonic() < self.slid_until else []
            if all(abs(at[0] - x) + abs(at[1] - y) > REACH for at in [(heap.x, heap.y), *over]):
                return "far", None
            many = self.fits(bag, heap.key, heap.many)
            if not many:
                return "stack" if heap.key in bag else "full", None
            bag[heap.key] = bag.get(heap.key, 0) + many
            if many == heap.many:
                del heaps[heap_id]
            else:
                heaps[heap_id] = heap._replace(many=heap.many - many)
            if heap.by is None:
                change["due"] = [*self.due, [heap.key, now + AGAIN_SECONDS]]
            change["told"], change["line"] = [heap_id], {"do": do, "id": heap_id, "key": heap.key, "many": many, "from": heap.by}
        elif do == "lay":
            slot, key, many = message.get("slot"), message.get("key"), message.get("many")
            if slot is not None:
                if not isinstance(slot, str) or slot not in worn:
                    return "unknown", None
                key, many = worn.pop(slot), 1
            elif not isinstance(key, str) or type(many) is not int or not 1 <= many <= bag.get(key, 0):
                return "unknown", None
            else:
                self.take_out(bag, key, many)
            # On those of the same kind they laid down there already
            heap_id = next((other for other, heap in heaps.items() if heap.by == user and heap.map == map_id and heap.key == key
                            and abs(heap.x - x) + abs(heap.y - y) <= REACH and heap.many + many <= self.stack), None)
            if heap_id:
                heaps[heap_id] = heaps[heap_id]._replace(many=heaps[heap_id].many + many, at=now)
            else:
                why = self.crowded(change)
                if why:
                    return why, None
                heap_id = self.fresh(change)
                heaps[heap_id] = Heap(map_id, key, many, *self.beside(map_id, x, y, f, free, heaps), user, now)
            change["told"], change["line"] = [heap_id], {"do": do, "id": heap_id, "key": key, "many": many}
        elif do == "wear":
            key = message.get("key")
            if not isinstance(key, str) or key not in bag:
                return "unknown", None
            slot = self.kinds[key]
            before = worn.get(slot)
            self.take_out(bag, key)
            worn[slot] = key
            why = before and self.put_in(bag, before)
            if why:
                return why, None
        elif do == "bare":
            slot = message.get("slot")
            if not isinstance(slot, str) or slot not in worn:
                return "unknown", None
            why = self.put_in(bag, worn.pop(slot))
            if why:
                return why, None
        elif do == "make":
            key = message.get("key")
            parts = self.makes.get(key) if isinstance(key, str) else None
            if not parts or not all([self.spend(change, part) for part in parts]):
                return "unknown", None
            why = self.put_in(bag, key)
            if why:
                return why, None
            change["got"], change["line"] = {key: 1}, {"do": do, "key": key}
        elif do == "use":
            why = self.use(change, message.get("key"), x, y, f, now, free, soil, piece, people)
            if why:
                return why, None
        else:
            return "unknown", None
        return None, change

    # --- what one does with them (items.py, DEEDS) ---

    def spend(self, change, key):
        """Uses one up, of the bag before the one in the hand. False when they
        have none."""
        if key in change["bag"]:
            self.take_out(change["bag"], key)
        elif change["worn"].get("hand") == key:
            del change["worn"]["hand"]
        else:
            return False
        return True

    def slow(self, message):
        """How long one stays there for what they ask, in seconds, or None
        when it is done at once."""
        key = message.get("key")
        deed = self.deeds.get(self.uses.get(key)) if message.get("do") == "use" and isinstance(key, str) else None
        return random.uniform(*deed["stay"]) if deed and deed["stay"] else None

    def use(self, change, key, x, y, f, now, free, soil, piece, people):
        """Makes of `change` what comes of using that thing. What went wrong,
        or None."""
        bag, worn, map_id, user = change["bag"], change["worn"], change["map"], change["user"]
        do = self.uses.get(key) if isinstance(key, str) else None
        if do is None or (key not in bag and worn.get("hand") != key):
            return "unknown"
        deed = self.deeds[do]
        if deed["held"] and worn.get("hand") != key:
            return "hand"
        if deed["at"] and not (piece and piece.startswith(tuple(deed["at"]))):
            return "place"
        change["line"] = {"do": do, "key": key}
        # The hat they have on now
        return getattr(self, do)(change, key, x, y, f, now, free, soil, people, self.powers.get(worn.get("head")))

    def eat(self, change, key, *_):
        self.spend(change, key)
        change["feels"] = {"fast": self.lasts[key]}

    def shrink(self, change, key, *_):
        self.spend(change, key)
        change["feels"] = {"small": self.lasts[key]}

    def read(self, change, key, *_):
        """Whoever is there hears it (Village.carry), and nothing changes."""
        change["line"] = None

    def plant(self, change, key, x, y, f, now, free, soil, people, power):
        why = self.crowded(change)
        if why:
            return why
        there = [*change["heaps"].values(), *change["plants"].values(), *change["holes"].values()]
        place = self.spot(change["map"], x, y, self.around(f), lambda *at: free(*at) and soil(*at) is None, there)
        if place is None:
            return soil(quarter(x + self.ahead(f)[0]), quarter(y + self.ahead(f)[1])) or "taken"
        self.spend(change, key)
        plant_id = self.fresh(change)
        change["plants"][plant_id] = Plant(change["map"], key, *place, change["user"], now, None)
        change["soil"], change["line"]["id"] = [plant_id], plant_id

    def dig(self, change, key, x, y, f, now, free, soil, people, power):
        """Before them, or under their feet."""
        there, ahead = [*change["plants"].values(), *change["holes"].values()], self.ahead(f)
        place = self.spot(change["map"], x, y, [ahead, (0, 0)], lambda *at: free(*at) and soil(*at) is None, there)
        if place is None:
            return soil(quarter(x + ahead[0]), quarter(y + ahead[1])) or "taken"
        buried = {buried_id: abs(other.x - place[0]) + abs(other.y - place[1]) for buried_id, other in change["buried"].items() if other.map == change["map"]}
        nearest = min(buried, key=buried.get, default=None)
        if nearest is not None and buried[nearest] <= TREASURE:
            found = change["buried"].pop(nearest).key
            change["due"] = [*self.due, [found, now + AGAIN_SECONDS]]
        elif sum(1 for hole in change["holes"].values() if hole.by == change["user"]) >= HOLES:
            return "tired"
        else:
            # Twice as often with the helmet
            lucky = random.random() < (self.often["dig"] + self.better(change["user"], "dig")) * (2 if power == "dig" else 1)
            found = random.choices(list(self.loot), list(self.loot.values()))[0] if lucky else None
        why = found and self.put_in(change["bag"], found)
        if why:
            return why
        hole_id = self.fresh(change)
        change["holes"][hole_id] = Hole(change["map"], *place, change["user"], now)
        change["soil"], change["got"] = [hole_id], {found: 1} if found else {}
        change["line"]["got"] = found

    def fill(self, change, key, *_):
        change["worn"]["hand"] = self.turns[key]

    def water(self, change, key, x, y, f, now, *_):
        """All that waits for water around them, with one bucket."""
        dry = [plant_id for plant_id, plant in change["plants"].items()
               if plant.map == change["map"] and plant.wet is None and abs(plant.x - x) + abs(plant.y - y) <= WATERED]
        if not dry:
            return "dry"
        for plant_id in dry:
            change["plants"][plant_id] = change["plants"][plant_id]._replace(wet=now)
        change["worn"]["hand"] = self.turns[key]
        change["soil"], change["line"]["ids"] = dry, dry

    def fish(self, change, key, *_):
        if not self.fits(change["bag"], self.catch, 1):
            return "stack" if self.catch in change["bag"] else "full"
        change["got"] = {}
        # A worm is used up, whatever bites: with one, something always does
        if self.spend(change, self.bait) or random.random() < self.often["fish"] + self.better(change["user"], "fish"):
            self.put_in(change["bag"], self.catch)
            change["got"] = {self.catch: 1}
        change["line"]["got"] = next(iter(change["got"]), None)

    def grill(self, change, key, x, y, f, now, free, soil, people, power):
        many = 1
        self.spend(change, key)
        if power == "grill" and self.spend(change, key):
            many = 2
        why = self.put_in(change["bag"], self.turns[key], many)
        if why:
            return why
        change["got"], change["line"]["many"] = {self.turns[key]: many}, many

    def open(self, change, key, *_):
        """One of what is behind that door: one they have not, while there is."""
        self.spend(change, key)
        has = {*change["bag"], *change["worn"].values()}
        hats = random.sample(self.hats, len(self.hats))
        for hat in sorted(hats, key=lambda hat: hat in has):
            if not self.put_in(change["bag"], hat):
                change["got"], change["line"]["got"] = {hat: 1}, hat
                return None
        return "full"

    def throw(self, change, key, x, y, f, now, free, soil, people, power):
        """To somebody before them, or as far as nothing is in the way. It
        lies where it lands: who catches it is seen then (Village.land)."""
        why = self.crowded(change)
        if why:
            return why
        dx, dy = self.ahead(f)

        def flies(to_x, to_y):
            """The last place on the way there before something is in it."""
            last = x, y
            for at in self.way(x, y, to_x, to_y):
                if not free(*at):
                    break
                last = at
            return last

        def off(other):
            return abs((other[0] - x) * dy) + abs((other[1] - y) * dx)
        before = [(other[0], other[1]) for other in people if 1 <= (other[0] - x) * dx + (other[1] - y) * dy <= PASS and off(other) <= (other[0] - x) * dx + (other[1] - y) * dy]
        to = next((other for other in sorted(before, key=lambda other: (off(other), abs(other[0] - x) + abs(other[1] - y))) if flies(*other) == other), None)
        to = to or flies(x + THROW * dx, y + THROW * dy)
        del change["worn"]["hand"]
        heap_id = self.fresh(change)
        change["heaps"][heap_id] = Heap(change["map"], key, 1, *to, change["user"], now)
        change["told"], change["thrown"], change["line"]["id"] = [heap_id], {"id": heap_id, "key": key, "from": [x, y], "to": list(to)}, heap_id

    def caught(self, user, map_id, heap_id):
        """What changes when that member catches what just landed: in the hand,
        which is free. None when it is no longer there, or their hand is not."""
        change = self.change(user, map_id)
        heap = change["heaps"].get(heap_id)
        if heap is None or "hand" in change["worn"]:
            return None
        change["worn"]["hand"] = heap.key
        if heap.many == 1:
            del change["heaps"][heap_id]
        else:
            change["heaps"][heap_id] = heap._replace(many=heap.many - 1)
        change["told"], change["line"] = [heap_id], {"do": "catch", "id": heap_id, "key": heap.key, "from": heap.by}
        return change

    # --- what is kept ---

    def keep(self, change):
        """Writes a change, then makes it: OSError when it could not be
        written, and nothing changed. What was picked up is in the bag and off
        the ground in one file: never in both, nor in none."""
        user = change["user"]
        bags, worn = ({**every, user: change[name]} if change[name] else {other: had for other, had in every.items() if other != user}
                      for every, name in ((self.bags, "bag"), (self.worn, "worn")))
        made = {"next": change["next"], "heaps": change["heaps"], "bags": bags, "worn": worn, "due": change["due"],
                "plants": change["plants"], "buried": change["buried"]}
        self.write(**made)
        if change["line"]:
            note(self.path.removesuffix(".json") + ".log", {"at": int(time.time()), "by": user, "map": change["map"], **change["line"]})
        self.__dict__.update(made, holes=change["holes"])
        for what, seconds in change["feels"].items():
            self.feels.setdefault(user, {})[what] = time.monotonic() + seconds

    def write(self, **changed):
        """All of it as it is, but for what is given."""
        now = {**{name: getattr(self, name) for name in ("next", "heaps", "bags", "worn", "due", "plants", "buried")}, **changed}
        save(self.path, {"about": "What members of the village carry, what lies about and what is in the ground (live.py)", **now,
                         **{name: {thing_id: thing._asdict() for thing_id, thing in now[name].items()} for name in ("heaps", "plants", "buried")}})

    def missing(self):
        """The things that should lie about by themselves by now, or be
        buried, and do not."""
        now, lie = time.time(), collections.Counter(heap.key for heap in self.heaps.values() if heap.by is None)
        lie.update(buried.key for buried in self.buried.values())
        later = collections.Counter(key for key, at in self.due if at > now)
        return [key for key, (_, many) in self.found.items() for _ in range(many - lie[key] - later[key])]

    def grow(self, good):
        """Puts back those that are due, each at a place of its own drawn at
        random: `good` says whether a tile of a map will do. The ids of those
        that lie about; what finds no place waits for the next time."""
        grown, heaps, buried, now = [], dict(self.heaps), dict(self.buried), int(time.time())
        for key in self.missing():
            place = self.found[key][0]
            spots = self.spots.get(place) or []
            for _ in range(60 if spots else 0):
                map_id, x, y = random.choice(spots)
                if good(map_id, x, y) and not any(other.map == map_id and abs(other.x - x) < 2 and abs(other.y - y) < 2
                                                  for other in (*heaps.values(), *buried.values(), *self.plants.values())):
                    thing_id, self.next = f"h{self.next}", self.next + 1
                    if place == "buried":
                        buried[thing_id] = Buried(map_id, key, x, y)
                    else:
                        heaps[thing_id] = Heap(map_id, key, 1, x, y, None, now)
                        grown.append(thing_id)
                    break
        self.heaps, self.buried, self.due = heaps, buried, [entry for entry in self.due if entry[1] > now]
        return grown

    def tend(self):
        """What time does to the ground: a watered flower is three, one nobody
        watered withers, a hole fills up. (ids of heaps, ids of the ground) by
        map, of what changed."""
        now, heaps, plants, holes, done = int(time.time()), dict(self.heaps), dict(self.plants), dict(self.holes), {}
        for plant_id, plant in self.plants.items():
            if now - (plant.at if plant.wet is None else plant.wet) >= (WITHER_SECONDS if plant.wet is None else RIPE_SECONDS):
                del plants[plant_id]
                told, soil = done.setdefault(plant.map, ([], []))
                soil.append(plant_id)
                if plant.wet is not None:
                    heap_id, self.next = f"h{self.next}", self.next + 1
                    heaps[heap_id] = Heap(plant.map, plant.key, BLOOM, plant.x, plant.y, plant.by, now)
                    told.append(heap_id)
        for hole_id, hole in self.holes.items():
            if now - hole.at >= HOLE_SECONDS:
                del holes[hole_id]
                done.setdefault(hole.map, ([], []))[1].append(hole_id)
        self.heaps, self.plants, self.holes = heaps, plants, holes
        return done

    def blow(self, side, free, hidden):
        """A gust of a storm: some of what lies outdoors slides that way, until
        something is in it, and stays where it is seen and on no other thing.
        What is stopped at once goes aslant, around what stops it.
        `free(map id, x, y)` says whether one can stand there, `hidden` whether
        what members built hides it. The ids of what moved, by map."""
        moved, heaps, now = {}, dict(self.heaps), int(time.time())
        self.slid, self.slid_until = {}, time.monotonic() + SLIDE_SECONDS + 1
        # The foremost first: they make room for those behind them
        for heap_id, heap in sorted(self.heaps.items(), key=lambda entry: -side * entry[1].x):
            if heap.map not in self.outside or now - heap.at < SETTLED or random.random() >= BLOWN:
                continue
            others = [other for other_id, other in (*heaps.items(), *self.plants.items()) if other_id != heap_id and other.map == heap.map
                      and abs(other.y - heap.y) < SLIDE[1] + 0.5]

            def good(x, y):
                # The tiles its middle is on
                tiles = {(int(across), int(down)) for across in (x + 0.25, x + 0.74) for down in (y + 0.25, y + 0.74)}
                return tiles <= self.outside[heap.map] and not hidden(heap.map, x, y) and not any(abs(other.x - x) < 0.5 and abs(other.y - y) < 0.5 for other in others)
            far, aslant = random.uniform(*SLIDE), random.choice((-1, 1))
            for down in (random.uniform(-0.25, 0.25), aslant, -aslant):
                over = [(heap.x, heap.y), *itertools.takewhile(lambda at: free(heap.map, *at), self.way(heap.x, heap.y, heap.x + side * far, heap.y + down * far))]
                end = next((n for n in range(len(over) - 1, 0, -1) if good(*over[n])), 0)
                if end:
                    heaps[heap_id] = heap._replace(x=over[end][0], y=over[end][1])
                    self.slid[heap_id] = over[:end]
                    moved.setdefault(heap.map, []).append(heap_id)
                    break
        self.heaps = heaps
        return moved

    @staticmethod
    def within(there, map_id, x, y, w, h):
        """What of `there` is on those tiles."""
        return [thing_id for thing_id, thing in there.items() if thing.map == map_id and overlap(thing.x + 0.25, thing.y + 0.25, 0.5, 0.5, x, y, w, h)]

    def clear(self, map_id, rect, back, free):
        """A house was built there: what lay on that ground, and the flowers
        planted in it, go around that place, holes are gone, and what was
        buried is, to be buried somewhere else. The ids of the heaps, and those
        of the ground, that changed."""
        lay, planted, holes = (self.within(there, map_id, *rect) for there in (self.heaps, self.plants, self.holes))
        for heap_id in planted:
            plant = self.plants[heap_id]
            self.heaps = {**self.heaps, heap_id: Heap(map_id, plant.key, 1, plant.x, plant.y, plant.by, plant.at)}
        moved = [*lay, *planted]
        heaps = {heap_id: heap for heap_id, heap in self.heaps.items() if heap_id not in moved}
        for heap_id in moved:
            x, y = self.beside(map_id, *back, 0, free, heaps)
            heaps[heap_id] = self.heaps[heap_id]._replace(x=x, y=y)
        under = self.within(self.buried, map_id, *rect)
        self.heaps = heaps
        self.plants = {plant_id: plant for plant_id, plant in self.plants.items() if plant_id not in planted}
        self.holes = {hole_id: hole for hole_id, hole in self.holes.items() if hole_id not in holes}
        self.buried = {buried_id: other for buried_id, other in self.buried.items() if buried_id not in under}
        return moved, [*planted, *holes]

    # --- what is told ---

    def entry(self, heap_id):
        heap = self.heaps[heap_id]
        return [heap_id, heap.key, heap.many, heap.x, heap.y]

    def patch(self, ground_id):
        """A flower in the ground, and whether it was watered, or a hole. None
        for one that is no more."""
        plant, hole = self.plants.get(ground_id), self.holes.get(ground_id)
        if plant:
            return [ground_id, plant.key, plant.x, plant.y, plant.wet is not None]
        return [ground_id, None, hole.x, hole.y, False] if hole else None

    def lying(self):
        """All that lies about, map by map."""
        maps = {}
        for heap_id, heap in self.heaps.items():
            maps.setdefault(heap.map, []).append(self.entry(heap_id))
        return maps

    def soil(self):
        """All that is seen of the ground, map by map."""
        maps = {}
        for ground_id, there in (*self.plants.items(), *self.holes.items()):
            maps.setdefault(there.map, []).append(self.patch(ground_id))
        return maps

    def lasting(self, user):
        """What a member feels, and for how many seconds more."""
        now = time.monotonic()
        left = {what: round(until - now, 1) for what, until in self.feels.get(user, {}).items() if until > now}
        if not left:
            self.feels.pop(user, None)
        return left

    def of(self, user):
        """What a member carries, what they have on, and what they feel."""
        feels = self.lasting(user)
        return {"bag": self.bags.get(user, {}), "on": self.worn.get(user, {}), **({"feels": feels} if feels else {})}


class Body:
    """How members are (body.py, in walk.json). `them`: user id -> what they
    have in their stomach, their hearts, in halves, `since` when these come
    back, None while they do not, and how often they `done` each skill.
    Whoever is not in it is fed and well, and did nothing yet. `way`: how far
    each walked since their last point of food, which is kept nowhere."""

    def __init__(self, path, kept_in, journal=None):
        with open(path, encoding="utf-8") as f:
            said = json.load(f).get("body")
        self.on, self.path, self.them, self.way, self.turned = bool(said and kept_in), kept_in, {}, {}, False
        said = said or {"full": 0, "hearts": 0, "wakes": 0, "tiles": 1, "efforts": [], "waits": [], "mends": 0, "mend": 1, "feeds": {}, "steps": [0], "more": {}, "teaches": {}, "cooked": None}
        self.full, self.hearts, self.wakes, self.tiles = said["full"], said["hearts"], said["wakes"], said["tiles"]
        self.waits, self.efforts, self.mends, self.mend_seconds, self.feeds = said["waits"], said["efforts"], said["mends"], said["mend"], said["feeds"]
        self.steps, self.more, self.teaches, self.cooked = said["steps"], said["more"], said["teaches"], said["cooked"]
        if self.on:
            self.load(journal)

    def load(self, journal):
        """As the furniture: a file that cannot be read stops the server."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)["members"]
        except FileNotFoundError:
            return self.recall(journal)
        within = lambda value, least, most: type(value) is int and least <= value <= most
        for user, one in kept.items():
            if (not USER_ID.fullmatch(user) or not within(one["food"], 0, self.full) or not within(one["hearts"], 0, self.hearts)
                    or type(one["since"]) not in (int, float, type(None)) or not all(type(many) is int and many > 0 for many in one["done"].values())):
                raise ValueError(f"body: how {user!r} is makes no sense")
            self.them[user] = {"food": one["food"], "hearts": one["hearts"], "since": one["since"],
                               "done": {skill: many for skill, many in one["done"].items() if skill in self.more}}

    def recall(self, journal):
        """What members did before anybody counted, from the journal of the
        things: the one before it too, when there is one."""
        for path in (journal + ".1", journal) if journal else ():
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
            except FileNotFoundError:
                continue
            for line in lines:
                try:
                    said = json.loads(line)
                    user, deed = said["by"], said["do"]
                except (ValueError, KeyError, TypeError):
                    continue
                if isinstance(user, str) and USER_ID.fullmatch(user) and isinstance(deed, str) and self.taught(deed, said):
                    self.learn(user, deed)
        if self.them:
            print(f"body: what {len(self.them)} members did is counted from {os.path.basename(journal)}", flush=True)

    @staticmethod
    def taught(deed, line):
        """Whether a deed teaches anything, from its line of the journal:
        picking up only does for what lay there by itself."""
        return deed != "take" or line.get("from", "") is None

    # --- how one is ---

    def one(self, user):
        return self.them.setdefault(user, {"food": self.full, "hearts": self.hearts, "since": None, "done": {}})

    def level(self, user, skill):
        many = self.them[user]["done"].get(skill, 0) if user in self.them else 0
        return sum(1 for step in self.steps if many >= step)

    def better(self, user, skill):
        """What their level gives them more than the first one does."""
        return self.more.get(skill, 0) * (self.level(user, skill) - 1)

    def ghost(self, user):
        """No heart left: until they eat."""
        one = self.them.get(user)
        return one is not None and not one["hearts"]

    def of(self, user):
        """What its member is told of it."""
        one = self.them.get(user) or {"food": self.full, "hearts": self.hearts, "done": {}}
        return {"food": one["food"], "hearts": one["hearts"], "done": dict(one["done"])}

    # --- what changes it ---

    def mend(self, user, now):
        """Gives back the hearts that came back by now. Whether any did."""
        one = self.them.get(user)
        many = int((now - one["since"]) // self.mend_seconds) if one and one["since"] is not None else 0
        if many < 1:
            return False
        one["hearts"], one["since"] = min(self.hearts, one["hearts"] + many), one["since"] + many * self.mend_seconds
        self.rest(one, now)
        return True

    def rest(self, one, now):
        """Their hearts come back while they are fed enough, and only then."""
        fed = one["hearts"] < self.hearts and one["food"] >= self.mends
        one["since"] = (now if one["since"] is None else one["since"]) if fed else None
        self.turned = True

    def tire(self, user, now):
        """A point of effort: of food, or half a heart without any."""
        self.mend(user, now)
        one = self.one(user)
        if one["food"]:
            one["food"] -= 1
        else:
            one["hearts"] = max(0, one["hearts"] - 1)
        self.rest(one, now)

    def eat(self, user, key, now):
        """A meal. A ghost has a heart again."""
        self.mend(user, now)
        one = self.one(user)
        one["hearts"] = one["hearts"] or self.wakes
        one["food"] = min(self.full, one["food"] + self.feeds.get(key, 0) + (self.better(user, "cook") if key == self.cooked else 0))
        self.rest(one, now)

    def walk(self, user, tiles, now):
        """Whether that cost them something."""
        far, a_point = self.way.get(user, 0.0) + tiles, self.tiles + self.better(user, "gather")
        self.way[user] = far - a_point if far >= a_point else far
        if far < a_point:
            return False
        self.tire(user, now)
        return True

    def learn(self, user, deed):
        """They did that once more. (skill, level) when it made them better."""
        skill, before = self.teaches.get(deed), 0
        if skill is None:
            return None
        before, done = self.level(user, skill), self.one(user)["done"]
        done[skill] = done.get(skill, 0) + 1
        self.turned = True
        level = self.level(user, skill)
        return (skill, level) if level > before else None

    def kept(self):
        """All of it as it is now, for `save`, which writes beside the loop."""
        return {"about": "What members of the village ate, their hearts (in halves), and what they did how often (live.py)",
                "members": {user: {**one, "done": dict(one["done"])} for user, one in self.them.items()}}


class Animals:
    """The animals (animals.py, in walk.json). Where one is follows from the
    time, as on the page (web/animals.js, the same rules line by line): only
    what members change of it is kept here. `acts`: animal -> what it does
    instead for a while, [do, from, to, since, until], in seconds, and for one
    that finds its way [..., the places where it turns, how long it takes]. `meals`:
    animal -> [when it last ate, {user id: how many meals they gave it}]."""

    def __init__(self, path, kept_in):
        with open(path, encoding="utf-8") as f:
            said = json.load(f).get("animals") or {"kinds": {}, "animals": []}
        self.on, self.path, self.kinds = bool(said["animals"]), kept_in, said["kinds"]
        self.all = {one["id"]: one for one in said["animals"]}
        self.of_map = {}
        for one in said["animals"]:
            self.of_map.setdefault(one["map"], []).append(one)
        self.acts, self.meals, self.done, self.taking = {}, {}, {}, set()
        self.after = {}     # animal that finds its way -> ((the member it looked for a way to, where they were), when)
        if self.on and kept_in:
            self.load()

    def load(self):
        """As the furniture: a file that cannot be read stops the server."""
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)["meals"]
        except FileNotFoundError:
            return
        for animal_id, (at, by) in kept.items():
            if animal_id in self.all:
                self.meals[animal_id] = [float(at), {user: int(many) for user, many in by.items()}]

    def kind(self, one):
        return self.kinds[one["kind"]]

    # --- where it is, as web/animals.js has it ---

    @staticmethod
    def need(kind, at):
        """What sends it home at that moment, or None."""
        hour = at % DAY_SECONDS / DAY_SECONDS * 24
        fair = weather_of(int(at // SPELL_SECONDS)) == FAIR
        if kind["hours"] and (fair or kind["rain"] != "wakes"):
            first, last = kind["hours"]
            if not (first <= hour < last if first <= last else hour >= first or hour < last):
                return "sleep"
        return "shelter" if kind["rain"] == ("out" if fair else "in") else None

    def settled(self, one, kind, n):
        """(where it is once it has settled in that slot, what for)."""
        why = self.need(kind, n * kind["slot"] - one["seed"] % kind["slot"])
        if why:
            return one["home"], why
        last = next((back for back in range(8) if chance(n - back, one["seed"]) < kind["roams"]), 8)
        drawn, spots = chance(n - last, one["seed"] + 1), one["spots"]
        if kind["line"]:
            return [a + (b - a) * drawn for a, b in zip(*spots)], "rest"
        return spots[int(drawn * len(spots))], "rest"

    @staticmethod
    def far(a, b):
        return math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]))

    @staticmethod
    def between(a, b, k):
        return [a[n] + (b[n] - a[n]) * k for n in range(3)]

    def long(self, points):
        """How long the way through those points is, in tiles."""
        return sum(self.far(a, b) for a, b in zip(points, points[1:]))

    def along(self, points, k):
        """The place that far along it, from 0 to 1."""
        left = k * self.long(points)
        for a, b in zip(points, points[1:]):
            leg = self.far(a, b)
            if left < leg:
                return self.between(a, b, left / leg)
            left -= leg
        return points[-1]

    @staticmethod
    def way(one, came, there):
        """From one of its places to another, by those where it turns."""
        if not one.get("turns"):
            return [came, there]
        places = [*one["spots"], one["home"]]
        a, b = places.index(came), places.index(there)
        return [came, *(one["turns"].get(f"{a}-{b}") or reversed(one["turns"].get(f"{b}-{a}", []))), there]

    def life(self, one, at):
        """(its place, what it does) when nobody troubles it."""
        kind = self.kind(one)
        slot = kind["slot"]
        since = at + one["seed"] % slot
        n = int(since // slot)
        came, (there, why) = self.settled(one, kind, n - 1)[0], self.settled(one, kind, n)
        points = self.way(one, came, there)
        takes = min(self.long(points) / kind["speed"], slot * 0.8)
        into = since - n * slot
        return (self.along(points, into / takes), "go") if into < takes else (there, why)

    def state(self, one, at):
        """(its place, what it does), whatever members did."""
        act = self.acts.get(one["id"])
        if act is None or at < act[3]:
            return self.life(one, at)
        kind, (do, came, there, since, until, *found) = self.kind(one), act
        turns, takes = found or ([], self.far(came, there) / kind["dash"])
        if at < since + takes:
            return self.along([came, *turns, there], (at - since) / takes), {"fled": "flee", "back": "back"}.get(do, "come")
        if at < until:
            return there, do
        away, (place, doing) = self.far(there, self.life(one, until)[0]), self.life(one, at)
        # Nowhere to go back to, or nobody to see it: it is there
        if not away or do == "back" or do in kind["unseen"] and doing in kind["unseen"]:
            return place, doing
        if kind.get("finds"):
            return (there, do) if at < until + STANDS_SECONDS else (place, doing)
        back = min(8, max(0.5, away / kind["speed"]))
        return (self.between(there, place, (at - until) / back), "back") if at < until + back else (place, doing)

    # --- what members change ---

    def seen(self, one, doing):
        return doing not in self.kind(one)["unseen"]

    def hungry(self, one, at):
        kind = self.kind(one)
        return bool(kind["likes"]) and at - self.meals.get(one["id"], [0])[0] >= kind["hungry"] * DAY_SECONDS / 24

    def knows(self, one, user, many=None):
        """Whether that member fed it often enough to be no stranger."""
        many = self.kind(one)["trust"] if many is None else many
        return many > 0 and self.meals.get(one["id"], [0, {}])[1].get(user, 0) >= many

    def friends(self, user):
        """How many meals that member gave to each: said to them alone."""
        return {animal_id: by[user] for animal_id, (_, by) in self.meals.items() if user in by}

    def act(self, one, do, there, at, seconds, turns=(), pace=None):
        """It goes there, and stays so many seconds. `turns`: where it turns on
        the way, for one that finds its own, `pace` how fast it goes then."""
        kind, place = self.kind(one), self.state(one, at)[0]
        there = [*there, 0][:3]
        takes = self.long([place, *turns, there]) / (pace or kind["dash"])
        self.acts[one["id"]] = [do, place, there, at, at + takes + seconds] + ([[*turns], takes] if kind.get("finds") else [])

    def flee(self, one, x, y, at, seconds=None):
        """Away from that place: home when it is not seen there, or else to the furthest of its own."""
        kind = self.kind(one)
        away = lambda spot: (spot[0] - x) ** 2 + (spot[1] - y) ** 2
        there = one["home"] if "fled" in kind["unseen"] else max([*one["spots"], one["home"]], key=away)
        self.act(one, "fled", there, at, random.uniform(*kind["stays"]) if seconds is None else seconds)

    def eaten(self, one, user, at):
        """It had a meal from that member. OSError when that could not be kept."""
        by = {**self.meals.get(one["id"], [0, {}])[1]}
        by[user] = by.get(user, 0) + 1
        meals = {**self.meals, one["id"]: [at, by]}
        if self.path:
            save(self.path, {"about": "When the animals of the village last ate, and who fed them (live.py)", "meals": meals})
        self.meals = meals

    def told(self, map_id=None, at=None):
        """What a page is to know: the server's time, what they do instead of
        what the time says, and when each last ate. Not who fed them."""
        at = time.time() if at is None else at
        self.acts = {animal_id: act for animal_id, act in self.acts.items() if at < act[4] + 9}
        there = lambda animal_id: map_id is None or self.all[animal_id]["map"] == map_id
        return {"now": at, "acts": {animal_id: act for animal_id, act in self.acts.items() if there(animal_id)},
                "fed": {animal_id: meal[0] for animal_id, meal in self.meals.items() if there(animal_id)}}


def trail(free, start, goal, near, most=1500):
    """The shortest way on foot, by steps of half a tile, from a place to one
    that is `near(x, y)`: ([where it turns], where it ends), or None when none
    was found after so many places looked at. `free(x, y)`: whether one can
    stand there."""
    known = {}

    def clear(a, b):
        for at in Items.way(*a, *b):
            if at not in known:
                known[at] = free(*at)
            if not known[at]:
                return False
        return True

    first = tuple(round(QUARTERS * value) / QUARTERS for value in start[:2])
    left = lambda at: math.hypot(at[0] - goal[0], at[1] - goal[1])
    came, gone, queue, tried = {first: None}, {first: 0.0}, [(left(first), first)], set()
    while queue and len(tried) < most:
        _, at = heapq.heappop(queue)
        if at in tried:
            continue
        tried.add(at)
        if near(*at):
            break
        for dx, dy in STEPS:
            to, far = (at[0] + dx, at[1] + dy), gone[at] + math.hypot(dx, dy)
            if far < gone.get(to, math.inf) and clear(at, to):
                came[to], gone[to] = at, far
                heapq.heappush(queue, (far + left(to), to))
    else:
        return None
    steps = [at]
    while came[steps[-1]]:
        steps.append(came[steps[-1]])
    steps.reverse()
    # Straight on wherever nothing stands in between
    turns, last = [], first
    for before, at in zip(steps[1:], steps[2:]):
        if not clear(last, at):
            turns.append(before)
            last = before
    return [[*turn, 0] for turn in turns], [*steps[-1], 0]


def walkable(world, map_id, x, y):
    """Whether one can stand at that place: nothing under their feet."""
    known = world.get(map_id)
    return bool(known) and all(0 <= across < QUARTERS * known[0] and 0 <= down < QUARTERS * known[1] and (across, down) not in known[2]
                               for across, down in feet(x, y))


def place_of(message):
    """The place a message names, or None: by quarters, a facing of 0 to 3."""
    x, y, f = quarter(message.get("x")), quarter(message.get("y")), message.get("f", 0)
    if x is None or y is None or not isinstance(f, int) or isinstance(f, bool) or not 0 <= f <= 3:
        return None
    return x, y, f


# --- the homeserver, asked from a thread ---

def ask(url, bearer=None, timeout=8, most=ANSWER_BYTES):
    """(status, JSON or None). 0 when nothing answered."""
    headers = {"Accept": "application/json"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read(most)
            return response.status, json.loads(text) if text else {}
    except urllib.error.HTTPError as error:
        return error.code, None
    except (OSError, ValueError):
        return 0, None


def whose(synapse, server_name, token):
    """The account an OpenID token belongs to, as the homeserver says:
    a user id, "" for a token it does not know, None when it did not answer."""
    status, body = ask(f"{synapse}/_matrix/federation/v1/openid/userinfo?access_token={urllib.parse.quote(token, safe='')}")
    if status == 200 and isinstance(body, dict):
        user = body.get("sub")
        if (isinstance(user, str) and len(user) <= 255 and USER_ID.fullmatch(user)
                and user.endswith(":" + server_name)):
            return user
        return ""
    return "" if status in (400, 401, 403) else None


def sound_of(speech, who, text, timeout=12):
    """(status, wav) as the speech server answers: 200 and the sound of a
    line, 204 when there is nothing in it to say, 0 when nothing answered."""
    request = urllib.request.Request(speech + "/speak", data=json.dumps({"who": who, "text": text}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            sound = response.read(SOUND_BYTES + 1)
            if response.status == 204:
                return 204, b""
            if response.status != 200 or len(sound) > SOUND_BYTES or sound[:4] != b"RIFF" or sound[8:12] != b"WAVE":
                return 502, b""
            return 200, sound
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (OSError, ValueError):
        return 0, b""


class Straight(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


STRAIGHT = urllib.request.build_opener(Straight)


def fetched(url, most, timeout=8):
    """(status, bytes) of an address outside the stack: no redirect is
    followed, and 0 stands for no answer or one longer than `most`."""
    try:
        with STRAIGHT.open(url, timeout=timeout) as response:
            body = response.read(most + 1)
            return (response.status, body) if len(body) <= most else (0, b"")
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (OSError, ValueError, http.client.HTTPException):
        return 0, b""


class Videos:
    """What YouTube says to anyone of a video, asked once for every page."""

    def __init__(self):
        self.titles, self.pictures = (setting(name).rstrip("/") for name in ("VILLAGE_YOUTUBE", "VILLAGE_YOUTUBE_PICTURES"))
        self.on = bool(self.titles and self.pictures)
        self.kept = collections.OrderedDict()   # id -> (good until, what is told of it), the oldest first
        self.asking = {}                        # id -> the question being asked for it
        self.turn = asyncio.Semaphore(4)

    def read(self, video):
        """(how long it is good for, what is told of it)."""
        link = urllib.parse.quote("https://www.youtube.com/watch?v=" + video, safe="")
        status, body = fetched(f"{self.titles}/oembed?format=json&url={link}", ANSWER_BYTES)
        # None, a private one, or one its owner lets nobody show elsewhere
        if status in (400, 401, 403, 404):
            return NO_VIDEO_SECONDS, {"error": "unknown"}
        try:
            said = json.loads(body) if status == 200 else {}
            # Of some it gives the title in the frame's tag alone
            title = said["title"] if "title" in said else html.unescape(re.search(r' title="([^"]*)"', said["html"])[1])
        except (ValueError, TypeError, KeyError):
            title = None
        if not isinstance(title, str):
            return RETRY_SECONDS, {"error": "unreachable"}
        told = {"title": title[:200]}
        status, picture = fetched(f"{self.pictures}/vi/{video}/mqdefault.jpg", STILL_BYTES)
        if status != 200 or picture[:3] != b"\xff\xd8\xff":
            return RETRY_SECONDS, told
        return VIDEO_SECONDS, {**told, "picture": base64.b64encode(picture).decode()}

    async def ask(self, video):
        try:
            async with self.turn:
                seconds, told = await asyncio.to_thread(self.read, video)
        finally:
            del self.asking[video]
        self.kept.pop(video, None)
        self.kept[video] = (time.monotonic() + seconds, told)
        while len(self.kept) > VIDEOS:
            self.kept.popitem(last=False)
        return told

    async def about(self, video):
        until, told = self.kept.get(video, (0, None))
        if time.monotonic() < until:
            return told
        if video not in self.asking:
            self.asking[video] = asyncio.ensure_future(self.ask(video))
        # Whoever stops waiting does not stop it for the others
        return await asyncio.shield(self.asking[video])


class Music:
    """What plays in the club since when, and what comes after it."""

    name, counted_as, about = "music", "tracks", "What plays in the club of the village (live.py)"

    def __init__(self, map_id, kept_in):
        self.map, self.path = map_id, kept_in
        self.timer = None       # goes on to the next one
        self.writing = asyncio.Lock()
        self.now = None         # {"k", "id", "title", "by", "at", "seconds"}: when it began, how long it is once known, 0 for a live one
        self.next = []          # the same without the two last ones, in their order
        self.last = 0           # each one added has a number of its own, `k`: a page names one and not a place in the list
        if self.map:
            self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                kept = json.load(f)
            now, waiting = kept["now"], kept["next"][:TRACKS]
            for entry in [*([now] if now else []), *waiting]:
                if not (VIDEO_ID.fullmatch(entry["id"]) and USER_ID.fullmatch(entry["by"]) and type(entry["k"]) is int
                        and (entry["title"] is None or isinstance(entry["title"], str))):
                    raise ValueError("an entry that is none")
            if now and not (type(now["at"]) in (int, float) and (now["seconds"] is None or type(now["seconds"]) is int)):
                raise ValueError("a beginning that is none")
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError) as error:
            return print(f"{self.name}: the list kept is not read: {type(error).__name__}: {error}", flush=True)
        self.now, self.next = now, waiting
        self.last = max([entry["k"] for entry in [*([now] if now else []), *waiting]], default=0)

    def kept(self):
        return {"about": self.about, "now": self.now, "next": self.next}

    def until(self):
        """When what plays is over, on time.time(), or None when nothing does."""
        if not self.now:
            return None
        seconds = self.now["seconds"]
        long = UNSAID_SECONDS if seconds is None else seconds + TRACK_REST if seconds else TRACK_SECONDS
        return self.now["at"] + min(long, TRACK_SECONDS)

    def add(self, video, title, user):
        self.last += 1
        self.next.append({"k": self.last, "id": video, "title": title, "by": user})
        if not self.now:
            self.go_on()

    def go_on(self):
        """The next one plays, from its beginning, or nothing when there is none."""
        self.now = {**self.next.pop(0), "at": time.time(), "seconds": None} if self.next else None

    def drop(self, k):
        """Takes one that waits off the list. False when it does not wait."""
        left = [entry for entry in self.next if entry["k"] != k]
        if len(left) == len(self.next):
            return False
        self.next = left
        return True

    def lasts(self, k, seconds):
        """How long what plays is, as a page heard it. A longer one is taken
        over what was said before, since no video plays past its end: what a
        page heard first may have been of something else, an advertisement.
        True when it changed."""
        if not self.now or self.now["k"] != k:
            return False
        said = self.now["seconds"]
        if said is not None and (said == 0 or 0 < seconds <= said or seconds == 0):
            return False
        self.now["seconds"] = seconds
        return True

    def told(self, names=True):
        def one(entry):
            return {"k": entry["k"], "id": entry["id"], "title": entry["title"], **({"by": entry["by"]} if names else {})}
        now = self.now and {**one(self.now), "into": max(0, round((time.time() - self.now["at"]) * 1000)), "seconds": self.now["seconds"]}
        return {"map": self.map, "now": now, "next": [one(entry) for entry in self.next]}


class Film(Music):
    """What plays on the screen of the cinema. Nobody ends it for the others
    by themselves there, but for who added it: neither by asking for the next
    one (Village.outvoted), nor by saying that it is shorter than it is."""

    name, counted_as, about = "film", "films", "What plays in the cinema of the village (live.py)"

    def __init__(self, map_id, kept_in):
        self.votes = set()      # who asked for the next one
        self.asked = None       # [how many of them sit there, how many it takes], or None
        self.said = {}          # member -> how long their page heard it is
        super().__init__(map_id, kept_in)

    def go_on(self):
        super().go_on()
        self.votes, self.asked, self.said = set(), None, {}

    def heard(self, k, seconds, user, audience):
        """How long it is, as the page of that member heard it. The longest
        that was said counts, a live one being longer than any: an
        advertisement is shorter than what it comes before. The film ends
        there once who added it said so, or half of those who sit, when
        anybody does; until then it is given ten minutes at least. True when
        it changed."""
        if not self.now or self.now["k"] != k:
            return False
        self.said[user] = seconds
        before = self.now["seconds"], self.now.get("sure", False)
        every = [*self.said.values(), *([] if before[0] is None else [before[0]])]
        self.now["seconds"] = 0 if 0 in every else max(every)
        self.now["sure"] = before[1] or self.now["by"] in self.said or 0 < len(audience) <= 2 * len(audience & set(self.said))
        return before != (self.now["seconds"], self.now["sure"])

    def until(self):
        over = super().until()
        return over if not self.now or self.now.get("sure") else max(over, self.now["at"] + UNSAID_SECONDS)

    def told(self, names=True):
        return {**super().told(names), **({"asked": self.asked} if self.now and self.asked else {})}


class Space:
    """The community's space, as the village's own account sees it. Every
    answer is None when the homeserver gave none: nobody is let through on
    a question it did not answer."""

    def __init__(self):
        self.synapse = setting("VILLAGE_SYNAPSE").rstrip("/")
        self.id, self.token = setting("VILLAGE_SPACE").strip(), setting("VILLAGE_TOKEN").strip()
        self.on = bool(self.id and self.token)

    def get(self, version, what, most=ANSWER_BYTES):
        status, body = ask(f"{self.synapse}/_matrix/client/{version}/rooms/{urllib.parse.quote(self.id, safe='')}/{what}",
                           bearer=self.token, most=most)
        if status == 200 and isinstance(body, dict):
            return body
        print(f"links: the space's {what.split('?')[0]} not read ({status or 'no answer'})", flush=True)
        return None

    def levels(self):
        return self.get("v3", "state/m.room.power_levels")

    @staticmethod
    def may(levels, user):
        """Whether these levels let that member change what the space holds."""
        whole = lambda value: isinstance(value, int) and not isinstance(value, bool)
        events, users = levels.get("events"), levels.get("users")
        needed = events.get("m.space.child") if isinstance(events, dict) else None
        if needed is None:
            needed = levels.get("state_default", 50)
        has = users.get(user) if isinstance(users, dict) else None
        if has is None:
            has = levels.get("users_default", 0)
        # Above zero whatever the space says: a space anyone may fill does
        # not make everyone who walks in a manager
        return whole(needed) and whole(has) and has >= max(needed, 1)

    def banned(self, user):
        """Whether that member is banned from the space. Who never was in it
        is not."""
        status, body = ask(f"{self.synapse}/_matrix/client/v3/rooms/{urllib.parse.quote(self.id, safe='')}"
                           f"/state/m.room.member/{urllib.parse.quote(user, safe='')}", bearer=self.token)
        if status == 200 and isinstance(body, dict):
            return body.get("membership") == "ban"
        if status == 404:
            return False
        print(f"furniture: whether a member is banned from the space not read ({status or 'no answer'})", flush=True)
        return None

    def rooms(self):
        """The rooms one can talk in under the space, in its order: a list of
        {"room", "name", "under"}, the last being the space each is in."""
        found, over, seen, since = [], {}, set(), ""
        for _ in range(SPACE_PAGES):
            page = self.get("v1", f"hierarchy?limit=50&max_depth={SPACE_DEPTH}" + since, PAGE_BYTES)
            if page is None or not isinstance(page.get("rooms"), list):
                return None
            for entry in page["rooms"]:
                room = entry.get("room_id") if isinstance(entry, dict) else None
                if not isinstance(room, str) or not ROOM_ID.fullmatch(room) or room in seen:
                    continue
                seen.add(room)
                name = entry.get("name") or entry.get("canonical_alias")
                name = " ".join(name.split())[:80] if isinstance(name, str) else ""
                if entry.get("room_type") == "m.space":
                    # The space itself needs no title over its own rooms
                    for child in entry.get("children_state") or []:
                        if isinstance(child, dict):
                            over.setdefault(child.get("state_key"), "" if room == self.id else name)
                elif not entry.get("room_type") and not entry.get("encryption"):
                    found.append({"room": room, "name": name or room})
            following = page.get("next_batch")
            if not isinstance(following, str) or not following:
                break
            since = "&from=" + urllib.parse.quote(following, safe="")
        return [{**entry, "under": over.get(entry["room"], "")} for entry in found]


# --- the WebSocket ---

def frame(opcode, payload=b""):
    size = len(payload)
    if size < 126:
        head = bytes([0x80 | opcode, size])
    elif size < 65536:
        head = bytes([0x80 | opcode, 126]) + struct.pack(">H", size)
    else:
        head = bytes([0x80 | opcode, 127]) + struct.pack(">Q", size)
    return head + payload


class Connection:
    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.seen = time.monotonic()
        self.user = None
        self.map = None             # where the member stands, once placed
        self.x = self.y = self.f = 0
        self.closed = False
        self.away = None            # what takes the member out, once their page went silent
        self.messages = Budget(80, 40)
        self.moves = Budget(96, 48)     # in quarters of a tile: 13 a second walked, 23 sprinted, 33 aslant
        self.places = Budget(8, 0.5)
        self.pokes = Budget(4, 0.5)
        self.speeches = Budget(8, 0.5)
        self.waiting = 0                # lines asked for and not yet answered
        self.sounds = asyncio.Lock()    # one sound at a time, in the order asked
        self.sounding = False           # a sound is on its way: `hand` waits for it, with its own limit
        self.links = Budget(10, 0.2)    # questions about the rooms, asked and written
        self.linking = False            # one of them is being answered
        self.furnishes = Budget(30, 2)
        self.furnishing = False         # a change of the furniture is being made
        self.claims = Budget(6, 0.2)
        self.claiming = False           # a parcel is being claimed or given back
        self.builds = Budget(10, 0.5)
        self.building = False           # a house is being built or taken down
        self.strokes = Budget(20, 2)
        self.painting = False           # some tiles are being painted
        self.banned, self.banned_at = None, 0.0     # what the space last said of them
        self.seat = None                # (piece id, place) while they sit: they keep the tile they came from
        self.sits = Budget(8, 1)
        self.uses = Budget(4, 0.5)
        self.videos = Budget(12, 0.5)
        self.tracks = Budget(12, 0.5)
        self.tracking = False           # a change of the music they asked for is being made
        self.carries = Budget(16, 4)
        self.carrying = False           # a thing is being picked up, laid down or put on
        self.working = False            # they stay somewhere for a while, to fish or to grill
        self.moved = asyncio.Event()    # set by their next step, which ends that
        self.walked = 0.0               # when they last made a step
        self.landed = -60.0             # and when they last pulled a fish out of the water
        self.tending = False            # they are doing something with an animal

    def send(self, message):
        if self.closed:
            return
        self.writer.write(frame(TEXT, json.dumps(message, separators=(",", ":")).encode()))
        if not self.sounding and self.writer.transport.get_write_buffer_size() > BACKLOG_BYTES:
            self.abort()

    def abort(self):
        self.closed = True
        self.writer.transport.abort()

    def close(self, code=1000, why=""):
        """Tells the page why, then the close frame. The socket itself is
        closed by whoever serves the connection."""
        if self.closed:
            return
        if why:
            self.send({"t": "bye", "why": why})
        self.closed = True
        try:
            self.writer.write(frame(CLOSE, struct.pack(">H", code)))
        except OSError:
            pass

    async def receive(self):
        """The next message of the page, as a dict."""
        while True:
            first, second = await self.reader.readexactly(2)
            opcode, size = first & 0x0F, second & 0x7F
            # A browser masks what it sends, never splits a message this
            # short and uses no extension, since none was agreed
            if first & 0x70 or not second & 0x80:
                raise Gone(1002)
            if size == 126:
                size = struct.unpack(">H", await self.reader.readexactly(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", await self.reader.readexactly(8))[0]
            if size > FRAME_BYTES or (opcode >= 8 and size > 125):
                raise Gone(1009)
            if not first & 0x80 or opcode == 0:
                raise Gone(1003)
            mask = await self.reader.readexactly(4)
            data = bytes(value ^ mask[i & 3] for i, value in enumerate(await self.reader.readexactly(size)))
            if self.closed:
                raise Gone()    # closed from elsewhere (replaced): nothing it says counts any more
            self.seen = time.monotonic()
            if opcode == PING:
                self.writer.write(frame(PONG, data))
            elif opcode == PONG:
                pass
            elif opcode == CLOSE:
                raise Gone(1000)
            elif opcode == TEXT:
                try:
                    message = json.loads(data.decode("utf-8"))
                except ValueError:
                    raise Gone(1007) from None
                if not isinstance(message, dict):
                    raise Gone(1007)
                return message
            else:
                raise Gone(1003)


class Village:
    def __init__(self):
        self.world = load_world(setting("VILLAGE_WALK"))    # and the rooms of the houses that stand (lay)
        self.first_rooms = load_rooms(setting("VILLAGE_ROOMS"), self.world)
        self.furniture = Furniture(setting("VILLAGE_WALK"), setting("VILLAGE_FURNITURE"),
                                   lambda parcel_id: self.parcels.owner(parcel_id), setting("VILLAGE_HOUSES"), setting("VILLAGE_PAINT"))
        self.houses, self.paint = self.furniture.houses, self.furniture.paint
        self.voices = Voices(setting("VILLAGE_WALK"))
        self.links_path = setting("VILLAGE_LINKS")
        # A room linked to the inside of a house stays when the house goes
        self.links = load_links(self.links_path, {**self.world, **self.furniture.grounds})
        self.space = Space()
        self.levels, self.levels_at = None, 0.0             # as last read, for whoever comes in
        self.writing = asyncio.Lock()                       # one change of the links at a time
        self.parcels = Parcels((parcel_id for ground in self.furniture.grounds.values() for parcel_id in ground.parcels),
                               setting("VILLAGE_PARCELS"))
        self.placing = asyncio.Lock()                       # one change of the furniture, the parcels, the houses or the paint at a time
        for map_id in self.furniture.grounds:
            self.lay(map_id)
        self.items = Items(setting("VILLAGE_WALK"), setting("VILLAGE_ITEMS"))
        self.animals = Animals(setting("VILLAGE_WALK"), setting("VILLAGE_ANIMALS"))
        self.body = Body(setting("VILLAGE_WALK"), setting("VILLAGE_BODY") if self.items.on else "", setting("VILLAGE_ITEMS").removesuffix(".json") + ".log")
        self.items.better = self.body.better
        self.embodying, self.unkept = asyncio.Lock(), False     # one writing of it at a time, and whether the last one failed
        self.carrying = asyncio.Lock()                      # one change of what is carried at a time. Taken after `placing`, never before
        if self.items.on:
            self.items.grow(self.good_spot())
        self.origins = {origin.strip().rstrip("/") for origin in setting("VILLAGE_ORIGINS").split(",") if origin.strip()}
        self.path = setting("VILLAGE_PATH")
        self.synapse = setting("VILLAGE_SYNAPSE").rstrip("/")
        self.server_name = setting("VILLAGE_SERVER_NAME")
        self.speech = setting("VILLAGE_SPEECH").rstrip("/")
        self.videos = Videos()
        music = setting("VILLAGE_MUSIC")
        if music and music not in self.world:
            print(f"music: this world has no map {music!r}: there is none", flush=True)
            music = ""
        self.music = Music(music, setting("VILLAGE_MUSIC_KEPT"))
        film = setting("VILLAGE_FILM")
        if film and film not in self.world:
            print(f"film: this world has no map {film!r}: there is none", flush=True)
            film = ""
        self.film = Film(film, setting("VILLAGE_FILM_KEPT"))
        try:
            self.id = pathlib.Path(setting("VILLAGE_ID")).read_text(encoding="utf-8").strip()
        except OSError:
            self.id = ""
        self.connections = set()
        self.members = {}                                   # user id -> their one connection, a silent one for a while
        self.outdoors = {map_id for map_id, ground in self.furniture.grounds.items() if ground.doors}    # where the buildings are
        self.away_seconds = float(setting("VILLAGE_AWAY"))
        self.maps = {map_id: set() for map_id in {**self.world, **self.furniture.grounds}}  # map id -> connections placed there
        self.asking = asyncio.Semaphore(ASKING)
        self.tasks = set()                                  # what runs on its own, kept until it ends
        self.kept = collections.OrderedDict()               # (who, text) as a hash -> the sound, the oldest first
        self.kept_bytes = 0
        self.making = {}                                    # the same -> the question being asked for it
        self.saying = asyncio.Semaphore(SAYING)
        self.handing = asyncio.Semaphore(HANDING)
        self.counts = {"hello": 0, "refused": 0, "lost": 0, "spoken": 0, "made": 0, "links": 0,
                       "furnished": 0, "claimed": 0, "built": 0, "strokes": 0, "tracks": 0, "films": 0, "taken": 0, "laid": 0, "used": 0, "tended": 0}
        self.started = time.time()
        self.wind_show(self.music)
        self.wind_show(self.film)

    # --- the rooms, and who may link them ---

    @property
    def rooms(self):
        """map id -> {"room", "name"}: what managers chose, and rooms.json
        for the maps they left alone."""
        rooms = {**self.first_rooms, **self.links}
        return {map_id: {"room": entry["room"], "name": entry["name"]} for map_id, entry in rooms.items() if entry["room"]}

    async def manager(self, user, fresh=False):
        """Whether that member may link rooms: True, False, or None when the
        homeserver did not say. `fresh` asks it now, whatever it said before."""
        if not self.space.on:
            return False
        if fresh or self.levels is None or time.monotonic() - self.levels_at > LEVELS_SECONDS:
            async with self.asking:
                self.levels = await asyncio.to_thread(self.space.levels)
            self.levels_at = time.monotonic()
        return None if self.levels is None else self.space.may(self.levels, user)

    async def tell_manager(self, connection):
        if await self.manager(connection.user):
            connection.send({"t": "manager"})

    def about_links(self, connection, message):
        """A question about the rooms, answered on its own: the homeserver is
        asked, and the member may walk meanwhile."""
        n, kind = message.get("n"), message["t"]
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        if connection.linking or not connection.links.take():
            return connection.send({"t": kind, "n": n, "error": "slow down"})
        connection.linking = True
        self.own(asyncio.ensure_future(self.answer_links(connection, n, kind, message)))

    async def answer_links(self, connection, n, kind, message):
        try:
            may = await self.manager(connection.user, fresh=True)
            if not may:
                return connection.send({"t": kind, "n": n, "error": "unreachable" if may is None else "refused"})
            map_id = message.get("map")
            if kind == "link" and not (isinstance(map_id, str) and map_id in self.world):
                return connection.send({"t": kind, "n": n, "error": "unknown"})
            async with self.asking:
                choices = await asyncio.to_thread(self.space.rooms)
            if choices is None:
                return connection.send({"t": kind, "n": n, "error": "unreachable"})
            if kind == "choices":
                return connection.send({"t": kind, "n": n, "rooms": choices})
            error = await self.link(connection.user, map_id, message.get("room"), choices)
            connection.send({"t": kind, "n": n, **({"error": error} if error else {})})
        finally:
            connection.linking = False

    async def link(self, user, map_id, room, choices):
        """Puts a room on a map, or none, for a manager. What went wrong, or None."""
        name = ""
        if room is not None:
            name = next((choice["name"] for choice in choices if choice["room"] == room), None)
            if name is None:
                return "unknown"
        async with self.writing:
            links = {**self.links, map_id: {"room": room, "name": name, "by": user, "at": int(time.time())}}
            try:
                await asyncio.to_thread(save_links, self.links_path, links)
            except OSError as error:
                print(f"links: not kept: {type(error).__name__}: {error}", flush=True)
                return "not kept"
            self.links = links
        self.counts["links"] += 1
        print(f"link {map_id} -> {room or 'no room'} by {user}", flush=True)
        for connection in list(self.members.values()):
            connection.send({"t": "rooms", "rooms": self.rooms})

    # --- the furniture ---

    def lay(self, map_id):
        """The tiles of a map, as its furniture and the houses leave them. The
        room of a house that does not stand is no map one can be on, and a
        barred one is left as load_world has it: shut."""
        if self.houses.shut(map_id):
            self.world.pop(map_id, None)
            return
        ground = self.furniture.grounds[map_id]
        if ground.barred:
            return
        self.world[map_id] = (ground.width, ground.height, self.furniture.blocked(map_id, self.furniture.pieces[map_id]))

    def about_furniture(self, connection, message):
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = None
        if not self.furniture.on:
            why = "off"
        elif connection.furnishing or not connection.furnishes.take():
            why = "slow down"
        if why:
            return connection.send({"t": "furnish", "n": n, "error": why})
        connection.furnishing = True
        self.own(asyncio.ensure_future(self.answer_furniture(connection, n, message)))

    async def answer_furniture(self, connection, n, message):
        try:
            error = await self.furnish(connection, message)
            connection.send({"t": "furnish", "n": n, **({"error": error} if error else {})})
        finally:
            connection.furnishing = False

    async def kept_out(self, connection):
        """Why a member may neither furnish nor claim, or None: banned from
        the space, or nobody says."""
        if self.space.on and (connection.banned is None or time.monotonic() - connection.banned_at > BANNED_SECONDS):
            async with self.asking:
                connection.banned = await asyncio.to_thread(self.space.banned, connection.user)
            connection.banned_at = time.monotonic()
            if connection.banned is None:
                return "unreachable"
        return "refused" if connection.banned else None

    async def furnish(self, connection, message):
        """Makes the change a member asks for, and tells everyone. What went
        wrong, or None."""
        why = await self.kept_out(connection)
        if why:
            return why
        async with self.placing:
            # They furnish where they stand: not a map they left meanwhile
            map_id = connection.map
            if connection.closed or map_id is None or message.get("map") != map_id:
                return "lost"
            if message.get("do") in ("move", "erase") and self.seated(map_id, message.get("id")):
                return "seated"
            people = set().union(*(feet(other.x, other.y) for other in self.maps[map_id]))
            why, piece_id, piece = self.furniture.ask(map_id, message, people, connection.user)
            if why:
                return why
            try:
                await asyncio.to_thread(self.furniture.keep, map_id, piece_id, piece, connection.user)
            except OSError as error:
                print(f"furniture: not kept: {type(error).__name__}: {error}", flush=True)
                return "not kept"
            self.lay(map_id)
            # Whoever sat down on it while it was being written
            for other in self.seated(map_id, piece_id):
                other.seat = None
                other.send({"t": "stand"})
                self.tell_others(other, {"t": "move", **self.where(other)})
            # Told while the next change waits: every page gets them in order
            self.counts["furnished"] += 1
            for other in list(self.members.values()):
                other.send({"t": "furniture", "map": map_id, "put": [[piece_id, piece.key, piece.x, piece.y]] if piece else [],
                            "gone": [] if piece else [piece_id]})
        return None

    # --- the parcels ---

    def about_parcels(self, connection, message):
        n, kind = message.get("n"), message["t"]
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        if connection.claiming or not connection.claims.take():
            return connection.send({"t": kind, "n": n, "error": "slow down"})
        connection.claiming = True
        self.own(asyncio.ensure_future(self.answer_parcels(connection, n, kind, message.get("id"))))

    async def answer_parcels(self, connection, n, kind, parcel_id):
        try:
            if not isinstance(parcel_id, str) or parcel_id not in self.parcels.known:
                error = "unknown"
            else:
                error = await (self.claim if kind == "claim" else self.free)(connection.user, parcel_id, connection)
            connection.send({"t": kind, "n": n, **({"error": error} if error else {})})
        finally:
            connection.claiming = False

    async def claim(self, user, parcel_id, connection):
        """Gives a member the parcel they ask for: nobody's, and their only
        one. What went wrong, or None."""
        why = await self.kept_out(connection)
        if why:
            return why
        async with self.placing:
            if self.parcels.owner(parcel_id):
                return "taken"
            if self.parcels.of(user):
                return "one"
            return await self.give(parcel_id, user, user)

    async def free(self, user, parcel_id, connection):
        """Takes a parcel back from whoever has it: themselves, or anyone
        for a manager. What stands on it stays."""
        may = self.parcels.owner(parcel_id) == user or await self.manager(user, fresh=True)
        if not may:
            return "unreachable" if may is None else "refused"
        async with self.placing:
            whose = self.parcels.owner(parcel_id)
            if not whose:
                return "unknown"
            # It was theirs when they asked, and is another's by now
            if whose != user and not await self.manager(user):
                return "refused"
            return await self.give(parcel_id, None, user)

    async def give(self, parcel_id, user, by):
        was = self.parcels.owner(parcel_id)
        try:
            await asyncio.to_thread(self.parcels.keep, parcel_id, user, by)
        except OSError as error:
            print(f"parcels: not kept: {type(error).__name__}: {error}", flush=True)
            return "not kept"
        self.counts["claimed"] += 1
        print(f"parcel {parcel_id}: {was or 'nobody'} -> {user or 'nobody'} by {by}", flush=True)
        for other in list(self.members.values()):
            other.send({"t": "parcels", "parcels": self.parcels.told()})
        return None

    # --- the houses ---

    def about_houses(self, connection, message):
        n, kind = message.get("n"), message["t"]
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        if connection.building or not connection.builds.take():
            return connection.send({"t": kind, "n": n, "error": "slow down"})
        connection.building = True
        self.own(asyncio.ensure_future(self.answer_houses(connection, n, kind, message)))

    async def answer_houses(self, connection, n, kind, message):
        try:
            answer = await (self.build if kind == "build" else self.raze)(connection, message)
            connection.send({"t": kind, "n": n, **({"error": answer} if isinstance(answer, str) else answer or {})})
        finally:
            connection.building = False

    async def build(self, connection, message):
        """Builds a house on the parcel of whoever asks. What went wrong, None,
        or how many pieces would go with it."""
        why = await self.kept_out(connection)
        if why:
            return why
        look, where, user = message.get("look"), place_of({"x": message.get("x"), "y": message.get("y")}), connection.user
        async with self.placing:
            parcel_id = self.parcels.of(user)
            if not parcel_id or not isinstance(look, str) or look not in self.houses.looks:
                return "unknown" if parcel_id else "parcel"
            map_id = self.furniture.stands_on[parcel_id]
            people = set().union(*(feet(other.x, other.y) for other in self.maps[map_id] if other is not connection))
            why, under = self.furniture.fits(parcel_id, look, *where[:2], people) if where else ("outside", None)
            if why:
                return why
            if any(self.seated(map_id, piece_id) for piece_id in under):
                return "seated"
            walls = self.furniture.walls_under(parcel_id, {"look": look, "x": where[0], "y": where[1]})
            if (under or walls) and message.get("clear") is not True:
                return {"error": "pieces", "count": len(under), **({"walls": len(walls)} if walls else {})}
            why = await self.keep_house(parcel_id, {"look": look, "x": where[0], "y": where[1]}, user)
            if why:
                return why
            if under:
                await asyncio.to_thread(self.furniture.make_room, map_id, under, user)
            if walls:
                await asyncio.to_thread(self.paint.keep, "walls", map_id, walls, None, user, True)
            self.lay(map_id)
            # Whoever stands in it now: the one who built it, or somebody who
            # walked there while it was being written
            back = self.houses.tile(self.houses.built[parcel_id], "back")
            for other in list(self.maps[map_id]):
                if not walkable(self.world, map_id, other.x, other.y):
                    self.place(other, map_id, *back, 0)
            for other in list(self.members.values()):
                if under:
                    other.send({"t": "furniture", "map": map_id, "put": [], "gone": under})
                if walls:
                    other.send({"t": "painted", "map": map_id, "ground": {}, "walls": {"": rows_of(walls)}})
                other.send({"t": "houses", "houses": self.houses.told()})
            if self.items.on:
                await self.clear_ground(map_id, parcel_id)
        return None

    async def raze(self, connection, message):
        """Takes a house down, for whoever has its parcel or for a manager. What
        went wrong, or None."""
        user, parcel_id = connection.user, message.get("id")
        if not isinstance(parcel_id, str) or parcel_id not in self.houses.parcels:
            return "unknown"
        may = self.parcels.owner(parcel_id) == user or await self.manager(user, fresh=True)
        if not may:
            return "unreachable" if may is None else "refused"
        async with self.placing:
            house = self.houses.built.get(parcel_id)
            if not house:
                return "unknown"
            # It was on their parcel when they asked, and is on another's by now
            if self.parcels.owner(parcel_id) != user and not await self.manager(user):
                return "refused"
            why = await self.keep_house(parcel_id, None, user)
            if why:
                return why
            # Those inside are before its door, told or not: their page goes
            # there by itself once it knows
            for other in list(self.maps[self.houses.parcels[parcel_id]["inside"]]):
                self.place(other, self.furniture.stands_on[parcel_id], *self.houses.tile(house, "back"), 0)
            for other in list(self.members.values()):
                other.send({"t": "houses", "houses": self.houses.told()})
        return None

    async def keep_house(self, parcel_id, house, user):
        try:
            await asyncio.to_thread(self.houses.keep, parcel_id, house, user)
        except OSError as error:
            print(f"houses: not kept: {type(error).__name__}: {error}", flush=True)
            return "not kept"
        self.lay(self.furniture.stands_on[parcel_id])
        self.lay(self.houses.parcels[parcel_id]["inside"])
        self.counts["built"] += 1
        print(f"house {parcel_id}: {house['look'] if house else 'taken down'} by {user}", flush=True)

    # --- the ground and the walls ---

    def about_paint(self, connection, message):
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = None
        if not self.paint.on:
            why = "off"
        elif connection.painting or not connection.strokes.take():
            why = "slow down"
        if why:
            return connection.send({"t": "paint", "n": n, "error": why})
        connection.painting = True
        self.own(asyncio.ensure_future(self.answer_paint(connection, n, message)))

    async def answer_paint(self, connection, n, message):
        try:
            error = await self.stroke(connection, message)
            connection.send({"t": "paint", "n": n, **({"error": error} if error else {})})
        finally:
            connection.painting = False

    async def stroke(self, connection, message):
        """Paints what a member asks for, and tells everyone. What went wrong,
        or None."""
        why = await self.kept_out(connection)
        if why:
            return why
        user, manages = connection.user, False
        # They paint where they stand, as they furnish
        lost = lambda: connection.closed or connection.map is None or message.get("map") != connection.map
        ask = lambda: self.furniture.stroke(
            connection.map, message, set().union(*(feet(other.x, other.y) for other in self.maps[connection.map])), user, manages,
            {(other.x, other.y) for other in self.others(connection)})
        # Whether they manage is asked before anyone is made to wait for it,
        # and only for what is on no parcel
        if not lost() and ask()[0] == "manager":
            manages = await self.manager(user, fresh=True)
            if not manages:
                return "unreachable" if manages is None else "manager"
        async with self.placing:
            if lost():
                return "lost"
            map_id, do, key = connection.map, message.get("do"), message.get("key")
            why, tiles = ask()
            if why:
                return why
            try:
                await asyncio.to_thread(self.paint.keep, do, map_id, tiles, key, user)
            except OSError as error:
                print(f"paint: not kept: {type(error).__name__}: {error}", flush=True)
                return "not kept"
            self.lay(map_id)
            self.counts["strokes"] += 1
            told = {"ground": {}, "walls": {}, do: self.paint.now(do, map_id, tiles)}
            for other in list(self.members.values()):
                other.send({"t": "painted", "map": map_id, **told})
        return None

    async def first_look(self):
        """Said once at the start: whether the space can be read, and how many
        may link rooms, which nothing else shows until a manager comes."""
        self.levels, self.levels_at = await asyncio.to_thread(self.space.levels), time.monotonic()
        if self.levels is not None:
            users = self.levels.get("users")
            count = sum(1 for user in users if self.space.may(self.levels, user)) if isinstance(users, dict) else 0
            print(f"links: the space is read, {count} accounts may link rooms", flush=True)

    # --- what one does with a piece ---

    def seated(self, map_id, piece_id):
        """Who sits on that piece."""
        return [other for other in self.maps[map_id] if other.seat and other.seat[0] == piece_id]

    def piece_near(self, connection, message, reach):
        """The piece of furniture a message names on the map of a member, and
        why they cannot use it: "far" from more than `reach` tiles away."""
        map_id, piece_id = connection.map, message.get("id")
        if map_id is None or message.get("map") != map_id:
            return None, "lost"
        piece = self.furniture.pieces.get(map_id, {}).get(piece_id) if isinstance(piece_id, str) else None
        if piece is None:
            return None, "unknown"
        size = self.furniture.catalog[piece.key]
        away = (max(piece.x - connection.x, connection.x - (piece.x + size["w"] - 1), 0)
                + max(piece.y - connection.y, connection.y - (piece.y + size["h"] - 1), 0))
        return (piece, None) if away <= reach else (None, "far")

    def sit(self, connection, message):
        """On a seat beside them, or off it when they name none. A step takes
        them off it too (place)."""
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = self.sat(connection, message) if connection.sits.take() else "slow down"
        connection.send({"t": "sit", "n": n, **({"error": why} if why else {})})

    def sat(self, connection, message):
        if message.get("id") is None:
            if connection.seat:
                connection.seat = None
                self.tell_others(connection, {"t": "move", **self.where(connection)})
                self.recount(connection.map)
            return None
        piece, why = self.piece_near(connection, message, 1)
        if why:
            return why
        at = message.get("at")
        if not isinstance(at, int) or isinstance(at, bool) or not 0 <= at < self.furniture.catalog[piece.key].get("seats", 0):
            return "unknown"
        seat = (message["id"], at)
        if any(other.seat == seat for other in self.others(connection)):
            return "taken"
        connection.seat = seat
        self.tell_others(connection, {"t": "move", **self.where(connection)})
        self.recount(connection.map)
        return None

    def use(self, connection, message):
        """Plays the piano, reads a book: the others are told, nothing is kept.
        What the piece answers, if it does, is told to everyone there."""
        piece, _ = self.piece_near(connection, message, 3)
        if piece and self.furniture.catalog[piece.key].get("act") and connection.uses.take():
            self.tell_others(connection, {"t": "used", "id": connection.user, "piece": message["id"]})
            line = self.voices.line(connection.map, message["id"], piece.key)
            if line:
                who = self.voices.who(piece.key)
                for member in list(self.maps[connection.map]):
                    member.send({"t": "says", "map": connection.map, "piece": message["id"], "text": line, **({"who": who} if who else {})})

    # --- what one carries ---

    def hidden(self, map_id, x, y):
        """Whether what members built or placed hides a thing that lies there."""
        for house in self.furniture.standing(map_id):
            size = self.houses.looks[house["look"]]
            if overlap(x, y, 1, 1, house["x"], house["y"] + size["h"] - size["tall"], size["w"], size["tall"]):
                return True
        for piece_id in self.furniture.changes.get(map_id, {}):
            piece = self.furniture.pieces[map_id].get(piece_id)
            if piece:
                size = self.furniture.catalog[piece.key]
                wide, high = self.items.tall.get(piece.key, (size["w"], size["h"]))
                if overlap(x, y, 1, 1, piece.x + (size["w"] - wide) / 2, piece.y + size["h"] - high, wide, high):
                    return True
        return False

    def good_spot(self):
        """What says whether a thing may lie on a tile by itself: one can walk
        there, and no piece a member placed since hides it."""
        reached = {}

        def good(map_id, x, y):
            if map_id not in self.world:
                return False
            if map_id not in reached:
                reached[map_id] = self.furniture.reach(map_id, self.world[map_id][2])
            return reached[map_id].has(x, y) and not self.hidden(map_id, x, y)
        return good

    def about_items(self, connection, message):
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why, stay = None, self.items.slow(message)
        # One may look in the bag while a fish is awaited
        busy = connection.carrying if stay is None else connection.working
        if not self.items.on:
            why = "off"
        elif busy or not connection.carries.take():
            why = "slow down"
        if why:
            return connection.send({"t": "item", "n": n, "error": why})
        if stay is None:
            connection.carrying = True
        else:
            connection.working = True
        self.own(asyncio.ensure_future(self.answer_items(connection, n, message, stay)))

    async def answer_items(self, connection, n, message, stay):
        got, began, rose = None, False, None
        try:
            error = await self.kept_out(connection)
            if not error and stay is not None:
                error = await self.wait(connection, message, stay)
                began = error in (None, "moved")
            if not error:
                error, got, rose = await self.carry(connection, message)
            if began:
                # And how it ended: nothing `got` when it did not come to that
                self.tell_there(connection.map, {"t": "done", "id": connection.user, **({} if got is None else {"got": got})})
            if rose:
                self.tell_there(connection.map, {"t": "level", "id": connection.user, "skill": rose[0], "level": rose[1]})
            connection.send({"t": "item", "n": n, **({"error": error} if error else {}), **({} if got is None else {"got": got})})
        finally:
            if stay is None:
                connection.carrying = False
            else:
                connection.working = False

    async def wait(self, connection, message, stay):
        """Everyone there sees what a member begins, who then stays there for
        that long: a step ends it. What went wrong, or None. Whether it can be
        done is looked at now, and again when it is."""
        why, _ = self.weigh(connection, message)
        if why:
            return why
        self.tell_there(connection.map, {"t": "did", "id": connection.user, "do": self.items.uses[message["key"]], "key": message["key"], "piece": message.get("id")})
        connection.moved.clear()
        try:
            await asyncio.wait_for(connection.moved.wait(), stay)
            return "moved"
        except asyncio.TimeoutError:
            return None

    def soil(self, map_id, user):
        """What says why a member cannot dig at a place of that map, or plant
        there, or None: paving, a building, the land of another."""
        ground = self.furniture.grounds[map_id]
        painted = self.furniture.paint.changed["ground"].get(map_id, {})

        def why(x, y):
            tile = int(x + 0.5), int(y + 0.5)       # the one under the middle of their feet
            for parcel_id, (left, top, w, h) in ground.parcels.items():
                if left <= tile[0] < left + w and top <= tile[1] < top + h and self.parcels.owner(parcel_id) != user:
                    return "theirs"
            soft = painted[tile] in self.items.earthy if painted.get(tile) else tile in self.items.earth.get(map_id, ())
            return None if soft else "hard"
        return why

    def weigh(self, connection, message):
        """What comes of what a member asks for, from where they stand, as
        (why not, what changes): nothing is changed yet."""
        # Not on a map they left meanwhile
        map_id, user, piece = connection.map, connection.user, None
        if connection.closed or map_id is None or message.get("map") != map_id:
            return "lost", None
        if message.get("do") == "use" and message.get("id") is not None:
            at, why = self.piece_near(connection, message, AT_HAND)
            if why:
                return why, None
            # Of the racks of rods, one is by the pond
            wild = message["id"] in self.furniture.grounds[map_id].rooted or not at.key.startswith(self.items.pond)
            piece = at.key if wild else None
        why, change = self.items.ask(user, map_id, connection.x, connection.y, connection.f, message, lambda x, y: walkable(self.world, map_id, x, y),
                                     self.soil(map_id, user), piece, [(other.x, other.y) for other in self.others(connection)])
        if not why and message["do"] == "use" and self.items.uses[message["key"]] in self.body.waits and self.body.ghost(user):
            return "weak", None
        return why, change

    async def carry(self, connection, message):
        """Picks up, lays down, puts on, takes off or uses what a member asks
        for. (what went wrong, or None, what they got, and the skill they are
        better at since, with its level, or None)."""
        do, key = message.get("do"), message.get("key")
        deed = self.items.uses.get(key) if do == "use" and isinstance(key, str) else None
        # What everyone on the map sees
        if deed in ("read", "throw") and not connection.uses.take():
            return "slow down", None, None
        async with self.carrying:
            why, change = self.weigh(connection, message)
            if why:
                return why, None, None
            # What takes a while was seen from its beginning (wait)
            if do in ("use", "make") and deed not in ("read", "throw") and self.items.slow(message) is None:
                change["did"] = {"do": deed or do, "key": key, "piece": message.get("id") if deed else None}
            why = None if deed == "read" else await self.settle(change)
            if why:
                return why, None, None
            rose = self.strain(connection.user, deed or do, key, change["line"])
            if do in ("take", "lay"):
                self.counts["taken" if do == "take" else "laid"] += 1
            elif change["line"]:
                self.counts["used"] += 1
            if deed == "fish" and change["got"]:
                connection.landed = time.monotonic()
        if deed == "read":
            line = self.voices.next(self.items.reads)
            self.tell_there(change["map"], {"t": "tells", "id": connection.user, "text": line})
        elif deed == "throw":
            self.own(asyncio.ensure_future(self.land(change["map"], change["thrown"]["id"], connection.user)))
        return None, change["got"], rose

    # --- how members are (body.py) ---

    def strain(self, user, deed, key, line):
        """What a deed did to whoever did it: it wore them out, fed them, or
        taught them something. (skill, level) when they are better at it."""
        body, now, was = self.body, time.time(), self.body.ghost(user)
        taught = deed in body.teaches and body.taught(deed, line or {})
        if not body.on or not (taught or deed == "eat" or deed in body.efforts):
            return None
        if deed in body.efforts:
            body.tire(user, now)
        if deed == "eat":
            body.eat(user, key, now)
        rose = body.learn(user, deed) if taught else None
        self.tell_body(user, was)
        return rose

    def tell_body(self, user, was=None):
        """Tells a member how they are, and whoever is there that they are a
        ghost now, or no longer. `was`: whether they were one before."""
        member = self.members.get(user)
        if not member:
            return
        member.send({"t": "body", **self.body.of(user)})
        if was is not None and was != self.body.ghost(user):
            self.tell_others(member, {"t": "ghost", "id": user, "is": not was})

    async def keep_body(self):
        """Writes how members are, when it changed. Not written, it is tried
        again: said once in the log, and nobody is refused anything for it."""
        async with self.embodying:
            if not self.body.turned:
                return
            self.body.turned = False
            try:
                await asyncio.to_thread(save, self.body.path, self.body.kept())
                self.unkept = False
            except OSError as error:
                self.body.turned = True
                if not self.unkept:
                    print(f"body: not kept: {type(error).__name__}: {error}", flush=True)
                self.unkept = True

    async def live_on(self):
        """The hearts of who is there come back, and what changed is kept."""
        while True:
            await asyncio.sleep(BODY_SECONDS)
            for user in list(self.members):
                if self.body.mend(user, time.time()):
                    self.tell_body(user)
            await self.keep_body()

    async def settle(self, change):
        """Keeps a change of what is carried, and tells whoever it is of. What
        went wrong, or None. Under `carrying`."""
        items, user, map_id = self.items, change["user"], change["map"]
        worn, buried, found = items.worn.get(user, {}), items.buried, items.power(user) == "find"
        try:
            await asyncio.to_thread(items.keep, change)
        except OSError as error:
            print(f"items: not kept: {type(error).__name__}: {error}", flush=True)
            return "not kept"
        # First what is seen of it: that it flies, before it is on the ground,
        # and the hand that digs, before there is a hole
        if change.get("thrown"):
            self.tell_there(map_id, {"t": "thrown", "map": map_id, **change["thrown"], "ms": int(FLIGHT_SECONDS * 1000), "by": user})
        if change.get("did"):
            there = [change["plants"].get(ground_id) or change["holes"].get(ground_id) for ground_id in change["soil"]]
            self.tell_there(map_id, {"t": "did", "id": user, **change["did"], "to": [[one.x, one.y] for one in there], "got": change["got"]})
        self.tell_lying(map_id, change["told"], user if (change["line"] or {}).get("do") in ("take", "lay", "catch") else None)
        self.tell_soil(map_id, change["soil"])
        # They may have come back on another connection meanwhile
        mine = self.members.get(user)
        if mine:
            mine.send({"t": "bag", **items.of(user)})
            if items.worn.get(user, {}) != worn:
                self.tell_others(mine, {"t": "wears", "id": user, "on": items.worn.get(user, {})})
            if "small" in change["feels"]:
                self.tell_others(mine, {"t": "small", "id": user, "for": change["feels"]["small"]})
            if found != (items.power(user) == "find"):
                self.tell_buried([mine])
        if items.buried != buried:
            self.tell_buried()
        return None

    async def land(self, map_id, heap_id, thrower):
        """What was thrown lands: whoever is there with a free hand has it."""
        await asyncio.sleep(FLIGHT_SECONDS)
        heap = self.items.heaps.get(heap_id)
        far = lambda other: abs(other.x - heap.x) + abs(other.y - heap.y)
        for other in sorted(self.maps.get(map_id, ()), key=far) if heap else ():
            if other.user == thrower or other.away or far(other) > CATCH or await self.kept_out(other):
                continue
            async with self.carrying:
                change = self.items.caught(other.user, map_id, heap_id) if other.map == map_id else None
                if change and not await self.settle(change):
                    return

    def tell_lying(self, map_id, heap_ids, by=None, ms=None):
        """Everyone is told what became of those, and whoever is there by whom
        they were picked up or laid down. `ms`: how long they slide there."""
        if not heap_ids:
            return
        put = [self.items.entry(heap_id) for heap_id in heap_ids if heap_id in self.items.heaps]
        gone = [heap_id for heap_id in heap_ids if heap_id not in self.items.heaps]
        for other in list(self.members.values()):
            other.send({"t": "lying", "map": map_id, "put": put, "gone": gone, **({"by": by} if by and other.map == map_id else {}), **({"ms": ms} if ms else {})})

    def tell_soil(self, map_id, ground_ids):
        """And of those flowers and those holes."""
        if not ground_ids:
            return
        there = {ground_id: self.items.patch(ground_id) for ground_id in ground_ids}
        for other in list(self.members.values()):
            other.send({"t": "soil", "map": map_id, "put": [patch for patch in there.values() if patch],
                        "gone": [ground_id for ground_id, patch in there.items() if not patch]})

    def buried(self, user):
        """Where things are buried, for whoever has the hat that shows it:
        nobody else is told, or their page would know."""
        return [[other.map, other.x, other.y] for other in self.items.buried.values()] if self.items.power(user) == "find" else []

    def tell_buried(self, members=None):
        """Those, or all who can see it."""
        for member in members or [member for member in self.members.values() if self.items.power(member.user) == "find"]:
            member.send({"t": "buried", "at": self.buried(member.user)})

    async def keep_items(self):
        """Writes what changed by itself. Not written, it is no harm: it is
        done again at the next start."""
        try:
            await asyncio.to_thread(self.items.write)
        except OSError as error:
            print(f"items: not kept: {type(error).__name__}: {error}", flush=True)

    async def grow(self):
        """Now and then, what was picked up lies somewhere again, and what is
        planted grows."""
        while True:
            async with self.carrying:
                done, buried = self.items.tend(), self.items.buried
                missing = self.items.missing()
                for heap_id in self.items.grow(self.good_spot()) if missing else ():
                    done.setdefault(self.items.heaps[heap_id].map, ([], []))[0].append(heap_id)
                if done or self.items.buried != buried:
                    await self.keep_items()
                for map_id, (told, soil) in done.items():
                    self.tell_lying(map_id, told)
                    self.tell_soil(map_id, soil)
                if self.items.buried != buried:
                    self.tell_buried()
            await asyncio.sleep(GROW_SECONDS)

    async def blow(self):
        """In a storm, what lies outdoors goes with the wind."""
        while True:
            await asyncio.sleep(GUST_SECONDS)
            side = storm(time.time())
            if side:
                await self.gust(side)

    async def gust(self, side):
        async with self.carrying:
            moved = self.items.blow(side, lambda *place: walkable(self.world, *place), self.hidden)
            if moved:
                await self.keep_items()
            for map_id, heap_ids in moved.items():
                self.tell_lying(map_id, heap_ids, ms=int(SLIDE_SECONDS * 1000))

    async def clear_ground(self, map_id, parcel_id):
        """What lay where a house was just built, or behind it, where nobody
        would see it, is before its door."""
        house = self.houses.built[parcel_id]
        size = self.houses.looks[house["look"]]
        async with self.carrying:
            buried = self.items.buried
            told, soil = self.items.clear(map_id, (house["x"], house["y"] + size["h"] - size["tall"], size["w"], size["tall"]),
                                          self.houses.tile(house, "back"), lambda x, y: walkable(self.world, map_id, x, y))
            if told or soil or self.items.buried != buried:
                await self.keep_items()
                self.tell_lying(map_id, told)
                self.tell_soil(map_id, soil)
                if self.items.buried != buried:
                    self.tell_buried()

    # --- the animals ---

    def tell_animals(self, map_id):
        self.tell_there(map_id, {"t": "animals", "map": map_id, **self.animals.told(map_id)})

    def taken(self, one):
        """The places near which another animal waits already, or eats."""
        return [act[2] for other, act in self.animals.acts.items() if other != one["id"] and act[0] in ("called", "fed")
                and time.time() < act[4] and self.animals.all[other]["map"] == one["map"]]

    def beside_them(self, one, member):
        """Where an animal goes that comes to a member: on them, beside them, or
        to the nearest of its own places when it cannot leave those."""
        kind, place = self.animals.kind(one), self.animals.state(one, time.time())[0]
        if kind["lands"]:
            return [member.x, member.y, 0.9]
        if kind["on"] in ("ground", "air"):
            free = lambda x, y: walkable(self.world, member.map, x, y)
            # Where another one waits already is not free
            taken = self.taken(one)
            around = ((1, 0), (-1, 0), (0, 1), (0, -1), (0.75, 0.75), (-0.75, 0.75), (0.75, -0.75), (-0.75, -0.75))
            sides = sorted(((member.x + dx, member.y + dy) for dx, dy in around
                            if all(max(abs(member.x + dx - x), abs(member.y + dy - y)) >= 0.75 for x, y, _ in taken)),
                           key=lambda at: (at[0] - place[0]) ** 2 + (at[1] - place[1]) ** 2)
            for x, y in sides:
                start = tuple(round(QUARTERS * value) / QUARTERS for value in place[:2])
                if free(x, y) and (kind["on"] == "air" or kind["finds"] or all(free(*at) for at in self.items.way(*start, x, y))):
                    return [x, y, 0]
        return min([*one["spots"], one["home"]], key=lambda spot: (spot[0] - member.x) ** 2 + (spot[1] - member.y) ** 2)

    def track(self, one, member, most=1500):
        """The way one that finds its own takes to a member: ([where it turns],
        where it stops, beside them), or None."""
        place, taken = self.animals.state(one, time.time())[0], self.taken(one)
        return trail(lambda x, y: walkable(self.world, member.map, x, y), place, (member.x, member.y),
                     lambda x, y: 0.9 <= math.hypot(x - member.x, y - member.y) <= 1.45
                     and all(max(abs(x - a), abs(y - b)) >= 0.75 for a, b, _ in taken), most)

    def follow(self, one, member, at):
        """It walks up to a member, and after them when they walk on. Whether
        there is anything to tell of it."""
        animals, kind, act = self.animals, self.animals.kind(one), self.animals.acts.get(one["id"])
        if act and act[0] == "called":
            # It has just set off, or it is beside them, or will be, and not under their feet
            if at - act[3] < 0.4 or act[4] - at >= 3 and 0.6 <= math.hypot(act[2][0] - member.x, act[2][1] - member.y) <= 1.6:
                return False
        # There was no way to them, and they did not move
        where, (looked, since) = (member.user, member.x, member.y), animals.after.get(one["id"], (None, 0))
        if looked == where and at - since < 2:
            return False
        animals.after[one["id"]] = where, at
        found = self.track(one, member)
        if found is None:
            return False
        turns, to = found
        long = animals.long([animals.state(one, at)[0], *turns, to])
        animals.act(one, "called", to, at, 10, turns, min(kind["dash"], max(kind["speed"], long / FOLLOW_SECONDS)))
        return True

    def send_back(self, one, at):
        """It walks to where it would be by then if nobody had troubled it."""
        animals, kind, place, there, takes = self.animals, self.animals.kind(one), self.animals.state(one, at)[0], None, 0
        for _ in range(3):
            before, there = there, animals.life(one, at + takes)[0]
            if there == before:
                break
            found = trail(lambda x, y: walkable(self.world, one["map"], x, y), place, there,
                          lambda x, y: math.hypot(x - there[0], y - there[1]) < 0.4, 6000)
            if found is None:       # shut in, or too far: it is there
                del animals.acts[one["id"]]
                return
            takes = animals.long([place, *found[0], there]) / kind["speed"]
        animals.act(one, "back", there, at, 0, found[0], kind["speed"])

    def shows(self, member, kind):
        """Whether they have something in hand that it likes. A thief also sees
        a fish just out of the water, before it is put away."""
        return self.items.worn.get(member.user, {}).get("hand") in kind["likes"] \
            or kind["steals"] > 0 and self.items.catch in kind["likes"] and 0.8 < time.monotonic() - member.landed < 5

    def heed(self):
        """What each animal makes of who is there: it comes for what they hold, or leaves."""
        at, animals = time.time(), self.animals
        for map_id, there in self.maps.items():
            members = [member for member in there if not member.away]
            changed = False
            for one in animals.of_map.get(map_id, ()) if members else ():
                kind, act = animals.kind(one), animals.acts.get(one["id"])
                if kind["finds"] and act and act[0] != "back" and act[4] <= at < act[4] + STANDS_SECONDS:
                    self.send_back(one, at)
                    changed = True
                    continue
                place, doing = animals.state(one, at)
                quiet = doing in ("sleep", "shelter")
                if quiet and not kind["tempted"] or doing in ("flee", "fled", "fed") or not animals.seen(one, doing) or one["id"] in animals.taking:
                    continue
                far = lambda member: math.hypot(member.x - place[0], member.y - place[1])
                if kind["comes"] and animals.hungry(one, at) and (kind["tempted"] or not animals.need(kind, at)):
                    holds = [member for member in members if self.shows(member, kind) and far(member) <= kind["comes"]]
                    if holds:
                        member = min(holds, key=far)
                        if kind["steals"] and far(member) <= kind["steals"]:
                            animals.taking.add(one["id"])
                            member.landed = -60.0       # one catch, one thief
                            self.own(asyncio.ensure_future(self.stolen(one, member)))
                            continue
                        if kind["finds"]:
                            changed = self.follow(one, member, at) or changed
                            continue
                        to = self.beside_them(one, member)
                        if not act or act[0] != "called" or act[4] - at < 3 or animals.far(act[2], to) > (0.2 if kind["lands"] else 0.75) and at - act[3] > 1:
                            animals.act(one, "called", to, at, 10)
                            changed = True
                        continue
                if quiet:
                    continue
                if doing == "called" and kind["lands"]:
                    # What it sat on is gone
                    animals.acts[one["id"]][4], changed = at, True
                # On a roof or in the air it is out of reach
                over = max(0, max(place[2], kind["lift"] if doing in ("go", "back") else 0) - 1.5)
                near = [member for member in members if kind["shy"] and doing not in ("come", "called") and time.monotonic() - member.walked < 1
                        and math.hypot(far(member), over) < kind["shy"] and not animals.knows(one, member.user)]
                if near:
                    animals.flee(one, near[0].x, near[0].y, at)
                    changed = True
            if changed:
                self.tell_animals(map_id)

    async def heeding(self):
        while True:
            await asyncio.sleep(HEED_SECONDS)
            try:
                self.heed()
            except Exception as error:      # an animal never stops the village
                print(f"animals: {type(error).__name__}: {error}", flush=True)

    async def stolen(self, one, member):
        """It takes what they hold by itself."""
        try:
            if not await self.kept_out(member):
                held = self.items.worn.get(member.user, {}).get("hand") in self.animals.kind(one)["likes"]
                await self.tend(member, one, "feed", {"after": [0, 0], "away": 0, "held": held})
        finally:
            self.animals.taking.discard(one["id"])

    def about_animals(self, connection, message):
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        if connection.tending or not connection.carries.take():
            return connection.send({"t": "animal", "n": n, "error": "slow down"})
        connection.tending = True
        self.own(asyncio.ensure_future(self.answer_animals(connection, n, message)))

    async def answer_animals(self, connection, n, message):
        try:
            got, error = None, await self.kept_out(connection)
            if not error:
                error, got = await self.approach(connection, message)
            connection.send({"t": "animal", "n": n, **({"error": error} if error else {"mine": self.animals.friends(connection.user)}), **({"got": got} if got else {})})
        finally:
            connection.tending = False

    async def approach(self, connection, message):
        """What a member does with an animal they stand by: (why not, None) or (None, what they got)."""
        animals, animal_id, do, at = self.animals, message.get("id"), message.get("do"), time.time()
        one = animals.all.get(animal_id) if isinstance(animal_id, str) else None
        if connection.closed or connection.map is None or message.get("map") != connection.map or one is None or one["map"] != connection.map:
            return "lost", None
        kind = animals.kind(one)
        deed = kind["deeds"].get(do) if isinstance(do, str) else None
        if deed is None:
            return "unknown", None
        place, doing = animals.state(one, at)
        if not animals.seen(one, doing) or doing in ("go", "come", "back") and kind["lift"]:
            return "away", None
        if doing in ("flee", "fled"):
            return "scared", None
        # As far as it went while they asked, too
        if math.hypot(place[0] - connection.x, place[1] - connection.y) > kind["reach"] + 0.75:
            return "far", None
        if doing in ("sleep", "shelter") and not deed["asleep"]:
            return "asleep", None
        if do != "feed" and kind["trust"] and not animals.knows(one, connection.user):
            return "wary", None
        if do == "feed" and not animals.hungry(one, at):
            return "fed", None
        if at < animals.done.get((animal_id, do), 0):
            return "later", None
        return await self.tend(connection, one, do, deed)

    async def tend(self, connection, one, do, deed):
        """Does it, keeps it, and tells whoever is there."""
        animals, items, user, map_id, key = self.animals, self.items, connection.user, connection.map, None
        kind = animals.kind(one)
        pick = lambda some: random.choices(list(some), list(some.values()))[0] if some else None
        gives = pick(deed.get("gives"))
        if do == "feed" or gives or deed.get("feels"):
            if not items.on:
                return "off", None
            async with self.carrying:
                change = items.change(user, map_id)
                change["line"] = {"do": do, "animal": one["id"]}
                if do == "feed":
                    held = change["worn"].get("hand")
                    key = held if held in kind["likes"] else None if deed.get("held") else next((like for like in kind["likes"] if like in change["bag"]), None)
                    if key is None:
                        return "nothing", None
                    # Out of the hand, and else out of the bag
                    if held == key:
                        del change["worn"]["hand"]
                    else:
                        items.take_out(change["bag"], key)
                    change["line"]["key"] = key
                if gives:
                    why = items.put_in(change["bag"], gives)
                    if why:
                        return why, None
                    change["got"] = {gives: 1}
                change["feels"] = dict(deed.get("feels") or {})
                why = await self.settle(change)
                if why:
                    return why, None
        at = time.time()
        if deed.get("every"):
            animals.done[one["id"], do] = at + deed["every"]
        if do == "feed":
            try:
                # Quick, and one at a time: no thread, so that no other meal is lost
                animals.eaten(one, user, at)
            except OSError as error:
                print(f"animals: not kept: {type(error).__name__}: {error}", flush=True)
            animals.act(one, "fed", animals.state(one, at)[0], at, 4)
        if deed.get("away"):
            animals.flee(one, connection.x, connection.y, at, deed["away"])
        brings = pick(deed.get("brings"))
        if brings and (not deed["known"] or animals.knows(one, user, deed["known"])):
            self.own(asyncio.ensure_future(self.bring(one, connection, brings, random.uniform(*deed["after"]))))
        line = random.choice(deed["says"]) if deed.get("says") else None
        self.counts["tended"] += 1
        self.tell_there(map_id, {"t": "tended", "id": user, "animal": one["id"], "do": do, "key": key, "got": gives, **({"says": line} if line else {})})
        self.tell_animals(map_id)
        return None, {gives: 1} if gives else None

    async def bring(self, one, member, key, seconds):
        """A while later it comes to who was kind to it, and lays something down."""
        await asyncio.sleep(seconds)
        items, animals, map_id = self.items, self.animals, one["map"]
        gone = lambda: member.closed or member.map != map_id
        kind = animals.kind(one)
        if gone() or animals.need(kind, time.time()) and not kind["tempted"]:
            return
        found, at = kind["finds"] and self.track(one, member, 6000), time.time()
        turns, to = found or ((), self.beside_them(one, member))
        if kind["finds"] and not found:     # no way there: it turns up beside them
            animals.acts[one["id"]] = ["called", to, to, at, at, [], 0]
        animals.act(one, "called", to, at, 6, turns)
        self.tell_animals(map_id)
        await asyncio.sleep(animals.acts[one["id"]][4] - 6 - at)
        async with self.carrying:
            if gone():
                return
            change = items.change(member.user, map_id)
            if items.crowded(change):
                return
            x, y = items.beside(map_id, member.x, member.y, member.f, lambda x, y: walkable(self.world, map_id, x, y), change["heaps"])
            heap_id = items.fresh(change)
            change["heaps"][heap_id] = Heap(map_id, key, 1, x, y, member.user, int(time.time()))
            change["told"], change["line"] = [heap_id], {"do": "brought", "key": key, "animal": one["id"]}
            await self.settle(change)

    # --- who stands where ---

    def seen(self, member):
        """What those who did not see a member yet are told of them: where
        they are, what they have on, for how long they are small, and that
        they are a ghost."""
        worn, small = self.items.worn.get(member.user), self.items.lasting(member.user).get("small")
        return {**self.where(member), **({"w": worn} if worn else {}), **({"z": small} if small else {}), **({"g": True} if self.body.ghost(member.user) else {})}

    @staticmethod
    def where(member):
        """What the others are told of where a member is: their place, and the
        seat they are on when they sit."""
        return {"id": member.user, "x": member.x, "y": member.y, "f": member.f, **({"s": list(member.seat)} if member.seat else {})}

    def others(self, connection):
        return [other for other in self.maps.get(connection.map, ()) if other is not connection]

    def tell_there(self, map_id, message):
        """Everyone on that map, whoever it is of too."""
        for member in list(self.maps.get(map_id, ())):
            member.send(message)

    def tell_others(self, connection, message):
        for other in self.others(connection):
            other.send(message)

    def leave(self, connection):
        """Off their map."""
        if connection.map is None:
            return
        connection.moved.set()
        self.tell_others(connection, {"t": "leave", "id": connection.user})
        left = connection.map
        self.maps[left].discard(connection)
        connection.map = connection.seat = None
        self.tell_indoors(left)
        self.recount(left)

    def place(self, connection, map_id, x, y, f):
        """Puts a member at a place of a map, wherever they were. False when
        nobody can stand there."""
        if not walkable(self.world, map_id, x, y):
            return False
        connection.moved.set()
        if connection.map == map_id:
            sat = connection.seat
            connection.x, connection.y, connection.f, connection.seat = x, y, f, None
            self.tell_others(connection, {"t": "move", **self.where(connection)})
            if sat:
                self.recount(map_id)
            return True
        self.leave(connection)
        connection.map, connection.x, connection.y, connection.f = map_id, x, y, f
        self.maps[map_id].add(connection)
        self.tell_others(connection, {"t": "join", **self.seen(connection)})
        self.tell_indoors(map_id)
        return True

    def indoors(self):
        """Who is in each building, by the map of its inside. Not where in it."""
        return {map_id: sorted(member.user for member in there) for map_id, there in self.maps.items() if there and map_id not in self.outdoors}

    def tell_indoors(self, map_id):
        """Somebody came to that map or left it: when it is the inside of a
        building, those outdoors are told who is in them now."""
        if map_id not in self.outdoors:
            for outside in self.outdoors:
                self.tell_there(outside, {"t": "indoors", "indoors": self.indoors()})

    def here(self, connection, echo=None):
        connection.send({"t": "here", "map": connection.map, "players": [self.seen(other) for other in self.others(connection)],
            **(echo or {})})
        if connection.map in self.outdoors and (indoors := self.indoors()):
            connection.send({"t": "indoors", "indoors": indoors})

    def lost(self, connection, echo=None):
        self.counts["lost"] += 1
        connection.send({"t": "lost", **(echo or {})})

    # --- speech ---

    def own(self, task):
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    def speak(self, connection, message):
        """A page asks for a line to be said. Answered at once when it will
        not be, and by `say` otherwise."""
        n, who, text = message.get("n"), message.get("who"), message.get("text")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = None
        if not self.speech:
            why = "off"
        elif (not isinstance(who, str) or len(who) > 255 or not USER_ID.fullmatch(who) and who not in self.voices.aloud.values()
                or not isinstance(text, str) or not text.strip()):
            why = "refused"
        elif connection.map is None:
            why = "lost"
        elif connection.waiting >= WAITING_SOUNDS:
            why = "busy"
        elif not connection.speeches.take():
            why = "slow down"
        if why:
            return connection.send({"t": "spoken", "n": n, "error": why})
        connection.waiting += 1
        self.own(asyncio.ensure_future(self.say(connection, n, who, text)))

    async def say(self, connection, n, who, text):
        try:
            async with connection.sounds:
                if connection.closed:
                    return
                sound = await self.sound(who, text)
                if connection.closed:
                    return
                if not sound:
                    return connection.send({"t": "spoken", "n": n, "error": "unreachable" if sound is None else "nothing"})
                await self.hand(connection, n, sound)
        finally:
            connection.waiting -= 1

    async def sound(self, who, text):
        """The sound of a line by that writer: bytes, b"" when there is
        nothing to say in it, None when the speech server did not make it.
        Asked once however many pages want it at the same time."""
        key = hashlib.sha256(who.encode("utf-8", "replace") + b"\0" + text.encode("utf-8", "replace")).digest()
        kept = self.kept.get(key)
        if kept is not None:
            self.kept.move_to_end(key)
            return kept
        making = self.making.get(key)
        if making is None:
            making = self.making[key] = asyncio.ensure_future(self.make(key, who, text))
            self.own(making)
        # Whoever stops waiting does not stop it for the others
        return await asyncio.shield(making)

    async def make(self, key, who, text):
        try:
            async with self.saying:
                status, sound = await asyncio.to_thread(sound_of, self.speech, who, text)
        finally:
            del self.making[key]
        if status not in (200, 204):
            return None
        self.counts["made"] += 1
        self.kept[key] = sound
        self.kept_bytes += len(sound)
        while len(self.kept) > 1 and (self.kept_bytes > SOUNDS_BYTES or len(self.kept) > SOUNDS):
            self.kept_bytes -= len(self.kept.popitem(last=False)[1])
        return sound

    async def hand(self, connection, n, sound):
        """The sound, to the page that asked: its number, then the wav. The
        page is given SOUND_SECONDS to take it, and dropped if it does not."""
        async with self.handing:
            if connection.closed:
                return
            connection.sounding = True
            try:
                connection.writer.write(frame(BINARY, struct.pack(">I", n) + sound))
                await asyncio.wait_for(connection.writer.drain(), SOUND_SECONDS)
                self.counts["spoken"] += 1
            except asyncio.TimeoutError:
                connection.abort()
            except OSError:
                pass
            finally:
                connection.sounding = False

    # --- videos ---

    def about_video(self, connection, message):
        n, video = message.get("n"), message.get("id")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = None
        if not self.videos.on:
            why = "off"
        elif not isinstance(video, str) or not VIDEO_ID.fullmatch(video):
            why = "refused"
        elif connection.map is None:
            why = "lost"
        elif not connection.videos.take():
            why = "slow down"
        if why:
            return connection.send({"t": "video", "n": n, "error": why})
        self.own(asyncio.ensure_future(self.tell_video(connection, n, video)))

    async def tell_video(self, connection, n, video):
        connection.send({"t": "video", "n": n, **await self.videos.about(video)})

    # --- the music of the club, and the film of the cinema ---

    def about_show(self, show, connection, message):
        if message.get("do") == "length":
            return self.show_lasts(show, connection, message)
        n = message.get("n")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < 1 << 31:
            return
        why = None
        if not show.map:
            why = "off"
        elif connection.tracking or not connection.tracks.take():
            why = "slow down"
        if why:
            return connection.send({"t": show.name, "n": n, "error": why})
        connection.tracking = True
        self.own(asyncio.ensure_future(self.answer_show(show, connection, n, message)))

    async def answer_show(self, show, connection, n, message):
        try:
            error = await self.change_show(show, connection, message)
            connection.send({"t": show.name, "n": n, **({"error": error} if error else {})})
        finally:
            connection.tracking = False

    async def change_show(self, show, connection, message):
        """Makes the change a member asks for, and tells everyone. What went
        wrong, or None."""
        do, video, k = message.get("do"), message.get("id"), message.get("k")
        away = lambda: connection.closed or connection.map != show.map
        if away():
            return "lost"
        why = await self.kept_out(connection)
        if why:
            return why
        if do == "add":
            if not isinstance(video, str) or not VIDEO_ID.fullmatch(video):
                return "unknown"
            if len(show.next) >= TRACKS:
                return "full"
            about = await self.videos.about(video) if self.videos.on else {}
            # None, or one YouTube plays on no other site. When it does not
            # answer, the pages will see for themselves
            if about.get("error") == "unknown":
                return "unknown"
            # Both may have changed while YouTube was asked
            if len(show.next) >= TRACKS:
                return "full"
            if away():
                return "lost"
            show.add(video, about.get("title"), connection.user)
            self.counts[show.counted_as] += 1
        elif away():
            return "lost"
        elif do == "skip":
            # Two who press at once go on by one, not by two
            entry = show.now
            if not entry or entry["k"] != k:
                return "gone"
            if show is self.film and not await self.ends_alone(connection, entry):
                # Which took a moment: it may be over since
                if show.now is not entry:
                    return "gone"
                if away() or not connection.seat:
                    return "stands"
                show.votes.add(connection.user)
                if not self.outvoted():
                    self.tell_show(show)
                    return None
            elif show.now is not entry:
                return "gone"
            video = entry["id"]
            show.go_on()
        elif do == "drop":
            entry = next((entry for entry in show.next if entry["k"] == k), None)
            if entry and show is self.film and not await self.ends_alone(connection, entry):
                return "theirs"
            video = entry and entry["id"]
            if not show.drop(k):
                return "gone"
        else:
            return "unknown"
        print(f"{show.name}: {do} {video} by {connection.user}", flush=True)
        self.show_changed(show)
        return None

    async def ends_alone(self, connection, entry):
        """Whether that member takes this film off by themselves: they added
        it, or they are a manager. Nobody is one when the homeserver does not
        answer."""
        return entry["by"] == connection.user or bool(await self.manager(connection.user))

    def audience(self):
        """Who sits in the cinema. Not whose page went silent: they answer nothing."""
        return {member.user for member in self.maps.get(self.film.map, ()) if member.seat and not member.away}

    def outvoted(self):
        """Whether half of those who sit in the cinema ask for the next film.
        Notes how many do, and how many it takes."""
        there = self.audience()
        asked, needed = len(self.film.votes & there), max(1, (len(there) + 1) // 2)
        self.film.asked = [asked, needed] if asked else None
        return asked >= needed

    def recount(self, map_id):
        """Somebody sat down on that map, got up or left it: half of the
        cinema is another number, and may be reached."""
        if map_id != self.film.map or not self.film.now or not self.film.votes:
            return
        before = self.film.asked
        if self.outvoted():
            print(f"film: skip {self.film.now['id']} by those who sit there", flush=True)
            self.film.go_on()
            self.show_changed(self.film)
        elif self.film.asked != before:
            self.tell_show(self.film)

    def show_lasts(self, show, connection, message):
        """A page there heard how long the video is."""
        k, seconds = message.get("k"), message.get("seconds")
        if connection.map is None or connection.map != show.map or type(k) is not int or type(seconds) is not int:
            return
        if not 0 <= seconds <= 1 << 20:
            return
        lasted = show.now and show.now["seconds"]
        if show is self.film:
            changed = show.heard(k, seconds, connection.user, self.audience())
        else:
            changed = show.lasts(k, seconds)
        if changed:
            self.wind_show(show)
            self.own(asyncio.ensure_future(self.keep_show(show)))
            # That one is live is told, for the canopy outside
            if show is self.film and show.now["seconds"] == 0 != lasted:
                self.tell_show(show)

    def tell_show(self, show):
        for other in list(self.members.values()):
            other.send({"t": show.name, show.name: show.told()})

    def show_changed(self, show):
        self.wind_show(show)
        self.tell_show(show)
        self.own(asyncio.ensure_future(self.keep_show(show)))

    def wind_show(self, show):
        """Sets the clock to the end of what plays."""
        if show.timer:
            show.timer.cancel()
        until = show.until()
        show.timer = None if until is None else asyncio.get_running_loop().call_later(max(0, until - time.time()), self.show_over, show)

    def show_over(self, show):
        show.go_on()
        self.show_changed(show)

    async def keep_show(self, show):
        async with show.writing:
            try:
                await asyncio.to_thread(save, show.path, json.loads(json.dumps(show.kept())))
            except OSError as error:
                print(f"{show.name}: not kept: {type(error).__name__}: {error}", flush=True)

    # --- one connection ---

    async def hello(self, connection):
        try:
            message = await asyncio.wait_for(connection.receive(), HELLO_SECONDS)
        except asyncio.TimeoutError:
            raise Gone(1008) from None
        token = message.get("token")
        if message.get("t") != "hello" or not isinstance(token, str) or not TOKEN.fullmatch(token):
            raise Gone(1008, "refused")
        async with self.asking:
            user = await asyncio.to_thread(whose, self.synapse, self.server_name, token)
        if user is None:
            raise Gone(1013, "unreachable")
        if not user:
            self.counts["refused"] += 1
            raise Gone(1008, "refused")
        before = self.members.get(user)
        if before is not None:
            # Told why and closed. Its own task ends it once the page has
            # answered, or the watch does when it never answers
            self.leave(before)
            before.close(1000, "replaced")
            if before.away:
                before.away.cancel()
        connection.user = user
        self.members[user] = connection
        self.counts["hello"] += 1
        self.body.mend(user, time.time())
        connection.send({"t": "welcome", "you": user, "rooms": self.rooms, "speech": bool(self.speech),
                         "furniture": self.furniture.told() if self.furniture.on else None,
                         "parcels": self.parcels.told() if self.parcels.known else None,
                         "houses": self.houses.told() if self.houses.parcels else None,
                         "paint": self.paint.told() if self.paint.on else None,
                         "music": self.music.told() if self.music.map else None,
                         "film": self.film.told() if self.film.map else None,
                         "items": {"lying": self.items.lying(), "soil": self.items.soil(), "buried": self.buried(user), **self.items.of(user)}
                         if self.items.on else None,
                         "body": self.body.of(user) if self.body.on else None,
                         "animals": {**self.animals.told(), "mine": self.animals.friends(user)} if self.animals.on else None})
        self.arrive(connection, message)
        if self.space.on:
            self.own(asyncio.ensure_future(self.tell_manager(connection)))
        print(f"in  {user} ({len(self.members)} here)", flush=True)

    def out(self, connection):
        """That member is no longer in the village, unless they came back on
        another connection."""
        if self.members.get(connection.user) is connection:
            self.leave(connection)
            del self.members[connection.user]
            print(f"out {connection.user} ({len(self.members)} here)", flush=True)

    def hold(self, connection):
        """Their page went silent without a word: a phone put it to sleep, or
        lost its network. They stay where they were for a while, for the
        others, and are told nothing."""
        connection.away = asyncio.get_running_loop().call_later(self.away_seconds, self.out, connection)
        self.recount(connection.map)
        print(f"away {connection.user}", flush=True)

    def arrive(self, connection, message, allowed=True):
        """A hello or a `map`: the member says where they are."""
        where, map_id, n = place_of(message), message.get("map"), message.get("n")
        echo = {"n": n} if isinstance(n, int) and not isinstance(n, bool) and 0 <= n < 1 << 31 else None
        if allowed and where and isinstance(map_id, str) and self.place(connection, map_id, *where):
            self.here(connection, echo)
        else:
            self.lost(connection, echo)

    def step(self, connection, message):
        where, before = place_of(message), (connection.x, connection.y)
        if (connection.map is None or not where or not self.way(connection, *where[:2])
                or not self.place(connection, connection.map, *where)):
            return self.lost(connection)
        connection.walked, was = time.monotonic(), self.body.ghost(connection.user)
        if self.body.on and self.body.walk(connection.user, math.dist(before, where[:2]), time.time()):
            self.tell_body(connection.user, was)

    def way(self, connection, x, y):
        """Whether a member can be there with one step more: a tile at most in
        a line, each place on the way one they can stand on, or a quarter
        aslant with both its sides free, or they would go through a corner
        (web/stride.js, stepFrom). A page says each quarter, one from before
        they were each tile."""
        dx, dy = x - connection.x, y - connection.y
        many = int(QUARTERS * (abs(dx) + abs(dy)))
        if dx and dy:
            return (QUARTERS * abs(dx) == QUARTERS * abs(dy) == 1 and connection.moves.take(many)
                    and walkable(self.world, connection.map, x, connection.y) and walkable(self.world, connection.map, connection.x, y))
        return (many <= QUARTERS and connection.moves.take(max(1, many))
                and all(walkable(self.world, connection.map, connection.x + dx * n / many, connection.y + dy * n / many) for n in range(1, many)))

    async def talk(self, connection):
        while True:
            message = await connection.receive()
            if not connection.messages.take():
                raise Gone(1008, "slow down")
            kind = message.get("t")
            if kind == "move":
                self.step(connection, message)
            elif kind == "map":
                self.arrive(connection, message, connection.places.take())
            elif kind == "said":
                if connection.map is not None and connection.pokes.take():
                    self.tell_others(connection, {"t": "said", "id": connection.user})
            elif kind == "speak":
                self.speak(connection, message)
            elif kind in ("choices", "link"):
                self.about_links(connection, message)
            elif kind == "furnish":
                self.about_furniture(connection, message)
            elif kind in ("claim", "free"):
                self.about_parcels(connection, message)
            elif kind in ("build", "raze"):
                self.about_houses(connection, message)
            elif kind == "paint":
                self.about_paint(connection, message)
            elif kind == "sit":
                self.sit(connection, message)
            elif kind == "use":
                self.use(connection, message)
            elif kind == "video":
                self.about_video(connection, message)
            elif kind == "music":
                self.about_show(self.music, connection, message)
            elif kind == "film":
                self.about_show(self.film, connection, message)
            elif kind == "item":
                self.about_items(connection, message)
            elif kind == "animal":
                self.about_animals(connection, message)
            # Anything else is from a page of another version than this server's: let be

    async def serve(self, reader, writer):
        connection, silent = None, False
        try:
            try:
                head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_SECONDS)
            except (asyncio.TimeoutError, asyncio.LimitOverrunError, asyncio.IncompleteReadError):
                return
            answer, key = self.upgrade(head)
            writer.write(answer)
            if not key:
                await writer.drain()
                return
            connection = Connection(reader, writer)
            self.connections.add(connection)
            await self.hello(connection)
            await self.talk(connection)
        except Gone as gone:
            if connection:
                connection.close(gone.code, gone.why)
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            silent = True
        finally:
            if connection:
                self.connections.discard(connection)
                connection.closed = True
                if silent and connection.map is not None and self.members.get(connection.user) is connection:
                    self.hold(connection)
                elif connection.user:
                    self.out(connection)
            # What the page was still sending is read and dropped before the
            # socket closes: closing over unread bytes resets the connection,
            # and the page would never read why it ended
            try:
                await asyncio.wait_for(writer.drain(), 2)
                await asyncio.wait_for(self.rest(reader), 2)
            except (asyncio.TimeoutError, asyncio.LimitOverrunError, OSError):
                pass
            try:
                writer.close()
                await asyncio.wait_for(writer.wait_closed(), 2)
            except (asyncio.TimeoutError, OSError):
                pass

    @staticmethod
    async def rest(reader):
        while await reader.read(4096):
            pass

    def upgrade(self, head):
        """The answer to a request's head, and the WebSocket key when it is
        the 101 that opens one."""
        def plain(status, body=b"", kind="text/plain"):
            return (f"HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nContent-Length: {len(body)}\r\n"
                    "Cache-Control: no-store\r\nConnection: close\r\n\r\n").encode() + body, None
        try:
            lines = head.decode("latin-1").split("\r\n")
            method, target, _ = lines[0].split(" ")
            headers = {name.strip().lower(): value.strip() for name, _, value in
                       (line.partition(":") for line in lines[1:] if line)}
        except ValueError:
            return plain("400 Bad Request")
        path, _, query = target.partition("?")
        if method != "GET":
            return plain("405 Method Not Allowed")
        if path == "/healthz":
            return plain("200 OK", json.dumps(self.health()).encode(), "application/json")
        if path != self.path:
            return plain("404 Not Found")
        # The furniture, which parcels are taken, the houses, what was painted
        # and what lies about, for a page that has no connection: a guest's
        if query == "furniture" and self.furniture.on and "upgrade" not in headers:
            return plain("200 OK", json.dumps({"maps": self.furniture.told(), "taken": sorted(self.parcels.whose),
                                               "houses": self.houses.told(), "paint": self.paint.told(), "lying": self.items.lying(),
                                               "soil": self.items.soil(), "animals": self.animals.told() if self.animals.on else None},
                                              separators=(",", ":")).encode(), "application/json")
        # What plays in the club and in the cinema, for a guest who walks in there
        for show in (self.music, self.film):
            if query == show.name and show.map and "upgrade" not in headers:
                return plain("200 OK", json.dumps(show.told(names=False), separators=(",", ":")).encode(), "application/json")
        key = headers.get("sec-websocket-key", "")
        if (headers.get("upgrade", "").lower() != "websocket" or headers.get("sec-websocket-version") != "13"
                or not re.fullmatch(r"[A-Za-z0-9+/]{22}==", key)):
            return plain("426 Upgrade Required")
        # Only the village's own page: a browser names the site a page is from
        if headers.get("origin", "").rstrip("/") not in self.origins:
            return plain("403 Forbidden")
        waiting = sum(1 for connection in self.connections if connection.user is None)
        if len(self.connections) >= CONNECTIONS or waiting >= WAITING:
            return plain("503 Service Unavailable")
        accept = base64.b64encode(hashlib.sha1(key.encode() + GUID).digest()).decode()
        return ("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode(), key

    def health(self):
        return {"ok": True, "id": self.id, "up": int(time.time() - self.started), "members": len(self.members), "away": sum(1 for member in self.members.values() if member.away),
                "maps": {map_id: len(there) for map_id, there in self.maps.items() if map_id in self.world},
                "rooms": len(self.rooms), "speech": bool(self.speech),
                "sounds": len(self.kept), "videos": len(self.videos.kept), "changed": sum(len(changes) for changes in self.furniture.changes.values()),
                "parcels": len(self.parcels.known), "owned": len(self.parcels.whose), "houses": len(self.houses.built),
                "music": len(self.music.next) + bool(self.music.now), "film": len(self.film.next) + bool(self.film.now),
                "painted": self.paint.count, "lying": len(self.items.heaps), "bags": len(self.items.bags),
                "planted": len(self.items.plants), "holes": len(self.items.holes), "buried": len(self.items.buried), "bodies": len(self.body.them),
                "animals": len(self.animals.all), **self.counts}

    async def watch(self):
        """Pings every page, and drops those that no longer answer."""
        while True:
            await asyncio.sleep(PING_SECONDS)
            now = time.monotonic()
            for connection in list(self.connections):
                if now - connection.seen > SILENT_SECONDS:
                    connection.abort()
                elif not connection.closed:
                    try:
                        connection.writer.write(frame(PING))
                    except OSError:
                        connection.abort()


async def main():
    village = Village()
    host, _, port = setting("VILLAGE_LISTEN").rpartition(":")
    server = await asyncio.start_server(village.serve, host or "0.0.0.0", int(port), limit=HEAD_BYTES)
    stop = asyncio.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(name, stop.set)
    watch = asyncio.ensure_future(village.watch())
    if village.items.on:
        village.own(asyncio.ensure_future(village.grow()))
        village.own(asyncio.ensure_future(village.blow()))
    if village.body.on:
        village.own(asyncio.ensure_future(village.live_on()))
    if village.animals.on:
        village.own(asyncio.ensure_future(village.heeding()))
    print(f"village live {village.id or '(no id)'}: {len(village.world)} maps, {len(village.rooms)} rooms, "
          f"speech {'on' if village.speech else 'off'}, "
          f"links {'on' if village.space.on else 'off'} ({len(village.links)} kept), "
          f"furniture {'on' if village.furniture.on else 'off'} "
          f"({sum(len(changes) for changes in village.furniture.changes.values())} changes kept), "
          f"parcels {len(village.parcels.known)} ({len(village.parcels.whose)} claimed), houses {len(village.houses.built)}, "
          f"paint {'on' if village.paint.on else 'off'} ({village.paint.count} tiles), "
          f"music {'on map ' + village.music.map if village.music.map else 'off'}, "
          f"film {'on map ' + village.film.map if village.film.map else 'off'}, "
          f"items {'on' if village.items.on else 'off'} ({len(village.items.heaps)} lying about, {len(village.items.bags)} bags), "
          f"for {sorted(village.origins)}, on {host}:{port}", flush=True)
    if village.space.on:
        village.own(asyncio.ensure_future(village.first_look()))
    await stop.wait()
    watch.cancel()
    server.close()
    for connection in list(village.connections):
        connection.close(1001, "restart")
        connection.writer.close()
    await village.keep_body()


def healthy():
    """Whether the server that listens where the settings say answers that it is well."""
    port = setting("VILLAGE_LISTEN").rpartition(":")[2]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=4) as response:
            return json.load(response).get("ok") is True
    except (OSError, ValueError, AttributeError):
        return False


if __name__ == "__main__":
    if sys.argv[1:] == ["--healthy"]:
        sys.exit(0 if healthy() else 1)
    if sys.argv[1:]:
        sys.exit(__doc__)
    try:
        asyncio.run(main())
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"village live: {type(error).__name__}: {error}")
