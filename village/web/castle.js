/*
 * The abandoned castle (castle.py): its door, which a hand opens to whoever
 * comes near, the mist of its yard, and the moon through the windows of its
 * last room.
 *
 * Not Valour's. The engine asks here three times (build.py): once it drew a
 * building, for the door; and once the light is on, for the mist outside and
 * the moon inside. On any other map, and with no artwork, nothing is drawn.
 *
 * All of it is in the artwork's own pixels, sixteen a tile. The mist moves by
 * whole pixels a few times a second: it is put together again only then, and
 * laid on the screen in between. Nothing here touches the page but the
 * canvases it draws on.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const GRID = 16;
const CASTLE = "buildings.castle", GREAT_WALL = "castle.wall";

const still = typeof matchMedia === "function" ? matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };

function make(width, height) {
    const canvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(width, height)
        : Object.assign(document.createElement("canvas"), { width, height });
    return { canvas, ctx: canvas.getContext("2d") };
}

// --- the door ---

// Where it is on the picture of the castle and its side, in pixels, and from how many tiles it opens
const DOOR = { x: 304, y: 351, side: 64 }, NEAR = 5.5;
const PARTS = { unlock: "castle.door.unlock", open: "castle.door.open", swirl: "castle.door.swirl", shut: "castle.door.shut" };
let near = null, since = 0;     // whether the player is near it, null before they ever were, and since when

/** Which of its pictures: a hand unlocks it, it opens, and what is behind it turns; and it shuts behind whoever leaves. */
function doorAt(frames, spent) {
    if (near === null) return [frames[PARTS.unlock], 0];
    if (!near) {
        const shut = frames[PARTS.shut], n = Math.floor(spent / shut.ms);
        return n < shut.count ? [shut, n] : [frames[PARTS.unlock], 0];
    }
    for (const part of [PARTS.unlock, PARTS.open]) {
        const { count, ms } = frames[part];
        if (spent < count * ms) return [frames[part], Math.floor(spent / ms)];
        spent -= count * ms;
    }
    const swirl = frames[PARTS.swirl];
    return [swirl, still.matches ? 0 : Math.floor(spent / swirl.ms) % swirl.count];
}

/** The engine, once it drew a building of the map shown: x and y are those of its picture, frames what the manifest says moves. */
export function drawDoor(ctx, building, frames, sprite, x, y, px, player, now) {
    if (building.spriteKey !== CASTLE || !player || Object.values(PARTS).some((part) => !frames?.[part])) return;
    const middle = building.x + building.width / 2 - 0.5, foot = building.y + building.height;
    const is = Math.hypot(player.renderX - middle, player.renderY - foot) < NEAR;
    if (is !== !!near) {
        near = is;
        since = now;
    }
    const [part, n] = doorAt(frames, now - since), tile = sprite.sw / sprite.tilesWide, unit = px / GRID;
    ctx.drawImage(sprite.image, (part.x + n * part.step) * tile, part.y * tile, DOOR.side, DOOR.side,
        x + DOOR.x * unit, y + DOOR.y * unit, DOOR.side * unit, DOOR.side * unit);
}

// --- the mist ---

// The ground it lies on, in tiles from the castle's; its sheets, repeated
// beside themselves, and how long each takes to move by a pixel, and which way
const MIST = { x: -8, y: -2, width: 58, height: 34 };
const SHEET = { width: 640, height: 320 }, SHEETS = [{ seed: 11, ms: 90, way: -1, from: 0 }, { seed: 47, ms: 180, way: 1, from: -130 }];
let banks = null, veil = null, bed = null, laid = -1;
// It covers the window: with no graphics card that is a third of a picture's
// time. Where most of them take longer than this, it goes away until the page
// is opened again. A longer gap is a tab one came back to
const SLOW_MS = 34, GAP_MS = 250, PATIENCE = 90;
let last = 0, slow = 0;

/** One sheet of it, in three thicknesses: whole pixels, no blur. The noise is the same each time. */
function sheetOf({ seed }) {
    const { width, height } = SHEET, { canvas, ctx } = make(width, height), image = ctx.createImageData(width, height);
    const dice = (x, y, n) => {
        const h = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(n, 974634777), k = Math.imul(h ^ (h >>> 13), 1274126177);
        return ((k ^ (k >>> 16)) >>> 0) / 4294967296;
    };
    const soft = (k) => k * k * (3 - 2 * k);
    // Smooth between points `cell` apart, longer than it is high, and whole at the edges of the sheet
    const noise = (x, y, cell, n) => {
        const u = x / (cell * 2), v = y / cell, i = Math.floor(u), j = Math.floor(v), a = soft(u - i), b = soft(v - j);
        const at = (dx, dy) => dice((i + dx) % (width / (cell * 2)), (j + dy) % (height / cell), n);
        return (at(0, 0) * (1 - a) + at(1, 0) * a) * (1 - b) + (at(0, 1) * (1 - a) + at(1, 1) * a) * b;
    };
    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const k = noise(x, y, 80, seed) * 0.5 + noise(x, y, 40, seed + 1) * 0.28 + noise(x, y, 20, seed + 2) * 0.15 + noise(x, y, 10, seed + 3) * 0.07
                + (((x & 1) + 2 * (y & 1)) / 3 - 0.5) * 0.03;
            image.data.set([206, 214, 232, k > 0.64 ? 74 : k > 0.56 ? 50 : k > 0.48 ? 25 : 0], (y * width + x) * 4);
        }
    }
    ctx.putImageData(image, 0, 0);
    return canvas;
}

/** Where it lies: an oval, cut by rows, that thins out in steps. */
function veilOf(wide, high) {
    const { canvas, ctx } = make(wide, high);
    ctx.fillStyle = "rgba(0, 0, 0, 0.17)";
    for (let row = 0; row < high; row++) {
        for (let n = 1; n <= 6; n++) {
            const v = (row / high - 0.56) / (0.44 * n / 6), half = Math.abs(v) < 1 ? Math.sqrt(1 - v * v) * wide * n / 12 : 0;
            ctx.fillRect(Math.round(wide / 2 - half), row, Math.round(half * 2), 1);
        }
    }
    return canvas;
}

/** The mist as it is at that moment, put together again when one of its sheets moved. */
function mistAt(now) {
    const wide = MIST.width * GRID, high = MIST.height * GRID, moment = still.matches ? 0 : Math.floor(now / SHEETS[0].ms);
    banks ??= SHEETS.map(sheetOf);
    veil ??= veilOf(wide, high);
    bed ??= make(wide, high);
    if (moment === laid) return bed.canvas;
    laid = moment;
    const { ctx } = bed;
    ctx.globalCompositeOperation = "source-over";
    ctx.clearRect(0, 0, wide, high);
    SHEETS.forEach(({ ms, way, from }, n) => {
        const gone = way * Math.floor(moment * SHEETS[0].ms / ms), across = ((gone % SHEET.width) + SHEET.width) % SHEET.width - SHEET.width;
        for (let top = from; top < high; top += SHEET.height) for (let left = across; left < wide; left += SHEET.width) ctx.drawImage(banks[n], left, top);
    });
    ctx.globalCompositeOperation = "destination-in";
    ctx.drawImage(veil, 0, 0);
    return bed.canvas;
}

/** Whether this machine is too slow for it, told by the time between two pictures of the yard. */
function tooSlow(now) {
    const spent = now - last;
    last = now;
    if (slow < PATIENCE && spent < GAP_MS) slow = Math.max(0, slow + (spent > SLOW_MS ? 1 : -1));
    return slow >= PATIENCE;
}

/** A picture in the artwork's pixels, laid on the ground at that tile: only the part of it the window shows. */
function lay(ctx, picture, x, y, px, cameraX, cameraY, width, height) {
    const unit = px / GRID, left = x * px - cameraX, top = y * px - cameraY;
    const fromX = Math.max(0, Math.floor(-left / unit)), fromY = Math.max(0, Math.floor(-top / unit));
    const toX = Math.min(picture.width, Math.ceil((width - left) / unit)), toY = Math.min(picture.height, Math.ceil((height - top) / unit));
    if (toX <= fromX || toY <= fromY) return;
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(picture, fromX, fromY, toX - fromX, toY - fromY, left + fromX * unit, top + fromY * unit, (toX - fromX) * unit, (toY - fromY) * unit);
}

/** The engine, once the light is on: the mist over the yard. Not while one builds: one sees what one builds. */
export function drawMist(ctx, map, px, cameraX, cameraY, width, height, building, now) {
    const castle = building ? null : (map.buildings ?? []).find((one) => one.spriteKey === CASTLE);
    if (!castle) return;
    const x = castle.x + MIST.x, y = castle.y + MIST.y;
    if (x * px > cameraX + width || y * px > cameraY + height || (x + MIST.width) * px < cameraX || (y + MIST.height) * px < cameraY) return;
    if (tooSlow(now)) return;
    ctx.save();
    lay(ctx, mistAt(now), x, y, px, cameraX, cameraY, width, height);
    ctx.restore();
}

// --- the moon through the windows ---

// The windows of the great wall, by their middle and in tiles from its left
// (castle_pictures.py), and how far what comes through them goes. No light
// goes through a wall: it stops at the width of that one
const WINDOWS = [0, 1, 2, 5, 6, 7].map((n) => (36 + 72 * n) / GRID), RAYS = { width: 36, height: 16, above: 3.75 }, LEAN = 0.42, DUST = 54;
const walls = new WeakMap();    // the pieces of a map -> the great wall among them, or null
let rays = null;

/** What comes in: a ray for each window, that thins out in steps as it goes down. */
function raysOf() {
    const wide = RAYS.width * GRID, high = RAYS.height * GRID, { canvas, ctx } = make(wide, high), image = ctx.createImageData(wide, high), top = 1.2 * GRID;
    for (let y = 0; y < high; y++) {
        for (let x = 0; x < wide; x++) {
            let k = 0;
            for (const window of WINDOWS) {
                const down = y - top, off = Math.abs(x - window * GRID - down * LEAN), half = 9 + down * 0.07;
                if (down >= 0 && off <= half) k = Math.max(k, (1 - down / (high - top)) * (off > half * 0.6 ? 0.55 : 1));
            }
            const steps = Math.floor(k * 6 + ((x + y) % 2) * 0.5) / 6 * 0.62;
            image.data.set([118 * steps, 146 * steps, 226 * steps, 255], (y * wide + x) * 4);
        }
    }
    ctx.putImageData(image, 0, 0);
    return canvas;
}

/** The engine, once the light is on: the moon in the room that has that wall, and the dust that turns in it. */
export function drawMoonlight(ctx, map, px, cameraX, cameraY, width, height, now) {
    const pieces = map.decorations;
    if (!pieces || map.mapKind !== "Interior") return;
    if (!walls.has(pieces)) walls.set(pieces, pieces.find((item) => item.definitionKey === GREAT_WALL) ?? null);
    const wall = walls.get(pieces);
    if (!wall) return;
    const left = wall.x, top = wall.y - RAYS.above, unit = px / GRID;
    if (left * px > cameraX + width || top * px > cameraY + height || (left + RAYS.width) * px < cameraX || (top + RAYS.height) * px < cameraY) return;
    rays ??= raysOf();
    ctx.save();
    ctx.globalCompositeOperation = "screen";
    lay(ctx, rays, left, top, px, cameraX, cameraY, width, height);
    ctx.globalCompositeOperation = "source-over";
    if (still.matches) now = 0;
    for (let n = 0; n < DUST; n++) {
        const down = (n * 0.618 + now / (30000 + n * 300)) % 1 * (RAYS.height * GRID - 40) + 20;
        const across = WINDOWS[n % WINDOWS.length] * GRID + down * LEAN + Math.sin(n * 2.4 + now / (4200 + n * 70)) * 9;
        if (across > RAYS.width * GRID) continue;
        ctx.fillStyle = `rgba(214, 226, 255, ${0.24 + 0.2 * Math.sin(n + now / 1100)})`;
        ctx.fillRect(left * px - cameraX + Math.round(across) * unit, top * px - cameraY + Math.round(down) * unit, unit, unit);
    }
    ctx.restore();
}
