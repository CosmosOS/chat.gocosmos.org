/*
 * What the pictures of a crow do not show: how it takes off, how it lands,
 * and that it hops.
 *
 * Its way through the air is the server's (animals.js, stateAt): only the
 * height over it, the picture and the way it looks are changed here.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { clock, kindOf, stateAt } from "./animals.js";
import { chance } from "./sky.js";

const FLYING = ["go", "flee", "come", "back"];
const SIT = 10 / 16;            // how much higher its body is in the pictures of the flight than where it stands
const CLIMB = 5, SINK = 7;      // over how many tiles it goes up, and comes down, on a long flight
const BEATS = 1.5, GLIDES = 1.1;            // seconds, one after the other, once it is up
const LOOKS = 4, HOP = 0.25, HOP_TAKES = 0.17;      // how long it looks one way, how far it hops, in how many seconds
const MENDS_MS = 700;

const drawn = new Map();        // crow -> how it was last drawn: { key, now, x, y, body, way, off }

const eased = (k) => { const t = Math.max(0, Math.min(1, k)); return t * t * (3 - 2 * t); };

/** The way it goes as one sees it: down from a roof is down, though the ground under it does not move. */
function wayTo(from, to) {
    const across = to[0] - from[0], down = to[1] - to[2] - from[1] + from[2];
    if (!across && !down) return null;
    if (Math.abs(across) >= 0.7 * Math.abs(down)) return across < 0 ? "left" : "right";
    return down < 0 ? "up" : "down";
}

function flies(state, one, { at, from, to, part }) {
    const long = Math.hypot(to[0] - from[0], to[1] - from[1], to[2] - from[2]), gone = long * part, left = long - gone;
    const up = Math.min(eased(gone / Math.min(CLIMB, long * 0.4)), eased(left / Math.min(SINK, long * 0.6)));
    state.high = at[2] + Math.min(kindOf(one).lift, long / 3) * up - SIT * (1 - eased(Math.min(gone, left)));
    state.way = wayTo(from, to) ?? state.way;
    const glides = gone > CLIMB && left > SINK && (clock() + one.seed % 100) % (BEATS + GLIDES) > BEATS;
    state.pose = `crow.${glides ? "hover" : "flap"}.${state.way}`;
}

/** It never stands still for long: it looks about, and on the ground it hops half a tile this way and that. */
function stands(state, one, { at, from, to, n }) {
    const { slot, speed } = kindOf(one), into = clock() + one.seed % slot - n * slot;
    const came = Math.min(Math.hypot(to[0] - from[0], to[1] - from[1], to[2] - from[2]) / speed, slot * 0.8);
    const time = into - came, turn = Math.floor(time / LOOKS), last = Math.floor((slot - came) / LOOKS) - 1;
    // Where it landed when it comes, and when it leaves
    const place = (k) => at[2] || k <= 0 || k >= last ? 0 : [-0.5, 0, 0.5][Math.floor(chance(n * 100 + k, one.seed + 3) * 3)];
    const was = place(turn - 1), goes = place(turn) - was, hops = Math.abs(goes) / HOP, done = (time - turn * LOOKS) / HOP_TAKES;
    state.way = goes ? goes < 0 ? "left" : "right" : ["left", "right", "left", "right", "down", "up"][Math.floor(chance(n * 100 + turn, one.seed + 4) * 6)];
    state.x += was + Math.sign(goes) * HOP * Math.min(hops, done);
    if (done < hops) state.high += 0.15 * Math.sin(Math.PI * (done % 1));
    state.pose = "crow.stand." + state.way;
}

export function place(state, one, now) {
    const life = stateAt(one), up = FLYING.includes(state.doing), was = drawn.get(one.id);
    if (up) flies(state, one, life);
    else if (state.doing === "rest") stands(state, one, life);
    else if (was && (state.doing === "called" || state.doing === "fed")) {
        // It looks at whom it came to
        state.way = was.way;
        state.pose = "crow.stand." + was.way;
    }
    // Somebody scared it in the air, or called it down: it goes on from where one saw it
    const key = state.doing + life.n, body = state.high + (up ? SIT : 0);
    let off = was?.off ?? null;
    if (was && was.key !== key) {
        off = now - was.now < 400 ? { x: was.x - state.x, y: was.y - state.y, high: was.body - body, since: now } : null;
        if (off && Math.hypot(off.x, off.y, off.high) > 8) off = null;
    }
    const left = off ? 1 - eased((now - off.since) / MENDS_MS) : 0;
    if (left > 0) {
        state.x += off.x * left;
        state.y += off.y * left;
        state.high += off.high * left;
    }
    drawn.set(one.id, { key, now, x: state.x, y: state.y, body: state.high + (up ? SIT : 0), way: state.way, off: left > 0 ? off : null });
}

/** Fed, it says its caw, which is read over it: no hearts behind that. */
export const lasts = 0;
export function tended() {}
