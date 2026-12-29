/*
 * The crabs, besides their pictures: they keep to their line, walk by steps,
 * and make bubbles.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { kindOf, stateAt } from "./animals.js";

// The picture of its walk is two steps, alike, of three frames of 110 ms: its body is up on the middle one
const STEP_MS = 330;
// How far over the bottom of its picture its feet are, in pixels
const under = (pose) => pose.includes(".bucket.") ? 8 : pose.endsWith(".walk") ? 1 : 2;

export function place(state, one, now) {
    // For the server it goes beside who holds a worm, wherever they are. It is seen
    // to come as near as its line lets it: it has no picture for any other way
    const [[left, line], [right]] = one.spots, x = state.x;
    state.x = Math.min(right, Math.max(left, x));
    state.y = line;
    if (state.pose.endsWith(".walk")) {
        const { from, to, doing } = stateAt(one), long = Math.hypot(to[0] - from[0], to[1] - from[1]);
        const { speed, dash } = kindOf(one), across = long && (to[0] - from[0]) / long * (doing === "flee" || doing === "come" ? dash : speed);
        if (x !== state.x || Math.abs(across) < 0.15) {
            state.pose = state.pose.replace(".walk", ".stand");
        } else {
            // It goes forward while its body is up, and stands on its legs the rest of the time, instead of sliding.
            // The same clock as the one its frame is picked by (animals.js, layAnimals)
            const beat = (now + one.seed % 5000) % STEP_MS / STEP_MS;
            const gone = Math.min(1, Math.max(0, (beat - 0.25) * 2));
            state.x += (gone - beat) * across * STEP_MS / 1000;
        }
    }
    state.high -= under(state.pose) / 16;
}

export const lasts = 2600;

const LIGHT = "#e8f8ff", EDGE = "#7cc4e8";
// When each leaves its mouth, in ms, how far to the side, and whether it is a large one
const BUBBLES = [[0, -2, true], [350, 2, false], [700, -1, false], [1050, 3, true], [1400, 0, false]];

/** Bubbles when it was fed, or shows what it has. Nothing for a pinch: that is read, and it runs. */
export function tended(pen, state, one, deed, since) {
    if (deed.do === "pet") return;
    const mouth = -under(state.pose) - 5;
    for (const [from, side, large] of BUBBLES) {
        const t = since - from;
        if (t < 0 || t > 1200) continue;
        const x = side + Math.round(Math.sin(t / 180 + from)), y = mouth - Math.round(t / 75), alpha = t > 900 ? (1200 - t) / 300 : 1;
        if (large) {
            for (const [dx, dy, w, h] of [[1, 0, 2, 1], [1, 3, 2, 1], [0, 1, 1, 2], [3, 1, 1, 2]]) pen.dot(x + dx, y + dy, w, h, EDGE, alpha);
            pen.dot(x + 1, y + 1, 1, 1, LIGHT, alpha);
        } else {
            pen.dot(x, y, 2, 2, EDGE, alpha);
            pen.dot(x, y, 1, 1, LIGHT, alpha);
        }
    }
}
