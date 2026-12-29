/*
 * The animals of the village: where each one is, what it does, and how it is
 * drawn.
 *
 * Valour's village has none. What there are, where they live and what they
 * need is said by animals.py and its fauna/. Where one is follows from the
 * time: the live server works it out by the same rules (live.py, Animals), so
 * everybody sees it at the same place and nothing is sent. The server only
 * says what members changed of that, as `acts`: one that fled, one that comes
 * for what somebody holds, one that eats, one that walks home after that.
 *
 * A kind of animal may have a script of its own, fauna-<kind>.js, for what
 * its pictures do not show. It exports what it needs of:
 *
 *     place(state, one, now)            changes where and how it is drawn: state.x, y, high (tiles), pose, way, alpha,
 *                                       frame (the one shown, or it goes through all). Without a pose it is not seen
 *     under(pen, state, one, now)       draws before its picture
 *     over(pen, state, one, now)        draws after it
 *     tended(pen, state, one, deed, since)   the same as over, for `lasts` ms after somebody did something with it:
 *     lasts                             deed is { do, key, got, id }, since in ms. Without it, hearts
 *
 * `pen.dot(x, y, w, h, colour, alpha)` fills pixels of the artwork, (0, 0)
 * being the middle of its foot, y downward.
 *
 * Nothing here touches the page or the network. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { DAY_MS, FAIR, SPELL_MS, chance, weatherOf } from "./sky.js";

const DAY = DAY_MS / 1000, SPELL = SPELL_MS / 1000;
// How long one that finds its way stays where it was called, for the server to say where it goes next (live.py)
const STANDS = 2;
// Where the foot of an animal is, in its tile, and the depth it is drawn at: as what lies about (items.js)
const FOOT = 0.85, DEPTH = 0.92;
const HEARTS_MS = 1500, HEART = ["#e2453c", "#ff9a80"];

let grid = 16, kinds = {}, poses = {}, picture = null;
let every = new Map(), byMap = new Map();
let mine = {};                          // animal -> how many meals the player gave it
let acts = {}, fed = {}, ahead = 0;     // ahead: how far the server's clock is from the page's, in seconds
const scripts = {};                     // kind -> what its fauna-<kind>.js exports
const drawnAt = new Map();              // animal -> [left, top, width, height] on the canvas, as last drawn
const deeds = new Map();                // animal -> { do, key, got, id, since }: what was last done with it

/** The frames of a picture drawn in fauna/, letter by letter, as strokes of one ink: [[x, y, long, colour]]. */
function strokesOf({ frames, inks }) {
    return frames.map((rows) => rows.flatMap((row, y) => [...row.matchAll(/([^.])\1*/g)].map((run) => [run.index, y, run[0].length, "#" + inks[run[1]]])));
}

/** To be called with `animals` of the scene, before the engine starts. */
export function knowAnimals(said) {
    grid = said?.tile ?? 16;
    kinds = said?.kinds ?? {};
    poses = Object.fromEntries(Object.entries(said?.poses ?? {}).map(([name, pose]) => [name, pose.frames ? { ...pose, strokes: strokesOf(pose) } : pose]));
    every = new Map((said?.animals ?? []).map((one) => [one.id, one]));
    byMap = new Map();
    for (const one of every.values()) byMap.set(one.map, [...(byMap.get(one.map) ?? []), one]);
}

/** Loads the script of each kind there is. One that does not load leaves its pictures. */
export async function loadFauna(from = (kind) => import(`./fauna-${kind}.js`)) {
    await Promise.all(Object.keys(kinds).map(async (kind) => {
        try {
            scripts[kind] = await from(kind);
        } catch (error) {
            console.warn("village: fauna-" + kind + ".js:", error);
        }
    }));
}

/** The picture they are cut from, once it is there: the atlas. */
export function showAnimals(image) {
    picture = image;
}

/** What the live server says they do: { now, map, acts, fed }, of every map without `map`. */
export function tellAnimals(said, page = Date.now() / 1000) {
    if (!said || typeof said !== "object") return;
    if (Number.isFinite(said.now)) ahead = said.now - page;
    const others = (some) => Object.fromEntries(Object.entries(some).filter(([id]) => said.map !== undefined && every.get(id)?.map !== said.map));
    if (said.acts) acts = { ...others(acts), ...said.acts };
    if (said.fed) fed = { ...others(fed), ...said.fed };
    if (said.mine) mine = said.mine;
}

/** Whether it minds the player: they did not feed it often enough yet. */
export const isWary = (one) => kinds[one.kind].trust > (mine[one.id] ?? 0);

/** Somebody did something with one: it is seen. */
export function tendedAnimal({ animal, ...deed }, now = performance.now()) {
    if (every.has(animal)) deeds.set(animal, { ...deed, since: now });
}

export const clock = () => Date.now() / 1000 + ahead;
export const animalOf = (id) => every.get(id) ?? null;
export const kindOf = (one) => kinds[one.kind];

// --- where it is: the same rules as live.py, Animals, line by line ---

function needAt(kind, at) {
    const hour = at % DAY / DAY * 24;
    const fair = weatherOf(Math.floor(at / SPELL)) === FAIR;
    if (kind.hours && (fair || kind.rain !== "wakes")) {
        const [first, last] = kind.hours;
        if (!(first <= last ? first <= hour && hour < last : hour >= first || hour < last)) return "sleep";
    }
    return kind.rain === (fair ? "out" : "in") ? "shelter" : null;
}

function settled(one, kind, n) {
    const why = needAt(kind, n * kind.slot - one.seed % kind.slot);
    if (why) return [one.home, why];
    let last = 0;
    while (last < 8 && !(chance(n - last, one.seed) < kind.roams)) last++;
    const drawn = chance(n - last, one.seed + 1), { spots } = one;
    if (kind.line) return [between(spots[0], spots[1], drawn), "rest"];
    return [spots[Math.floor(drawn * spots.length)], "rest"];
}

const far = (a, b) => Math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]));
const between = (a, b, k) => a.map((value, n) => value + (b[n] - value) * k);

/** How long the way through those points is, in tiles. */
const long = (points) => points.slice(1).reduce((sum, point, n) => sum + far(points[n], point), 0);

/** The place that far along it, from 0 to 1, and the leg of it one is on. */
function along(points, k) {
    let left = k * long(points);
    for (let n = 1; n < points.length; n++) {
        const from = points[n - 1], to = points[n], leg = far(from, to);
        if (left < leg) return { at: between(from, to, left / leg), from, to };
        left -= leg;
    }
    return { at: points.at(-1), from: points.at(-2), to: points.at(-1) };
}

/** From one of its places to another, by those where it turns. */
function wayFrom(one, from, to) {
    if (!one.turns) return [from, to];
    const places = [...one.spots, one.home], number = (place) => places.findIndex((other) => !far(other, place));
    const a = number(from), b = number(to);
    return [from, ...(one.turns[`${a}-${b}`] ?? [...(one.turns[`${b}-${a}`] ?? [])].reverse()), to];
}

/** Where it is when nobody troubles it, at a moment in seconds: { at: [x, y, high], doing, from, to, part }. */
export function lifeAt(one, at) {
    const kind = kinds[one.kind], { slot } = kind, since = at + one.seed % slot, n = Math.floor(since / slot);
    const [from] = settled(one, kind, n - 1), [to, why] = settled(one, kind, n);
    const points = wayFrom(one, from, to), takes = Math.min(long(points) / kind.speed, slot * 0.8), into = since - n * slot;
    if (into < takes) return { ...along(points, into / takes), doing: "go", part: into / takes, n };
    return { at: to, doing: why, from, to, part: 1, n };
}

/** Where it is, whatever members did. */
export function stateAt(one, at = clock()) {
    const act = acts[one.id];
    if (!act || at < act[3]) return lifeAt(one, at);
    const kind = kinds[one.kind], [what, from, to, since, until, turns = [], takes = far(from, to) / kind.dash] = act;
    if (at < since + takes) {
        const part = (at - since) / takes;
        return { ...along([from, ...turns, to], part), doing: { fled: "flee", back: "back" }[what] ?? "come", part, n: Math.floor(since) };
    }
    if (at < until) return { at: to, doing: what, from, to, part: 1, n: Math.floor(since) };
    const away = far(to, lifeAt(one, until).at), life = lifeAt(one, at);
    // Nowhere to go back to, or nobody to see it: it is there
    if (!away || what === "back" || kind.unseen.includes(what) && kind.unseen.includes(life.doing)) return life;
    if (kind.finds) return at < until + STANDS ? { at: to, doing: what, from, to, part: 1, n: Math.floor(since) } : life;
    const back = Math.min(8, Math.max(0.5, away / kind.speed));
    if (at >= until + back) return life;
    const part = (at - until) / back;
    return { at: between(to, life.at, part), doing: "back", from: to, to: life.at, part, n: life.n };
}

/** Whether it would eat. */
export const isHungry = (one, at = clock()) => kinds[one.kind].likes.length > 0 && at - (fed[one.id] ?? 0) >= kinds[one.kind].hungry * DAY / 24;

// --- how it is seen ---

const GOING = ["go", "flee", "come", "back"];

/** The way it goes or looks, of those its pictures have. */
function wayOf(one, kind, { doing, from, to, n }) {
    const ways = kind.ways ?? [];
    if (!ways.length) return "";
    const across = to[0] - from[0], down = to[1] - from[1];
    if (GOING.includes(doing) && (across || down)) {
        const side = across < 0 ? "left" : "right", along = down < 0 ? "up" : "down";
        const first = Math.abs(across) >= Math.abs(down) ? [side, along] : [along, side];
        return first.find((way) => ways.includes(way)) ?? ways[0];
    }
    return ways[Math.floor(chance(n, one.seed + 2) * ways.length)];
}

/** An animal as it is drawn at this moment, or null when it is not seen: { x, y, high, doing, pose, way, alpha, part }. */
export function look(one, at = clock(), now = performance.now()) {
    const kind = kinds[one.kind], state = stateAt(one, at), { doing, part, from, to } = state;
    if (kind.unseen.includes(doing)) return null;
    let [x, y, high] = state.at;
    if (GOING.includes(doing)) {
        const long = far(from, to);
        if (kind.lift) high += Math.min(kind.lift, long / 2) * Math.sin(Math.PI * part);
        else if (kind.hop) high += 0.35 * kind.hop * Math.abs(Math.sin(Math.PI * part * Math.max(1, Math.round(long / kind.hop))));
    }
    const way = wayOf(one, kind, state);
    const named = kind.poses[doing] ?? (GOING.includes(doing) ? kind.poses.go : null) ?? kind.poses.rest;
    const seen = { x, y, high, doing, part, way, alpha: 1, pose: named.replace("{look}", one.look).replace("{way}", way) };
    scripts[one.kind]?.place?.(seen, one, now);
    return seen.pose ? seen : null;
}

/** How high on the map the top of its picture is, in tiles: what it says is read over that. */
export const topOf = ({ pose, y, high }) => y + FOOT - high - (poses[pose].size[1] - poses[pose].box[1]) / grid;

/** Those one sees on a map: [{ one, seen }]. */
export function animalsOf(map, at = clock(), now = performance.now()) {
    return (byMap.get(map) ?? []).map((one) => ({ one, seen: look(one, at, now) })).filter(({ seen }) => seen);
}

/** Where one was last drawn on the canvas, [left, top, width, height] in pixels, or null: for a test to read. */
export const boxOf = (id) => drawnAt.get(id) ?? null;

/** The one drawn at that point of the map, in tiles, the nearest of two, or null. A small one is easier to touch than it is large. */
export function animalAt(map, x, y) {
    let best = null;
    for (const { one, seen } of animalsOf(map)) {
        const pose = poses[seen.pose];
        if (!pose) continue;
        const [left, top, right, bottom] = pose.box, [wide, high] = pose.size;
        const middle = seen.x + 0.5 + ((left + right) / 2 - wide / 2) / grid, foot = seen.y + FOOT - seen.high - (high - bottom) / grid;
        const across = Math.max(0.35, (right - left) / grid / 2), tall = Math.max(0.6, (bottom - top) / grid);
        if (Math.abs(x - middle) > across || y > foot + 0.15 || y < foot - tall - 0.1) continue;
        const away = Math.hypot(x - middle, y - foot + tall / 2);
        if (away < (best?.away ?? Infinity)) best = { away, one };
    }
    return best?.one ?? null;
}

function penOf(ctx, left, foot, pixel, shown) {
    return {
        dot(x, y, w, h, colour, alpha = 1) {
            if (alpha <= 0) return;
            const x0 = Math.round(left + x * pixel), y0 = Math.round(foot + y * pixel);
            ctx.globalAlpha = Math.min(1, alpha) * shown;
            ctx.fillStyle = colour;
            ctx.fillRect(x0, y0, Math.max(1, Math.round(left + (x + w) * pixel) - x0), Math.max(1, Math.round(foot + (y + h) * pixel) - y0));
            ctx.globalAlpha = shown;
        },
    };
}

/** Three hearts that go up, one after another. */
function hearts(pen, tall, since) {
    for (let n = 0; n < 3; n++) {
        const t = since - n * 220;
        if (t < 0 || t > 900) continue;
        const x = [-6, 3, -2][n], y = Math.round(-tall - 4 - t / 90), alpha = t > 600 ? (900 - t) / 300 : 1;
        for (const [dx, dy, w, h] of [[0, 0, 2, 1], [3, 0, 2, 1], [0, 1, 5, 1], [1, 2, 3, 1], [2, 3, 1, 1]]) pen.dot(x + dx, y + dy, w, h, HEART[0], alpha);
        pen.dot(x, y, 1, 1, HEART[1], alpha);
    }
}

/**
 * The engine, at each drawing of what stands on a map: the animals there are
 * added to it, each in its order, and over all that stands while it flies.
 */
export function layAnimals(drawables, ctx, map, px, cameraX, cameraY, width, height) {
    const now = performance.now(), pixel = px / grid;
    drawnAt.clear();
    for (const { one, seen } of animalsOf(map, clock(), now)) {
        const pose = poses[seen.pose], script = scripts[one.kind];
        if (!pose) continue;
        const middle = (seen.x + 0.5) * px - cameraX, ground = (seen.y + FOOT) * px - cameraY, foot = ground - seen.high * px;
        if (middle < -3 * px || middle > width + 3 * px || ground < -px || foot - 3 * px > height) continue;
        const [wide, high] = pose.size, flies = seen.high > 0.05, [x0, y0, x1, y1] = pose.box;
        drawnAt.set(one.id, [middle + (x0 - wide / 2) * pixel, foot + (y0 - high) * pixel, (x1 - x0) * pixel, (y1 - y0) * pixel]);
        drawables.push({
            sort: flies && kinds[one.kind].on === "air" ? Number.MAX_SAFE_INTEGER / 2 + seen.y : seen.y + DEPTH,
            draw() {
                ctx.save();
                ctx.globalAlpha = seen.alpha;
                const pen = penOf(ctx, middle, foot, pixel, seen.alpha);
                // Its shadow stays on the ground
                if (flies && GOING.includes(seen.doing)) {
                    ctx.beginPath();
                    ctx.ellipse(middle, ground, px * 0.22, px * 0.07, 0, 0, Math.PI * 2);
                    ctx.fillStyle = "rgba(0, 0, 0, 0.2)";
                    ctx.fill();
                }
                script?.under?.(pen, seen, one, now);
                const frame = seen.frame ?? Math.floor((now + one.seed % 5000) / pose.ms) % pose.count;
                if (pose.strokes) {
                    for (const [x, y, w, colour] of pose.strokes[frame]) pen.dot(x - wide / 2, y - high, w, 1, colour);
                } else if (picture && pose.at) {
                    ctx.imageSmoothingEnabled = false;
                    ctx.drawImage(picture, (pose.at[0] + frame * (wide / grid + 1)) * grid, pose.at[1] * grid, wide, high,
                        Math.round(middle - wide * pixel / 2), Math.round(foot - high * pixel), wide * pixel, high * pixel);
                } else {
                    ctx.beginPath();
                    ctx.arc(middle, foot - px * 0.2, px * 0.18, 0, Math.PI * 2);
                    ctx.fillStyle = "#7a6a8c";
                    ctx.fill();
                }
                script?.over?.(pen, seen, one, now);
                const deed = deeds.get(one.id), since = deed ? now - deed.since : Infinity;
                if (since >= 0 && since < (script?.tended ? script.lasts ?? HEARTS_MS : HEARTS_MS)) {
                    if (script?.tended) script.tended(pen, seen, one, deed, since);
                    else hearts(pen, high - pose.box[1], since);
                }
                ctx.restore();
            },
        });
    }
}
