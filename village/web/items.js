/*
 * Things: what lies about the village, what members hold and wear, and what
 * one sees of what they did with it.
 *
 * Nobody carries anything in Valour's village. Here the live server (live.py)
 * says what lies where, who has what on and what is in the ground, and the
 * engine asks this file, through rules of build.py, to draw it: what lies
 * about and what is planted among what stands, a ball that flies, what one
 * has on over their token, and how small they are. What one does with a thing
 * is said by items.py, and what it looks like while they do is acts.js. The
 * bag itself is bag.js.
 *
 * A thing is a tile of the artwork (items.py), drawn in its pixels wherever
 * it is. Without the artwork each is a disc of a colour of its own.
 *
 * Nothing here touches the page or the network. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { BOUNCE_MS, bloom, bounce, drawOnMap, drawOnMember, drawRise, dug, risen, roseOf, soaked, untilEaten } from "./acts.js";
import { isPlace } from "./bases.js";
import { shoved } from "./wind.js";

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
// How large a member is who ate a red mushroom, and how long they take to
// shrink and to grow again (ms)
const SMALL = 0.55, SHRINK_MS = 300;
// How far one sees at most, as the engine counts its zoom, and with binoculars
const NEAR = 0.5, FAR = 0.3;
// How high a ball flies, in tiles for each tile it goes, and how high it
// bounces where it lands. What one lays down barely does
const ARC = 0.22, BALL = 0.45, LAID = 0.12;
// How long a thing takes from a hand to the ground, and from there to a hand (ms)
const LAY_MS = 240, TAKE_MS = 200;
// At which distance of a fire or a fountain one is told what to do there, in
// tiles. The server allows a little more
const AT_HAND = 2;

// What turns over as it flies, and how high its middle is over its foot, in tiles
const SPINS = { basketball: 0.34 };

let grid = 16, hand = [0, 0], kinds = new Map(), picture = null;
let makes = {}, powers = {}, marks = {};
const lying = new Map();    // map id -> id -> { id, key, many, x, y }
const worn = new Map();     // user id -> { slot: key }
const ground = new Map();   // map id -> id -> { id, key, x, y, wet, since, soaked }: a flower that grows, or a hole (key: null), and since when
let buried = [];            // [map id, x, y]: only for whoever has the hat that shows it
let flights = [];           // { map, id, key, from, to, since, ms, high }: what was thrown, laid down or picked up, until it lies still
const small = new Map();    // user id -> { since, until }
let far = false;            // whether the player looks through binoculars
let wide = false;           // or sits in the cinema
let hint = null;            // what the player is told of the thing at hand: { key }, or null
let gained = null;          // { words, over, since }
const better = [];          // those drawn who just got better at something, and where: until drawRisen

const whole = (value) => Number.isInteger(value);

/** To be called with `items` of the scene, before the engine starts. */
export function knowThings(said) {
    grid = said?.tile ?? 16;
    hand = said?.hand ?? [0, 0];
    kinds = new Map((said?.kinds ?? []).map((kind) => [kind.key, kind]));
    makes = said?.makes ?? {};
    powers = said?.powers ?? {};
    marks = said?.marks ?? {};
}

/** The picture they are cut from, once it is there: the atlas. */
export function showThings(image) {
    picture = image;
}

/** What is known of a thing: { key, name, slot, right, low, at, hint, use: { do, label, at, held } or null }, or null. */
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

/** Where a thing is seen at that moment: on its way when a storm blows it, quick at first, then slower. */
function shown(heap, now) {
    const part = heap.slide ? (now - heap.slide.since) / heap.slide.ms : 1;
    if (part >= 1) return heap;
    const left = (1 - Math.max(0, part)) ** 2, [x, y] = heap.slide.from;
    return { ...heap, x: heap.x + (x - heap.x) * left, y: heap.y + (y - heap.y) * left };
}

/**
 * What changed of it: { map, put, gone, ms }. `who`: where whoever did it
 * stands, [x, y]: it goes from their hand to there, or back. `ms`: how long
 * those that lay somewhere else slide to there.
 */
export function lie({ map, put, gone, ms } = {}, who = null, now = performance.now()) {
    if (typeof map !== "string") return;
    if (!lying.has(map)) lying.set(map, new Map());
    const there = lying.get(map), taken = ({ key, x, y }) => who && fly({ map, id: null, key, from: [x, y], to: who, ms: TAKE_MS }, now);
    for (const id of Array.isArray(gone) ? gone : []) {
        if (there.has(id)) taken(shown(there.get(id), now));
        there.delete(id);
    }
    for (const heap of (Array.isArray(put) ? put : []).map(read).filter(Boolean)) {
        const before = there.get(heap.id);
        const slides = before && ms > 0 && ms < 5000, seen = slides && shown(before, now);
        there.set(heap.id, slides ? { ...heap, slide: { from: [seen.x, seen.y], since: now, ms } } : heap);
        if (!who) continue;
        if (before && before.many > heap.many) taken(heap);
        // On those that lie there already: they stay to be seen
        else fly({ map, id: before ? null : heap.id, key: heap.key, from: who, to: [heap.x, heap.y], ms: LAY_MS, high: LAID }, now);
    }
}

/** The heap of that id on that map, or null. */
export const heapOf = (map, id) => lying.get(map)?.get(id) ?? null;

/** Those that lie on a map, where they are seen: what was thrown is one of them once it lands. */
export function heapsOf(map, now = performance.now()) {
    const above = new Set(flights.filter((flight) => now < flight.since + flight.ms).map((flight) => flight.id));
    return [...(lying.get(map)?.values() ?? [])].filter((heap) => !above.has(heap.id)).map((heap) => shown(heap, now));
}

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

// --- what is in the ground, and in the air ---

/** All that is seen of the ground, map by map: { map: [[id, flower or null for a hole, x, y, watered]] }. */
export function growAll(maps) {
    ground.clear();
    for (const [map, entries] of Object.entries(maps ?? {})) grow({ map, put: entries }, -Infinity);
}

/** What changed of it: { map, put, gone }. It is seen to: a hole is dug, a flower comes up, drinks, and blooms. */
export function grow({ map, put, gone } = {}, now = performance.now()) {
    if (typeof map !== "string") return;
    if (!ground.has(map)) ground.set(map, new Map());
    const there = ground.get(map);
    for (const id of Array.isArray(gone) ? gone : []) {
        const was = there.get(id);
        if (was?.wet) bloom(map, was.key, was.x, was.y, now);
        there.delete(id);
    }
    for (const entry of Array.isArray(put) ? put : []) {
        if (!Array.isArray(entry)) continue;
        const [id, key, x, y, wet] = entry;
        if (typeof id === "string" && (key === null || kinds.has(key)) && isPlace(x) && isPlace(y)) {
            const was = there.get(id);
            there.set(id, { id, key, x, y, wet: !!wet, since: was?.since ?? now, soaked: was?.wet ? was.soaked : now });
        }
    }
}

/** What is seen of the ground of a map. */
export const groundOf = (map) => [...(ground.get(map)?.values() ?? [])];

/** Where things are buried, for whoever is told: [[map, x, y]]. */
export function showBuried(list) {
    buried = (Array.isArray(list) ? list : []).filter((entry) => Array.isArray(entry) && isPlace(entry[1]) && isPlace(entry[2]));
}

/** Something flies: { map, id: the heap it is once it landed, or null, key, from: [x, y], to: [x, y], ms, high: how it bounces then, in tiles }. */
export function fly({ map, id, key, from, to, ms, high = BALL } = {}, now = performance.now()) {
    flights = flights.filter((flight) => now < flight.since + flight.ms + BOUNCE_MS);
    if (!kinds.has(key) || ![from, to].every((at) => Array.isArray(at) && at.every(isPlace)) || !(ms > 0 && ms < 5000)) return;
    flights.push({ map, id, key, from, to, since: now, ms, high });
}

// --- what one feels ---

/** That member is small for so many seconds more, once they have eaten, or no longer with none. */
export function shrink(userId, seconds, now = performance.now()) {
    const id = String(userId), was = small.get(id);
    if (seconds > 0) small.set(id, { since: was && now < was.until ? was.since : now + untilEaten(id, now), until: now + seconds * 1000 });
    else if (was) was.until = Math.min(was.until, now);
}

/** The engine: how large it draws that member, 1 as ever. */
export function sizeOf(userId, now = performance.now()) {
    const feels = small.get(String(userId));
    if (!feels) return 1;
    const part = Math.min(1, (now - feels.since) / SHRINK_MS, (feels.until + SHRINK_MS - now) / SHRINK_MS);
    if (now >= feels.until + SHRINK_MS) small.delete(String(userId));
    return 1 - (1 - SMALL) * Math.max(0, part);
}

/** Whether what the player holds shows more of the map. */
export function lookFar(on) {
    far = on;
}

/** Whether the player sits in the cinema, whose screen is to be seen whole on a phone too (film.js). */
export function lookWide(on) {
    wide = on;
}

/** The engine: how small it may draw the map. */
export function leastZoom() {
    return far || wide ? FAR : NEAR;
}

// --- what one does with a thing ---

/** What two things one has make: the thing, or null. `part` is the one looked at. */
export function madeOf(part, bag, on = {}) {
    const has = (key) => bag.has(key) || on.hand === key;
    return Object.keys(makes).find((key) => makes[key].includes(part) && makes[key].every(has)) ?? null;
}

const nearest = (pieces, starts, x, y) => {
    const outside = (at, from, size) => Math.max(from - at, at - (from + size - 1), 0);
    return pieces.filter((piece) => meant(piece, starts))
        .map((piece) => ({ piece, far: outside(x, piece.x, piece.width) + outside(y, piece.y, piece.height) }))
        .filter((there) => there.far <= AT_HAND).sort((a, b) => a.far - b.far)[0]?.piece ?? null;
};
// Of the racks of rods members put anywhere, none is by the pond but the one the forest was made with
const RACK = "forest.fishing";
const meant = (piece, starts) => starts.some((start) => piece.definitionKey.startsWith(start)) && (piece.rooted || !piece.definitionKey.startsWith(RACK));

/** The words of the button: a chef grills two. */
function labelOf(use, key, bag, on) {
    const many = (bag.get(key) ?? 0) + (on.hand === key ? 1 : 0);
    return use.do === "grill" && powers[on.head] === "grill" && many > 1 ? "Grill two fish" : use.label;
}

/**
 * What the player does with what is in their hand, where they stand: { key,
 * label, piece }, or null. `pieces`: the furniture of the map.
 */
export function deedInHand(bag, on, pieces, x, y) {
    const use = kinds.get(on.hand)?.use;
    if (!use) return null;
    const piece = use.at.length ? nearest(pieces, use.at, x, y) : null;
    return use.at.length && !piece ? null : { key: on.hand, label: labelOf(use, on.hand, bag, on), piece };
}

/**
 * What the player does at a piece they click on with what they carry: { key,
 * label, hold: it goes in the hand first }, { label, not: why it is not done },
 * or null when nothing of it is for that piece. What they hold comes first. A
 * bucket in the bag does not take the place of what one does at a fountain.
 */
export function deedAt(piece, bag, on) {
    const rack = piece.definitionKey.startsWith(RACK);
    for (const key of new Set([on.hand, ...bag.keys()])) {
        const use = kinds.get(key)?.use;
        if (!use || !meant(piece, use.at) || (use.do === "fill" && on.hand !== key)) continue;
        return { key, label: labelOf(use, key, bag, on), hold: use.held && on.hand !== key };
    }
    if (!rack) return null;
    return { label: "Fish", not: piece.rooted ? "You need a fishing rod: a stick and a rope make one." : "No fish here: there is a pond in the forest." };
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

/** A mark on the ground (items.py, MARKS), as a thing is drawn. `tall`: how high it stands on its foot, of its height. */
function drawMark(ctx, name, left, bottom, size, tall = 1) {
    const at = marks["mark." + name];
    if (picture && at) {
        ctx.drawImage(picture, at[0] * grid, at[1] * grid, grid, grid, Math.round(left), Math.round(bottom - size * tall), size, size * tall);
        return;
    }
    ctx.beginPath();
    ctx.arc(left + size / 2, bottom - size * 0.25, size * 0.2, 0, Math.PI * 2);
    ctx.fillStyle = { hole: "#432d2b", sprout: "#9ad86a", wet: "#3a7d44", buried: "#e2453c" }[name];
    ctx.fill();
}

/** Which way the nearest thing buried is, on a ring around the player, and how many tiles away. */
function drawWay(ctx, [, x, y], px, centerX, centerY, player, words) {
    const across = x - player.renderX, down = y - player.renderY, angle = Math.atan2(down, across), ring = px * 1.3;
    ctx.save();
    ctx.translate(centerX + Math.cos(angle) * ring, centerY + Math.sin(angle) * ring);
    ctx.rotate(angle);
    ctx.beginPath();
    ctx.moveTo(px * 0.2, 0);
    ctx.lineTo(-px * 0.12, -px * 0.16);
    ctx.lineTo(-px * 0.12, px * 0.16);
    ctx.fillStyle = "#e2453c";
    ctx.strokeStyle = HAND_LINE;
    ctx.lineWidth = Math.max(1.5, px * 0.05);
    ctx.lineJoin = "round";
    ctx.closePath();
    ctx.stroke();
    ctx.fill();
    ctx.restore();
    write(ctx, String(Math.round(Math.hypot(across, down))), centerX + Math.cos(angle) * (ring + px * 0.55), centerY + Math.sin(angle) * (ring + px * 0.55), words);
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
    const on = worn.get(String(userId)) ?? {}, pixel = px / grid, rose = roseOf(userId);
    if (rose) better.push({ ctx, rose, px, pixel, centerX, centerY });
    const wear = (slot) => {
        if (!on[slot]) return;
        const { right, low } = kinds.get(on[slot]);
        drawThing(ctx, on[slot], centerX + right * pixel - px / 2, centerY + low * pixel, px);
    };
    const show = ([x, y]) => drawHand(ctx, centerX + x * pixel, centerY + y * pixel, pixel, ring);
    // While they do something their hand moves, and what it holds with it, about where they hold it
    const hold = (hands, key, { turn = 0, eaten = 0, about = null }, pen) => {
        const kind = kinds.get(key);
        if (kind) pen.thing(key, ...hands[0], { turn, eaten, about: about ?? [hand[0] - kind.right + grid / 2, kind.low - hand[1]] });
        hands.forEach(show);
    };
    wear("face");
    wear("head");
    if (drawOnMember(ctx, userId, pixel, centerX, centerY, { on: on.hand ?? null, hand, draw: drawThing, hold })) return;
    wear("hand");
    if (on.hand) show(hand);
}

/**
 * The engine, once the night is over the map: what those it has just drawn
 * got better at, over their head and the hat on it. Under the night these
 * words would be as dark as it is.
 */
export function drawRisen(ctx) {
    for (const { rose, px, pixel, centerX, centerY } of better.splice(0).filter((one) => one.ctx === ctx)) {
        drawRise(ctx, pixel, centerX, centerY, rose.t);
        ctx.save();
        ctx.globalAlpha = rose.alpha;
        write(ctx, rose.words, centerX, centerY - px * (0.8 + 0.35 * rose.up), Math.max(9, Math.round(px * 0.26)), "#ffd84a");
        ctx.restore();
    }
}

/** Words as the engine writes the names of the members. */
function write(ctx, words, x, y, size, colour = "#ffffff") {
    ctx.font = `600 ${size}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineWidth = Math.max(2, size * 0.3);
    ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(0, 0, 0, 0.72)";
    ctx.strokeText(words, x, y);
    ctx.fillStyle = colour;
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

/** Said over the player's head for a moment, in so many ms. `over`: over the thing itself, which is then held up there. */
export function sayGained(words, wait = 0, over = false) {
    gained = { words, over, since: performance.now() + wait };
}

/**
 * The engine, at each drawing of what stands on a map: what lies there is
 * added to it, in its order, then what the player is told of it. `player` is
 * the engine's own: renderX and renderY, where they are drawn. `outside`:
 * whether the wind reaches them.
 */
export function layThings(drawables, ctx, map, px, cameraX, cameraY, width, height, player, outside = false) {
    const words = Math.max(9, Math.round(px * 0.26)), now = performance.now();
    const seen = (left, bottom) => !(left > width || left + px < 0 || bottom < 0 || bottom - px > height);
    // Flat on the ground, under all that stands
    const flat = (name, x, y, much = 1) => {
        const left = x * px - cameraX, bottom = (y + 1) * px - cameraY, less = px * (1 - much);
        if (much && seen(left, bottom)) drawables.push({ sort: -1, draw: () => drawMark(ctx, name, left + less / 2, bottom - less / 4, px * much) });
        return seen(left, bottom);
    };
    for (const { key, x, y, wet, since, soaked: when } of ground.get(map)?.values() ?? []) {
        const left = x * px - cameraX, bottom = (y + BOTTOM) * px - cameraY, drunk = wet && soaked(now - when);
        const tall = risen(now - since) * (drunk ? 1 + 0.25 * bounce(now - when - 520) : 1);
        if (key === null) flat("hole", x, y, dug(now - since));
        else if (tall && seen(left, bottom)) drawables.push({ sort: y + DEPTH, draw: () => drawMark(ctx, drunk ? "wet" : "sprout", left, bottom, px, tall) });
    }
    const here = buried.filter((entry) => entry[0] === map);
    const inSight = here.filter(([, x, y]) => flat("buried", x, y)).length;
    for (const { key, from, to, since, ms } of flights.filter((flight) => flight.map === map && now < flight.since + flight.ms)) {
        const part = Math.max(0, now - since) / ms, x = from[0] + (to[0] - from[0]) * part, y = from[1] + (to[1] - from[1]) * part;
        const high = Math.sin(part * Math.PI) * Math.hypot(to[0] - from[0], to[1] - from[1]) * ARC + 0.3 * (1 - part);
        const left = x * px - cameraX, bottom = (y + BOTTOM) * px - cameraY;
        drawables.push({
            sort: y + 1.05,
            draw() {
                ctx.save();
                ctx.beginPath();
                ctx.ellipse(left + px / 2, bottom - px * 0.02, px * 0.2, px * 0.06, 0, 0, Math.PI * 2);
                ctx.fillStyle = "rgba(0, 0, 0, 0.24)";
                ctx.fill();
                if (key in SPINS) {
                    // By quarters: turned less, its pixels would no longer be those of the artwork
                    ctx.translate(Math.round(left + px / 2), Math.round(bottom - (high + SPINS[key]) * px));
                    ctx.rotate(Math.floor(part * 8) * Math.PI / 2 * (to[0] < from[0] ? -1 : 1));
                    drawThing(ctx, key, -px / 2, SPINS[key] * px, px);
                } else {
                    drawThing(ctx, key, left, bottom - high * px, px);
                }
                ctx.restore();
            },
        });
    }
    drawOnMap(drawables, ctx, map, px, cameraX, cameraY, { draw: drawThing, sizeOf }, now);
    for (const heap of heapsOf(map, now)) {
        const left = heap.x * px - cameraX + (outside ? shoved(now, heap.x, heap.y) * px / grid : 0), bottom = (heap.y + BOTTOM) * px - cameraY;
        const landed = flights.find((flight) => flight.id === heap.id), up = landed ? landed.high * bounce(now - landed.since - landed.ms) * px : 0;
        if (!seen(left, bottom)) continue;
        drawables.push({
            sort: heap.y + DEPTH,
            draw() {
                ctx.save();
                ctx.beginPath();
                ctx.ellipse(left + px / 2, bottom - px * 0.02, px * 0.26, px * 0.08, 0, 0, Math.PI * 2);
                ctx.fillStyle = "rgba(0, 0, 0, 0.24)";
                ctx.fill();
                drawThing(ctx, heap.key, left, bottom - up, px);
                if (heap.many > 1) write(ctx, "×" + heap.many, left + px * 0.86, bottom - px * 0.06, words);
                ctx.restore();
            },
        });
    }
    if (!player) return;
    if (here.length && !inSight) {
        const away = ([, x, y]) => Math.hypot(x - player.renderX, y - player.renderY);
        const next = here.reduce((best, entry) => (away(entry) < away(best) ? entry : best));
        drawables.push({
            sort: Number.MAX_VALUE,
            draw: () => drawWay(ctx, next, px, (player.renderX + MIDDLE_X) * px - cameraX, (player.renderY + MIDDLE_Y) * px - cameraY, player, words),
        });
    }
    const near = hint && !player.moving ? heapNear(map, player.renderX, player.renderY) : null;
    const since = gained ? now - gained.since : Infinity;
    if (since >= GAINED_MS) gained = null;
    if (!near && !(since >= 0 && gained)) return;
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
            if (gained && since >= 0) {
                ctx.globalAlpha = Math.min(1, (GAINED_MS - since) / 400);
                write(ctx, gained.words, (player.renderX + MIDDLE_X) * px - cameraX,
                    (player.renderY + MIDDLE_Y) * px - cameraY - px * (gained.over ? 1.9 : 0.75) - px * 0.5 * since / GAINED_MS, words);
            }
            ctx.restore();
        },
    });
}
