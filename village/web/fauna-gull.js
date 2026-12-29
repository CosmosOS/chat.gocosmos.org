/*
 * The gulls: what their pictures do not show.
 *
 * What one took is in its beak for a moment, so that whoever lost it sees
 * where it went. One that waits for a fish, or has just taken it, keeps
 * looking the way it came, which is where its victim stands. Left alone it
 * looks around.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { clock } from "./animals.js";
import { chance } from "./sky.js";

const GOING = ["go", "flee", "come", "back"], WAYS = ["left", "right", "up", "down"];
const LOOKS = 7;                        // how long it looks one way, in seconds
const HANDED_MS = 260, GULP_MS = 400;   // how long a thing takes from the hand to the beak (host.js), and to go down

export const lasts = 3400;

const came = new Map();                 // gull -> the way it last went

/** Which way it looks. */
export function place(state, one) {
    let { way } = state;
    if (GOING.includes(state.doing)) return void came.set(one.id, way);
    if (state.doing === "called" || state.doing === "fed") way = came.get(one.id) ?? way;
    else if (state.doing === "rest" || state.doing === "fled") way = WAYS[Math.floor(chance(Math.floor(clock() / LOOKS), one.seed + 3) * WAYS.length)];
    else return;
    // From the side, for one to see what it holds
    if (state.doing === "fed" && way !== "right") way = "left";
    Object.assign(state, { way, pose: "gull.stand." + way });
}

const INK = "#3a3a50";
// It hangs from the beak: back, side and belly, as the things themselves are drawn (drawings.py)
const hanging = (back, side, belly) => [
    [-2, -2, 1, 2, INK], [2, -2, 1, 2, INK], [-1, -1, 1, 1, back], [1, -1, 1, 1, back],
    [-1, 1, 3, 1, INK], [-2, 2, 5, 4, INK], [-1, 6, 3, 1, INK],
    [-1, 2, 1, 4, back], [0, 1, 1, 5, side], [1, 2, 1, 4, belly],
];
const HELD = {
    "fish.raw": hanging("#3f7fb8", "#8cc9ea", "#dbeaf5"),
    "fish.grilled": hanging("#b56a34", "#e09a52", "#f0b870"),
    "bread": [[-2, -1, 5, 6, INK], [-1, 0, 3, 4, "#f0c070"], [-1, 0, 3, 1, "#b97a3a"]],
};
// Where the tip of its beak is, from its foot. Seen from behind it has none
const BEAK = { left: [-10, -17], right: [9, -17], down: [0, -5] };

/** What it took, in its beak, until it swallows it. */
export function tended(pen, state, one, deed, since) {
    const at = BEAK[state.way], held = HELD[deed.key];
    if (deed.do !== "feed" || !at || !held || since < HANDED_MS) return;
    const left = lasts - since;
    for (const [x, y, w, h, colour] of held) {
        // The end of it goes last
        const cut = left < GULP_MS ? Math.max(0, y + h - 3) : 0;
        if (h > cut) pen.dot(at[0] + x, at[1] + y, w, h - cut, colour);
    }
}
