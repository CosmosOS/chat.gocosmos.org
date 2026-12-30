/*
 * What the pieces of furniture stand on, for the engine and for the page.
 *
 * Valour's village goes by whole tiles: one steps from tile to tile, a piece
 * blocks its tiles and is placed on them. Here a place, of a member or of a
 * piece, is by quarters of a tile, and a piece blocks its base alone: the
 * trunk of a tree, the feet of a table (scene.py, BASES). The engine asks
 * this file, through rules of build.py, what blocks, where what one holds
 * goes and whether it may, and at which depth a piece is drawn.
 *
 * The live server decides by the same rules (live.py, Furniture.refused).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { inThicket } from "./forest.js";

const QUARTERS = 4;
// The box a member stands on, in tiles from their place: scene.py's FEET
const FEET = { x: 0.25, y: 0.25, width: 0.5, height: 0.5 };
// How far under their feet the place of a member ends: they are drawn at that depth
const UNDER = 1 - FEET.y - FEET.height;

// The depth, in the scene, of what moves and lies on the ground: the floating
// stones of the castle (castle.py, FLAT). Under whoever walks there
const FLAT = 2;

const pieces = new Map();   // key -> what the catalog says of it

/** To be called with the catalog of the scene, before the engine starts. */
export function knowBases(catalog) {
    pieces.clear();
    for (const item of catalog ?? []) pieces.set(item.key, item);
}

const overlap = (a, b) => a.x < b.x + b.width && a.x + a.width > b.x && a.y < b.y + b.height && a.y + a.height > b.y;
const holds = (rect, inner) => inner.x >= rect.x && inner.y >= rect.y
    && inner.x + inner.width <= rect.x + rect.width && inner.y + inner.height <= rect.y + rect.height;

/** Whether that is a place: a number of tiles, by quarters. */
export const isPlace = (value) => typeof value === "number" && Number.isInteger(value * QUARTERS);

/** What is under the feet of a member at that place, in tiles. */
export function feetAt(x, y) {
    return { ...FEET, x: x + FEET.x, y: y + FEET.y };
}

/** The tile a member at that place is on: the one under the middle of their feet. */
export function tileAt(x, y) {
    return { x: Math.floor(x + FEET.x + FEET.width / 2), y: Math.floor(y + FEET.y + FEET.height / 2) };
}

/** What a piece of that key stands on there, as boxes in tiles: its base, or its whole ground when it has none. */
export function basesAt(key, x, y, width, height) {
    return pieces.get(key)?.base?.map(([left, top, across, down]) => ({
        x: x + left / QUARTERS, y: y + top / QUARTERS, width: across / QUARTERS, height: down / QUARTERS,
    })) ?? [{ x, y, width, height }];
}

/** The same of a piece, a wall or a building of the map. */
export function basesOf(item) {
    return basesAt(item.definitionKey, item.x, item.y, item.width, item.height);
}

/** The boxes of a piece that blocks, or null for what has no base: a wall, a building. */
export function blockedBy(item) {
    return pieces.get(item.definitionKey)?.base ? basesOf(item) : null;
}

/** The depth a piece that stands is drawn at: a member whose feet are under its base is in front of it. */
export function depthOf(item) {
    if (item.zIndex === FLAT) return item.y - 1;
    if (!pieces.get(item.definitionKey)?.base) return item.y + item.height;
    return Math.max(...basesOf(item).map((box) => box.y + box.height)) + UNDER;
}

/** The desks and tables of a map that hold that piece. */
export function holdersOf(map, item) {
    return (map.decorations ?? []).filter((other) => other.zIndex === 0 && pieces.get(other.definitionKey)?.supportsItems && holds(other, item));
}

/**
 * Where what one holds goes when the pointer is there, in tiles: a piece by
 * quarters, held by the middle of its base. The pointer itself for a tool
 * that picks a piece, and null for what goes by tiles, a house or a stroke.
 */
export function heldAt({ tool, definition, movingObject }, strokes, x, y) {
    if (strokes || definition?.house) return null;
    if (!definition || !(tool === "Furnish" || (tool === "Move" && movingObject))) return { x, y };
    const boxes = basesAt(definition.key, 0, 0, definition.footprintWidth ?? 1, definition.footprintHeight ?? 1);
    const middle = (from, size) => (Math.min(...boxes.map((box) => box[from])) + Math.max(...boxes.map((box) => box[from] + box[size]))) / 2;
    const near = (value) => Math.round(value * QUARTERS) / QUARTERS;
    return { x: near(x - middle("x", "width")), y: near(y - middle("y", "height")) };
}

/**
 * Whether what one holds, a piece or a wall, may go there as far as the page
 * knows, or null for another tool. `people`: who is on the map, the player
 * too. `editable`: whether one may furnish that box of the map.
 */
export function pieceFits(map, { tool, definition, movingObject }, x, y, width, height, people, editable) {
    if (tool === "Paint" || tool === "Erase") return null;
    const wall = tool === "Walls", layer = wall ? "Furniture" : definition?.placementLayer ?? "Furniture";
    const boxes = wall ? [{ x, y, width, height }] : basesAt(definition?.key, x, y, width, height);
    const on = (box) => boxes.some((own) => overlap(own, box));
    if (boxes.some((box) => box.x < 0 || box.y < 0 || box.x + box.width > map.width || box.y + box.height > map.height)) return false;
    if (!boxes.every(editable) || (map.plots ?? []).some((plot) => plot.forSale && on(plot))) return false;
    if (map.spawnTile && on({ ...map.spawnTile, width: 1, height: 1 })) return false;
    // What goes on a desk is where the desk may be
    if (layer !== "Surface" && ((map.buildings ?? []).some(on) || boxes.some((box) => inThicket(map, box.x, box.y, box.width, box.height)))) return false;
    // Nor on what the world has that is no furniture: the red carpet of the
    // cinema, and its stage, where no rug goes under it either
    if (layer !== "Surface" && ((map.groundTiles ?? []).some((item) => item.zIndex > -100 && item.zIndex < -10 && on(item))
        || (map.decorations ?? []).some((item) => !pieces.has(item.definitionKey) && !String(item.definitionKey).startsWith("wall:") && on(item)))) return false;
    if ((wall || definition?.blocksMovement) && people.some((person) => on(feetAt(person.tileX, person.tileY)))) return false;
    if (layer === "Floor") return !(map.groundTiles ?? []).some((item) => item.zIndex === -10 && item.id !== movingObject?.id && on(item));
    for (const item of map.decorations ?? []) {
        if (item.id === movingObject?.id) continue;
        // One paints over a wall to change its style
        if (wall && String(item.definitionKey).startsWith("wall:")) continue;
        // What stands is in the way of what stands, what is on a desk of what is on it too
        if ((item.zIndex === 5) === (layer === "Surface") && basesOf(item).some(on)) return false;
    }
    return layer !== "Surface" || holdersOf(map, { x, y, width, height }).length > 0;
}
