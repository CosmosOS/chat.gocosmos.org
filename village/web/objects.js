/*
 * A click on a piece of furniture: what one can do with it.
 *
 * A small box opens where one clicked: sit on it, or do what one does with
 * such a thing, move it, delete it. The first two walk the member up to it.
 * The live server decides of all of them (live.py) and tells the others.
 * Build mode (palette.js) is for furnishing at length; a click there keeps
 * its own meaning, and this box stays away.
 *
 * A guest, whom the server does not know, may only sit, on their own page.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { depthOf, tileAt } from "./bases.js";
import { NOT_DONE } from "./palette.js";
import { seat } from "./seats.js";

const $ = (id) => document.getElementById(id);

// How far from a piece one uses it, in tiles: the server's own limits. A cup
// may stand in the middle of a table
const BESIDE = 1, AT_HAND = 3;
// How long a word of what went wrong stays
const SAID_MS = 4500;
// Between the box and the piece, and between it and the window's edge
const GAP = 8, EDGE = 8;
// How far above the click the box may go to clear the piece, in tiles: a
// tree is higher than that
const CLEAR = 2.2;
// A step is a quarter of a tile
const STEPS = [["down", 0, 0.25], ["left", -0.25, 0], ["right", 0.25, 0], ["up", 0, -0.25]];
const NOT_SAT = {
    taken: "Somebody was faster: that seat is taken.",
    far: "You cannot get to it from here.",
    unknown: "That piece is no longer there.",
    lost: "The village lost sight of you: take a step, then try again.",
    "slow down": "Too fast: wait a moment.",
    unreachable: "No answer: try again in a moment.",
};

/**
 *   engine, scene, canvas, furniture (furniture.js)
 *   finger      whether the page is steered with one
 *   who()       the id the player is drawn under
 *   where()     where they stand: { map, x, y }
 *   kept(map, piece)    why it is not the player's to move (NOT_DONE), or null
 *   server()    the connection to the live server, or null when it keeps
 *               nothing of what this player does: a guest, or no answer
 *   deed(piece) what they do there with what they carry, before what one does with such a piece: { label, run(piece) } or null
 *   on.act(piece, act)  the player does something with that piece
 *   on.change()         what is shown changed
 */
export function makeObjects({ engine, scene, canvas, furniture, finger, who, where, kept, server, deed = () => null, on = {} }) {
    const catalog = new Map((scene.buildCatalog ?? []).map((item) => [item.key, item]));
    const box = {
        all: $("village-object"), name: $("village-object-name"), use: $("village-object-use"), move: $("village-object-move"),
        remove: $("village-object-delete"), note: $("village-object-note"),
    };
    const bar = { all: $("village-hand"), note: $("village-hand-note"), cancel: $("village-hand-cancel") };
    let shown = null;       // the piece the box is of: { map, id, piece, kind, place, does }
    let hand = null;        // the piece one carries: { map, id, piece, asking }
    let errand = null;      // where one is walking to: { map, find, reach, then, steps, way }
    let mine = null;        // the seat the player has: { map, id, place }
    let moves = 0;          // counted, to know whether one stayed where they asked from
    let timer = null;

    // --- what is said ---

    function draw() {
        bar.all.hidden = !hand && !timer;
        bar.cancel.hidden = !hand;
        on.change?.();
    }

    /** For a moment, or for as long as a piece is in hand. */
    function say(words, wrong = true) {
        clearTimeout(timer);
        timer = null;
        bar.note.textContent = words;
        bar.note.toggleAttribute("data-wrong", wrong);
        if (!hand) {
            timer = setTimeout(() => {
                timer = null;
                draw();
            }, SAID_MS);
        }
        draw();
    }

    function hush() {
        clearTimeout(timer);
        timer = null;
        draw();
    }

    // --- the box ---

    function close() {
        if (!shown) return;
        shown = null;
        box.all.hidden = true;
        on.change?.();
    }

    function note(words) {
        box.note.textContent = words;
        box.note.hidden = false;
    }

    /** The places of a seat nobody is on, the player's own left out too. */
    function free(map, id, kind) {
        const taken = new Set((server()?.people ?? []).filter((person) => person.seat?.[0] === id).map((person) => person.seat[1]));
        if (mine?.map === map && mine.id === id) taken.add(mine.place);
        return kind.seat.places.map((_, place) => place).filter((place) => !taken.has(place));
    }

    /**
     * The engine: a click on that piece, or on none. `at`: where, on the
     * canvas (left, top) and on the map in tiles (x, y), each `size` pixels.
     */
    function select(id, map, at) {
        close();
        hush();
        const piece = id === null || id === undefined ? null : furniture.piece(map, String(id));
        const kind = piece && catalog.get(piece.definitionKey);
        if (!kind || hand || map !== where().map) return;
        const known = !!server();
        if (!kind.seat && !known) return;
        const does = known && !kind.seat ? deed(piece) : null;
        shown = { map, id: piece.id, piece, kind, place: null, does };
        box.name.textContent = kind.name;
        box.note.hidden = true;
        box.use.disabled = false;
        box.use.hidden = !kind.seat && !kind.act && !does;
        if (kind.seat) {
            const here = mine?.map === map && mine.id === piece.id;
            // Of a bench, the end one clicked on
            const [place] = free(map, piece.id, kind)
                .sort((a, b) => Math.abs(piece.x + kind.seat.places[a] + 0.5 - at.x) - Math.abs(piece.x + kind.seat.places[b] + 0.5 - at.x));
            shown.place = here ? null : place ?? null;
            box.use.textContent = here ? "Stand up" : place === undefined ? "Taken" : "Sit";
            box.use.disabled = !here && place === undefined;
        } else if (does || kind.act) {
            box.use.textContent = (does ?? kind.act).label;
        }
        box.move.hidden = box.remove.hidden = !known;
        // The server would say no: said before they carry it across the place
        const why = !known ? null : kept(map, piece) ?? (server().people.some((person) => person.seat?.[0] === piece.id) ? "seated" : null);
        box.move.disabled = box.remove.disabled = !!why;
        if (why) note(NOT_DONE[why]);
        box.all.hidden = false;
        // Above the piece as it is drawn, or under it where there is no room
        const { offsetWidth: width, offsetHeight: height } = box.all;
        const room = canvas.getBoundingClientRect();
        const foot = piece.y + piece.height;
        const middle = at.left + (piece.x + piece.width / 2 - at.x) * at.size;
        const above = at.top + Math.max(foot - kind.height - at.y, -CLEAR) * at.size - GAP - height;
        const under = at.top + (foot - at.y) * at.size + GAP;
        box.all.style.left = Math.round(Math.max(EDGE, Math.min(middle - width / 2, room.width - width - EDGE))) + "px";
        box.all.style.top = Math.round(above >= EDGE ? above : Math.min(under, room.height - height - EDGE)) + "px";
        on.change?.();
    }

    // --- walking up to it ---

    /** The way to a place within reach of a piece, each step as [direction, x, y] with where it leads: [] when there already, null when there is none. */
    function wayTo(piece, reach) {
        const { map: mapId, x, y } = where();
        const map = scene.maps.find((item) => item.id === mapId);
        // A door or a mat takes one elsewhere: walked around
        const away = new Set((map.portals ?? []).map((tile) => tile.x + "," + tile.y));
        for (const building of map.buildings ?? []) {
            for (const tile of building.entranceTiles ?? [building.entranceTile]) if (tile) away.add(tile.x + "," + tile.y);
        }
        // But for the one they stand on, which does nothing before they are off
        // it: whoever just came in is on the mat
        const own = tileAt(x, y);
        away.delete(own.x + "," + own.y);
        const outside = (at, from, size) => Math.max(from - at, at - (from + size - 1), 0);
        const far = (tile) => outside(tile.x, piece.x, piece.width) + outside(tile.y, piece.y, piece.height);
        const seen = new Set([x + "," + y]);
        const queue = [{ x, y, from: null, direction: null }];
        let best = null;
        for (let i = 0; i < queue.length; i++) {
            const tile = queue[i], distance = far(tile);
            // The nearest of all first, then the shortest way
            if (distance <= reach && distance < (best?.distance ?? Infinity)) best = { distance, tile };
            if (distance <= 1) break;
            for (const [direction, dx, dy] of STEPS) {
                const next = { x: tile.x + dx, y: tile.y + dy, from: tile, direction }, key = next.x + "," + next.y;
                if (seen.has(key)) continue;
                seen.add(key);
                const on = tileAt(next.x, next.y);
                if (!away.has(on.x + "," + on.y) && engine.walkable(next.x, next.y)) queue.push(next);
            }
        }
        if (!best) return null;
        const way = [];
        for (let tile = best.tile; tile.from; tile = tile.from) way.unshift([tile.direction, tile.x, tile.y]);
        return way;
    }

    /** They go there, or nowhere any more with null. */
    function head(there) {
        if (errand === there) return;
        errand = there;
        on.change?.();
    }

    /** One step nearer, or what one came for. The way is looked for once, and again when the furniture moved. */
    function advance() {
        const going = errand;
        const piece = going && where().map === going.map ? going.find() : null;
        if (!piece) return head(null);
        const { x, y } = where();
        // That step was made
        if (going.way?.length && going.way[0][1] === x && going.way[0][2] === y) going.way.shift();
        const next = going.way?.[0];
        const goesOn = next && Math.abs(next[1] - x) + Math.abs(next[2] - y) === 0.25 && engine.walkable(next[1], next[2]);
        if (!goesOn) going.way = wayTo(piece, going.reach);
        if (going.way && !going.way.length) {
            head(null);
            return going.then(piece);
        }
        if (!going.way || going.steps-- <= 0) {
            head(null);
            return say(NOT_SAT.far);
        }
        // Refused while a step is still being made: once it is, moved() goes on
        engine.step(going.way[0][0]);
    }

    /** Up to what find() gives, as long as it does: a piece, or anything with a place and a size in tiles. */
    function walk(map, find, reach, then) {
        head({ map, find, reach, then, steps: 1600, way: null });
        advance();
    }

    const go = (piece, map, reach, then) => walk(map, () => furniture.piece(map, piece.id), reach, then);

    // --- sitting ---

    /** Where a member on that seat is drawn (seats.js), or null for no seat. */
    function placeOf(map, id, place) {
        const piece = furniture.piece(map, id), kind = piece && catalog.get(piece.definitionKey);
        const across = kind?.seat?.places[place];
        if (across === undefined) return null;
        return { map, x: piece.x + across, y: piece.y + piece.height - 1 - kind.seat.lift, front: depthOf(piece), behind: kind.seat.behind };
    }

    async function sit(map, id, place) {
        const asked = moves, connection = server();
        if (connection) {
            const answer = await connection.sit(map, id, place);
            // They walked on while the answer came, and the server has seen it
            if (asked !== moves) return;
            if (answer.error) {
                stood();
                return say(NOT_SAT[answer.error] ?? NOT_SAT.unreachable);
            }
        }
        const there = placeOf(map, id, place);
        if (!there) return;
        mine = { map, id, place };
        seat(who(), there);
        on.change?.();
    }

    /** They are on no seat any more. */
    function stood() {
        mine = null;
        seat(who(), null);
        on.change?.();
    }

    async function stand() {
        const connection = server(), was = mine;
        stood();
        if (was && connection) await connection.sit(was.map, null, null);
    }

    box.use.addEventListener("click", () => {
        if (!shown) return;
        const { map, piece, kind, place, does } = shown;
        close();
        if (kind.seat && place === null) return void stand();
        if (kind.seat) return go(piece, map, BESIDE, () => sit(map, piece.id, place));
        go(piece, map, AT_HAND, (there) => {
            if (does) return does.run(there);
            server()?.use(map, there.id);
            on.act?.(there, kind.act);
        });
    });

    // --- moving, removing ---

    function drop() {
        if (!hand) return;
        hand = null;
        engine.setBuildMode({ enabled: false });
        hush();
    }

    box.move.addEventListener("click", async () => {
        if (!shown) return;
        const { map, id, piece, kind } = shown;
        close();
        head(null);
        // One does not carry what one sits on
        if (mine?.id === id) await stand();
        if (furniture.piece(map, id) !== piece || where().map !== map) return;
        hand = { map, id, piece, asking: false };
        engine.setBuildMode({ enabled: true, tool: "Move", definition: kind, moving: piece, selectionKey: kind.key });
        say(finger ? "Tap where it goes." : "Click where it goes. Escape lets go of it.", false);
    });

    box.remove.addEventListener("click", async () => {
        const of = shown, connection = server();
        if (!of || !connection) return;
        box.move.disabled = box.remove.disabled = box.use.disabled = true;
        if (mine?.id === of.id) await stand();
        const answer = await connection.furnish({ map: of.map, do: "erase", id: of.id });
        if (shown !== of) return;
        if (!answer.error) return close();
        box.move.disabled = box.remove.disabled = box.use.disabled = false;
        note(NOT_DONE[answer.error] ?? NOT_DONE.unreachable);
    });

    bar.cancel.addEventListener("click", drop);
    addEventListener("keydown", (event) => {
        // A key is the player's own way: they no longer go where they clicked
        if (event.target instanceof Element && event.target.closest("form, dialog, input, select")) return;
        head(null);
        if (event.key !== "Escape" || (!hand && !shown)) return;
        drop();
        close();
        canvas.focus({ preventScroll: true });
    });
    canvas.addEventListener("pointerdown", () => head(null));
    addEventListener("resize", close);

    return {
        select, close, drop, placeOf, walk, say,
        /** As drop(), when build mode is already somebody else's (palette.js). */
        letGo() {
            hand = null;
            hush();
        },
        /** The engine: that tile was chosen for the piece in hand. */
        async put(x, y) {
            const of = hand, connection = server();
            if (!of || of.asking) return;
            of.asking = true;
            const answer = connection ? await connection.furnish({ map: of.map, do: "move", id: of.id, x, y }) : { error: "unreachable" };
            of.asking = false;
            if (hand !== of) return;
            if (!answer.error) return drop();
            if (answer.error === "unknown") drop();
            say(NOT_DONE[answer.error] ?? NOT_DONE.unreachable);
        },
        /** The player made a step, or went through a door. */
        moved() {
            moves++;
            close();
            // A step takes one off the seat. The server saw the same step
            if (mine) stood();
            if (errand) advance();
        },
        /** Somebody furnished: what one was about to move or do may be gone. */
        changed() {
            if (errand) errand.way = null;
            if (shown && furniture.piece(shown.map, shown.id) !== shown.piece) close();
            if (hand && furniture.piece(hand.map, hand.id) !== hand.piece) {
                const own = hand.asking;
                drop();
                if (!own) say("Somebody else just moved that.");
            }
            // Theirs is never moved under them, but for what a lost connection missed
            if (mine) {
                const there = placeOf(mine.map, mine.id, mine.place);
                if (there) seat(who(), there);
                else stood();
            }
        },
        /** The server has the player on their tile again, and on no seat: they ask for theirs. */
        again() {
            if (mine) sit(mine.map, mine.id, mine.place);
        },
        /** The server took them off their seat. */
        stood,
        /** What is shown and done, for a test to read. */
        get state() {
            return {
                piece: shown && { id: shown.id, key: shown.piece.definitionKey, use: box.use.hidden ? null : box.use.textContent, note: box.note.hidden ? "" : box.note.textContent },
                hand: hand?.id ?? null, going: !!errand, seat: mine && { id: mine.id, place: mine.place }, said: bar.all.hidden ? "" : bar.note.textContent,
            };
        },
        get carrying() { return !!hand; },
    };
}
