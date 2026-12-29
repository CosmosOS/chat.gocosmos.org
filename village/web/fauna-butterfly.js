/*
 * The butterflies, besides their pictures: how they fly, where they settle on
 * a member, and how they are gone into their tree (animals.js, `place`).
 *
 * Where one is on the map stays as the time says. What is changed here is
 * only seen: a few pixels around that place, whole ones of the artwork.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const PIXEL = 1 / 16;
// Where the foot of an animal is in its tile, as in animals.js
const FOOT = 0.85;
const GOING = ["go", "flee", "come", "back"];
// How long it takes to be off, and to have come down on its flower, in ms, and how fast it shifts on a member, in pixels a ms
const OFF_MS = 250, DOWN_MS = 700, SHIFT = 0.02;
// Near its tree it fades, over that many tiles
const HIDES = 1.25;
// On a member, in pixels from where the server has it land, over their head:
// the flower they hold, their head, their other side, the leaves, between the first two.
// The first to come has the flower. Five live on the commons, and whoever walks across with one has them all
const PERCHES = [[9, 6], [-1, 5], [-6, 8], [14, 12], [4, 2]];
// Those that near each other are on the same member, in tiles
const TOGETHER = 1.5;

// animal -> { now, x, y, air: how much it flies, 0 to 1, perch: its place on a member or null, right, low: how far it has shifted to it }
const last = new Map();

const whole = (tiles) => Math.round(tiles / PIXEL) * PIXEL;
const toward = (value, wanted, step) => (value < wanted ? Math.min(wanted, value + step) : Math.max(wanted, value - step));

/** Its place on the member it came to: the one it has, or the first that is free when it has none or another one was there before. */
function perchOf(id, had, x, y) {
    const others = [...last].filter(([other, was]) => other !== id && was.perch !== null && Math.hypot(was.x - x, was.y - y) < TOGETHER);
    if (had !== null && !others.some(([other, was]) => was.perch === had && other < id)) return had;
    return Math.max(0, PERCHES.findIndex((_, n) => !others.some(([, was]) => was.perch === n)));
}

export function place(state, one, now) {
    const { x, y, doing } = state, goes = GOING.includes(doing);
    const was = last.get(one.id) ?? { now, air: goes ? 1 : 0, perch: null, right: 0, low: 0 }, passed = Math.max(0, now - was.now);
    const air = toward(was.air, goes ? 1 : 0, passed / (goes ? OFF_MS : DOWN_MS));
    // It keeps its place while it follows somebody
    const perch = doing === "called" ? perchOf(one.id, was.perch, x, y) : doing === "come" ? was.perch : null;
    const [right, low] = (PERCHES[perch] ?? [0, 0]).map((wanted, n) => toward(n ? was.low : was.right, wanted, passed * SHIFT));
    last.set(one.id, { now, x, y, air, perch, right, low });

    state.alpha = Math.min(1, Math.hypot(x - one.home[0], y - one.home[1]) / HIDES);
    // Never a straight line: a slow swing and a quick one, across and up, that do not fall together
    const t = now + one.seed % 60000;
    const across = air * (5 * Math.sin(t / 310) + 4 * Math.sin(t / 131)) + right;
    const down = air * (4 * Math.sin(t / 233) + 4 * Math.sin(t / 97)) + low;
    state.x = whole(x + across * PIXEL);
    state.high = y + FOOT - whole(y + FOOT - state.high + down * PIXEL);
    // Wings beat until it has come down
    state.pose = `butterfly.${one.look}.${air > 0 ? "fly" : "sit"}`;
}
