/*
 * The worms: the earth they come out of and go back into (animals.js for the
 * contract, fauna/worm.py for what they do).
 *
 * The pack has a worm that crawls and nothing of how it gets there. A little
 * heap of earth is laid over it where it goes in or out, and that is all: it
 * crawls from under it, or the heap closes over it.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { clock, kindOf, lifeAt, stateAt } from "./animals.js";

const GRID = 16;
// How far a picture is from the middle of its frame and from the bottom of it,
// in pixels: the pack has no two alike, and a worm would jump as it turns round
const OFF = { left: [-2, 5], right: [1, 5] }, OFF_1 = { left: [1, 5], right: [0, 0] };
// The heap, wide enough for a worm: rows from its top down, [from, how many, colour]. The earth is that of the shovel (acts.js)
const LIGHT = "#b98a5e", EARTH = "#8f6040", DARK = "#5a3b30";
const HEAP = [
    [[-3, 2, EARTH], [0, 3, EARTH], [1, 1, LIGHT]],
    [[-4, 9, EARTH], [-3, 1, LIGHT], [0, 1, DARK], [2, 1, LIGHT]],
    [[-5, 11, EARTH], [-4, 2, DARK], [-1, 1, LIGHT], [1, 2, DARK], [-7, 1, DARK], [7, 1, EARTH]],
];
// How long the earth is seen where one goes in away from its hole, in seconds, and how long it takes to close
const SEEN = 0.9, CLOSES = 0.3;
// How far from its hole the heap is still whole, and where the last of it is gone, in pixels
const WHOLE = 10, GONE = 22;

const far = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

/** Where it is drawn, and in state.heap the earth over it: [x, y, rows]. */
export function place(state, one) {
    const at = clock(), kind = kindOf(one), now = stateAt(one, at), life = lifeAt(one, at), { from, to } = now;
    // The rain stopped while it was gone: it stays in the ground
    if (now.doing === "back" && kind.unseen.includes(life.doing)) return void (state.pose = "");
    // It looks where it went, at rest too
    const last = now.doing === "back" ? now : life;
    state.way = last.to[0] < last.from[0] ? "left" : "right";
    state.pose = `worm.${one.look}.crawl.${state.way}`;
    const [across, low] = (one.look === "1" ? OFF_1 : OFF)[state.way];
    if (now.doing === "flee") {
        // It does not run home: it goes in right there
        const since = now.part * far(from, to) / kind.dash;
        if (since > SEEN) return void (state.pose = "");
        [state.x, state.y] = from;
        state.heap = [-across, -low, Math.ceil(HEAP.length * Math.min(1, since / CLOSES))];
    } else {
        const away = GRID * far(now.at, one.home);
        const hole = now.doing === "back" || now.doing === "go" && [from, to].some((end) => far(end, one.home) === 0);
        if (hole && away < GONE) {
            state.heap = [GRID * (one.home[0] - state.x) - across, GRID * (one.home[1] - state.y) - low,
                Math.ceil(HEAP.length * Math.min(1, (GONE - away) / (GONE - WHOLE)))];
        }
    }
    // It lies still where it stops: the pack only has it crawling
    if (now.doing === "rest") state.frame = 0;
    state.x += across / GRID;
    state.y += low / GRID;
}

/** The heap, its lowest rows first when there are not all of them. */
export function over(pen, { heap }) {
    if (!heap) return;
    const [x, y, rows] = heap;
    HEAP.slice(HEAP.length - rows).forEach((row, n) => row.forEach(([from, many, colour]) => pen.dot(x + from, y + n - rows, many, 1, colour)));
}

// One that is picked up goes in one's bag, without the hearts of an animal that is petted
export const lasts = 0;
export function tended() {}
