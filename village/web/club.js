/*
 * The lights of the club: what the Studio becomes while music plays there.
 *
 * Not Valour's. The room goes dark, the floor before the wall of speakers
 * lights up tile by tile, lamps above the speakers sweep it with beams, and
 * a mirror ball sends its spots around the house.
 *
 * The engine asks here twice (build.py): for the floor, once the ground is
 * drawn and before whatever stands on it, and for the light, once everything
 * stands. The light is a small picture, sixteen pixels a tile as the artwork
 * has, that multiplies what is drawn: a lamp shows the room in its colour
 * instead of being painted over it.
 *
 * Everything is worked out from the time since the track began, and from
 * nothing else: two pages told the same moment show the same lights. They
 * keep a beat of their own, not the music's: a page cannot hear what
 * YouTube's player plays. No tile changes more than twice a second, and
 * nothing flashes as a whole: more than three flashes a second can harm
 * someone with epilepsy.
 *
 * Nothing here touches the page. So this file also runs under Node.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** One beat (ms), and after how many the lights are back where they began. */
export const BEAT_MS = 500;
export const LOOP_BEATS = 32;
/** How long the room takes to go dark, and to be lit again (ms). */
export const FADE_MS = 1500;

/** How long one drawing of the lights is kept (ms): twenty a second, as pixel art moves, whatever the screen does. */
export const PICTURE_MS = 50;

const GRID = 16;            // pixels of the artwork in a tile
const ABOVE = 2;            // tiles above the map its back wall is drawn on
/** The floor that lights up, in tiles of the Studio: before the speakers. */
export const FLOOR = { x: 2, y: 2, width: 8, height: 9 };
const WALL_X = 11;          // the partition: no beam goes past it
const RIG_Y = -0.7;         // the height the lamps hang at, on the back wall

const DARK = [66, 58, 112];
const GLASS = [46, 40, 82]; // a tile of the floor that is off
const AROUND = [16, 26, 32];    // what the engine draws around the inside of a house
const PINK = [255, 44, 150], CYAN = [32, 214, 255], VIOLET = [140, 76, 255], AMBER = [255, 170, 40], GREEN = [60, 255, 150];
const COLOURS = [PINK, CYAN, VIOLET, AMBER, GREEN];
// Where each lamp hangs, how it swings (turns in a loop, where it starts) and its colours, one after the other
const LAMPS = [
    { x: 1.6, turns: 3, from: 0.00, deep: 8.5, colours: [0, 2, 1, 3] },
    { x: 3.8, turns: 4, from: 0.35, deep: 10.0, colours: [1, 0, 4, 2] },
    { x: 6.0, turns: 2, from: 0.15, deep: 11.0, colours: [2, 3, 0, 1] },
    { x: 8.2, turns: 4, from: 0.85, deep: 10.0, colours: [3, 1, 2, 0] },
    { x: 10.4, turns: 3, from: 0.50, deep: 8.5, colours: [4, 2, 3, 1] },
];

let party = null;           // { map, began, ended }

/** Music plays on a map since `began`, on the clock of performance.now(). */
export function light(map, began, now = performance.now()) {
    if (party && party.map === String(map) && party.ended === null) {
        party.began = began;
        return;
    }
    party = { map: String(map), began, lit: now, ended: null };
}

/** The music stopped: the room is lit again. */
export function unlight(now = performance.now()) {
    if (party && party.ended === null) party.ended = now;
}

/** How dark a map is, 0 as ever and 1 in the middle of a track. */
export function level(map, now = performance.now()) {
    if (!party || party.map !== String(map)) return 0;
    const up = Math.min(1, (now - party.lit) / FADE_MS);
    const down = party.ended === null ? 1 : 1 - (now - party.ended) / FADE_MS;
    return Math.max(0, Math.min(up, down));
}

const rgb = ([r, g, b], a = 1) => `rgba(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)}, ${a})`;
const mix = (from, to, k) => from.map((value, i) => value + (to[i] - value) * k);
const wave = (k) => Math.sin(k * Math.PI * 2);

/** Which beat it is, and how far into it, on a loop of LOOP_BEATS. */
function beat(now) {
    const beats = (((now - party.began) / BEAT_MS) % LOOP_BEATS + LOOP_BEATS) % LOOP_BEATS;
    return { at: beats, step: Math.floor(beats), into: beats % 1, turn: beats / LOOP_BEATS };
}

/** The colour of a tile of the floor at a step, or null for one that is off. */
export function tile(x, y, step) {
    const cx = (FLOOR.width - 1) / 2, cy = (FLOOR.height - 1) / 2;
    const n = step % LOOP_BEATS;
    switch (Math.floor(n / 8)) {
    case 0: {   // squares that open from the middle
        const ring = Math.max(Math.abs(x - cx), Math.abs(y - cy)) | 0;
        return (ring - n + 64) % 2 ? null : COLOURS[(ring + 64 - n) % 4];
    }
    case 1: {   // a chequered floor that turns over, one colour melting into the next across it
        return (x + y + n) % 2 ? null : mix(CYAN, PINK, (x + y) / (FLOOR.width + FLOOR.height - 2));
    }
    case 2: {   // stripes that cross it
        const stripe = (x + y - n + 64) % 4;
        return stripe === 3 ? null : COLOURS[(stripe + 1) % 4];
    }
    default: {  // two halves that answer each other
        const side = (x < FLOOR.width / 2) === (n % 2 === 0);
        return side ? mix(VIOLET, AMBER, y / (FLOOR.height - 1)) : null;
    }
    }
}

/** A tile between two steps: it takes its new colour in the first third of a beat. */
function shade(x, y, { step, into }) {
    const before = tile(x, y, step + LOOP_BEATS - 1), after = tile(x, y, step);
    const k = Math.min(1, into * 3);
    const lit = (before ? 1 - k : 0) + (after ? k : 0);
    if (!lit) return null;
    return { colour: mix(before ?? after, after ?? before, k), lit };
}

/** Where a lamp points at, on the floor, in tiles, and its colour. */
function aim(lamp, { at, turn }) {
    const swing = turn * lamp.turns + lamp.from;
    const toX = Math.max(2, Math.min(WALL_X - 1.4, 6 + wave(swing) * 3.8 + (lamp.x - 6) * 0.25));
    const toY = lamp.deep - 2.2 + wave(swing * 2 + 0.25) * 1.8;
    const bar = at / 4, k = Math.max(0, bar % 1 * 4 - 3);
    const of = (n) => COLOURS[lamp.colours[n % 4]];
    return { x: lamp.x, toX, toY, colour: mix(of(Math.floor(bar)), of(Math.floor(bar) + 1), k) };
}

const sheets = new Map();

function sheet(name, width, height) {
    let kept = sheets.get(name);
    if (!kept || kept.canvas.width !== width || kept.canvas.height !== height) {
        const canvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(width, height)
            : Object.assign(document.createElement("canvas"), { width, height });
        kept = { canvas, ctx: canvas.getContext("2d") };
        sheets.set(name, kept);
    }
    return kept;
}

// The two pictures of the light are worked out here, pixel by pixel, and not
// drawn by the canvas: as hundreds of small rectangles, one took a slow
// machine longer than it is shown. A picture is { data, wide, high }, its
// pixels as an ImageData has them. Light adds up, and stops at white

/** Adds a colour to a row of a picture, between two columns, no further than `from` and `to`. */
function add(picture, left, y, width, colour, strength, from = 0, to = picture.wide) {
    if (y < 0 || y >= picture.high) return;
    const { data, wide } = picture;
    const r = colour[0] * strength, g = colour[1] * strength, b = colour[2] * strength;
    const end = (y * wide + Math.min(to, left + width)) * 4;
    for (let i = (y * wide + Math.max(from, left)) * 4; i < end; i += 4) {
        data[i] += r;
        data[i + 1] += g;
        data[i + 2] += b;
    }
}

/** An ellipse in whole pixels, brighter towards its middle. */
function pool(picture, cx, cy, rx, ry, colour, strength, from, to) {
    const middle = Math.round(cx), centre = Math.round(cy);
    for (const [size, a] of [[1, 0.35], [0.72, 0.3], [0.42, 0.35]]) {
        const high = Math.round(ry * size);
        for (let row = -high; row <= high; row++) {
            const half = Math.round(rx * size * Math.sqrt(Math.max(0, 1 - (row / (high + 0.5)) ** 2)));
            add(picture, middle - half, centre + row, half * 2, colour, strength * a, from, to);
        }
    }
}

/** A beam in whole pixels, from a lamp to where it points: fainter as it goes, in steps, and brighter in its middle. */
function beam(picture, fromX, fromY, toX, toY, wide, colour, strength, from, to) {
    const top = Math.round(fromY), end = Math.round(toY);
    for (let row = top; row < end; row++) {
        const k = (row - top) / (end - top);
        const middle = fromX + (toX - fromX) * k, faint = Math.ceil((1 - k * 0.8) * 10) / 20;
        for (const size of [1, 0.5]) {
            const half = Math.max(1, (1.5 + wide * k) * size), left = Math.round(middle - half);
            add(picture, left, row, Math.max(1, Math.round(middle + half) - left), colour, strength * faint, from, to);
        }
    }
}

// The rings of the mirror ball's spots: how far (tiles), how many
const SPOTS = [[255, 255, 255], [255, 170, 225], [165, 225, 255]];
const RINGS = [[2.4, 7], [4.4, 11], [6.6, 15], [9, 19], [11.6, 23]];

/** The spots of the mirror ball, on rings around it that turn one way, then the other. */
function* spots({ turn }) {
    for (const [index, [radius, count]] of RINGS.entries()) {
        for (let n = 0; n < count; n++) {
            const angle = (n / count + (index % 2 ? -1 : 1) * turn * (3 / count)) * Math.PI * 2;
            yield [6 + Math.cos(angle) * radius * 1.25, 6.4 + Math.sin(angle) * radius * 0.85, (n + index) % 3];
        }
    }
}

// What the sheets show: drawn again when it is another moment, or another look of the room
let shown = { floor: "", lights: "" };

/** The moment the lights are drawn at, the same one for a while, and whether the sheet of that name is of another. */
function picture(name, map, much, now) {
    const at = party.began + Math.floor((now - party.began) / PICTURE_MS) * PICTURE_MS;
    const key = [map.id, map.width, map.height, at, Math.round(much * 40)].join();
    const old = shown[name] !== key;
    shown[name] = key;
    return { time: beat(at), old };
}

/** The floor, over the ground and under whatever stands. */
export function drawClubFloor(ctx, map, px, cameraX, cameraY, now) {
    const much = level(map.id, now);
    if (!much) return;
    const { time, old } = picture("floor", map, much, now);
    const { canvas, ctx: floor } = sheet("floor", FLOOR.width * GRID, FLOOR.height * GRID);
    if (old) paintFloor(floor, canvas, time);
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.globalAlpha = much * 0.94;
    ctx.drawImage(canvas, Math.round(FLOOR.x * px - cameraX), Math.round(FLOOR.y * px - cameraY),
        Math.round(FLOOR.width * px), Math.round(FLOOR.height * px));
    ctx.restore();
}

function paintFloor(floor, canvas, time) {
    floor.clearRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < FLOOR.height; y++) {
        for (let x = 0; x < FLOOR.width; x++) {
            const left = x * GRID, top = y * GRID;
            floor.fillStyle = "#17142b";
            floor.fillRect(left, top, GRID, GRID);
            const shown = shade(x, y, time);
            const colour = shown ? mix(GLASS, shown.colour, 0.78 * shown.lit) : GLASS;
            floor.fillStyle = rgb(colour);
            floor.fillRect(left + 1, top + 1, GRID - 2, GRID - 2);
            // A tile of glass: light along its top and left edges, and a glint
            floor.fillStyle = rgb(mix(colour, [255, 255, 255], 0.35));
            floor.fillRect(left + 1, top + 1, GRID - 2, 1);
            floor.fillRect(left + 1, top + 1, 1, GRID - 2);
            floor.fillRect(left + 3, top + 3, 3, 1);
            floor.fillRect(left + 3, top + 3, 1, 3);
        }
    }
}

/** The dark and the lights, over whatever stands. people: where each one is, as the engine moves them (renderX, renderY). */
export function drawClubLights(ctx, map, px, cameraX, cameraY, width, height, people, now) {
    const much = level(map.id, now);
    if (!much) return;
    const { time, old } = picture("lights", map, much, now);
    const wide = map.width * GRID, high = (map.height + ABOVE) * GRID;
    const dark = mix([255, 255, 255], DARK, much);
    const room = sheet("room", wide, high), glow = sheet("glow", wide, high);
    if (old) {
        for (const kept of [room, glow]) kept.image ??= kept.ctx.createImageData(wide, high);
        paintLights({ data: room.image.data, wide, high }, { data: glow.image.data, wide, high }, map.decorations ?? [], much, dark, time);
        for (const kept of [room, glow]) kept.ctx.putImageData(kept.image, 0, 0);
    }

    // Whoever is there keeps enough light to be known by, and their name
    // read. They move at every picture of the screen, so this is not kept
    const seen = sheet("seen", wide, high);
    seen.ctx.globalCompositeOperation = "copy";
    seen.ctx.globalAlpha = 1;
    seen.ctx.drawImage(room.canvas, 0, 0);
    seen.ctx.globalCompositeOperation = "lighten";
    seen.ctx.globalAlpha = much;
    const own = ownLight();
    for (const { renderX, renderY } of people) {
        seen.ctx.drawImage(own, Math.round((renderX + 0.5) * GRID) - OWN.x, Math.round(renderY * GRID) + ABOVE * GRID - OWN.y);
    }

    const x0 = Math.round(-cameraX), y0 = Math.round(-ABOVE * px - cameraY);
    const x1 = Math.round(map.width * px - cameraX), y1 = Math.round(map.height * px - cameraY);
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.globalCompositeOperation = "multiply";
    ctx.drawImage(seen.canvas, x0, y0, x1 - x0, y1 - y0);
    // As dark around the room as in it, or the picture's edge would show.
    // The engine has one colour there
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = rgb(AROUND.map((value, i) => value * dark[i] / 255));
    ctx.fillRect(0, 0, width, y0);
    ctx.fillRect(0, y1, width, height - y1);
    ctx.fillRect(0, y0, x0, y1 - y0);
    ctx.fillRect(x1, y0, width - x1, y1 - y0);
    ctx.globalCompositeOperation = "screen";
    ctx.drawImage(glow.canvas, x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
}

// The light around one member: its size, and where in it the top of the middle of their tile is
const OWN = { width: 37, height: 37, x: 18, y: 6 };

/** A dim ring, their name, and the round token the engine draws (drawCharacter). Drawn once. */
function ownLight() {
    const kept = sheets.get("own");
    if (kept) return kept.canvas;
    const { canvas, ctx } = sheet("own", OWN.width, OWN.height);
    for (const [lower, rx, ry, light] of [[0.55, 18, 13, [92, 83, 143]], [0.6, 14, 9, [142, 132, 188]], [0.35, 7, 7, [244, 240, 255]]]) {
        const cy = Math.round(lower * GRID) + OWN.y;
        ctx.fillStyle = rgb(light);
        for (let row = -ry; row <= ry; row++) {
            const half = Math.round(rx * Math.sqrt(1 - (row / (ry + 0.5)) ** 2));
            ctx.fillRect(OWN.x - half, cy + row, half * 2, 1);
        }
    }
    return canvas;
}

/** The two pictures of a moment: what the light lets one see of the room (seen), and what is seen of the light itself (glow). */
export function paintLights(seen, glow, decorations, much, dark, time) {
    const { wide, high } = seen, down = ABOVE * GRID;
    const lamps = LAMPS.map((lamp) => aim(lamp, time));
    // The same dark everywhere, and no light yet: whole pixels at once
    const whole = (picture, [r, g, b]) => {
        new Uint32Array(picture.data.buffer).fill(new Uint32Array(new Uint8ClampedArray([r, g, b, 255]).buffer)[0]);
    };
    whole(seen, dark);
    whole(glow, [0, 0, 0]);

    for (let y = 0; y < FLOOR.height; y++) {
        for (let x = 0; x < FLOOR.width; x++) {
            const shown = shade(x, y, time);
            const light = shown ? mix(DARK, mix(shown.colour, [255, 255, 255], 0.5), shown.lit) : DARK;
            for (let row = 0; row < GRID; row++) add(seen, (FLOOR.x + x) * GRID, (FLOOR.y + y) * GRID + down + row, GRID, light, much * 0.7);
        }
    }

    // No beam goes through the walls of the room
    const from = 11, to = WALL_X * GRID + 4;
    for (const { x, toX, toY, colour } of lamps) {
        const hangs = [x * GRID, RIG_Y * GRID + down], points = [toX * GRID, toY * GRID + down];
        for (const [picture, through, spot] of [[seen, 0.5, 0.9], [glow, 0.3, 0.22]]) {
            beam(picture, ...hangs, ...points, 15, colour, much * through, from, to);
            pool(picture, ...points, 24, 13, colour, much * spot, from, to);
        }
    }

    for (const [x, y, tint] of spots(time)) {
        // Inside the house, its walls included
        if (x < 0.6 || x > wide / GRID - 0.6 || y < -0.9 || y > high / GRID - ABOVE - 0.6) continue;
        const left = Math.round(x * GRID), top = Math.round(y * GRID) + down, colour = SPOTS[tint];
        for (const row of [-1, 0, 1]) {
            add(seen, left - 1, top + row, 3, colour, much * 0.6);
            add(glow, row ? left : left - 1, top + row, row ? 1 : 3, colour, much * 0.3);
        }
        // The middle of its cross is lit twice
        add(glow, left, top, 1, colour, much * 0.3);
    }

    // The speakers breathe with the beat, a glow around each cone. What has
    // a screen of its own is seen in the dark
    const thump = Math.max(0, 1 - time.into * 1.6) ** 2;
    for (const item of decorations) {
        const left = item.x * GRID, top = item.y * GRID + down;
        if (item.definitionKey.startsWith("recreation.arcade.")) {
            pool(seen, left + 8, top - 1, 9, 13, [215, 235, 255], much);
            pool(seen, left + 8, top + 18, 13, 6, [90, 150, 220], much * 0.7);
            pool(glow, left + 8, top - 2, 7, 5, [120, 200, 255], much * 0.3);
        }
        if (item.definitionKey !== "music.speaker") continue;
        pool(glow, left + 8, top + 8, 5, 4, time.turn < 0.5 ? PINK : VIOLET, much * (0.15 + 0.35 * thump));
        pool(glow, left + 8, top - 4, 5, 4, CYAN, much * (0.1 + 0.25 * thump));
    }

    // The lamps themselves
    const put = (left, top, width, height, [r, g, b]) => {
        for (let y = top; y < top + height; y++) {
            for (let i = (y * wide + left) * 4; i < (y * wide + left + width) * 4; i += 4) {
                glow.data.set([r * much, g * much, b * much], i);
            }
        }
    };
    for (const lamp of lamps) {
        const left = Math.round(lamp.x * GRID), top = Math.round(RIG_Y * GRID) + down;
        put(left - 3, top - 5, 6, 5, [20, 18, 34]);
        put(left - 1, top - 8, 2, 3, [20, 18, 34]);
        put(left - 2, top - 1, 4, 2, mix(lamp.colour, [255, 255, 255], 0.55));
    }
}
