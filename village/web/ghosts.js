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
 * Not Valour's, whose village only shows who is in it. The picture is
 * LimeZu's, a ghost among the older characters of Modern Interiors: art.py
 * puts its frames in the atlas and the tileset's manifest says where
 * (`ghost`, written by build.py). Without artwork a ghost is a plain shape,
 * as everything is. The engine asks here twice (build.py): to draw the
 * ghosts, after the world and before what is said, and for where one is,
 * when it has a bubble to put above it.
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
const SEEN_THROUGH = 0.86;      // a little of the world shows through it
// Without artwork: a frame of one tile by three, the head 14 rows of 16 down
const PLAIN = { wide: 1, high: 3, top: 14 };
const PLAIN_TILE = 16;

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
            id: key, name: "", map: String(map), born: now, last: now, until: now, seen: null,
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
        id: ghost.id, name: ghost.name, map: ghost.map, x: ghost.x, y: ghost.y,
        shown: shown(ghost, now), way: facing(ghost, now),
    }));
}

/**
 * Where a ghost may fly, in tiles: what the member sees of the map, less
 * the top of the page (its bar, and room for a bubble of three lines above a
 * head) and `taken`, what the room and the hint take at the bottom. A ghost and
 * its name are under three tiles high.
 */
export function sight(map, px, cameraX, cameraY, width, height, taken = 0) {
    const left = Math.max(0, cameraX / px), right = Math.min(map.width, (cameraX + width) / px);
    const up = Math.max(0, cameraY / px), down = Math.min(map.height, (cameraY + height - taken) / px);
    const area = {
        left: left + 1, right: right - 2,
        top: Math.max(up, (cameraY + 150) / px), bottom: down - 2.8,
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

function drawPlain(ctx, left, top, px, way) {
    const wide = px * 0.8, x = left + px * 0.1, bottom = top + px * 1.5, round = wide / 2;
    ctx.beginPath();
    ctx.moveTo(x, bottom);
    ctx.lineTo(x, top + round);
    ctx.arc(x + round, top + round, round, Math.PI, 0);
    ctx.lineTo(x + wide, bottom);
    for (let fold = 3; fold > 0; fold--) {
        ctx.quadraticCurveTo(x + wide * (fold - 0.5) / 3, bottom - px * 0.22, x + wide * (fold - 1) / 3, bottom);
    }
    ctx.closePath();
    ctx.fillStyle = "#e9e6f2";
    ctx.fill();
    ctx.fillStyle = "#3a3550";
    const eyes = way === DOWN ? [0.32, 0.68] : way === RIGHT ? [0.7] : way === LEFT ? [0.3] : [];
    for (const eye of eyes) {
        ctx.beginPath();
        ctx.arc(x + wide * eye, top + round, px * 0.06, 0, Math.PI * 2);
        ctx.fill();
    }
}

function drawName(ctx, name, centerX, y, px) {
    if (!name) {
        return;
    }
    // As the engine writes a name under a member, down to the font it
    // asks for: a browser that does not take it (none reads `var()` there)
    // writes both names alike all the same
    const size = Math.max(9, Math.round(px * 0.26));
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
 * Draws the ghosts of a map and moves them on. `texture` is the engine's
 * record of the atlas ({ loaded, image }) and `sheet` what the manifest says
 * of the ghost's frames, in tiles of `tile` pixels; either missing, a ghost
 * is a plain shape. `px` is a tile on the screen, the camera and the window
 * are in the canvas's own units, and `taken()` says how much of the window's
 * bottom the page's own boxes cover: asked only when there is a ghost.
 */
export function drawGhosts(ctx, texture, sheet, tile, map, px, cameraX, cameraY, width, height, taken,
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
    const drawn = texture?.loaded && sheet ? sheet : null;
    const frame = drawn ?? PLAIN;
    const rows = drawn ? tile : PLAIN_TILE;
    for (const ghost of flying) {
        const left = Math.round(ghost.x * px - cameraX);
        const top = Math.round((ghost.y - frame.top / rows) * px - cameraY);
        const way = facing(ghost, now);
        ctx.save();
        ctx.globalAlpha = shown(ghost, now) * SEEN_THROUGH;
        if (drawn) {
            const at = way * drawn.count + (Math.floor(now / drawn.ms) + ghost.beat) % drawn.count;
            ctx.drawImage(texture.image, (drawn.x + at * drawn.step) * tile, drawn.y * tile, drawn.wide * tile, drawn.high * tile,
                left, top, drawn.wide * px, drawn.high * px);
        } else {
            drawPlain(ctx, left, top + frame.top / rows * px, px, way);
        }
        drawName(ctx, ghost.name, left + frame.wide * px / 2, top + frame.high * px, px);
        ctx.restore();
    }
}
