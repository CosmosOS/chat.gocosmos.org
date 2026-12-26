/*
 * Ghosts: whoever speaks in the room of a map without standing on it.
 *
 * The room of a map is a room of the chat, and most of what is said there
 * is written from the chat, or from Discord through the bridge, by people
 * who are not in the village. Their lines were in the log and nowhere on the
 * map. Now the one who wrote comes as a ghost: it appears where the member
 * is looking, flies about at random, over the houses and the trees, says its
 * line in a bubble as anyone on the map would, and fades a while after its
 * last one.
 *
 * Not Valour's, whose village only shows who is in it. There a member is a
 * round token with their picture in it, not a figure of the artwork: so a
 * ghost is that token under a sheet, as wide, drawn by the same means, with
 * the picture for a face, or two eyes when they have none. The engine asks
 * here twice (build.py): to draw the ghosts, after the world and before what
 * is said, and for where one is, when it has a bubble to put above it.
 *
 * Each page flies its own: a ghost is where this member looks, not at a
 * place of the map two members would agree on, and nothing is sent.
 *
 * Nothing here touches the page. So this file also runs under Node, where it
 * is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** How long a ghost stays after its last line (ms). */
export const STAY_MS = 20000;
/** How long it takes to appear, and to fade (ms). */
export const FADE_MS = 1200;
/** Ghosts at once. One more, and the one silent the longest leaves. */
export const MOST = 8;
/** After a line it turns to whoever reads it, and hardly moves (ms). */
export const FACING_MS = 3000;
/** The ways it faces, in the order of its frames. */
export const RIGHT = 0, UP = 1, LEFT = 2, DOWN = 3;

const SPEED = 2.2;              // tiles a second, on its way somewhere
const HOVER_MS = [600, 2200];   // how long it stays where it arrived
const SEEN_THROUGH = 0.9;       // a little of the world shows through it
// As the engine draws a member (drawCharacter): the middle of the token in
// its tile, and its radius, in tiles
const MIDDLE_X = 0.5, MIDDLE_Y = 0.35, RADIUS = 0.36;
// Of a ghost, in radiuses: from its middle to the hem, its picture, and how
// far the hem is left behind at full speed
const HEM = 1.3, FACE = 0.7, TRAIL = 0.4;

const ghosts = new Map();       // user id -> ghost

/** A number from 0 to 1 that is always the same for the same words. */
function always(words) {
    let sum = 7;
    for (const letter of words) {
        sum = (sum * 31 + letter.codePointAt(0)) >>> 0;
    }
    return sum / 2 ** 32;
}

/** How much of a ghost is there: 0 when gone, 1 once it has come. */
function shown(ghost, now) {
    return Math.max(0, Math.min(1, (now - ghost.born) / FADE_MS, 1 - (now - ghost.until) / FADE_MS));
}

function forget(now) {
    for (const [id, ghost] of ghosts) {
        if (now >= ghost.until + FADE_MS) {
            ghosts.delete(id);
        }
    }
}

/**
 * Someone who does not stand on the map said something in its room: their
 * ghost comes, or stays longer if it was there.
 */
export function haunt(id, name, map, now = performance.now()) {
    forget(now);
    const key = String(id);
    let ghost = ghosts.get(key);
    if (ghost && ghost.map !== String(map)) {
        ghost = null;
    }
    if (!ghost) {
        const staying = [...ghosts.values()].filter((other) => other.id !== key && other.until > now);
        if (staying.length >= MOST) {
            staying.sort((a, b) => a.last - b.last)[0].until = now;
        }
        ghost = {
            id: key, name: "", picture: "", map: String(map), born: now, last: now, until: now, seen: null,
            x: null, y: null, vx: 0, vy: 0, toX: 0, toY: 0, rest: 0,
            // Its own turn of mind, so that two do not fly as one
            bend: always(key) * Math.PI * 2, beat: Math.floor(always(key + "\n") * 64),
        };
        ghosts.set(key, ghost);
    } else if (now > ghost.until) {
        // It was fading: it comes back from as much as was left of it
        ghost.born = now - shown(ghost, now) * FADE_MS;
    }
    if (name) {
        ghost.name = String(name);
    }
    ghost.last = now;
    ghost.until = now + STAY_MS;
    return ghost;
}

/** The address of the picture of the one a ghost is of, once it is known. */
export function dress(id, address) {
    const ghost = ghosts.get(String(id));
    if (ghost && address) {
        ghost.picture = String(address);
    }
}

/** The one a ghost is of walked onto the map: the ghost goes. */
export function leave(id, now = performance.now()) {
    const ghost = ghosts.get(String(id));
    if (ghost && ghost.until > now) {
        ghost.until = now;
    }
}

/** Another room, or none: no ghost is left. */
export function clear() {
    ghosts.clear();
}

/** The ghosts there are, for a test or for the page: where, how much, facing which way. */
export function list(now = performance.now()) {
    return [...ghosts.values()].filter((ghost) => now < ghost.until + FADE_MS).map((ghost) => ({
        id: ghost.id, name: ghost.name, picture: ghost.picture, map: ghost.map, x: ghost.x, y: ghost.y,
        shown: shown(ghost, now), way: facing(ghost, now),
    }));
}

/**
 * Where a ghost may fly, in tiles: what the member sees of the map, less
 * the top of the page (its bar, and room for a bubble of three lines above a
 * head) and `taken`, what the room and the hint take at the bottom. A ghost and
 * its name reach a tile and a half down from the top of its tile.
 */
export function sight(map, px, cameraX, cameraY, width, height, taken = 0) {
    const left = Math.max(0, cameraX / px), right = Math.min(map.width, (cameraX + width) / px);
    const up = Math.max(0, cameraY / px), down = Math.min(map.height, (cameraY + height - taken) / px);
    const area = {
        left: left + 1, right: right - 2,
        top: Math.max(up, (cameraY + 150) / px), bottom: down - 1.6,
    };
    // A window too small for all that: the middle of what is seen
    if (area.right < area.left) {
        area.left = area.right = (left + right - 1) / 2;
    }
    if (area.bottom < area.top) {
        area.top = area.bottom = Math.max(up, (up + down) / 2 - 1);
    }
    return area;
}

/** Which way a ghost faces: where it goes, or the reader when it speaks or hovers. */
export function facing(ghost, now) {
    if (now < ghost.last + FACING_MS || Math.hypot(ghost.vx, ghost.vy) < 0.35) {
        return DOWN;
    }
    if (Math.abs(ghost.vx) >= Math.abs(ghost.vy)) {
        return ghost.vx > 0 ? RIGHT : LEFT;
    }
    return ghost.vy > 0 ? DOWN : UP;
}

/**
 * Moves a ghost by `seconds`, inside `area`. It appears somewhere in sight,
 * picks a place in sight at random, flies there on a bent path, hovers a
 * moment, and picks another. A place that is no longer in sight (the member
 * walked on) is given up for one that is, and a ghost left far behind
 * hurries.
 */
export function fly(ghost, area, seconds, now, random = Math.random) {
    const somewhere = () => [area.left + random() * (area.right - area.left), area.top + random() * (area.bottom - area.top)];
    const inSight = (x, y) => x >= area.left - 0.01 && x <= area.right + 0.01 && y >= area.top - 0.01 && y <= area.bottom + 0.01;
    if (ghost.x === null) {
        [ghost.x, ghost.y] = somewhere();
        [ghost.toX, ghost.toY] = somewhere();
    }
    if (!inSight(ghost.toX, ghost.toY)) {
        [ghost.toX, ghost.toY] = somewhere();
        ghost.rest = 0;
    }
    const dx = ghost.toX - ghost.x, dy = ghost.toY - ghost.y;
    const far = Math.hypot(dx, dy);
    if (far < 0.3) {
        if (!ghost.rest) {
            ghost.rest = now + HOVER_MS[0] + random() * (HOVER_MS[1] - HOVER_MS[0]);
        } else if (now >= ghost.rest) {
            [ghost.toX, ghost.toY] = somewhere();
            ghost.rest = 0;
        }
    }
    // Slower as it arrives, and hardly moving while what it just said is
    // being read. Out of sight, it hurries back: the further, the faster
    const behind = Math.max(0, area.left - ghost.x, ghost.x - area.right, area.top - ghost.y, ghost.y - area.bottom);
    let pace = SPEED * Math.min(1, far / 1.2);
    if (behind > 0) {
        pace *= 1 + behind / 3;
    } else if (now < ghost.last + FACING_MS) {
        pace *= 0.15;
    }
    // Not straight there: it leans to one side, then the other
    const bent = far > 2.5 ? Math.sin(now / 1100 + ghost.bend) * 0.7 : 0;
    const wantX = far > 0.01 ? (dx * Math.cos(bent) - dy * Math.sin(bent)) / far * pace : 0;
    const wantY = far > 0.01 ? (dx * Math.sin(bent) + dy * Math.cos(bent)) / far * pace : 0;
    const turn = Math.min(1, seconds * 3);
    ghost.vx += (wantX - ghost.vx) * turn;
    ghost.vy += (wantY - ghost.vy) * turn;
    ghost.x += ghost.vx * seconds;
    ghost.y += ghost.vy * seconds;
    if (!behind) {
        // The bend of its path does not take it out of sight
        ghost.x = Math.max(area.left, Math.min(area.right, ghost.x));
        ghost.y = Math.max(area.top, Math.min(area.bottom, ghost.y));
    }
}

/**
 * Where the ghost of someone is on a map, for the bubble the engine puts
 * above a head: the tile its head is in, as for anyone. Null when they have
 * no ghost there.
 */
export function ghostAt(id, map, now = performance.now()) {
    const ghost = ghosts.get(String(id));
    if (!ghost || ghost.map !== String(map) || ghost.x === null || now >= ghost.until + FADE_MS) {
        return null;
    }
    return { x: ghost.x, y: ghost.y };
}

/** The outline of a sheet over a head: a dome, two sides, a hem of three folds that floats behind. */
function sheet(ctx, x, y, r, trail, now, beat) {
    const hem = y + r * HEM, wide = r * 1.06;
    ctx.beginPath();
    ctx.moveTo(x - r, y);
    ctx.arc(x, y, r, Math.PI, 0);
    ctx.quadraticCurveTo(x + r * 1.02, y + r * 0.7, x + wide - trail, hem);
    for (let fold = 0; fold < 3; fold++) {
        const from = x + wide - trail - fold * wide * 2 / 3, to = from - wide * 2 / 3;
        const low = hem + r * (0.42 + 0.16 * Math.sin(now / 230 + fold * 2.1 + beat));
        // Up to the next fold, but for the last, which ends at the other side
        ctx.quadraticCurveTo((from + to) / 2 + trail * 0.2, low, to, hem - (fold < 2 ? r * 0.1 : 0));
    }
    ctx.quadraticCurveTo(x - r * 1.02, y + r * 0.7, x - r, y);
    ctx.closePath();
}

function drawEyes(ctx, x, y, r, way, talking, now, beat) {
    if (way === UP) {
        return;
    }
    const turned = way === RIGHT ? r * 0.3 : way === LEFT ? -r * 0.3 : 0;
    const shut = (now + beat * 97) % 3900 < 130;
    ctx.fillStyle = "#37324f";
    for (const side of [-1, 1]) {
        ctx.beginPath();
        ctx.ellipse(x + turned + side * r * 0.33, y - r * 0.02, r * 0.12, shut ? r * 0.03 : r * 0.19, 0, 0, Math.PI * 2);
        ctx.fill();
    }
    ctx.beginPath();
    ctx.ellipse(x + turned, y + r * 0.42, r * 0.11, r * (talking ? 0.09 + 0.07 * Math.sin(now / 90) : 0.05), 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "rgba(240, 130, 160, 0.45)";
    for (const side of [-1, 1]) {
        ctx.beginPath();
        ctx.ellipse(x + turned * 0.6 + side * r * 0.58, y + r * 0.27, r * 0.13, r * 0.08, 0, 0, Math.PI * 2);
        ctx.fill();
    }
}

/**
 * Draws one ghost, the middle of its head at (x, y) and `r` its radius, as a
 * member's token. `picture` is that of whoever it is of, once loaded.
 */
export function drawGhost(ctx, x, y, r, { picture = null, way = DOWN, trail = 0, talking = false, beat = 0 } = {}, now = 0) {
    const cloth = ctx.createLinearGradient(0, y - r, 0, y + r * (HEM + 0.4));
    cloth.addColorStop(0, "#ffffff");
    cloth.addColorStop(0.6, "#e9e8fb");
    cloth.addColorStop(1, "#bfc0ec");
    sheet(ctx, x, y, r, trail, now, beat);
    ctx.fillStyle = cloth;
    ctx.fill();
    ctx.strokeStyle = "rgba(74, 70, 122, 0.75)";
    ctx.lineWidth = Math.max(1, r * 0.09);
    ctx.lineJoin = "round";
    ctx.stroke();
    if (!picture) {
        drawEyes(ctx, x, y, r, way, talking, now, beat);
        return;
    }
    const face = r * FACE, top = y + r * 0.06;
    ctx.save();
    ctx.beginPath();
    ctx.arc(x, top, face, 0, Math.PI * 2);
    ctx.closePath();
    ctx.clip();
    // Cut to a square, not squeezed into one, as on a token
    const side = Math.min(picture.width, picture.height);
    ctx.drawImage(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side, x - face, top - face, face * 2, face * 2);
    ctx.restore();
}

function drawName(ctx, name, centerX, y, px) {
    if (!name) {
        return;
    }
    // As the engine writes a name under a member, down to the font it
    // asks for: a browser that does not take it (none reads `var()` there)
    // writes both names alike all the same
    const size = Math.max(9, Math.round(px * 0.26));
    y += size * 0.35;
    ctx.font = `600 ${size}px var(--font-family, sans-serif)`;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.lineWidth = Math.max(2, size * 0.3);
    ctx.strokeStyle = "rgba(0, 0, 0, 0.72)";
    ctx.lineJoin = "round";
    ctx.strokeText(name, centerX, y);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(name, centerX, y);
    ctx.textAlign = "start";
    ctx.textBaseline = "alphabetic";
}

/**
 * Draws the ghosts of a map and moves them on. `load` gives the engine's
 * record of a picture ({ loaded, image }) for its address: until it is
 * loaded, a ghost has eyes. `px` is a tile on the screen, the camera and the
 * window are in the canvas's own units, and `taken()` says how much of the
 * window's bottom the page's own boxes cover: asked only when there is a
 * ghost.
 */
export function drawGhosts(ctx, load, map, px, cameraX, cameraY, width, height, taken,
    now = performance.now(), random = Math.random) {
    if (!ghosts.size) {
        return;
    }
    forget(now);
    const here = String(map.id);
    const area = sight(map, px, cameraX, cameraY, width, height, typeof taken === "function" ? taken() : 0);
    const flying = [];
    for (const ghost of ghosts.values()) {
        if (ghost.map !== here) {
            continue;
        }
        // No leap after a while without a picture (the page was hidden)
        const seconds = ghost.seen === null ? 0 : Math.min(0.05, Math.max(0, (now - ghost.seen) / 1000));
        ghost.seen = now;
        fly(ghost, area, seconds, now, random);
        flying.push(ghost);
    }
    // The one further down is nearer: drawn last
    flying.sort((a, b) => a.y - b.y);
    const r = RADIUS * px;
    for (const ghost of flying) {
        const x = (ghost.x + MIDDLE_X) * px - cameraX, y = (ghost.y + MIDDLE_Y) * px - cameraY;
        const texture = ghost.picture ? load(ghost.picture) : null;
        ctx.save();
        ctx.globalAlpha = shown(ghost, now) * SEEN_THROUGH;
        drawGhost(ctx, x, y, r, {
            picture: texture?.loaded ? texture.image : null, way: facing(ghost, now), beat: ghost.beat,
            trail: Math.max(-1, Math.min(1, ghost.vx / SPEED)) * r * TRAIL, talking: now < ghost.last + FACING_MS,
        }, now);
        drawName(ctx, ghost.name, x, y + r * (HEM + 0.3), px);
        ctx.restore();
    }
}
