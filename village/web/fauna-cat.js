/*
 * What the pictures of the cat do not say: which way it looks and how fast
 * its legs go, when it sits, that it purrs, and what is left of the fish.
 * See animals.js for what a script of an animal exports.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// How far it goes on one picture of its walk, in tiles, whether it strolls or runs: at a stroll each lasts a tenth of a
// second, as LimeZu shows them. And how many there are
const STEP = 5 / 32, STEPS = 6;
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
        state.frame = Math.floor(is.trod / STEP) % STEPS;
    } else {
        state.way = is.way;
    }
    // It goes on looking where it went: at who called it. It sits, and eats, seen from the side alone: before or behind, it stands
    const side = is.way === "left" ? "left" : "right";
    if (doing === "rest" || doing === "called" && is.way === side && now - is.moved >= SITS) state.pose = "cat.sit." + side;
    else if (doing === "called" && is.way === side) Object.assign(state, { pose: "cat.walk." + side, frame: 0 });
    else if (doing === "called") state.pose = "cat.idle." + is.way;
    if (doing === "fed") state.pose = "cat.eat." + side;
    const back = doing !== "fed" ? 0 : is.way === "left" ? BACK : -BACK, most = Math.max(0, now - (was?.at ?? now)) / STEPS_BACK * BACK;
    is.back += Math.max(-most, Math.min(most, back - is.back));
    state.x += is.back;
}

/** The shadow under it. Its foot is three pixels over the last row of its pictures (animals.py, cat). */
export function under(pen, state) {
    pen.dot(...(/up|down/.test(state.pose) ? [-6, -3, 10, 2] : [-9, -4, 18, 2]), DARK, 0.25);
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

/** The bones, before its paws on the side of its mouth: further they would be under who fed it. */
function bones(pen, { pose }) {
    const left = pose === "cat.eat.right" ? 1 : pose === "cat.eat.left" ? -10 : -5;
    pen.dot(left, 1, 9, 1, DARK, 0.3);
    for (const [x, y, w, h] of [[0, 1, 8, 1], [0, 0, 1, 1], [0, 2, 1, 1], [2, 0, 1, 3], [4, 0, 1, 3], [6, 0, 2, 3], [8, 1, 1, 1]]) pen.dot(left + x, y - 2, w, h, PALE);
    pen.dot(left + 6, -2, 1, 1, DARK);
}

/** Its purr, by its head: what it says is over it already, and hides what is there. */
function purr(pen, since, { pose }) {
    if (since > 2700) return;
    const t = since % 900, high = pose === "cat.sleep" ? 13 : 19, left = pose.endsWith("left");
    const wave = (x, y, tall, alpha) => {
        for (const [dx, dy, h] of [[0, 0, 1], [1, 1, tall], [0, tall + 1, 1]]) pen.dot(left ? -x - dx - 1 : x + dx, y + dy, 1, h, DARK, alpha);
    };
    if (t < 750) wave(12, -high, 3, 0.9);
    if (t > 250 && t < 750) wave(15, -high - 1, 5, 0.6);
}

export function tended(pen, state, one, deed, since) {
    if (deed.do === "feed") bones(pen, state);
    else purr(pen, since, state);
}
