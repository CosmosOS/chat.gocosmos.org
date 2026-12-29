/*
 * The frogs: what their one picture, sitting, does not show. The leap, the
 * dive with its rings, the head out of the water, and the throat of one that
 * croaks (animals.js says how such a script is called).
 *
 * The water of the pond is one flat colour: what is under it is painted over
 * with that colour.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { clock, stateAt } from "./animals.js";
import { DAY_MS, FAIR, SPELL_MS, chance, weatherOf } from "./sky.js";

const WATER = "#3ca3b2", FOAM = "#c9f1ee", RING = "#8fd6da", LINE = "#3a3a50";
// look -> its throat, and the shade under it
const THROATS = { 1: ["#dceca0", "#9bc246"], 2: ["#b7ffee", "#50a7e8"], 3: ["#fff0b4", "#f2b22b"], 4: ["#ece4b4", "#b48f54"] };

// A dive: the leap takes this much of the way's time, the rings the rest
const LEAP = 0.5;
const LONGEST = 3.3;                     // tiles in one leap, as `hop` of fauna/frog.py
const NIGHT = [20, 6];                  // the hours it croaks at. In the rain, at any hour
const CROAKS = 3, CROAK_MS = 420;       // so many in a row

// The water of the pond by row, first and last tile, and the pier in it (forest_plan.py)
const POND = { 55: [68, 70], 56: [68, 70], 57: [64, 70], 58: [63, 73], 59: [62, 75], 60: [62, 76], 61: [63, 77], 62: [63, 77],
    63: [63, 78], 64: [63, 79], 65: [64, 79], 66: [67, 78], 67: [74, 76] };
const PIER = [72, 73, 64];

const same = (a, b) => a[0] === b[0] && a[1] === b[1];
const own = (one, at) => same(one.home, at) || one.spots.some((spot) => same(spot, at));

function wet([x, y]) {
    const column = Math.floor(x + 0.5), row = Math.floor(y + 0.5), [first, last] = POND[row] ?? [1, 0];
    return first <= column && column <= last && !(row >= PIER[2] && PIER[0] <= column && column <= PIER[1]);
}

export function place(state, one) {
    const { doing, from, to, part } = stateAt(one);
    // state.deep: 1 with its head out of the water, 2 all under. state.gone: how far the rings are, 0 to 1
    state.deep = 0;
    if (part >= 1 || !["go", "flee", "come", "back"].includes(doing)) {
        if (doing === "sleep" || wet(to) && !own(one, to)) state.deep = 1;
        return;
    }
    const dives = same(one.home, to), rises = same(one.home, from);
    const k = dives ? part / LEAP : rises ? (part - 1 + LEAP) / LEAP : part;
    state.high = 0;
    if (dives && k >= 1 || rises && k <= 0) {
        [state.x, state.y] = one.home;
        state.deep = dives ? 2 : 1;
        state.gone = dives ? (part - LEAP) / (1 - LEAP) : part / (1 - LEAP);
        return;
    }
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]), leaps = Math.max(1, Math.round(long / LONGEST));
    state.x = from[0] + (to[0] - from[0]) * k;
    state.y = from[1] + (to[1] - from[1]) * k;
    state.high = Math.min(1.1, 0.3 + long / leaps * 0.25) * Math.abs(Math.sin(Math.PI * k * leaps));
}

/** A ring on the water around (0, y), `r` pixels to each side. */
function ring(pen, y, r, alpha) {
    const flat = Math.max(1, Math.round(r * 0.45));
    for (let down = -flat; down <= flat; down++) {
        const x = Math.round(r * Math.sqrt(1 - (down / (flat + 0.6)) ** 2));
        if (Math.abs(down) === flat) pen.dot(-x, y + down, 2 * x + 1, 1, RING, alpha);
        else for (const side of [-x, x]) pen.dot(side, y + down, 1, 1, RING, alpha);
    }
}

/** How full its throat is, 0 to 2, at this moment. */
function throat(one) {
    const at = clock(), hour = at % (DAY_MS / 1000) / (DAY_MS / 1000) * 24;
    const rains = weatherOf(Math.floor(at / (SPELL_MS / 1000))) !== FAIR;
    if (!rains && hour < NIGHT[0] && hour >= NIGHT[1]) return 0;
    // Each at its own moment, so that they answer one another, and more of them when it rains
    const every = rains ? 5000 : 8000, ms = at * 1000 + one.seed % every, into = ms % every;
    if (into > CROAKS * CROAK_MS || chance(Math.floor(ms / every), one.seed + 3) < 0.25) return 0;
    return [1, 2, 2, 1, 0][Math.floor(into % CROAK_MS / CROAK_MS * 5)];
}

export function over(pen, state, one) {
    if (state.deep) {
        // Down to the eyes, or to nothing. A pixel more on each side: the picture and a dot are not rounded alike
        const top = state.deep === 2 ? -14 : -8;
        pen.dot(-6, top, 13, -2 - top, WATER);
        if (state.deep === 1) for (const [x, w] of [[-6, 3], [4, 3]]) pen.dot(x, -8, w, 1, RING, 0.8);
        if (state.gone === undefined) return;
        if (state.deep === 1) return ring(pen, -8, 6 + Math.round(state.gone * 5), 1 - state.gone);
        ring(pen, -5, 2 + Math.round(state.gone * 6), 1 - state.gone);
        if (state.deep === 2 && state.gone < 0.45) {
            const up = Math.round(Math.sin(state.gone / 0.45 * Math.PI) * 5), out = Math.round(state.gone * 10);
            for (const [x, y] of [[-3 - out, -6 - up], [3 + out, -6 - up], [0, -8 - up], [-1, -5 - up]]) pen.dot(x, y, 1, 1, FOAM);
        }
        return;
    }
    const full = state.doing === "rest" ? throat(one) : 0;
    if (!full) return;
    // Under its eyes, which stay seen
    const [pale, shade] = THROATS[one.look];
    if (full === 1) {
        pen.dot(-5, -7, 3, 2, pale);
        pen.dot(-4, -5, 2, 1, shade);
        return;
    }
    for (const [x, y, w, h] of [[-6, -7, 1, 2], [-5, -8, 1, 1], [-5, -5, 1, 1], [-4, -4, 3, 1], [-1, -5, 1, 1]]) pen.dot(x, y, w, h, LINE);
    pen.dot(-4, -8, 3, 1, pale);
    pen.dot(-5, -7, 5, 2, pale);
    pen.dot(-2, -6, 2, 1, shade);
    pen.dot(-4, -5, 3, 1, shade);
    // And what is heard of it
    for (const [x, y, h] of [[-9, -8, 2], [-12, -9, 4]]) {
        pen.dot(x, y, 1, h, FOAM, 0.6);
        for (const end of [y - 1, y + h]) pen.dot(x + 1, end, 1, 1, FOAM, 0.6);
    }
}
