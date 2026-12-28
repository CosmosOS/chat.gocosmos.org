/*
 * The sky over the village: what time it is there, and what the weather does.
 *
 * Not Valour's, where it is always noon and nothing falls. A day of the
 * village is shorter than ours, so that whoever comes at the same hour every
 * evening sees it by day too. Three weathers follow one another: fair, rain
 * and storm. A storm comes out of the rain and goes back to it.
 *
 * Everything is worked out from the time and from nothing else: nobody
 * decides it, nothing is kept, no message says it, and all the members stand
 * under the same sky, guests included. A clock that is wrong is put right by
 * the server's (`setClock`).
 *
 * Nothing here touches the page. So this file also runs under Node.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** How long a day of the village lasts (ms). Not a part of ours: no hour of ours is always its night. */
export const DAY_MS = 100 * 60_000;
/** How long a weather holds, and how long it takes to turn into the next (ms). */
export const SPELL_MS = 15 * 60_000;
export const TURN_MS = 75_000;
const DAY_SPELLS = 96;          // a day of ours, in spells
/** How long the ground takes to be all wet, and to dry (ms). */
const SOAK_MS = 4 * 60_000;
/** At most one flash of lightning in each of these (ms). */
const BOLT_MS = 9_000;

export const FAIR = 0, RAIN = 1, STORM = 2;
// How often, before the rain around the storms is counted
const STORMS = 0.08, RAINS = 0.17;

// What each weather is made of: how much falls (gently, hard), how hard the
// wind pushes and how much it varies, what it leaves of the light of the day
const WEATHERS = [
    { rain: 0, storm: 0, push: 0.42, gusts: [0.34, 0.16, 0.08], shade: [255, 255, 255] },
    { rain: 1, storm: 0, push: 0.8, gusts: [0.4, 0.22, 0.12], shade: [188, 200, 220] },
    { rain: 0, storm: 1, push: 2.6, gusts: [0.75, 0.5, 0.4], shade: [132, 144, 174] },
];

// The light at each hour of the village: white is noon, as LimeZu drew it
const NIGHT = [84, 97, 166];
const HOURS = [
    [0, NIGHT], [4.5, NIGHT], [6, [150, 140, 186]], [7.2, [244, 212, 194]], [8.6, [255, 255, 255]],
    [17.2, [255, 255, 255]], [18.6, [255, 230, 186]], [19.8, [240, 184, 150]], [20.8, [176, 142, 166]], [22, NIGHT], [24, NIGHT],
];

let ahead = 0;          // how far the server's clock is ahead of the page's (ms)
let held = null;        // what a trial wants of the sky instead of the hour's: { at, hour, weather, side, wet, flash }

/** What the server's clock said, and the page's at that moment. A second or two apart is nothing. */
export function setClock(server, page = Date.now()) {
    if (Number.isFinite(server)) ahead = Math.abs(server - page) > 2000 ? server - page : 0;
}

/** For trials: { at: a moment, as Date.now() gives it }, or { hour: 0 to 24, weather: FAIR, RAIN or STORM, side: -1 or 1 }. Null: the sky as it is. */
export function pretend(what) {
    held = what;
    seen = null;
}

/** A number from 0 to 1 that is always the same for the same two. */
export function chance(n, salt) {
    let h = Math.imul(n | 0, 0x9E3779B1) ^ Math.imul(salt + 1, 0x85EBCA77);
    h = Math.imul(h ^ (h >>> 15), 0x2C1B3C6D);
    h = Math.imul(h ^ (h >>> 12), 0x297A2D39);
    return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

const own = (spell) => {
    const drawn = chance(spell, 1);
    return drawn < STORMS ? STORM : drawn < STORMS + RAINS ? RAIN : FAIR;
};

/** The weather of a spell, by its number since 1970. It rains before a storm, and after it. */
export function weatherOf(spell) {
    const kind = own(spell);
    return kind === FAIR && (own(spell - 1) === STORM || own(spell + 1) === STORM) ? RAIN : kind;
}

/**
 * Where the wind goes during a spell: 1 to the right, -1 to the left. It does
 * not turn while the bad weather lasts, and turns after each storm: what one
 * blew against the trees, the next one blows away from them. The first of
 * a day is drawn. The live server works out the same (live.py, `side_of`).
 */
export function sideOf(spell) {
    let first = spell;
    while (weatherOf(first) !== FAIR && weatherOf(first - 1) !== FAIR) first--;
    const day = Math.floor(first / DAY_SPELLS);
    let side = chance(day, 2) < 0.5 ? -1 : 1, stormy = false;
    for (let n = day * DAY_SPELLS; n < first; n++) {
        const weather = weatherOf(n);
        if (weather === STORM) stormy = true;
        if (weather !== FAIR || !stormy) continue;
        side = -side;
        stormy = false;
    }
    return side;
}

const mix = (from, to, k) => (Array.isArray(from) ? from.map((value, i) => value + (to[i] - value) * k) : from + (to - from) * k);
const eased = (k) => k * k * (3 - 2 * k);

/** The light of an hour of the village, before what the weather takes of it: [r, g, b], up to 255. */
export function lightAt(hour) {
    const next = HOURS.findIndex(([at]) => at > hour);
    const [from, before] = HOURS[next - 1], [to, after] = HOURS[next];
    return mix(before, after, (hour - from) / (to - from));
}

/** How much falls at a moment, 0 to 1. */
function falling(ms) {
    const spell = Math.floor(ms / SPELL_MS), k = Math.min(1, (ms - spell * SPELL_MS) / TURN_MS);
    return mix(weatherOf(spell - 1) === FAIR ? 0 : 1, weatherOf(spell) === FAIR ? 0 : 1, k);
}

/** A flash of lightning, 0 when there is none, 1 at its brightest. One at a time, seconds apart: several a second can harm someone with epilepsy. */
export function flashAt(ms) {
    const bolt = Math.floor(ms / BOLT_MS);
    if (chance(bolt, 3) > 0.45) return 0;
    const since = ms - bolt * BOLT_MS - 500 - chance(bolt, 4) * (BOLT_MS - 2500);
    if (since < 0 || since > 1200) return 0;
    return (0.55 + 0.45 * chance(bolt, 5)) * Math.min(1, since / 50) * Math.exp(-Math.max(0, since - 90) / 260);
}

/**
 * The sky at a moment of the server's clock:
 *
 *   hour     of the village, 0 to 24
 *   rain     how much falls gently, 0 to 1; storm: how much falls hard, and how strong the storm is
 *   side     where the wind goes: 1 to the right, -1 to the left, between the two while it turns
 *   fall     where the rain leans, -1 or 1: it does not turn
 *   push     how hard the wind pushes, 1 being all a tree leans on a fine day; gusts: how much it varies
 *   wet      how wet the ground is, 0 to 1
 *   light    what is left of the light of noon, [r, g, b] up to 255
 *   dark     how much light is missing, 0 by day, near 1 at night
 *   flash    see flashAt
 */
export function skyAt(ms) {
    const spell = Math.floor(ms / SPELL_MS), k = eased(Math.min(1, (ms - spell * SPELL_MS) / TURN_MS));
    const before = WEATHERS[weatherOf(spell - 1)], after = WEATHERS[weatherOf(spell)];
    const sky = { hour: ((ms / DAY_MS) % 1) * 24, side: mix(sideOf(spell - 1), sideOf(spell), k), fall: sideOf(weatherOf(spell) !== FAIR ? spell : spell - 1) };
    for (const name of Object.keys(after)) sky[name] = mix(before[name], after[name], k);
    let soaked = 0;
    for (let n = 0; n < 8; n++) soaked += falling(ms - (n + 0.5) * SOAK_MS / 8) / 8;
    sky.wet = soaked;
    return lit(sky, ms);
}

function lit(sky, ms) {
    const day = lightAt(sky.hour), bright = (day[0] * 0.3 + day[1] * 0.59 + day[2] * 0.11) / 255;
    // Clouds take much of the light of noon and little of the moon's: one has to see where one walks
    sky.light = day.map((value, i) => value * mix(1, sky.shade[i] / 255, 0.35 + 0.65 * bright));
    sky.dark = 1 - (sky.light[0] * 0.3 + sky.light[1] * 0.59 + sky.light[2] * 0.11) / 255;
    sky.flash = sky.storm ? sky.storm * flashAt(ms) : 0;
    return sky;
}

let seen = null;        // the sky of the last tenth of a second, asked for by every plant at every picture

/** The sky now. */
export function sky() {
    const ms = Date.now() + ahead, at = Math.floor(ms / 100);
    if (seen?.at === at) {
        if (seen.sky.storm && held?.flash === undefined) seen.sky.flash = seen.sky.storm * flashAt(ms);
        return seen.sky;
    }
    let now = skyAt(held?.at ?? ms);
    if (held && held.at === undefined) {
        const { hour = now.hour, weather, side = now.fall } = held;
        now = { ...now, ...(weather === undefined ? {} : { ...WEATHERS[weather], wet: weather === FAIR ? 0 : 1 }), hour, side, fall: side };
        if (held.wet !== undefined) now.wet = held.wet;
        now = lit(now, ms);
        if (held.flash !== undefined) now.flash = held.flash;
    }
    seen = { at, sky: now };
    return now;
}
