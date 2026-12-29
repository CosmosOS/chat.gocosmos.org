/*
 * What the picture of the cat does not show: how it turns up, that it sleeps,
 * that it purrs, and what is left of the fish. See animals.js for what a
 * script of an animal exports.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// It is not there, then it is. Beside who holds a fish it first makes sure that
// they stand still: behind somebody who walks on it is gone again before it is seen
const WAITS = 1200, COMES = 400;
// It is nearly two tiles wide: it lies that much farther from them, in tiles, on
// the side it came from, or its head would be under them
const ASIDE = 0.5;
const PALE = "#f6f1e4", DARK = "#3a3a50";       // bones, and the outline of its picture

const lies = new Map();     // cat -> { x, y, since, aside }: where it was last seen, and since when it is there

export function place(state, one, now) {
    const { x, y, doing } = state, was = lies.get(one.id), called = doing === "called" || doing === "fed";
    if (was?.x !== x || was?.y !== y) {
        const across = x - (was?.x ?? x), aside = Math.abs(across) >= 1 ? -Math.sign(across) * ASIDE : was?.aside ?? 0;
        lies.set(one.id, { x, y, since: now, aside: called ? aside : 0 });
    }
    const { since, aside } = lies.get(one.id);
    state.x += aside;
    // Over its meal it is there at once: the fish flies to it
    // Its tail wags while it is up, and only then
    if (doing === "sleep") state.frame = 0;
    state.alpha = doing === "fed" ? 1 : Math.max(0, Math.min(1, (now - since - (called ? WAITS : 0)) / COMES));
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

/** The bones, before its belly: before its chin they would be under who fed it. */
function bones(pen) {
    pen.dot(-9, 3, 9, 1, DARK, 0.3);
    for (const [x, y, w, h] of [[0, 1, 8, 1], [0, 0, 1, 1], [0, 2, 1, 1], [2, 0, 1, 3], [4, 0, 1, 3], [6, 0, 2, 3], [8, 1, 1, 1]]) pen.dot(x - 9, y, w, h, PALE);
    pen.dot(-3, 0, 1, 1, DARK);
}

/** Its purr, by its head: what it says is over it already, and hides what is there. */
function purr(pen, since) {
    if (since > 2700) return;
    const t = since % 900;
    if (t < 750) for (const [dx, dy, w, h] of [[0, 0, 1, 1], [1, 1, 1, 3], [0, 4, 1, 1]]) pen.dot(12 + dx, dy - 11, w, h, DARK, 0.9);
    if (t > 250 && t < 750) for (const [dx, dy, w, h] of [[0, 0, 1, 1], [1, 1, 1, 5], [0, 6, 1, 1]]) pen.dot(15 + dx, dy - 12, w, h, DARK, 0.6);
}

export function tended(pen, state, one, deed, since) {
    if (deed.do === "feed") bones(pen);
    else purr(pen, since);
}
