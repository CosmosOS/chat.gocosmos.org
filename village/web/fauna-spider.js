/*
 * What the picture of a spider does not show: the thread above it, as long as
 * it let itself down, and how it goes out of sight at the top.
 *
 * Its spots are the corner it minds people from, and its home is where it is
 * seen (fauna/spider.py says why): it is drawn there whatever it does, and
 * only goes up and down.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const TILE = 16;
// The thread of the picture starts this high over its foot, one pixel wide,
// of two greys in turn, the second at an even height
const THREAD = 26, LEFT = -1, GREYS = ["#bab0b9", "#aea4af"];
// How far above its highest place it is gone, in pixels
const SLIPS = 6;

/** How far under its home it is, in pixels. */
const below = (state, one) => (one.home[2] - state.high) * TILE;

export function place(state, one) {
    [state.x, state.y] = one.home;
    // The picture cannot be cut where the wall ends: it fades before it gets
    // there, faster than it climbs, or its thread is seen over the wall
    state.alpha = Math.max(0, Math.min(1, below(state, one) / SLIPS)) ** 2;
}

export function over(pen, state, one) {
    const long = THREAD - SLIPS + Math.round(below(state, one));
    for (let up = THREAD + 1; up <= long; up++) pen.dot(LEFT, -up, 1, 1, GREYS[(up + 1) % 2]);
}

// No hearts: it climbs away
export const lasts = 0;
export function tended() {}
