/*
 * How the cinema looks (cinema.py): the curtain, the dark while a film plays,
 * the light its screen throws on the seats and on the floor, the beam of the
 * projector, what the canopy outside says, and the view of whoever sits.
 *
 * film.js says when a film plays and since when; the engine calls what draws
 * (build.py). The film itself is YouTube's player, which the page puts over
 * the canvas where the screen is: it is told where at each picture (`place`).
 * A page cannot see what a player shows: the light is one of its own, and
 * goes from a colour to the next in seconds, never as a flash.
 *
 * What it draws is worked out once, on the grid of the artwork, sixteen
 * pixels a tile, tinted twenty times a second, and only laid over the hall
 * at each picture.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { seatedAt } from "./seats.js";

const GRID = 16;
// How many tiles above the map the back wall goes, and the light with it
const ABOVE = 2;
/** Where the film shows in the hall, in tiles: sixteen by nine (cinema_pictures.py, SCREEN). */
export const SCREEN = { x: 4.5, y: 0.875, width: 14, height: 7.875 };
/** The picture the curtain hangs before, and the building whose canopy says what plays. */
export const STAGE = "cinema.screen", FRONT = "buildings.cinema";
const MIDDLE = 11.5, LENS = { x: 11.5, y: 15.4 }, STAND = { x: 2, y: 15.3 };
const AISLE = { left: 10, right: 13, top: 11, bottom: 19 };
// The curtain, in pixels of the hall from its left and from the row above it
const CURTAIN = { x: 38, y: 8, width: 292, height: 150 };
/** The lights go down, then the curtain opens (ms). Both at once at the end, the other way round. */
export const DARK_MS = 1200, OPENS_MS = 500, CURTAIN_MS = 1800;
// How dark the hall is, and what is around it
const DARK = [54, 45, 88], AROUND = [16, 26, 32], LAMP = [214, 222, 240], OFF = [35, 32, 46];
const MOODS = [[168, 190, 255], [255, 214, 178], [176, 226, 240], [226, 196, 255], [255, 236, 200], [150, 178, 250]];
const MOOD_MS = 3800;
// The same light for that long (ms)
const PICTURE_MS = 50;
const VELVET = ["#d56868", "#c25660", "#a94559", "#8c3650", "#6f2a45", "#55213b"], FOLD = [1, 0, 1, 2, 3, 4, 5, 4, 2];
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((n) => (n + 0.5) / 16);

const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
const rgb = ([r, g, b]) => `rgb(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)})`;
const part = (v) => Math.min(1, Math.max(0, v));
const smooth = (k) => k * k * (3 - 2 * k);
/** By steps, dotted where two meet, as pixel art has its shades. */
const steps = (v, x, y, n) => Math.min(1, Math.floor(v * n + BAYER[(y & 3) * 4 + (x & 3)]) / n);

let map = null;             // the map of the hall
let since = null;           // when the lights went down, on performance.now(), or null
let ended = null;           // and when the film was over
let words = "", live = false;   // what the canopy says
let place = null, sits = null;  // what the page is told: where the screen is, whether the player sits

/** Which map is the cinema, and who is told where its screen is and that the player sat down there or got up. */
export function openHall(mapId, on) {
    map = mapId;
    ({ place, sits } = on);
}

/**
 * A film plays there, which began at `began`: whoever comes in the middle of
 * it finds the hall dark and the curtain open. One after the other, the hall
 * stays as it is.
 */
export function dim(began, now = performance.now()) {
    if (since !== null && ended === null) return;
    // The lights were coming up again after the one before: from there
    const { dark, open } = hallAt(now);
    since = ended === null ? began : now - (open ? OPENS_MS + open * CURTAIN_MS : dark * DARK_MS);
    ended = null;
}

/** Nothing plays any more. */
export function lighten(now = performance.now()) {
    if (since !== null && ended === null) ended = now;
}

/** How dark the hall is and how far open its curtain, from 0 to 1. */
export function hallAt(now) {
    if (since === null) return { dark: 0, open: 0 };
    const dark = part((now - since) / DARK_MS), open = part((now - since - OPENS_MS) / CURTAIN_MS);
    if (ended === null) return { dark, open };
    const left = { dark: Math.min(dark, 1 - part((now - ended - CURTAIN_MS + DARK_MS) / DARK_MS)), open: Math.min(open, 1 - part((now - ended) / CURTAIN_MS)) };
    if (!left.dark && !left.open) since = ended = null;
    return left;
}

/** What the canopy says: a title, and whether it is a live one. Null when nothing plays. */
export function announce(title, isLive) {
    words = title === null ? "" : letters(title) || "NOW SHOWING";
    live = title !== null && isLive;
}

// --- pictures worked out once ---

const sheets = new Map();
/** A canvas of that name and size, drawn on by `paint` when it is made. */
function sheet(name, width, height, paint) {
    let kept = sheets.get(name);
    if (!kept || kept.canvas.width !== width || kept.canvas.height !== height) {
        const canvas = new OffscreenCanvas(width, height);
        kept = { canvas, ctx: canvas.getContext("2d") };
        sheets.set(name, kept);
        paint?.(kept.ctx);
    }
    return kept;
}

/** Paints a sheet by the pixel: at(x, y) gives how much light falls there, from 0 to 1. */
function mask(name, width, height, at) {
    return sheet(name, width, height, (ctx) => {
        const image = ctx.createImageData(width, height);
        for (let y = 0, i = 0; y < height; y++) {
            for (let x = 0; x < width; x++, i += 4) {
                image.data.fill(255, i, i + 3);
                image.data[i + 3] = Math.round(255 * part(at(x, y)));
            }
        }
        ctx.putImageData(image, 0, 0);
    }).canvas;
}

const down = ABOVE * GRID, middle = MIDDLE * GRID, side = SCREEN.width / 2 * GRID;
const over = SCREEN.y * GRID + down, under = (SCREEN.y + SCREEN.height) * GRID + down;

/** How much of the film's light falls on a pixel of the hall. None on the screen, which has its own, nor through the walls. */
function falls(x, y, wide) {
    if (x < 11 || x >= wide - 11) return 0;
    const dx = Math.abs(x + 0.5 - middle);
    if (dx < side && y >= over && y < under) return 0;
    const floor = (deep) => Math.max(0, 1 - Math.hypot(dx / (12.5 * GRID), deep / (10.5 * GRID))) ** 1.15 * 1.05;
    const v = y >= under ? floor(y - under) : Math.max(floor(0) * Math.exp((y - under) / 14),
        Math.max(0, 1 - Math.hypot(Math.max(0, dx - side), Math.max(0, over - y)) / (3.6 * GRID)) * 0.62);
    return steps(Math.min(1, v), x, y, 9);
}

/** The beam, from the lens to the foot of the screen. */
function beam(x, y) {
    const from = LENS.y * GRID + down;
    if (y >= from || y < under - 2) return 0;
    const far = (from - y) / (from - under), half = 1.5 + far * (side - 1.5), dx = Math.abs(x + 0.5 - middle);
    return dx < half ? steps((0.55 - 0.3 * far) * (1 - 0.55 * dx / half), x, y, 5) * 0.27 : 0;
}

/** The small lights of the hall: along the aisle, the lens, the lamp of the stand. */
function lamps(ctx) {
    const pool = (x, y, rx, ry, colour, much) => {
        for (let j = -ry; j <= ry; j++) {
            for (let k = -rx; k <= rx; k++) {
                const v = 1 - Math.hypot(k / rx, j / ry), px = Math.round(x) + k, py = Math.round(y) + j;
                if (v <= 0) continue;
                ctx.fillStyle = `rgba(${colour.join()}, ${steps(Math.min(1, v * 1.3), px, py, 5) * much})`;
                ctx.fillRect(px, py, 1, 1);
            }
        }
    };
    ctx.globalCompositeOperation = "lighter";
    for (let row = AISLE.top; row < AISLE.bottom; row++) {
        for (const x of [AISLE.left * GRID + 2, AISLE.right * GRID - 2]) pool(x, row * GRID + 8 + down, 6, 5, [255, 214, 120], 0.75);
    }
    pool(LENS.x * GRID, LENS.y * GRID + down - 2, 9, 8, [225, 235, 255], 0.9);
    pool(STAND.x * GRID, STAND.y * GRID + down, 26, 24, [255, 196, 112], 0.8);
}

/** That mask in that colour. */
function tinted(name, shape, colour) {
    const { canvas, ctx } = sheet(name, shape.width, shape.height);
    ctx.globalCompositeOperation = "copy";
    ctx.drawImage(shape, 0, 0);
    ctx.globalCompositeOperation = "source-in";
    ctx.fillStyle = rgb(colour);
    ctx.fillRect(0, 0, shape.width, shape.height);
    return canvas;
}

/** The light of the film: it goes slowly from one colour to the next. */
function mood(now) {
    const at = now / MOOD_MS, n = Math.floor(at);
    return mix(MOODS[n % MOODS.length], MOODS[(n + 1) % MOODS.length], smooth(at % 1));
}

// --- what the engine calls ---

/** Once it drew the screen, at x and y on the canvas: the lamp on it, and the curtain before it. */
export function drawCurtain(ctx, key, x, y, px, now) {
    if (key !== STAGE) return;
    const { dark, open } = hallAt(now), unit = px / GRID;
    const box = (left, top, width, height) => [Math.round(x + left * unit), Math.round(y + top * unit), Math.round(width * unit), Math.round(height * unit)];
    if (dark) {
        ctx.fillStyle = rgb(mix(OFF, LAMP, smooth(part(open * 1.6))));
        ctx.fillRect(...box(SCREEN.x * GRID, (SCREEN.y + 1) * GRID, SCREEN.width * GRID, SCREEN.height * GRID));
    }
    if (open >= 1) return;
    const { width, height } = CURTAIN, half = Math.round(width / 2 * (1 - smooth(open)));
    const { canvas, ctx: paint } = sheet("curtain", width, height);
    if (canvas.half !== half) {
        canvas.half = half;
        paint.clearRect(0, 0, width, height);
        // Its folds are tighter as it opens
        const tight = 0.35 + 0.65 * (half / (width / 2));
        for (let i = 0; i < half; i++) {
            const shade = FOLD[Math.floor((i / tight + 2) % 12 / 12 * 9)], hem = i === half - 1;
            for (const column of [i, width - 1 - i]) {
                const put = (ink, top, high) => {
                    paint.fillStyle = ink;
                    paint.fillRect(column, top, 1, high);
                };
                put(hem ? "#3a3a50" : VELVET[shade], 0, height);
                if (hem) continue;
                // The footlights on its foot, and a gold fringe
                const lit = VELVET[Math.max(0, shade - 1)];
                put(lit, height - 30, 18);
                for (let row = height - 58; row < height - 30; row++) if ((row - height + 58) / 28 > BAYER[(row & 3) * 4 + (column & 3)]) put(lit, row, 1);
                put(i % 2 ? "#e7d78c" : "#dbae6c", height - 12, 3);
                put("#8f6d42", height - 9, 1);
                put(i % 2 ? "#dbae6c" : "#c69b50", height - 8, 5 + i % 2);
            }
        }
    }
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(canvas, ...box(CURTAIN.x, CURTAIN.y, width, height));
    ctx.restore();
}

// Nothing goes about in the light for who asked their system for less movement
const still = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

/**
 * Over whatever stands: the dark, and the light of the film. `people`: who is
 * on the map, as the engine moves them. Tells the page where the screen is.
 */
export function drawHall(ctx, on, px, cameraX, cameraY, width, height, people, now) {
    if (on.id !== map) return;
    const { open: opened } = hallAt(now);
    place?.({
        left: Math.round(SCREEN.x * px - cameraX), top: Math.round(SCREEN.y * px - cameraY),
        width: Math.round(SCREEN.width * px), height: Math.round(SCREEN.height * px), open: opened >= 1,
    });
    now = Math.floor(now / PICTURE_MS) * PICTURE_MS;
    const { dark: much, open } = hallAt(now);
    if (!much) return;
    const wide = on.width * GRID, high = on.height * GRID + down, dark = mix([255, 255, 255], DARK, much);
    const seen = sheet("seen", wide, high), glow = sheet("glow", wide, high);
    if (seen.at !== now) {
        seen.at = now;
        paintLight(seen.ctx, glow.ctx, on, wide, high, much, open, dark, people, now);
    }

    const x0 = Math.round(-cameraX), y0 = Math.round(-ABOVE * px - cameraY), x1 = Math.round(on.width * px - cameraX), y1 = Math.round(on.height * px - cameraY);
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.globalCompositeOperation = "multiply";
    ctx.drawImage(seen.canvas, x0, y0, x1 - x0, y1 - y0);
    // The page around the hall goes dark with it
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = rgb(AROUND.map((v, i) => v * dark[i] / 255));
    ctx.globalAlpha = much;
    ctx.fillRect(0, 0, width, y0);
    ctx.fillRect(0, y1, width, height - y1);
    ctx.fillRect(0, y0, x0, y1 - y0);
    ctx.fillRect(x1, y0, width - x1, y1 - y0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "screen";
    ctx.drawImage(glow.canvas, x0, y0, x1 - x0, y1 - y0);
    ctx.restore();
}

/** What the light shows of the hall on one sheet, what it adds to it on the other. */
function paintLight(paint, adds, on, wide, high, much, open, dark, people, now) {
    const film = mood(still ? 0 : now);
    const lit = much * smooth(open) * (still ? 0.95 : 0.93 + 0.05 * Math.sin(now / 900) + 0.02 * Math.sin(now / 370));
    const small = sheet("lamps", wide, high, lamps).canvas, light = mask("falls", wide, high, (x, y) => falls(x, y, wide));

    const lay = (way, alpha, picture) => {
        paint.globalCompositeOperation = way;
        paint.globalAlpha = alpha;
        if (picture) paint.drawImage(picture, 0, 0);
    };
    lay("source-over", 1);
    paint.fillStyle = rgb(dark);
    paint.fillRect(0, 0, wide, high);
    lay("source-over", lit, tinted("shown", light, film));
    lay("lighter", much, small);
    lay("source-over", 1);
    paint.fillStyle = "#ffffff";
    paint.fillRect(SCREEN.x * GRID, over, SCREEN.width * GRID, SCREEN.height * GRID);
    // Whoever is there is seen, on their seat or on their way to it
    lay("lighten", much);
    for (const person of people) {
        const { x, y } = seatedAt(person.userId, on.id, person.renderX, person.renderY);
        const left = Math.round((x + 0.5) * GRID), top = Math.round(y * GRID) + down;
        for (const [rx, ry, dy, ink] of [[12, 9, 8, "rgb(104, 96, 150)"], [7, 7, 6, "rgb(214, 212, 240)"]]) {
            paint.fillStyle = ink;
            for (let row = -ry; row <= ry; row++) {
                const half = Math.round(rx * Math.sqrt(1 - (row / (ry + 0.5)) ** 2));
                paint.fillRect(left - half, top + dy + row, half * 2, 1);
            }
        }
    }

    // And what it adds to it: a dark carpet would stay dark, however lit
    adds.globalCompositeOperation = "source-over";
    adds.globalAlpha = 1;
    adds.fillStyle = "#000000";
    adds.fillRect(0, 0, wide, high);
    adds.globalAlpha = lit;
    const added = mask("added", wide, high, (x, y) => (y < under ? 0 : falls(x, y, wide) ** 2 * 0.26) + beam(x, y));
    adds.drawImage(tinted("adds", added, film), 0, 0);
    adds.globalCompositeOperation = "lighter";
    adds.globalAlpha = much * 0.2;
    adds.drawImage(small, 0, 0);
    // The dust that drifts in the beam
    const from = LENS.y * GRID + down;
    adds.fillStyle = "rgb(255, 250, 235)";
    for (let n = 0; n < 46 && lit && !still; n++) {
        const far = (n * 0.618 + now / (26000 + n * 310)) % 1, across = Math.sin(n * 2.4 + now / (5200 + n * 90)) * far * side * 0.92;
        adds.globalAlpha = lit * (0.28 + 0.24 * Math.sin(n + now / 1300));
        adds.fillRect(Math.round(LENS.x * GRID + across), Math.round(from - far * (from - under)), 1, 1);
    }
}

let free = { top: 0, right: 0, bottom: 0, clear: 0 };   // of the window (px), what the boxes of the page take: the screen keeps out of it

// Of the screen's width and of its frame, how many tiles are to be seen, and how many rows from the pelmet down
const ACROSS = SCREEN.width + 0.1, ROWS = 14.5, FIRST = -0.45;
// How high YouTube wants its player at least (px)
const LEAST = 200;

/**
 * How large to draw a tile (px) for who sits at that row, so that they see
 * the screen whole and themselves under it. `taken`: what is kept free for
 * the page, { top, right, bottom, clear }: over the hall, beside its screen,
 * under their seat, and over that screen alone, where the pelmet may go
 * behind a box. In a window too low for all that, the screen goes first.
 */
export function sizeFor(width, height, row, taken) {
    free = taken;
    const high = height - taken.top;
    const fits = Math.min(high / ROWS, (high - taken.bottom) / (row + 1 - FIRST), (high - taken.bottom - taken.clear) / (row + 1 - SCREEN.y));
    return Math.min(Math.max(fits, LEAST / SCREEN.height), (width - taken.right) / ACROSS);
}

/**
 * The view of the player who sits in the cinema is set on its screen, and no
 * more on them. `at`: where they are drawn (seats.js), `player` where they
 * stand. Changes `camera`, and tells the page the row they sit at, or null.
 */
export function frameHall(on, px, camera, width, height, at, player) {
    if (on.id !== map) return;
    const seated = at.x !== player.renderX || at.y !== player.renderY;
    sits?.(seated ? at.y : null);
    if (!seated) return;
    camera.x = MIDDLE * px - Math.min(width / 2, width - free.right - ACROSS / 2 * px);
    const whole = (on.height + 1) * px, high = height - free.top;
    // The hall in the middle of a window it fits in, or its top at the top
    camera.y = (high >= whole ? -px - (high - whole) / 2 : Math.min(FIRST * px, SCREEN.y * px - free.clear)) - free.top;
    // And never the foot of the screen under that of the window
    camera.y = Math.max(camera.y, (SCREEN.y + SCREEN.height) * px - height);
}

// --- the canopy outside ---

// Five by seven, as rows of a letter one after the other
const LETTERS = {
    A: "01110100011000111111100011000110001", B: "11110100011000111110100011000111110", C: "01111100001000010000100001000001111", D: "11110100011000110001100011000111110",
    E: "11111100001000011110100001000011111", F: "11111100001000011110100001000010000", G: "01111100001000010111100011000101111", H: "10001100011000111111100011000110001",
    I: "11111001000010000100001000010011111", J: "00111000100001000010000101001001100", K: "10001100101010011000101001001010001", L: "10000100001000010000100001000011111",
    M: "10001110111010110101100011000110001", N: "10001110011010110011100011000110001", O: "01110100011000110001100011000101110", P: "11110100011000111110100001000010000",
    Q: "01110100011000110001101011001001101", R: "11110100011000111110101001001010001", S: "01111100001000001110000010000111110", T: "11111001000010000100001000010000100",
    U: "10001100011000110001100011000101110", V: "10001100011000110001100010101000100", W: "10001100011000110101101011101110001", X: "10001100010101000100010101000110001",
    Y: "10001100010101000100001000010000100", Z: "11111000010001000100010001000011111", 0: "01110100011001110101110011000101110", 1: "00100011000010000100001000010001110",
    2: "01110100010000100110010001000011111", 3: "11110000010000101110000010000111110", 4: "10010100101001011111000100001000010", 5: "11111100001111000001000010000111110",
    6: "01110100001000011110100011000101110", 7: "11111000010001000100010000100001000", 8: "01110100011000101110100011000101110", 9: "01110100011000101111000010000101110",
    ":": "00000001000000000000001000000000000", "-": "00000000000000011111000000000000000", "'": "00100001000000000000000000000000000", ".": "00000000000000000000000000000000100",
    ",": "00000000000000000000000000010001000", "!": "00100001000010000100001000000000100", "?": "01110100010000100110001000000000100", "&": "01100100101010001000101011001001101",
    "+": "00000001000010011111001000010000000", "/": "00001000010001000100010001000010000", "(": "00010001000100001000010000010000010", ")": "01000001000001000010000100010001000",
};
const BOARD = { x: 40, y: 121, width: 112, height: 12 }, SCROLL_MS = 90, GAP = 40;

/** A title in the letters the canopy has. What it has no letter for is a space. */
export function letters(title) {
    const plain = String(title).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2018\u2019]/g, "'").replace(/[\u2013\u2014|]/g, "-").toUpperCase();
    return [...plain].map((letter) => (LETTERS[letter] ? letter : " ")).join("").replace(/ +/g, " ").replace(/^[ -]+|[ -]+$/g, "").slice(0, 120);
}

/** Once the engine drew a building: what plays, on the canopy of the cinema, whose picture is at x and y. */
export function drawCanopy(ctx, key, x, y, px, now) {
    if (key !== FRONT) return;
    const text = words ? (live ? "LIVE " : "") + words : "COME IN", long = text.length * 6 - 1, moves = long > BOARD.width - 4;
    const { canvas, ctx: paint } = sheet("canopy", BOARD.width, BOARD.height);
    const left = moves ? (still ? 4 : 4 - Math.floor(now / SCROLL_MS) % (long + GAP)) : Math.round((BOARD.width - long) / 2);
    if (canvas.said !== text + left) {
        canvas.said = text + left;
        paint.clearRect(0, 0, BOARD.width, BOARD.height);
        for (const start of moves ? [left, left + long + GAP] : [left]) {
            [...text].forEach((letter, n) => {
                const from = start + n * 6;
                if (from < -5 || from > BOARD.width) return;
                paint.fillStyle = live && n < 4 ? "#c23b44" : "#3a3a50";
                [...(LETTERS[letter] ?? "")].forEach((on, i) => on === "1" && paint.fillRect(from + i % 5, 3 + Math.floor(i / 5), 1, 1));
            });
        }
    }
    const unit = px / GRID;
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(canvas, x + BOARD.x * unit, y + BOARD.y * unit, BOARD.width * unit, BOARD.height * unit);
    ctx.restore();
}
