/*
 * Things: what lies about the village, and what members hold and wear.
 *
 * Nobody carries anything in Valour's village. Here the live server (live.py)
 * says what lies where and who has what on, and the engine asks this file,
 * through rules of build.py, to draw both: what lies about among what stands,
 * and what one has on over their token. The bag itself is bag.js.
 *
 * A thing is a tile of the artwork (items.py), drawn in its pixels wherever
 * it is. Without the artwork each is a disc of a colour of its own.
 *
 * Nothing here touches the page or the network. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { isPlace } from "./bases.js";

/** Where one has a thing on, in the order they are drawn, and what that is called. */
export const SLOTS = { face: "Face", head: "Head", hand: "Hand" };
/** From how far one picks a thing up, in tiles across and down together. The server allows a little more. */
export const REACH = 1.25;

// As the engine draws a member (drawCharacter): the middle of the token in its tile
const MIDDLE_X = 0.5, MIDDLE_Y = 0.35;
// Where the bottom of a thing that lies is, in its tile, and the depth it is
// drawn at: just before whoever stands at the same place
const BOTTOM = 0.85, DEPTH = 0.9;
// A member's hand: how large, and the outline around it, in pixels of the artwork
const HAND = 1.75, HAND_EDGE = 0.45, HAND_LINE = "#3a3a50";
// How long what one just picked up is said over their head (ms)
const GAINED_MS = 1400;

let grid = 16, hand = [0, 0], kinds = new Map(), picture = null;
const lying = new Map();    // map id -> id -> { id, key, many, x, y }
const worn = new Map();     // user id -> { slot: key }
let hint = null;            // what the player is told of the thing at hand: { key }, or null
let gained = null;          // { words, since }

const whole = (value) => Number.isInteger(value);

/** To be called with `items` of the scene, before the engine starts. */
export function knowThings(said) {
    grid = said?.tile ?? 16;
    hand = said?.hand ?? [0, 0];
    kinds = new Map((said?.kinds ?? []).map((kind) => [kind.key, kind]));
}

/** The picture they are cut from, once it is there: the atlas. */
export function showThings(image) {
    picture = image;
}

/** What is known of a thing: { key, name, slot, right, low, at }, or null. */
export const kindOf = (key) => kinds.get(key) ?? null;

// --- what lies about ---

function read(entry) {
    if (!Array.isArray(entry)) return null;
    const [id, key, many, x, y] = entry;
    return typeof id === "string" && kinds.has(key) && whole(many) && many > 0 && isPlace(x) && isPlace(y) ? { id, key, many, x, y } : null;
}

/** All that lies about, map by map, over whatever is shown: { map: [[id, key, many, x, y]] }. */
export function lieAll(maps) {
    lying.clear();
    for (const [map, entries] of Object.entries(maps ?? {})) lie({ map, put: entries });
}

/** What changed of it: { map, put, gone }. */
export function lie({ map, put, gone } = {}) {
    if (typeof map !== "string") return;
    if (!lying.has(map)) lying.set(map, new Map());
    const there = lying.get(map);
    for (const id of Array.isArray(gone) ? gone : []) there.delete(id);
    for (const heap of (Array.isArray(put) ? put : []).map(read).filter(Boolean)) there.set(heap.id, heap);
}

/** The heap of that id on that map, or null. */
export const heapOf = (map, id) => lying.get(map)?.get(id) ?? null;

/** Those that lie on a map. */
export const heapsOf = (map) => [...(lying.get(map)?.values() ?? [])];

const away = (heap, x, y) => Math.abs(heap.x - x) + Math.abs(heap.y - y);

/** The one a member at that place would pick up, the nearest, or null. */
export function heapNear(map, x, y, reach = REACH) {
    let best = null;
    for (const heap of heapsOf(map)) {
        const far = away(heap, x, y);
        if (far <= reach && far < (best?.far ?? Infinity)) best = { far, heap };
    }
    return best?.heap ?? null;
}

/** The one drawn at that point of the map, in tiles: of two, the one whose middle is nearer. */
export function heapAt(map, x, y) {
    const middle = (heap) => Math.hypot(heap.x + 0.5 - x, heap.y + BOTTOM - 0.35 - y);
    return heapsOf(map)
        .filter((heap) => x >= heap.x && x <= heap.x + 1 && y >= heap.y + BOTTOM - 1 && y <= heap.y + BOTTOM)
        .sort((a, b) => middle(a) - middle(b))[0] ?? null;
}

// --- what one has on ---

/** What a message says somebody has on, as { slot: key }: only what there is. */
export function onOf(said) {
    if (!said || typeof said !== "object") return {};
    return Object.fromEntries(Object.keys(SLOTS).filter((slot) => kinds.get(said[slot])?.slot === slot).map((slot) => [slot, said[slot]]));
}

/** That member has these on now, or nothing. */
export function dress(userId, on) {
    const known = onOf(on);
    if (Object.keys(known).length) worn.set(String(userId), known);
    else worn.delete(String(userId));
}

/** Forgets everyone but those: they left the map. */
export function onlyDressed(userIds) {
    const kept = new Set([...userIds].map(String));
    for (const id of [...worn.keys()]) if (!kept.has(id)) worn.delete(id);
}

/** What that member has on. */
export const wornBy = (userId) => ({ ...worn.get(String(userId)) });

// --- drawing ---

/** A colour that is always the same for the same thing. */
function colour(key) {
    let sum = 7;
    for (const letter of key) sum = (sum * 31 + letter.codePointAt(0)) % 360;
    return `hsl(${sum} 60% 55%)`;
}

/** A thing in a square of `size` pixels, whose left and bottom these are. */
export function drawThing(ctx, key, left, bottom, size) {
    const at = kinds.get(key)?.at;
    if (picture && at) {
        ctx.drawImage(picture, at[0] * grid, at[1] * grid, grid, grid, Math.round(left), Math.round(bottom - size), size, size);
        return;
    }
    ctx.beginPath();
    ctx.arc(left + size / 2, bottom - size * 0.3, size * 0.25, 0, Math.PI * 2);
    ctx.fillStyle = colour(key);
    ctx.fill();
}

/** The hand of a member, on what it holds. */
function drawHand(ctx, x, y, pixel, colour) {
    for (const [radius, filled] of [[HAND + HAND_EDGE, HAND_LINE], [HAND, colour]]) {
        ctx.beginPath();
        ctx.arc(x, y, radius * pixel, 0, Math.PI * 2);
        ctx.fillStyle = filled;
        ctx.fill();
    }
}

/**
 * The engine, for each member it draws: what they have on, over their token,
 * whose middle this is and whose ring is of that colour. Where each thing is
 * on them is said by items.py.
 */
export function drawWorn(ctx, userId, px, centerX, centerY, ring) {
    const on = worn.get(String(userId));
    if (!on) return;
    const pixel = px / grid;
    for (const slot of Object.keys(SLOTS)) {
        if (!on[slot]) continue;
        const { right, low } = kinds.get(on[slot]);
        drawThing(ctx, on[slot], centerX + right * pixel - px / 2, centerY + low * pixel, px);
    }
    if (on.hand) drawHand(ctx, centerX + hand[0] * pixel, centerY + hand[1] * pixel, pixel, ring);
}

/** Words as the engine writes the names of the members. */
function write(ctx, words, x, y, size) {
    ctx.font = `600 ${size}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineWidth = Math.max(2, size * 0.3);
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(0, 0, 0, 0.72)";
    ctx.strokeText(words, x, y);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(words, x, y);
}

/** The key that picks it up, as the page draws its own. */
function writeKey(ctx, key, x, y, size) {
    const side = Math.round(size * 1.5);
    ctx.fillStyle = "#4f3a3e";
    ctx.fillRect(Math.round(x - side / 2), Math.round(y - side / 2) + 2, side, side);
    ctx.fillStyle = "#d0be9c";
    ctx.fillRect(Math.round(x - side / 2), Math.round(y - side / 2), side, side);
    ctx.fillStyle = "#3a3a50";
    ctx.font = `600 ${size}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(key, x, y + 1);
}

/** Whether the player is told what is at hand, and by which key they pick it up: "" where there are no keys, null for not at all. */
export function offerThings(key) {
    hint = key === null ? null : { key };
}

/** Said over the player's head for a moment. */
export function sayGained(words) {
    gained = { words, since: performance.now() };
}

/**
 * The engine, at each drawing of what stands on a map: what lies there is
 * added to it, in its order, then what the player is told of it. `player` is
 * the engine's own: renderX and renderY, where they are drawn.
 */
export function layThings(drawables, ctx, map, px, cameraX, cameraY, width, height, player) {
    const words = Math.max(9, Math.round(px * 0.26));
    for (const heap of lying.get(map)?.values() ?? []) {
        const left = heap.x * px - cameraX, bottom = (heap.y + BOTTOM) * px - cameraY;
        if (left > width || left + px < 0 || bottom < 0 || bottom - px > height) continue;
        drawables.push({
            sort: heap.y + DEPTH,
            draw() {
                ctx.save();
                ctx.beginPath();
                ctx.ellipse(left + px / 2, bottom - px * 0.02, px * 0.26, px * 0.08, 0, 0, Math.PI * 2);
                ctx.fillStyle = "rgba(0, 0, 0, 0.24)";
                ctx.fill();
                drawThing(ctx, heap.key, left, bottom, px);
                if (heap.many > 1) write(ctx, "×" + heap.many, left + px * 0.86, bottom - px * 0.06, words);
                ctx.restore();
            },
        });
    }
    if (!player) return;
    const near = hint && !player.moving ? heapNear(map, player.renderX, player.renderY) : null;
    const since = gained ? performance.now() - gained.since : Infinity;
    if (since >= GAINED_MS) gained = null;
    if (!near && !gained) return;
    drawables.push({
        // Over all that stands
        sort: Number.MAX_VALUE,
        draw() {
            ctx.save();
            if (near) {
                // On the side of it the player is not
                const under = near.y > player.renderY;
                const x = (near.x + 0.5) * px - cameraX, y = (near.y + BOTTOM + (under ? 0 : -1)) * px - cameraY + (under ? 1 : -1) * words;
                const name = kinds.get(near.key).name + (near.many > 1 ? " ×" + near.many : "");
                write(ctx, name, x, y, words);
                if (hint.key) writeKey(ctx, hint.key, x - ctx.measureText(name).width / 2 - words * 1.4, y, words);
            }
            if (gained) {
                ctx.globalAlpha = Math.min(1, (GAINED_MS - since) / 400);
                write(ctx, gained.words, (player.renderX + MIDDLE_X) * px - cameraX,
                    (player.renderY + MIDDLE_Y - 0.75) * px - cameraY - px * 0.5 * since / GAINED_MS, words);
            }
            ctx.restore();
        },
    });
}
