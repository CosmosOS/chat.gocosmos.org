/*
 * What one sees of the sky from the ground: the night and what lights it,
 * the rain, the lightning, and what the wind carries.
 *
 * Not Valour's. The engine asks here three times (build.py): once the ground
 * is drawn and before whatever stands on it, for the puddles and the drops
 * that hit the ground; for each house, for its lit windows; and once
 * everything stands, for the light and what falls.
 *
 * As the lights of the club (club.js), the light is a small picture that
 * multiplies what is drawn: a lamp shows the village in its colour instead
 * of being painted over it. All of it is worked out in the artwork's own
 * pixels, sixteen a tile, fixed to the ground and not to the window, then
 * put on the screen at once.
 *
 * Nothing of it is drawn inside the houses, nor while one builds: one sees
 * what one builds. But for a room the scene says is dark, the dungeon of the
 * castle: it is lit by its lamps alone, and by what each one carries there.
 * Nothing here touches the page but the canvases it draws on.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { chance, sky } from "./sky.js";

const GRID = 16;                // pixels of the artwork in a tile
const SHEET = 128;              // the side of a sheet of rain, repeated over the window

// What falls: how many drops on a sheet, how long, how far they lean for each
// pixel they fall, how fast they fall (pixels a second), how much they show
const GENTLE = [
    { name: "near", many: 42, long: 7, lean: 0.2, pace: 330, alpha: 0.6 },
    { name: "far", many: 48, long: 4, lean: 0.2, pace: 240, alpha: 0.36 },
];
const HARD = [
    { name: "near", many: 74, long: 12, lean: 0.62, pace: 460, alpha: 0.62 },
    { name: "far", many: 90, long: 7, lean: 0.62, pace: 350, alpha: 0.4 },
];
const DROP = "#cfe2f4";
// The drops that hit the ground: how many on a sheet over a turn of so many pictures, each shown so long (ms)
const HITS = 150, HIT_PICTURES = 32, HIT_MS = 85;

// What the wind carries, in a square repeated over the window: how many, how
// fast (pixels a second) and how much of it is fallen leaves and twigs
const FIELD = { width: 640, height: 480 };
const CARRIED = { fair: { many: 5, pace: 34 }, rain: { many: 12, pace: 80 }, storm: { many: 130, pace: 270 } };
const LEAVES = [[143, 209, 79], [92, 184, 60], [185, 222, 90], [116, 194, 71], [232, 173, 63], [217, 121, 58]], TWIG = [128, 88, 58];
const GUST_LINES = 9;

const LIGHTS = {
    amber: [255, 186, 92], warm: [255, 206, 138], fire: [255, 150, 66], screen: [130, 200, 255], pane: [255, 196, 112],
    // Those of the castle: an orb, what haunts it, a spell, and the moon on its walls
    orb: [255, 62, 104], ghost: [96, 236, 160], spell: [178, 112, 255], moon: [74, 80, 104],
};
// The glass of a window that is lit in another colour than a lamp's
const GLASS = { ghost: [126, 206, 160] };
// What whoever walks in the dark of a room carries: how far, and how bright
const CARRIED_LIGHT = { colour: "warm", reach: 66, much: 0.62 };
// What one sees of the members at night, whatever the dark: the ground about them, their name, their token
const OWN = { width: 39, height: 39, x: 19, y: 8 };
const OWN_RINGS = [[0.5, 19, 14, [97, 110, 178]], [0.58, 14, 10, [118, 130, 194]], [0.35, 6, 6, [240, 240, 255]]];

const still = typeof matchMedia === "function" ? matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
const sheets = new Map();
let open = false;               // whether the last map drawn is under the sky

function make(width, height) {
    const canvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(width, height)
        : Object.assign(document.createElement("canvas"), { width, height });
    return { canvas, ctx: canvas.getContext("2d") };
}

/** A canvas of that name, kept from one picture to the next. Its size only grows, or the window's edge would make one at each step. */
function sheet(name, width, height) {
    let kept = sheets.get(name);
    if (!kept || kept.canvas.width < width || kept.canvas.height < height) {
        kept = make(Math.ceil(width / 64) * 64, Math.ceil(height / 64) * 64);
        sheets.set(name, kept);
    }
    return kept;
}

/** Something drawn once and kept. */
function once(name, width, height, draw) {
    let kept = sheets.get(name);
    if (!kept) {
        kept = make(width, height);
        draw(kept.ctx);
        sheets.set(name, kept);
    }
    return kept.canvas;
}

const rgb = ([r, g, b], k = 1) => `rgb(${Math.round(r * k)}, ${Math.round(g * k)}, ${Math.round(b * k)})`;
const inTurn = (value, size) => ((value % size) + size) % size;

/** The window in the artwork's pixels: the first one it shows, how many, and where that is on the canvas. */
function view(px, cameraX, cameraY, width, height) {
    const unit = px / GRID, left = Math.floor(cameraX / unit), top = Math.floor(cameraY / unit);
    return { unit, left, top, wide: Math.ceil(width / unit) + 2, high: Math.ceil(height / unit) + 2, x: left * unit - cameraX, y: top * unit - cameraY };
}

/** Every place of a view a sheet is laid at, in the artwork's pixels of that view. (x, y): a place of the ground that is one of its corners. */
function lay({ left, top, wide, high }, x, y, draw) {
    for (let row = -inTurn(top - y, SHEET); row < high; row += SHEET) {
        for (let column = -inTurn(left - x, SHEET); column < wide; column += SHEET) draw(column, row);
    }
}

// --- the ground ---

// The drops that hit the ground at one moment of their turn, as boxes to
// fill: a point, a crown, a ring, then nothing. Few are seen at once, and
// filling them costs less than a picture as large as the window
const CROWN = [[[0, 0, 1, 1]], [[-1, -1, 1, 1], [1, -1, 1, 1], [0, 0, 1, 1]], [[-2, -1, 1, 1], [2, -1, 1, 1], [-1, 0, 3, 1]], [[-2, 0, 1, 1], [2, 0, 1, 1]]];
const CROWN_ALPHA = [0.9, 0.8, 0.5, 0.3];
const splashes = Array.from({ length: HIT_PICTURES }, (_, picture) => CROWN.map((boxes, age) => {
    const out = [];
    for (let n = 0; n < HITS; n++) {
        if (inTurn(picture - Math.floor(chance(n, 10) * HIT_PICTURES), HIT_PICTURES) !== age) continue;
        const x = Math.floor(chance(n, 11) * SHEET), y = Math.floor(chance(n, 12) * SHEET);
        for (const [dx, dy, w, h] of boxes) out.push([x + dx, y + dy, w, h]);
    }
    return out;
}));

// The puddles: of four shapes, by rows (from, wide), at three sizes as the ground gets wet
const SHAPES = [
    [[4, 7], [2, 13], [0, 18], [1, 18], [3, 14], [6, 7]],
    [[6, 6], [3, 14], [1, 19], [0, 21], [2, 17], [5, 9], [7, 4]],
    [[2, 8], [0, 14], [0, 15], [2, 11], [4, 5]],
    [[8, 9], [5, 15], [1, 21], [0, 23], [1, 20], [4, 12]],
];
const puddle = (shape, size) => once("puddle" + shape + size, 26, 9, (ctx) => {
    const rows = SHAPES[shape], less = 2 - size;
    rows.forEach(([from, wide], y) => {
        if (y < less || y >= rows.length - less || wide - 4 * less < 2) return;
        ctx.fillStyle = "rgba(84, 112, 150, 0.62)";
        ctx.fillRect(from + 2 * less, y, wide - 4 * less, 1);
        // The sky in it, near its upper edge, and its lower edge darker than the ground
        if (y === less + 1) {
            ctx.fillStyle = "rgba(206, 226, 244, 0.75)";
            ctx.fillRect(from + 2 * less + 3, y, Math.max(2, Math.floor((wide - 4 * less) / 3)), 1);
        }
    });
});

const paved = new WeakMap();    // the tiles of the ground of a map -> those that hold water, as { x, y, shape, at, dx, dy }

/** Where water stays: on what is paved, never over its edge. */
function hollows(map) {
    const ground = map.groundTiles ?? [];
    let kept = paved.get(ground);
    if (kept?.many === ground.length) return kept.places;
    const stone = new Set();
    for (const { definitionKey, x, y } of ground) if (definitionKey === "floor.limestone") stone.add(x + "," + y);
    const places = [];
    for (const at of stone) {
        const [x, y] = at.split(",").map(Number), n = x * 517 + y;
        if (chance(n, 20) < 0.1 && stone.has(x + 1 + "," + y)) {
            places.push({ x, y, shape: Math.floor(chance(n, 21) * 4), at: 0.25 + chance(n, 22) * 0.55, dx: Math.floor(chance(n, 23) * 7), dy: Math.floor(chance(n, 24) * 7) });
        }
    }
    paved.set(ground, { many: ground.length, places });
    return places;
}

/** The engine: the ground of the map is drawn, and nothing that stands on it. */
export function drawWet(ctx, map, px, cameraX, cameraY, width, height, building, now) {
    open = map.mapKind !== "Interior" && !building;
    if (!open) return;
    const { wet, rain, storm } = sky(), falls = Math.min(1, rain + storm);
    if (wet < 0.02 && !falls) return;
    const window = view(px, cameraX, cameraY, width, height), { unit, left, top, wide, high } = window;
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    for (const { x, y, shape, at, dx, dy } of hollows(map)) {
        const size = Math.min(2, Math.floor((wet - at) / 0.08));
        const to = x * GRID + dx - left, down = y * GRID + dy - top;
        if (size >= 0 && to > -26 && down > -9 && to < wide && down < high) ctx.drawImage(puddle(shape, size), window.x + to * unit, window.y + down * unit, 26 * unit, 9 * unit);
    }
    if (falls) {
        ctx.fillStyle = "#e3f0fb";
        splashes[Math.floor(now / HIT_MS) % HIT_PICTURES].forEach((boxes, age) => {
            ctx.globalAlpha = Math.min(1, 0.6 * rain + storm) * CROWN_ALPHA[age];
            lay(window, 0, 0, (column, row) => {
                for (const [dx, dy, w, h] of boxes) ctx.fillRect(window.x + (column + dx) * unit, window.y + (row + dy) * unit, w * unit, h * unit);
            });
        });
    }
    ctx.restore();
}

// --- the light ---

/** The light of a lamp, in whole pixels: rings brighter towards its middle, so many that none is seen, flat as the ground is. */
const RINGS = 16;
const pool = (colour, reach) => once(colour + reach, reach * 2 + 1, reach * 2 + 1, (ctx) => {
    ctx.globalCompositeOperation = "lighter";
    for (let ring = 0; ring < RINGS; ring++) {
        const across = Math.round(reach * (1 - ring / RINGS) ** 1.15), down = Math.round(across * 0.82);
        ctx.fillStyle = rgb(LIGHTS[colour], 1 / RINGS);
        for (let row = -down; row <= down; row++) {
            const half = Math.round(across * Math.sqrt(1 - (row / (down + 0.5)) ** 2));
            ctx.fillRect(reach - half, reach + row, half * 2 + 1, 1);
        }
    }
});

const own = () => once("own", OWN.width, OWN.height, (ctx) => {
    for (const [lower, across, down, light] of OWN_RINGS) {
        const middle = Math.round(lower * GRID) + OWN.y;
        ctx.fillStyle = rgb(light);
        for (let row = -down; row <= down; row++) {
            const half = Math.round(across * Math.sqrt(1 - (row / (down + 0.5)) ** 2));
            ctx.fillRect(OWN.x - half, middle + row, half * 2 + 1, 1);
        }
    }
});

const rooted = new WeakMap();   // a forest -> what gives light in it
/** What gives light on a map, of the furniture, of the buildings and of the forest. */
function lampsOf(map, lamps) {
    const lit = (map.decorations ?? []).filter((item) => lamps[item.definitionKey]);
    for (const { spriteKey, x, y, width, height } of map.buildings ?? []) if (lamps[spriteKey]) lit.push({ definitionKey: spriteKey, x, y, width, height });
    if (!map.forest) return lit;
    if (!rooted.has(map.forest)) {
        rooted.set(map.forest, map.forest.standing.filter(([key]) => lamps[key])
            .map(([definitionKey, x, y]) => ({ definitionKey, x, y, width: map.forest.sizes[definitionKey][0], height: map.forest.sizes[definitionKey][1] })));
    }
    return [...lit, ...rooted.get(map.forest)];
}

/** Whether somebody has the light on behind a window at that hour: most in the evening, few late at night. A place with one window keeps it lit. */
function awake(building, window, many, hour, dark) {
    if (dark < 0.22) return false;
    if (many === 1) return true;
    const n = [...String(building)].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) | 0, 7) + window * 101;
    const until = 22 + chance(n, 30) * 6.5, rises = 5 + chance(n, 31) * 2;
    if (chance(n, 32) < 0.15) return false;
    return hour > 12 ? hour < until : hour + 24 < until || hour > rises;
}

const lived = new Map();        // the windows lit in the last picture: the id of what they are of -> { windows, lit: [which], left, top }

/**
 * The engine, once it drew a house, or a piece one lives in: its windows are
 * lit over it. `windows` is what the manifest says of that picture, null on a
 * map that is not the one shown. The sprite is where the engine drew it.
 */
export function drawPanes(ctx, windows, id, sprite, x, y, px, cameraX, cameraY) {
    if (!windows || !open) return;
    // One lit in a colour of its own is nobody's: it goes out at dawn alone
    const { hour, dark } = sky(), lit = windows.map((_, n) => n).filter((n) => (windows[n][0][4] ? dark >= 0.22 : awake(id, n, windows.length, hour, dark)));
    if (!lit.length) return;
    const width = sprite.tilesWide * px, height = sprite.tilesHigh * px;
    const canvas = once(["panes", sprite.sx, sprite.sy, ...lit].join(), sprite.sw, sprite.sh, (paint) => {
        for (const n of lit) {
            for (const [left, top, wide, high, colour = "pane"] of windows[n]) {
                // The glass as LimeZu drew it, its shine and its flowers kept, in the colour of a lamp
                paint.globalCompositeOperation = "source-over";
                paint.drawImage(sprite.image, sprite.sx + left, sprite.sy + top, wide, high, left, top, wide, high);
                paint.globalCompositeOperation = "color";
                paint.fillStyle = rgb(GLASS[colour] ?? LIGHTS[colour]);
                paint.fillRect(left, top, wide, high);
                paint.globalCompositeOperation = "soft-light";
                paint.fillStyle = "#fff2c8";
                paint.fillRect(left, top, wide, high);
            }
        }
    });
    ctx.drawImage(canvas, x, y, width, height);
    lived.set(id, { windows, lit, left: (x + cameraX) / px * GRID, top: (y + cameraY) / px * GRID });
}

/** The picture of the light: what there is left of noon, what the lamps add to it, and whoever is there. */
function drawLight(ctx, map, window, lamps, people, { light, dark, flash }, now) {
    const { unit, left, top, wide, high } = window, shade = sheet("light", wide, high), paint = shade.ctx;
    paint.globalCompositeOperation = "source-over";
    paint.globalAlpha = 1;
    paint.fillStyle = rgb(light);
    paint.fillRect(0, 0, wide, high);
    const lit = Math.max(0, Math.min(1, (dark - 0.12) / 0.4));
    if (lit) {
        paint.globalCompositeOperation = "lighter";
        const shine = (colour, reach, x, y, much) => {
            if (x < -reach || y < -reach || x > wide + reach || y > high + reach) return;
            paint.globalAlpha = lit * much;
            paint.drawImage(pool(colour, reach), Math.round(x) - reach, Math.round(y) - reach);
        };
        for (const item of lampsOf(map, lamps)) {
            const { size, at } = lamps[item.definitionKey];
            const x = item.x * GRID + (item.width - size[0]) * GRID / 2 - left, y = (item.y + item.height - size[1]) * GRID - top;
            for (const [dx, dy, reach, colour, flickers] of at) {
                // A fire breathes, by whole pixels and never as a flash
                const breath = flickers ? Math.round(2 * Math.sin(now / 170 + item.x) + 1.5 * Math.sin(now / 73 + item.y)) : 0;
                shine(colour, reach + breath, x + dx, y + dy, 1);
            }
        }
        for (const { windows, lit: on, left: x, top: y } of lived.values()) {
            for (const n of on) {
                for (const [dx, dy, w, h, colour = "pane"] of windows[n]) shine(colour, 30, x + dx + w / 2 - left, y + dy + h / 2 + 4 - top, 0.62);
            }
        }
        if (map.light) {
            const { colour, reach, much } = CARRIED_LIGHT;
            for (const { renderX, renderY } of people) shine(colour, reach, (renderX + 0.5) * GRID - left, (renderY + 0.5) * GRID - top, much);
        }
        // The glass itself is as bright as by day
        paint.globalCompositeOperation = "lighten";
        paint.globalAlpha = lit;
        paint.fillStyle = "#ffffff";
        for (const { windows, lit: on, left: x, top: y } of lived.values()) {
            for (const n of on) for (const [dx, dy, w, h] of windows[n]) paint.fillRect(Math.round(x + dx - left), Math.round(y + dy - top), w, h);
        }
        for (const { renderX, renderY } of people) {
            const x = Math.round((renderX + 0.5) * GRID) - left - OWN.x, y = Math.round(renderY * GRID) - top - OWN.y;
            if (x < -OWN.width || y < -OWN.height || x > wide || y > high) continue;
            paint.drawImage(own(), x, y);
        }
    }
    if (flash) {
        paint.globalCompositeOperation = "lighten";
        paint.globalAlpha = Math.min(1, flash);
        paint.fillStyle = "#eef2ff";
        paint.fillRect(0, 0, wide, high);
    }
    ctx.save();
    ctx.globalCompositeOperation = "multiply";
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(shade.canvas, 0, 0, wide, high, window.x, window.y, wide * unit, high * unit);
    ctx.restore();
}

// --- what falls and what flies ---

/** A sheet of drops that all lean the same way, whole at its edges: it is laid beside itself. */
const drops = (kind, { name, many, long, lean }, side) => once(kind + name + side, SHEET, SHEET, (ctx) => {
    ctx.fillStyle = DROP;
    for (let n = 0; n < many; n++) {
        const x = Math.floor(chance(n, 40) * SHEET), y = Math.floor(chance(n, name === "near" ? 41 : 42) * SHEET);
        const size = Math.max(2, Math.round(long * (0.7 + 0.5 * chance(n, 43))));
        for (let step = 0; step < size; step++) {
            // Brighter at its foot
            ctx.globalAlpha = 0.45 + 0.55 * (step + 1) / size;
            ctx.fillRect(inTurn(x + Math.round(step * lean * side), SHEET), inTurn(y + step, SHEET), 1, 1);
        }
    }
});

function drawRain(ctx, window, { rain, storm, fall, light }, now) {
    const { unit, wide, high } = window, air = sheet("air", wide, high), paint = air.ctx;
    paint.clearRect(0, 0, air.canvas.width, air.canvas.height);
    // Drops are seen by the light there is
    const seen = 0.5 + 0.5 * (light[1] / 255);
    for (const [kind, layers, much] of [["gentle", GENTLE, rain], ["hard", HARD, storm]]) {
        if (!much) continue;
        for (const layer of layers) {
            const down = now / 1000 * layer.pace;
            const falling = drops(kind, layer, fall);
            paint.globalAlpha = much * layer.alpha * seen;
            lay(window, Math.floor(down * layer.lean * fall), Math.floor(down), (column, row) => paint.drawImage(falling, column, row));
        }
    }
    paint.globalAlpha = 1;
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(air.canvas, 0, 0, wide, high, window.x, window.y, wide * unit, high * unit);
    ctx.restore();
}

/** What the wind carries: leaves that turn over as they go, and in a storm the lines of the gusts. */
function drawCarried(ctx, window, { rain, storm, side, fall, light }, now) {
    const { unit, left, top, wide, high, x: x0, y: y0 } = window, seconds = now / 1000;
    const way = side < 0 ? -1 : 1, calm = Math.abs(side);
    const dot = (x, y, w, h) => ctx.fillRect(x0 + x * unit, y0 + y * unit, w * unit, h * unit);
    const everywhere = (x, y, draw) => {
        for (let row = inTurn(y - top, FIELD.height) - FIELD.height; row < high; row += FIELD.height) {
            for (let column = inTurn(x - left, FIELD.width) - FIELD.width; column < wide; column += FIELD.width) {
                if (row > -4 && column > -40) draw(Math.floor(column), Math.floor(row));
            }
        }
    };
    // Over the light, or none would be seen at night: less dark than what they fly over
    const shaded = [...LEAVES, TWIG].map((colour) => rgb(colour.map((value, i) => value * (0.4 + 0.6 * light[i] / 255))));
    ctx.save();
    for (const [salt, { many, pace }, much] of [[50, CARRIED.fair, Math.max(0, 1 - rain - storm)], [60, CARRIED.rain, rain], [70, CARRIED.storm, storm]]) {
        for (let n = 0; n < Math.round(many * much * calm); n++) {
            const swift = 0.7 + 0.6 * chance(n, salt), turn = chance(n, salt + 1) * 6.28;
            const x = chance(n, salt + 2) * FIELD.width + way * pace * swift * seconds;
            const y = chance(n, salt + 3) * FIELD.height + pace * 0.16 * swift * seconds + Math.sin(seconds * (1.4 + pace / 90) * swift + turn) * (5 + pace / 40);
            const turned = Math.floor(seconds * (2 + pace / 28) * swift + turn) & 3, twig = salt === 70 && n % 9 === 0;
            ctx.fillStyle = shaded[twig ? LEAVES.length : Math.floor(chance(n, salt + 4) * LEAVES.length)];
            everywhere(x, y, (cx, cy) => {
                if (twig) dot(cx, cy, 5, 1), dot(cx + (turned & 1 ? 1 : 3), cy + (turned & 2 ? 1 : -1), 1, 1);
                else if (turned === 0) dot(cx, cy, 3, 1), dot(cx + 1, cy + 1, 3, 1);
                else if (turned === 1) dot(cx, cy, 2, 3);
                else if (turned === 2) dot(cx, cy + 1, 2, 2), dot(cx + 2, cy, 1, 2);
                else dot(cx, cy + 1, 4, 1);
            });
        }
    }
    if (storm) {
        ctx.fillStyle = "#eaf3fb";
        for (let n = 0; n < GUST_LINES; n++) {
            const pace = 520 + 160 * chance(n, 80), at = seconds * pace / FIELD.width + chance(n, 81), turn = Math.floor(at);
            const x = fall * at * FIELD.width, y = chance(n + turn * 31, 82) * FIELD.height, long = 26 + Math.floor(20 * chance(n + turn * 31, 83));
            // It comes and goes on its way
            ctx.globalAlpha = 0.42 * storm * Math.sin((at - turn) * Math.PI);
            everywhere(x, y, (cx, cy) => {
                for (let part = 0; part < long; part += 4) dot(cx + part, cy + Math.round(Math.sin((cx + part + left) * 0.07 + n) * 2.5), 4, 1);
            });
        }
    }
    ctx.restore();
}

/**
 * The engine: everything stands. people: where each one is, as the engine
 * moves them (renderX, renderY). lamps: what the manifest says gives light.
 */
export function drawSky(ctx, map, px, cameraX, cameraY, width, height, people, lamps, now) {
    if (open) {
        const over = sky(), window = view(px, cameraX, cameraY, width, height);
        if (still.matches) over.flash = 0;
        if (over.dark > 0.004 || over.flash) drawLight(ctx, map, window, lamps ?? {}, people, over, now);
        drawCarried(ctx, window, over, now);
        if (over.rain || over.storm) drawRain(ctx, window, over, now);
        if (over.flash) {
            ctx.save();
            ctx.globalAlpha = 0.16 * over.flash;
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, width, height);
            ctx.restore();
        }
    } else if (map.light) {
        drawLight(ctx, map, view(px, cameraX, cameraY, width, height), lamps ?? {}, people, { light: map.light, dark: 1, flash: 0 }, now);
    }
    lived.clear();
}
