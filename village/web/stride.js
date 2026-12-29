/*
 * How one walks: which way, how far a step goes and how long it takes.
 *
 * Valour's village knows four directions and one pace, and of two keys held
 * the last one pressed wins. Here two keys make a slant, as fast as a line,
 * and one sprints with Shift held, or with the finger well away from where it
 * landed. The engine asks this file, through rules of build.py.
 *
 * The live server takes a slanted step by the same rule (live.py, way).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const QUARTER = 0.25;
// How many times faster than a walk. The live server takes 48 quarters of a
// tile and 40 messages a second: a sprint is some 23 of each, 33 quarters aslant
const SPRINT = 1.75;
// And after a meal (items.py): some 43 quarters aslant, still under it
const FED = 1.3;
// How far the finger goes from where it landed before one sprints, in pixels:
// out of the ring the engine draws, 46 wide
const FAR = 64;

let fed = 0;                // until when one walks faster, on the clock of performance.now()
let hungry = false;         // whether their stomach is empty

/** One ate: they walk faster for so many seconds more. */
export function hasten(seconds, now = performance.now()) {
    fed = now + 1000 * seconds;
}

/** Nobody sprints on an empty stomach (body.py). */
export function starve(empty) {
    hungry = empty;
}

const WAYS = {
    up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0],
    "up-left": [-1, -1], "up-right": [1, -1], "down-left": [-1, 1], "down-right": [1, 1],
};
const ROUND = ["right", "down-right", "down", "down-left", "left", "up-left", "up", "up-right"];

/** The way the keys held lead, or null. Of two that are opposite, the last one pressed, or neither when it is another. */
export function wayOfKeys(held, last) {
    const one = (a, b) => (held.has(a) && held.has(b) ? (last === a || last === b ? last : null) : held.has(a) ? a : held.has(b) ? b : null);
    return [one("up", "down"), one("left", "right")].filter(Boolean).join("-") || null;
}

/** The way a finger leads, that far from where it landed: the nearest of eight. */
export function wayOfFinger(dx, dy) {
    return ROUND[(Math.round(Math.atan2(dy, dx) / (Math.PI / 4)) + 8) % 8];
}

/** Whether a finger that far from where it landed sprints. */
export function isFar(dx, dy) {
    return Math.hypot(dx, dy) > FAR;
}

/**
 * Where a step that way leads from there, or null when it is blocked. A slant
 * needs both its sides free, or one would go through a corner. When they are
 * not one goes along what is in the way.
 */
export function stepFrom(way, x, y, walkable) {
    const [across, down] = WAYS[way] ?? [0, 0];
    if (!across && !down) return null;
    const at = (dx, dy) => (walkable(x + dx * QUARTER, y + dy * QUARTER) ? { x: x + dx * QUARTER, y: y + dy * QUARTER } : null);
    if (!across || !down) return at(across, down);
    const beside = at(across, 0), above = at(0, down);
    return (beside && above && at(across, down)) || beside || above;
}

/** How long that step takes when one of a quarter in a line takes `walk` ms: a slant is longer. */
export function stepMs(walk, from, to, sprints, now = performance.now()) {
    const length = Math.hypot(to.x - from.x, to.y - from.y) / QUARTER;
    return walk * length / (sprints && !hungry ? SPRINT : 1) / (now < fed ? FED : 1);
}
