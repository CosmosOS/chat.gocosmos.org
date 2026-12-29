/*
 * The fish: what is seen of them on the water (animals.js).
 *
 * Their pictures are shadows, so faint that one looks for them. A ring where
 * one touches the surface says where they are, now and then by itself, and
 * often under the eyes of who holds bread. The rings are those of the
 * fishing line (acts.js).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const RING = "#a8e2ff", DROPS = ["#e8fbff", "#a8e2ff", "#4aa8e8"];
const CRUMBS = { bread: ["#f0c070", "#b97a3a"], worm: ["#e59a94", "#b9645f"] };
// The shoal crosses its tile in so long, and none of it is left then (SHEETS of animals.py)
const SHOAL = "1", CROSSES_MS = 12 * 150;
const ALONE_MS = 9000, CALLED_MS = 1300;
// The middle of the water it is in, from its foot
const MIDDLE = -8;
// What was thrown lands after so long (host.js), and a mouthful goes every so often
const FALLS_MS = 260, BITES = 5, BITE_MS = 380;

const known = new Map();    // animal -> { doing, x, y: where it began to, since, dived, turn, at: where the shoal came up }

const chance = (n) => Math.abs(Math.sin(n * 12.9898 + 4.1) * 43758.5453) % 1;

function ring(pen, x, y, t, wide, ms = 900) {
    if (t < 0 || t >= ms) return;
    const p = t / ms, r = 1 + wide * (1 - (1 - p) * (1 - p));
    for (let n = 0; n < 16; n++) {
        if (n % 4 === 3) continue;
        const angle = n / 16 * Math.PI * 2;
        pen.dot(Math.round(x + Math.cos(angle) * r), Math.round(y + Math.sin(angle) * r * 0.5), 1, 1, RING, 0.8 * (1 - p));
    }
}

function splash(pen, x, y, t, seed, many = 5, ms = 360) {
    if (t < 0 || t >= ms) return;
    const p = t / ms;
    for (let n = 0; n < many; n++) {
        const aside = (chance(seed + n) * 2 - 1) * 5, up = 3 + 4 * chance(seed + n * 3 + 1);
        pen.dot(Math.round(x + aside * p), Math.round(y - up * 4 * p * (1 - p)), 1, 1, DROPS[n % DROPS.length], p > 0.8 ? 0.6 : 1);
    }
}

/** Somewhere near it, another place each time. Not further: by the pier, a ring would lie on the planks. */
const near = (seed, n) => [Math.round(chance(seed + n) * 6 - 3), MIDDLE + Math.round(chance(seed + n * 7 + 1) * 6 - 3)];

export function place(state, one, now) {
    let was = known.get(one.id);
    if (was?.doing !== state.doing) known.set(one.id, was = { doing: state.doing, x: state.x, y: state.y, since: now, dived: was?.doing === "flee" });
    // It dives, and comes up again. Back from a meal it never was down there
    if (state.doing === "flee") state.alpha = 1 - state.part;
    if (state.doing === "back" && was.dived) state.alpha = Math.min(1, 2 * state.part);
    // The shoal swims to the left, whichever way it goes: it stays where it
    // came up until it is gone, and is further on the next time
    if (one.look !== SHOAL || state.doing === "flee" || state.doing === "come") return;
    const turn = Math.floor((now + one.seed % 5000) / CROSSES_MS);
    if (was.turn !== turn) Object.assign(was, { turn, at: [state.x, state.y] });
    [state.x, state.y] = was.at;
}

export function over(pen, state, one, now) {
    const was = known.get(one.id), seed = one.seed % 997;
    if (state.doing === "flee") {
        // Where it was, not where it is
        const x = (was.x - state.x) * 16, y = (was.y - state.y) * 16 + MIDDLE;
        ring(pen, x, y, now - was.since, 6, 700);
        return splash(pen, x, y, now - was.since, seed);
    }
    if (state.doing === "come" || state.doing === "back") return;
    const every = state.doing === "called" ? CALLED_MS : ALONE_MS, t = now + seed * 31, n = Math.floor(t / every) % 1000;
    ring(pen, ...near(seed, n), t % every, state.doing === "called" ? 3 : 4);
}

export const lasts = FALLS_MS + BITES * BITE_MS + 900;

/** Fed: what fell floats, and goes a mouthful at a time. */
export function tended(pen, state, one, deed, since) {
    const t = since - FALLS_MS, seed = one.seed % 997 + 50, colours = CRUMBS[deed.key] ?? CRUMBS.bread;
    if (t < 0) return;
    splash(pen, 0, MIDDLE, t, seed, 8, 420);
    for (let n = 0; n < BITES; n++) {
        const [x, y] = near(seed, n), gone = (n + 1) * BITE_MS;
        if (t < gone) pen.dot(x, y + (Math.floor(t / 300 + n) % 2), 2, 1, colours[n % 2]);
        ring(pen, x, y, t - gone, 4, 800);
        splash(pen, x, y, t - gone, seed + n * 11, 4);
    }
}
