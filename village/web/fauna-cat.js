/*
 * What the pictures of the cat do not show: which way it looks and how fast
 * its legs go, that it sleeps, that it purrs, and what is left of the fish.
 * See animals.js for what a script of an animal exports.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// How far it goes on one picture of its walk, in tiles: its paws do not slide, whether it strolls or runs
const STEP = 5 / 16;
// It walks everywhere. Further than that at once it was not looked at meanwhile, or found no way: it comes into sight
const JUMP = 1.5, COMES = 400;
const SITS = 350;           // how long it stands before it sits down: whoever it follows may walk on
// It is long when it eats: it steps back that much, in tiles, or its head would be under who fed it. And how long that takes
const BACK = 0.5, STEPS_BACK = 250;
const PALE = "#f6f1e4", DARK = "#3a3a50";       // bones, and the outline of its picture
const GOING = ["go", "flee", "come", "back"];

const known = new Map();    // cat -> where it was last seen (x, y) and when (at), since when it is in sight, how far it walked (trod), which way it
                            // went, when it last did (moved), and how far back it stepped

export function place(state, one, now) {
    const { x, y, doing } = state, was = known.get(one.id), far = was ? Math.hypot(x - was.x, y - was.y) : Infinity;
    const is = far > JUMP ? { since: now, trod: 0, way: "down", moved: 0, back: 0 } : { ...was, trod: was.trod + far };
    Object.assign(is, { x, y, at: now });
    known.set(one.id, is);
    state.alpha = Math.min(1, (now - is.since) / COMES);
    if (GOING.includes(doing)) {
        is.way = state.way;
        is.moved = now;
        state.frame = Math.floor(is.trod / STEP) % 4;
    } else {
        state.way = is.way;
    }
    // It goes on looking where it went: at who called it
    if (doing === "called" && now - is.moved < SITS) Object.assign(state, { pose: "cat.walk." + is.way, frame: 1 });
    else if (doing === "called") state.pose = "cat.sit." + is.way;
    if (doing === "fed") state.pose = "cat.eat." + (is.way === "left" ? "left" : "right");
    const back = doing !== "fed" ? 0 : is.way === "left" ? BACK : -BACK, most = Math.max(0, now - (was?.at ?? now)) / STEPS_BACK * BACK;
    is.back += Math.max(-most, Math.min(most, back - is.back));
    state.x += is.back;
    // Its tail wags while it is up, and only then
    if (doing === "sleep") state.frame = 0;
}

/** The shadow of its feet, which the picture of it lying has already. */
export function under(pen, state) {
    if (state.pose !== "cat.lie") pen.dot(...(/left|right/.test(state.pose) ? [-9, -1, 18, 2] : [-5, -1, 10, 2]), DARK, 0.25);
}

// Letters of a few pixels: [x, y, wide, high] each
const SMALL = [[0, 0, 4, 1], [2, 1, 1, 1], [1, 2, 1, 1], [0, 3, 4, 1]];
const LARGE = [[0, 0, 5, 1], [3, 1, 1, 1], [2, 2, 1, 1], [1, 3, 1, 1], [0, 4, 5, 1]];
const BREATH = 4800;        // one breath, and what comes of it: a small z, then a larger one

export function over(pen, state, one, now) {
    if (state.doing !== "sleep") return;
    const t = (now + one.seed % BREATH) % BREATH;
    for (const [shape, from, x, y] of [[SMALL, 0, 12, -16], [LARGE, 1100, 17, -23]]) {
        const age = t - from;
        if (age < 0 || age > 2600) continue;
        for (const [dx, dy, w, h] of shape) pen.dot(x + dx, y + dy - Math.floor(age / 900), w, h, DARK, age > 2100 ? 0.45 : 0.9);
    }
}

export const lasts = 4000;  // as long as it stays over its meal (live.py)

/** The bones, where its mouth is. Lying, before its belly: before its chin they would be under who fed it. */
function bones(pen, { pose }) {
    const left = pose === "cat.eat.right" ? 9 : pose === "cat.eat.left" ? -19 : -9;
    pen.dot(left, 3, 9, 1, DARK, 0.3);
    for (const [x, y, w, h] of [[0, 1, 8, 1], [0, 0, 1, 1], [0, 2, 1, 1], [2, 0, 1, 3], [4, 0, 1, 3], [6, 0, 2, 3], [8, 1, 1, 1]]) pen.dot(left + x, y, w, h, PALE);
    pen.dot(left + 6, 0, 1, 1, DARK);
}

/** Its purr, by its head: what it says is over it already, and hides what is there. */
function purr(pen, since) {
    if (since > 2700) return;
    const t = since % 900;
    if (t < 750) for (const [dx, dy, w, h] of [[0, 0, 1, 1], [1, 1, 1, 3], [0, 4, 1, 1]]) pen.dot(12 + dx, dy - 11, w, h, DARK, 0.9);
    if (t > 250 && t < 750) for (const [dx, dy, w, h] of [[0, 0, 1, 1], [1, 1, 1, 5], [0, 6, 1, 1]]) pen.dot(15 + dx, dy - 12, w, h, DARK, 0.6);
}

export function tended(pen, state, one, deed, since) {
    if (deed.do === "feed") bones(pen, state);
    else purr(pen, since);
}
