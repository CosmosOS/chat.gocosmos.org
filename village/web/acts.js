/*
 * What one sees of somebody who does something with a thing: the line in the
 * water and the fish that comes out of it, the shovel and the earth it
 * throws, the water poured on a flower, a bite taken out of an apple.
 *
 * Nobody carries anything in Valour's village, and LimeZu's packs have no
 * picture of any of it: these are the things as they are drawn (items.js),
 * moved, and a few pixels of the artwork's size around them. The live server
 * says who does what, where, and what came of it (live.py: did, done, tells,
 * thrown); all the rest is worked out here from the page's clock, and nothing
 * is sent for it.
 *
 * An act is one member's, and they do one at a time. What is on them, the
 * hand and what it holds, is drawn with them (drawOnMember) and goes where
 * they go; what is on the map stays where it is (drawOnMap).
 *
 * Lengths are in pixels of the artwork, sixteen to a tile, but for places,
 * which are in tiles. Nothing here touches the page or the network. So this
 * file also runs under Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

const TILE = 16;
// As the engine draws a member (drawCharacter): the middle of the token in its
// tile, its radius, and the shadow at its foot
const MIDDLE_X = 0.5, MIDDLE_Y = 0.35, RADIUS = 5.8;
// Where a thing somebody shows is held up: over their head, and the hat on it
const SHOWN = -19;

// How long each lasts, once it is done (ms). Those that are not here go on
// until the server says how they ended
const LASTS = { eat: 1000, shrink: 1250, dig: 1000, plant: 650, water: 1050, fill: 850, open: 1000, make: 750, read: 2800, throw: 260 };
// And from when on what came of it is shown, held up for so long
const SHOW_MS = 900;
// What somebody got better at is said after that, and after the words of it, for so long
const SAID_MS = 1400, RISE_MS = 2400;
// A shovel goes in three times; a flower is in the ground, and wet, after so long
const STROKE_MS = 300, PLANTED_MS = 330, WET_MS = 520;
// The line: drawn back, thrown, in the water. And once something bit, or not:
// under, then out of the water and up to whoever caught it, or back to the rod
const BACK_MS = 260, CAST_MS = 480, BITE_MS = 260, LEAP_MS = 520, REEL_MS = 380;
// A fish is turned over the fire so often, and is done after so long
const TURN_MS = 750, DONE_MS = 1700, HOME_MS = 380;
// How far from whoever fishes the line lands, in tiles, the first that is in the water
const CASTS = [3, 2.5, 3.5, 2];

const WATER = ["#e8fbff", "#a8e2ff", "#4aa8e8"], EARTH = ["#b98a5e", "#8f6040", "#5a3b30"], SPARKS = ["#fff6c8", "#ffd84a", "#ffffff"];
const FIRE = ["#ffd84a", "#ff9a2e", "#fff6c8"], LINE = "#f4f7ff", DARK = "#3a3a50";
// What falls of each food
const CRUMBS = {
    "apple": ["#f6e3b4", "#e2453c"], "orange": ["#ffb347", "#f08a24"], "bread": ["#f0c070", "#b97a3a"], "donut": ["#f490b8", "#e0a860"],
    "mushroom": ["#f3e6cf", "#a8683c"], "mushrooms.red": ["#e2453c", "#ffffff"], "fish.grilled": ["#e09a52", "#7d4326"],
};
// And of each flower
const PETALS = { "flower.pink": ["#f490b8", "#ffd84a"], "flower.red": ["#e2453c", "#ffb0a0"], "flower.white": ["#ffffff", "#ffd84a"], "sunflower": ["#ffd84a", "#f0a030"] };

// The ways one looks, as the engine numbers them
const WAYS = { 0: [0, 1], 1: [-1, 0], 2: [1, 0], 3: [0, -1] };

const acts = new Map();     // user id -> { do, key, map, x, y, since, to, got, piece, cast, ended }
let blooms = [];            // { map, key, x, y, since }
const rises = new Map();    // user id -> { words, since }: they got better at something
const waters = new Map();   // map id -> "x,y" of the tiles one can fish in

const now_ = () => performance.now();
/** A number from 0 to 1 that is always the same for the same one: what looks thrown at random is not. */
const chance = (n) => Math.abs(Math.sin(n * 12.9898 + 4.1) * 43758.5453) % 1;
const between = (value, low, high) => Math.max(low, Math.min(high, value));
/** How far between two moments it is, from 0 to 1. */
const part = (t, from, to) => between((t - from) / (to - from), 0, 1);
const slow = (p) => 1 - (1 - p) * (1 - p);
const mix = (a, b, p) => a + (b - a) * p;
const hashOf = (words) => [...String(words)].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) % 9973, 7);

// --- where there is water ---

/** To be called with the maps of the scene: where a line can land. */
export function knowWater(maps) {
    waters.clear();
    for (const map of maps ?? []) {
        const floor = map.forest?.floor;
        if (!floor) continue;
        const wet = new Set();
        const rows = floor.layers;
        for (let y = 0; y < rows[0].length; y++) {
            for (let x = 0; x < rows[0][y].length; x++) {
                const over = rows.map((layer) => layer[y]?.[x]).filter((mark) => mark && mark !== ".").at(-1);
                if (/^forest\.floor\.(pond\.all|ripple\.)/.test(floor.keys[over] ?? "")) wet.add(x + "," + y);
            }
        }
        waters.set(String(map.id), wet);
    }
}

/** Where the line of whoever fishes there lands, in tiles: the way they look if there is water, or else beside them. Null for no water. */
export function castFrom(map, x, y, f, id = "") {
    const wet = waters.get(String(map));
    if (!wet) return null;
    const ahead = WAYS[f] ?? WAYS[0];
    // Two who stand at the same place do not have the same line
    const aside = [(hashOf(id) % 9 - 4) / TILE, (hashOf(id + "y") % 9 - 4) / TILE];
    for (const [dx, dy] of [ahead, WAYS[2], WAYS[1], WAYS[3], WAYS[0]]) {
        for (const far of CASTS) {
            const at = [x + MIDDLE_X + dx * far + aside[0], y + MIDDLE_Y + dy * far + aside[1]];
            if (wet.has(Math.floor(at[0]) + "," + Math.floor(at[1]))) return at;
        }
    }
    return null;
}

// --- who does what ---

/**
 * That member does this from now on: { id, do, key, map, x, y, f: where they
 * are and the way they look, to: the places it is done at, got: { thing: how
 * many } that came of it, piece: { x, y, width, height } it is done at }.
 */
export function act({ id, do: deed, key = null, map, x, y, f = 0, to = [], got = null, piece = null }, now = now_()) {
    if (!(deed in LASTS) && deed !== "fish" && deed !== "grill") return;
    const cast = deed === "fish" ? castFrom(map, x, y, f, id) : null;
    acts.set(String(id), { do: deed, key, map: String(map), x, y, f, to, got: Object.keys(got ?? {})[0] ?? null, piece, cast, since: now, ended: null });
}

/** What goes on until the server says so is over: with what they `got`, {} for nothing, or cut short, null. */
export function endAct(id, got, now = now_()) {
    const one = acts.get(String(id));
    if (!one || one.ended !== null || one.do in LASTS) return;
    if (!got) return void acts.delete(String(id));
    one.ended = now;
    one.got = Object.keys(got)[0] ?? null;
}

/** Forgets what everyone does but those: they left the map. */
export function onlyActing(ids) {
    const kept = new Set([...ids].map(String));
    for (const some of [acts, rises]) for (const id of [...some.keys()]) if (!kept.has(id)) some.delete(id);
}

/** A watered flower came into bloom there. */
export function bloom(map, key, x, y, now = now_()) {
    blooms = blooms.filter((one) => now < one.since + 900);
    blooms.push({ map: String(map), key, x, y, since: now });
}

/** How long that act lasts in all, from its beginning, or Infinity: nobody knows yet. */
function lastOf(one) {
    if (one.do === "fish") return one.ended === null ? Infinity : one.ended - one.since + (one.got ? BITE_MS + LEAP_MS + SHOW_MS : BITE_MS + REEL_MS);
    if (one.do === "grill") return one.ended === null ? Infinity : one.ended - one.since + HOME_MS + SHOW_MS;
    return LASTS[one.do] + (one.got ? SHOW_MS : 0);
}

/** What that member does at this moment, or null. */
function actOf(id, now) {
    const one = acts.get(String(id));
    if (!one) return null;
    if (now < one.since + lastOf(one)) return one;
    acts.delete(String(id));
    return null;
}

/** For a test to read, and for the page: what that member does, or null. */
export const doing = (id, now = now_()) => actOf(id, now)?.do ?? null;

/** In how long what that member got is seen (ms): it is said then, and not before. */
export function untilShown(id, now = now_()) {
    const one = actOf(id, now);
    if (!one) return 0;
    const at = one.do === "fish" ? (one.ended === null ? 0 : one.ended - one.since + BITE_MS + (one.got ? LEAP_MS : 0))
        : one.do === "grill" ? (one.ended === null ? 0 : one.ended - one.since + HOME_MS) : LASTS[one.do];
    return Math.max(0, one.since + at - now);
}

/** In how long a member who eats has eaten (ms): what they feel begins then. */
export function untilEaten(id, now = now_()) {
    const one = actOf(id, now);
    return one && (one.do === "eat" || one.do === "shrink") ? Math.max(0, one.since + LASTS.eat - now) : 0;
}

/** That member got better at something: it is said over their head, once what they did has been seen. */
export function rise(id, words, now = now_()) {
    rises.set(String(id), { words, since: now + untilShown(id, now) + SAID_MS });
}

/** What is said of it at that moment: { words, up: how high it went, from 0 to 1, alpha }, or null. */
export function roseOf(id, now = now_()) {
    const one = rises.get(String(id)), t = one ? now - one.since : -1;
    if (t >= RISE_MS) rises.delete(String(id));
    return t < 0 || t >= RISE_MS ? null : { words: one.words, t, up: slow(part(t, 0, 500)), alpha: 1 - part(t, RISE_MS - 400, RISE_MS) };
}

/** How much of a hole is dug at a moment after it was begun, in the ground of a flower, and whether it is wet by then. */
export const dug = (t) => (t < 0 ? 0 : t >= 3 * STROKE_MS ? 1 : [0, 0.45, 0.75][Math.floor(t / STROKE_MS)]);
/** How high a sprout stands, of its height: it comes up, a little too far, and settles. */
export const risen = (t) => (t < PLANTED_MS ? 0 : t >= PLANTED_MS + 320 ? 1 : Math.min(1.25, part(t, PLANTED_MS, PLANTED_MS + 140) * 1.25) - 0.25 * part(t, PLANTED_MS + 160, PLANTED_MS + 320));
export const soaked = (t) => t >= WET_MS;
/** How high a thing is over the ground after it landed, of the height it bounces to, and for how long it does (ms). */
export const BOUNCE_MS = 420;
export const bounce = (t) => (t < 0 || t >= BOUNCE_MS ? 0 : Math.abs(Math.sin(2 * Math.PI * t / BOUNCE_MS)) * (t < BOUNCE_MS / 2 ? 1 : 0.4));

// --- drawing ---

/**
 * Draws in pixels of the artwork, each on whole pixels of the screen. (left,
 * top): where 0, 0 is on the canvas, `pixel`: how large one is there. `draw`:
 * how a thing is drawn (items.js, drawThing).
 */
function penOf(ctx, left, top, pixel, draw) {
    const pen = {
        dot(x, y, w, h, colour, alpha = 1) {
            if (alpha <= 0) return;
            const x0 = Math.round(left + x * pixel), y0 = Math.round(top + y * pixel);
            ctx.globalAlpha = Math.min(1, alpha);
            ctx.fillStyle = colour;
            ctx.fillRect(x0, y0, Math.max(1, Math.round(left + (x + w) * pixel) - x0), Math.max(1, Math.round(top + (y + h) * pixel) - y0));
            ctx.globalAlpha = 1;
        },
        /** The places a line goes through, a pixel each. */
        along(x0, y0, x1, y1, then) {
            const many = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
            for (let n = 0; n <= many; n++) then(Math.round(mix(x0, x1, n / many)), Math.round(mix(y0, y1, n / many)), n, many);
        },
        /**
         * A thing whose middle is there. `turn`: by how much, in degrees, about
         * its middle or `about`, [x, y] from its left bottom corner, which is then what is
         * there. `tall`: how high, of its height, on its foot, less than 0 for upside down.
         * `eaten`: how much of it is no longer there, from the left. `size`: of its own.
         */
        thing(key, x, y, { turn = 0, about = null, tall = 1, eaten = 0, size = 1, alpha = 1 } = {}) {
            const side = TILE * pixel * size, [ax, ay] = about ?? [TILE / 2, TILE / 2];
            ctx.save();
            ctx.globalAlpha = alpha;
            ctx.translate(Math.round(left + x * pixel), Math.round(top + y * pixel));
            if (turn) ctx.rotate(turn * Math.PI / 180);
            if (tall !== 1) ctx.scale(1, tall);
            if (eaten) {
                ctx.beginPath();
                ctx.rect(-ax * pixel * size + side * eaten, -side * 2, side * 2, side * 4);
                ctx.clip();
            }
            draw(ctx, key, -ax * pixel * size, ay * pixel * size, side);
            ctx.restore();
        },
    };
    return pen;
}

/** Small bits that fly up from a place and fall back: `t` since they left it (ms). */
function spray(pen, x, y, t, { many = 8, ms = 420, colours, wide = 9, high = 11, seed = 1, size = 1.4 }) {
    if (t < 0 || t >= ms) return;
    const p = t / ms;
    for (let n = 0; n < many; n++) {
        const way = (chance(seed + n) * 2 - 1) * wide, up = (0.45 + 0.55 * chance(seed + n * 3 + 1)) * high;
        const w = Math.round(1 + chance(seed + n * 7) * (size - 1) * 2);
        pen.dot(Math.round(x + way * p), Math.round(y - up * 4 * p * (1 - p)), w, w, colours[n % colours.length], p > 0.8 ? 0.6 : 1);
    }
}

/** A few small lights that come and go around a place. */
function sparkle(pen, x, y, t, { ms = 700, wide = 9, many = 6, seed = 3, colours = SPARKS } = {}) {
    if (t < 0 || t >= ms) return;
    for (let n = 0; n < many; n++) {
        const at = (t / ms * 1.6 - n / many * 0.8) * 2;
        if (at < 0 || at > 1) continue;
        const angle = (n / many + chance(seed + n) * 0.1) * Math.PI * 2, far = wide * (0.75 + 0.35 * at);
        const sx = Math.round(x + Math.cos(angle) * far), sy = Math.round(y + Math.sin(angle) * far * 0.85), colour = colours[n % colours.length];
        pen.dot(sx, sy, 1, 1, colour);
        if (at > 0.25 && at < 0.75) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) pen.dot(sx + dx, sy + dy, 1, 1, colour, 0.75);
    }
}

/** Rings on the water that widen and go. */
function ripple(pen, x, y, t, ms = 900, wide = 8) {
    if (t < 0 || t >= ms) return;
    const p = t / ms, r = 2 + wide * slow(p), alpha = 0.85 * (1 - p);
    for (let n = 0; n < 20; n++) {
        // In pieces: a whole ring reads as a hoop
        if (n % 5 === 4) continue;
        const angle = n / 20 * Math.PI * 2;
        pen.dot(Math.round(x + Math.cos(angle) * r), Math.round(y + Math.sin(angle) * r * 0.45), 1, 1, WATER[1], alpha);
    }
}

/** The lights around whoever got better at something: `t` since it is said. */
export function drawRise(ctx, pixel, centerX, centerY, t) {
    const pen = penOf(ctx, centerX, centerY, pixel, null);
    sparkle(pen, 0, 0, t, { ms: 900, wide: 11, many: 10, seed: 7 });
    sparkle(pen, 0, 0, t - 500, { ms: 900, wide: 14, many: 8, seed: 19 });
}

/** What they got, if anything, up over their head: `t` since it got there. */
function showUp(pen, key, t) {
    if (!key || t < 0 || t >= SHOW_MS) return;
    sparkle(pen, 0, SHOWN, t, { ms: SHOW_MS, wide: 10 });
    pen.thing(key, 0, SHOWN - 2 * Math.sin(part(t, 0, 200) * Math.PI), { alpha: t > SHOW_MS - 160 ? (SHOW_MS - t) / 160 : 1 });
}

/** A thing that goes from a place to another in a bow. */
function toss(pen, key, [x0, y0], [x1, y1], p, { high = 12, turn = 0 } = {}) {
    pen.thing(key, mix(x0, x1, p), mix(y0, y1, p) - high * 4 * p * (1 - p), { turn });
}

/** The way from a member to a place, one long, and how far it is, in pixels of the artwork. */
function wayTo(one, [x, y]) {
    const dx = (x - one.x) * TILE, dy = (y - one.y) * TILE, far = Math.hypot(dx, dy);
    return far < 1 ? { dx: 0, dy: 0, far: 0 } : { dx: dx / far, dy: dy / far, far };
}

/** Of a piece of furniture, what one does something at, from the middle of who does it. */
function spotOf(one, inX, inY) {
    if (!one.piece) return [0, -TILE];
    const { x, y, width } = one.piece;
    return [(x + width / 2 + inX - one.x - MIDDLE_X) * TILE, (y + inY - one.y - MIDDLE_Y) * TILE];
}

const fireOf = (one) => spotOf(one, 0, -0.3);
const doorOf = (one) => spotOf(one, -0.5, 0.35);

// --- the rod ---

const ROD = 13;

/** How the rod is held at that moment: on which side, at which angle (degrees, 0 to the front, -90 up), and how bent. */
function rodOf(one, now) {
    const t = now - one.since, side = one.cast && one.cast[0] < one.x + MIDDLE_X - 0.3 ? -1 : 1;
    const breath = Math.sin(t / 700) * 1.5;
    let angle, bend = 6;
    if (t < BACK_MS) angle = mix(-55, -125, slow(t / BACK_MS));
    else if (t < BACK_MS + 160) angle = mix(-125, -20, (t - BACK_MS) / 160);
    else angle = mix(-20, -42, part(t, BACK_MS + 160, BACK_MS + CAST_MS)) + breath;
    if (one.ended !== null) {
        const e = now - one.ended, pulled = one.got ? 1 : 0.4;
        if (e < BITE_MS) {
            angle = mix(-42, -52, e / BITE_MS);
            bend = 6 + 44 * pulled * part(e, 0, 120);
        } else {
            angle = mix(-52, -95, slow(part(e, BITE_MS, BITE_MS + 260)));
            bend = mix(6 + 44 * pulled, 0, part(e, BITE_MS, BITE_MS + 200));
        }
    }
    const hand = [side * 7, 3], joints = [];
    let [x, y] = hand;
    for (let n = 0; n <= ROD; n++) {
        joints.push([x, y]);
        const way = (angle + bend * (n / ROD)) * Math.PI / 180;
        x += Math.cos(way) * side;
        y += Math.sin(way);
    }
    return { side, hand, joints, tip: joints.at(-1) };
}

function drawRod(pen, { joints }) {
    const at = joints.map(([x, y]) => [Math.round(x), Math.round(y)]);
    for (const [x, y] of at) pen.dot(x - 1, y - 1, 3, 3, DARK);
    at.forEach(([x, y], n) => pen.dot(x, y, 1, 1, n < 3 ? "#f3e6cf" : n > ROD - 3 ? "#e2453c" : n % 4 === 3 ? "#6d4632" : "#d9a866"));
}

function drawLine(pen, [x0, y0], [x1, y1], sag) {
    const many = Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 1.6);
    for (let n = 0; n <= many; n++) {
        const p = n / many;
        pen.dot(mix(x0, x1, p), mix(y0, y1, p) + sag * 4 * p * (1 - p), 0.55, 0.55, LINE, 0.9);
    }
}

function drawFloat(pen, x, y, sunk = 0) {
    const left = Math.round(x) - 1, top = Math.round(y) - 3 + sunk;
    pen.dot(left - 1, top, 5, Math.max(0, 4 - sunk), DARK, sunk < 4 ? 1 : 0);
    if (sunk < 3) pen.dot(left, top, 3, 2, "#e2453c");
    if (sunk < 2) pen.dot(left, top + 2, 3, 1, "#ffffff");
    if (sunk < 3) pen.dot(left, top, 1, 1, "#ff9a80");
}

/** The line, the float, the fish: from the middle of who fishes. */
function drawFishing(pen, one, now) {
    if (!one.cast) return;
    const t = now - one.since, rod = rodOf(one, now), tip = rod.tip;
    const to = [(one.cast[0] - one.x - MIDDLE_X) * TILE, (one.cast[1] - one.y - MIDDLE_Y) * TILE];
    const landed = BACK_MS + CAST_MS;
    if (one.ended === null || now - one.ended < BITE_MS) {
        if (t < BACK_MS + 90) return drawLine(pen, tip, [tip[0], tip[1] + 4], 0), drawFloat(pen, tip[0], tip[1] + 7);
        if (t < landed) {
            const p = part(t, BACK_MS + 90, landed), at = [mix(tip[0], to[0], p), mix(tip[1], to[1], p) - 22 * 4 * p * (1 - p) * 0.5];
            drawLine(pen, tip, at, -3);
            return drawFloat(pen, ...at);
        }
        spray(pen, to[0], to[1], t - landed, { colours: WATER, wide: 6, high: 8, seed: 11 });
        ripple(pen, to[0], to[1], t - landed);
        const w = t - landed;
        // The water goes up and down, and now and then something touches the line
        const nibble = w % 2300, touched = w > 1200 && nibble > 1500 && nibble < 1900;
        ripple(pen, to[0], to[1], w % 2300 - 1500, 700, 6);
        const bite = one.ended === null ? 0 : now - one.ended;
        const low = one.ended !== null ? Math.min(5, bite / 25) : touched ? 1 + Math.sin((nibble - 1500) / 400 * Math.PI * 4) : Math.sin(w / 420) > 0.3 ? 1 : 0;
        if (one.ended !== null) {
            ripple(pen, to[0], to[1], bite, 500, 9);
            spray(pen, to[0], to[1], bite, { colours: WATER, many: 10, wide: 7, high: 8, seed: 23, ms: 380 });
        }
        drawLine(pen, tip, [to[0], to[1] - 3 + low], one.ended !== null ? 0 : 5);
        return drawFloat(pen, to[0], to[1], Math.round(low));
    }
    const e = now - one.ended - BITE_MS;
    if (one.got) {
        const p = part(e, 0, LEAP_MS);
        spray(pen, to[0], to[1], e, { colours: WATER, many: 16, wide: 10, high: 15, seed: 31, ms: 520, size: 1.6 });
        ripple(pen, to[0], to[1], e, 800, 11);
        if (p >= 1) return showUp(pen, one.got, e - LEAP_MS);
        const at = [mix(to[0], 0, p), mix(to[1], SHOWN, p) - 14 * 4 * p * (1 - p)];
        drawLine(pen, tip, at, 0);
        // Its head to the rod, and it struggles
        pen.thing(one.got, ...at, { turn: Math.sin(e / 45) * 22 });
        for (let n = 1; n < 5; n++) {
            const q = p - n * 0.07;
            if (q > 0) pen.dot(Math.round(mix(to[0], 0, q)), Math.round(mix(to[1], SHOWN, q) - 14 * 4 * q * (1 - q)) + 5 + n * 2, 1, 1, WATER[n % 3], 0.9 - n * 0.15);
        }
        return;
    }
    // It got away: a shadow that leaves, and the line comes back
    const p = part(e, 0, REEL_MS), away = Math.sign(to[0]) || 1;
    for (const [dx, wide] of [[0, 6], [-3, 2]]) pen.dot(Math.round(to[0] + away * (4 + 26 * slow(p)) + dx * away), Math.round(to[1] + 2 + 3 * p), wide, 2, "#1f4f7a", 0.55 * (1 - p));
    const at = [mix(to[0], tip[0], p), mix(to[1], tip[1] + 6, p) - 8 * 4 * p * (1 - p)];
    drawLine(pen, tip, at, 2 * (1 - p));
    drawFloat(pen, ...at);
}

// --- over the fire ---

function drawGrilling(pen, one, now) {
    const t = now - one.since, fire = fireOf(one);
    if (one.ended !== null) {
        const e = now - one.ended, p = part(e, 0, HOME_MS);
        return p < 1 ? toss(pen, one.got ?? "fish.grilled", fire, [0, SHOWN], p, { high: 6 }) : showUp(pen, one.got, e - HOME_MS);
    }
    const out = slow(part(t, 0, 300)), at = [mix(0, fire[0], out), mix(2, fire[1], out)], hand = reach(fire, 7);
    pen.along(hand[0], hand[1], at[0], at[1], (x, y, n) => pen.dot(x, y, 1, 1, n % 4 ? "#9a6a42" : "#6d4632"));
    if (t < 300) return pen.thing(one.key, ...at);
    // Turned over: thinner, then the other side
    const turned = part(t % TURN_MS, TURN_MS - 200, TURN_MS), tall = Math.max(0.2, Math.abs(Math.cos(turned * Math.PI)));
    for (let n = 0; n < 5; n++) {
        const p = ((t + n * 420) % 1300) / 1300, much = part(t, 300, DONE_MS);
        const wide = 1 + Math.round(p * 2);
        pen.dot(Math.round(at[0] - 3 + chance(n + 5) * 6 + Math.sin(p * 5 + n) * 2), Math.round(at[1] - 5 - p * 17), wide, wide, "#f2f2f2", 0.55 * (1 - p) * much);
    }
    for (let n = 0; n < 4; n++) {
        const p = ((t + n * 260) % 700) / 700;
        pen.dot(Math.round(at[0] + (chance(n + Math.floor((t + n * 260) / 700) * 5) * 2 - 1) * 8 * p), Math.round(at[1] + 7 - p * 13), 1, 1, FIRE[n % 3], 1 - p);
    }
    pen.thing(t < DONE_MS ? one.key : "fish.grilled", ...at, { tall });
}

/** Where a hand is that points to a place, `far` from the middle of who does. */
function reach([x, y], far) {
    const long = Math.hypot(x, y) || 1;
    return [x / long * far, y / long * far];
}

// --- with a member ---

/**
 * How a member holds what they hold, while they do something: null for as
 * ever, or { hands: [[x, y]], key: what is in it, null for nothing, turn,
 * about, eaten }. `on` is what they have in their hand, `hand` where that is.
 */
function poseOf(one, now, on, hand) {
    const t = now - one.since;
    const away = Math.sin(part(t, 0, 200) * Math.PI / 2);
    switch (one.do) {
    case "eat":
    case "shrink": {
        if (t >= LASTS.eat) return null;
        // Up to the mouth, three bites, or three sips
        const up = part(t, 0, 160), bites = Math.min(3, Math.floor(t / 280)), chew = Math.sin(t / 280 * Math.PI * 2);
        const drinks = !(one.key in CRUMBS);
        return { hands: [[mix(hand[0], 5, up), mix(hand[1], 4, up) + (up < 1 ? 0 : chew * 0.7)]], key: bites > 2 && !drinks ? null : one.key,
            turn: drinks ? -35 * up * (0.6 + 0.4 * Math.max(0, chew)) : 0, eaten: drinks ? 0 : 0.28 + bites * 0.17 - (bites ? 0 : 0.28) };
    }
    case "dig": {
        if (t >= 3 * STROKE_MS) return null;
        const { dx, dy, far } = wayTo(one, one.to[0] ?? [one.x, one.y + 1]);
        const [ux, uy] = far ? [dx, dy] : [0.5, 0.87], p = t % STROKE_MS / STROKE_MS;
        // Down fast, then up with the earth
        const deep = p < 0.4 ? p / 0.4 : 1 - (p - 0.4) / 0.6;
        const side = ux < -0.3 ? -1 : 1, start = [ux * 4 + side * (Math.abs(ux) < 0.5 ? 5 : 1), uy * 3 - 2];
        return { hands: [[start[0] + ux * 5 * deep, start[1] + uy * 5 * deep]], key: "shovel",
            turn: Math.atan2(uy, ux) * 180 / Math.PI + 48 + side * (1 - deep) * -42 };
    }
    case "plant":
        return t < PLANTED_MS ? { hands: [reachDown(one, hand, part(t, 0, 200))], key: null } : null;
    case "water": {
        const { dx } = wayTo(one, middleOf(one.to) ?? [one.x + 1, one.y]), side = dx < -0.05 ? -1 : 1;
        const over = part(t, 60, 260) - part(t, LASTS.water - 200, LASTS.water);
        return { hands: [[mix(hand[0], side * 6, over), mix(hand[1], -8, over)]], key: t < LASTS.water - 330 ? "bucket.full" : "bucket", turn: side * 118 * over, about: [8, 5] };
    }
    case "fill": {
        const { dx, dy } = one.piece ? wayTo(one, [one.piece.x + one.piece.width / 2 - 0.5, one.piece.y + 0.4]) : { dx: 0, dy: -1 };
        const out = Math.sin(part(t, 0, LASTS.fill) * Math.PI);
        return { hands: [[mix(hand[0], dx * 14 + 2, out), mix(hand[1], dy * 16, out)]], key: t < LASTS.fill * 0.5 ? "bucket" : "bucket.full", turn: dx * 40 * out };
    }
    case "throw": {
        // Against a wall it lands at their feet: they throw it the way they look
        const to = wayTo(one, one.to[0] ?? [one.x, one.y]), [dx, dy] = to.far ? [to.dx, to.dy] : WAYS[one.f] ?? WAYS[0], p = t / LASTS.throw, out = p < 0.3 ? -p : 1.2 * Math.sin(part(p, 0.3, 1) * Math.PI);
        return { hands: [[hand[0] + dx * 6 * out, hand[1] + dy * 6 * out]], key: on };
    }
    case "fish": {
        const rod = rodOf(one, now);
        return { hands: [rod.hand], key: null, rod };
    }
    case "grill":
        return one.ended === null ? { hands: [reach(fireOf(one), mix(4, 7, away))], key: null } : null;
    case "read":
        return { hands: [[-7, 4], [7, 4]], key: null, book: true };
    case "open":
        return t < 850 ? { hands: [reach(doorOf(one), mix(4, 8, away))], key: null } : null;
    default:
        return null;
    }
}

const middleOf = (places) => places.length ? [0, 1].map((way) => places.reduce((sum, at) => sum + at[way], 0) / places.length) : null;

function reachDown(one, hand, p) {
    const { dx, dy } = wayTo(one, one.to[0] ?? [one.x, one.y + 1]);
    return [mix(hand[0], dx * 9, p), mix(hand[1], dy * 9 + 2, p)];
}

/** An open book, whose pages turn. */
function drawBook(pen, t) {
    const y = 1;
    pen.dot(-7, y - 1, 15, 8, DARK);
    pen.dot(-6, y, 13, 6, "#a3523c");
    pen.dot(-6, y, 6, 5, "#fdf6e4");
    pen.dot(1, y, 6, 5, "#fdf6e4");
    pen.dot(0, y, 1, 6, "#d8c9a8");
    for (const row of [1, 3]) {
        pen.dot(-5, y + row, 4, 1, "#b9ab90");
        pen.dot(2, y + row, 4, 1, "#b9ab90");
    }
    // One page goes over from the right to the left
    const p = t % 900 / 420;
    if (p >= 1) return;
    const wide = Math.round(Math.cos(p * Math.PI) * 6), lift = Math.round(Math.sin(p * Math.PI) * 3);
    if (wide > 0) pen.dot(1, y - lift, wide, 5 + (lift > 1 ? 1 : 0), "#ffffff");
    else pen.dot(wide, y - lift, Math.max(1, -wide), 5 + (lift > 1 ? 1 : 0), "#ece0c4");
}

/**
 * The engine, after it drew a member and what they wear: what is in their
 * hand and what happens around them, from their middle. `hold(hands, key,
 * how)` draws a hand and what it holds. False when they do nothing: they are
 * then drawn as ever.
 */
export function drawOnMember(ctx, id, pixel, centerX, centerY, { on, hand, draw, hold }, now = now_()) {
    const one = actOf(id, now);
    if (!one) return false;
    const pen = penOf(ctx, centerX, centerY, pixel, draw), t = now - one.since, pose = poseOf(one, now, on, hand);
    if (pose?.rod) drawRod(pen, pose.rod);
    if (pose?.book) drawBook(pen, t);
    hold(pose?.hands ?? (on ? [hand] : []), pose ? pose.key : on, pose ?? {}, pen);
    if (one.do === "eat" || one.do === "shrink") {
        const colours = CRUMBS[one.key];
        if (colours) for (const n of [0, 1, 2]) spray(pen, 1, 4, t - 280 * (n + 0.75), { colours, many: 5, ms: 380, wide: 6, high: 5, seed: 40 + n * 9 });
        else for (let n = 0; n < 4; n++) {
            const p = ((t + n * 230) % 800) / 800;
            pen.dot(Math.round(3 + Math.sin(p * 6 + n * 2) * 1.6), Math.round(-3 - p * 9), 1, 1, "#ffffff", 0.8 * (1 - p));
        }
        if (one.do === "shrink") sparkle(pen, 0, 0, t - LASTS.eat + 150, { ms: 400, wide: 9, many: 9, colours: ["#ff9a80", "#ffffff", "#e2453c"] });
    }
    if (one.do === "make") {
        const p = part(t, 0, LASTS.make), far = 10 * (1 - p * p), turn = p * 540;
        if (p < 1) for (const [n, key] of ["stick", "rope"].entries()) {
            const angle = turn * Math.PI / 180 + n * Math.PI;
            pen.thing(key, Math.cos(angle) * far, SHOWN + Math.sin(angle) * far * 0.6);
        }
        else showUp(pen, one.got ?? one.key, t - LASTS.make);
    }
    return true;
}

// --- on the map ---

/**
 * The engine, at each drawing of what stands on a map: what is done there is
 * added to it, in its order. `sizeOf(id)`: how large that member is drawn.
 */
export function drawOnMap(drawables, ctx, map, px, cameraX, cameraY, { draw, sizeOf }, now = now_()) {
    const pixel = px / TILE, add = (sort, x, y, scale, then) => drawables.push({
        sort,
        // From there, as the middle of a member who stands at x, y
        draw: () => then(penOf(ctx, (x + MIDDLE_X) * px - cameraX, (y + MIDDLE_Y + 0.36 * (1 - scale)) * px - cameraY, pixel * scale, draw)),
    });
    for (const id of [...acts.keys()]) {
        const one = actOf(id, now);
        if (!one || one.map !== String(map)) continue;
        const t = now - one.since, over = Math.max(one.y, ...one.to.map(([, y]) => y), one.cast ? one.cast[1] - 1 : 0) + 1.06;
        const from = ([x, y]) => [(x - one.x) * TILE, (y - one.y) * TILE + 6];
        switch (one.do) {
        case "fish":
            add(over, one.x, one.y, sizeOf(id), (pen) => drawFishing(pen, one, now));
            break;
        case "grill":
            add(over, one.x, one.y, 1, (pen) => drawGrilling(pen, one, now));
            break;
        case "dig":
            add(over, one.x, one.y, 1, (pen) => {
                const at = from(one.to[0] ?? [one.x, one.y]);
                for (const n of [0, 1, 2]) spray(pen, ...at, t - STROKE_MS * (n + 0.4), { colours: EARTH, many: 9, wide: 11, high: 12, ms: 460, seed: 60 + n * 13, size: 1.8 });
                if (!one.got) return;
                const p = part(t, 3 * STROKE_MS - 80, LASTS.dig + 120);
                if (p > 0 && t < LASTS.dig) toss(pen, one.got, at, [0, SHOWN], slow(part(t, 3 * STROKE_MS - 80, LASTS.dig)), { high: 8 });
                else showUp(pen, one.got, t - LASTS.dig);
            });
            break;
        case "plant":
            add(over, one.x, one.y, 1, (pen) => {
                const at = from(one.to[0] ?? [one.x, one.y]), p = part(t, 80, PLANTED_MS);
                if (p < 1) toss(pen, one.key, [mix(5, at[0], 0.3), -2], [at[0], at[1] - 4], p, { high: 5 });
                spray(pen, at[0], at[1] + 1, t - PLANTED_MS + 40, { colours: EARTH, many: 8, wide: 8, high: 6, ms: 340, seed: 90 });
            });
            break;
        case "water":
            add(over, one.x, one.y, 1, (pen) => {
                const { dx } = wayTo(one, middleOf(one.to) ?? [one.x + 1, one.y]), mouth = [dx < -0.05 ? -13 : 13, -5];
                for (const [place, to] of one.to.entries()) {
                    const at = from(to);
                    for (let n = 0; n < 24; n++) {
                        const p = (t - 210 - n * 23) / 260;
                        if (p < 0 || p >= 1) continue;
                        const x = mix(mouth[0], at[0] + (chance(n + place * 20) * 8 - 4), p), y = mix(mouth[1], at[1], p) - 5 * 4 * p * (1 - p);
                        pen.dot(Math.round(x), Math.round(y), n % 3 ? 2 : 1, 2, WATER[n % 3]);
                    }
                    for (const n of [0, 1, 2]) spray(pen, at[0], at[1], t - 480 - n * 150, { colours: WATER, many: 6, wide: 7, high: 5, ms: 260, seed: 120 + n * 5 + place });
                }
            });
            break;
        case "fill":
            add(over, one.x, one.y, 1, (pen) => {
                const at = spotOf(one, 0, 0.35), near = reach(at, Math.min(22, Math.hypot(...at)));
                spray(pen, ...near, t - LASTS.fill * 0.42, { colours: WATER, many: 14, wide: 9, high: 11, ms: 480, seed: 150, size: 1.6 });
            });
            break;
        case "open":
            add(Math.max(over, (one.piece?.y ?? 0) + (one.piece?.height ?? 0) + 0.1), one.x, one.y, 1, (pen) => {
                const door = doorOf(one);
                if (t < 380) toss(pen, one.key, [0, 0], door, slow(t / 380), { high: 6 });
                else if (t < 850) pen.thing(one.key, ...door, { turn: 90 * part(t, 450, 700) });
                sparkle(pen, ...door, t - 640, { ms: 420, wide: 8, many: 8 });
                if (one.got && t >= 700 && t < LASTS.open) toss(pen, one.got, door, [0, SHOWN], slow(part(t, 700, LASTS.open)), { high: 9 });
                if (one.got) showUp(pen, one.got, t - LASTS.open);
            });
            break;
        }
    }
    for (const one of blooms) {
        const t = now - one.since;
        if (one.map !== String(map) || t >= 900) continue;
        add(one.y + 1.05, one.x, one.y, 1, (pen) => {
            const colours = PETALS[one.key] ?? SPARKS;
            spray(pen, 0, 2, t, { colours, many: 14, wide: 14, high: 15, ms: 800, seed: 170, size: 1.5 });
            sparkle(pen, 0, 0, t, { ms: 900, wide: 10, many: 8 });
        });
    }
}

/** Forgets all of it: for a test. */
export function stopAll() {
    acts.clear();
    rises.clear();
    blooms = [];
}
