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
 * Not Valour's, whose village only shows who is in it. A ghost is as big as
 * a member's token, see-through, and drawn in pixels, those of the artwork
 * around it: a sheet with the picture of whoever it is of for a face, or two
 * eyes when they have none. The engine asks here twice (build.py): to draw
 * the ghosts, after the world and before what is said, and for where one is,
 * when it has a bubble to put above it.
 *
 * Each page flies its own: a ghost is where this member looks, not at a
 * place of the map two members would agree on, and nothing is sent.
 *
 * And a member who has no heart left (body.py) is a ghost until they eat:
 * the same drawing, in the place of their token, where they stand and go,
 * the same for everyone (drawHaunted). The live server says who.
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
const SEEN_THROUGH = 0.65;      // the world shows through it, not through its name
// As the engine draws a member (drawCharacter): the middle of the token in
// its tile, in tiles
const MIDDLE_X = 0.5, MIDDLE_Y = 0.35;
/** Pixels of the artwork in a tile. */
const GRID = 16;

const ghosts = new Map();       // user id -> ghost
const heartless = new Map();    // user id -> { is, since, x, at, vx }: the members who are one, or were until `since`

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

/**
 * A ghost, pixel by pixel, on the grid of the artwork (16 to a tile) and in
 * its colours. Drawn for this village, in the box a member's token takes:
 * the packs' own ghosts are twice as high and have no place for a face. `o`
 * is the outline, `w` to `d` the sheet from its lit side to its shade; the
 * hem under these rows is made by rowsOf().
 */
const HEAD = [
    "...ooooo...",
    "..owwwwwo..",
    ".owwwwwwlo.",
    "owwwwwwwllo",
    "owwwwwwwllo",
    "owwwwwwlllo",
    "owwwwwllllo",
    "owwwwllllmo",
    "owwlllllmmo",
];
const COLORS = { o: "#46465e", w: "#f7f4fb", l: "#ddd6ea", m: "#c0b8d6", d: "#a29fc4", e: "#2f2f45", g: "#ffffff", c: "#eea5b8" };
/** Of the sprite: its size, and where the middle of a token would be in it. */
export const WIDE = 11, HIGH = 12, HEAD_X = 5.5, HEAD_Y = 6;
/** The round window of a face: its first row, and the columns of each row. */
const WINDOW_TOP = 2, WINDOW = [[4, 7], [3, 8], [2, 9], [2, 9], [2, 9], [3, 8], [4, 7]];
/** The pixels a picture is shown in, each way. */
const FACE = 14;
const smaller = new WeakMap();  // picture -> itself in that many
/** How far down each column of the hem reaches, a fold every four: it runs along the hem. */
const FOLDS = [2, 2, 1, 0];
export const HEM_FRAMES = FOLDS.length;

/** The rows of a ghost, with the hem of frame `frame`. */
function rowsOf(frame) {
    const from = HEAD.length;
    const reach = (column) => column < 0 || column >= WIDE ? -1 : from + FOLDS[(column + frame) % FOLDS.length];
    const rows = [...HEAD];
    for (let row = from; row < HIGH; row++) {
        let line = "";
        for (let column = 0; column < WIDE; column++) {
            const low = reach(column);
            const edge = row === low || row > reach(column - 1) || row > reach(column + 1);
            line += row > low ? "." : edge ? "o" : column > 7 ? "d" : "m";
        }
        rows.push(line);
    }
    return rows;
}

const SPRITES = FOLDS.map((_, frame) => rowsOf(frame));

/** How many pixels of the artwork a row is left behind: the hem floats after the head. */
function left(row, trail) {
    return row < HEAD.length ? 0 : Math.round(trail);
}

/**
 * Draws one ghost with the middle of its head at (x, y); `unit` is a pixel
 * of the artwork on the screen, `ratio` the screen's own pixels in one of
 * the canvas's. `picture` is that of whoever it is of, once loaded.
 *
 * Nothing of it is drawn over anything else of it: the canvas draws a ghost
 * see-through, and where two layers meet it would not be any more. So a face
 * goes in the place of the sheet, not on it.
 */
export function drawGhost(ctx, x, y, unit, ratio, { picture = null, way = DOWN, trail = 0, talking = false, beat = 0 } = {}, now = 0) {
    // From a whole pixel of the screen, so that its pixels do not swell and
    // shrink as it flies; no gap between two, whatever the zoom
    const originX = Math.round((x - HEAD_X * unit) * ratio), originY = Math.round((y - HEAD_Y * unit) * ratio);
    const across = (column) => (originX + Math.round(column * unit * ratio)) / ratio;
    const down = (row) => (originY + Math.round(row * unit * ratio)) / ratio;
    const rows = SPRITES[Math.floor(now / 170 + beat) % HEM_FRAMES].map((line) => [...line]);
    if (picture) {
        WINDOW.forEach(([from, to], n) => rows[WINDOW_TOP + n].fill(".", from, to));
    } else if (way !== UP) {
        putEyes(rows, way, talking, now, beat);
    }
    rows.forEach((line, row) => {
        const shift = -left(row, trail);
        for (let column = 0; column < WIDE;) {
            let end = column + 1;
            while (end < WIDE && line[end] === line[column]) {
                end++;
            }
            if (line[column] !== ".") {
                ctx.fillStyle = COLORS[line[column]];
                ctx.fillRect(across(column + shift), down(row), across(end + shift) - across(column + shift), down(row + 1) - down(row));
            }
            column = end;
        }
    });
    if (picture) {
        drawFace(ctx, picture, across, down);
    }
}

/**
 * A picture in few enough pixels to belong there, two for each of the
 * artwork's: with one, nobody is recognised. Made once for each picture. The
 * picture itself where there is no canvas to make it on.
 */
function inPixels(picture) {
    const side = Math.min(picture.width, picture.height);
    const square = [picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side];
    if (typeof OffscreenCanvas === "undefined") {
        return square;
    }
    let made = smaller.get(picture);
    if (!made) {
        made = new OffscreenCanvas(FACE, FACE);
        const ctx = made.getContext("2d");
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        // Cut to a square, not squeezed into one, as on a token
        ctx.drawImage(...square, 0, 0, FACE, FACE);
        smaller.set(picture, made);
    }
    return [made, 0, 0, FACE, FACE];
}

function drawFace(ctx, picture, across, down) {
    const bottom = WINDOW_TOP + WINDOW.length;
    const first = Math.min(...WINDOW.map(([from]) => from)), last = Math.max(...WINDOW.map(([, to]) => to));
    ctx.save();
    ctx.beginPath();
    WINDOW.forEach(([from, to], n) => {
        const top = down(WINDOW_TOP + n);
        ctx.rect(across(from), top, across(to) - across(from), down(WINDOW_TOP + n + 1) - top);
    });
    ctx.clip();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(...inPixels(picture), across(first), down(WINDOW_TOP), across(last) - across(first), down(bottom) - down(WINDOW_TOP));
    ctx.restore();
}

/** Puts eyes, cheeks and a mouth in the rows of a ghost, in the place of its sheet. */
function putEyes(rows, way, talking, now, beat) {
    const turned = way === RIGHT ? 1 : way === LEFT ? -1 : 0;
    const shut = (now + beat * 97) % 3900 < 130;
    for (const column of [3, 7]) {
        const at = column + turned;
        rows[5][at] = "e";
        if (!shut) {
            rows[3][at] = "g";
            rows[4][at] = "e";
        }
    }
    rows[6][2 + turned] = rows[6][8 + turned] = "c";
    rows[7][5 + turned] = "e";
    if (talking && Math.floor(now / 140) % 2) {
        rows[8][5 + turned] = "e";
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

/** That member has no heart left, or has one again, in `wait` ms: once they have eaten. */
export function become(id, is, wait = 0, now = performance.now()) {
    const key = String(id), one = heartless.get(key);
    if (is === !!one?.is) return;
    heartless.set(key, { x: null, at: now, vx: 0, ...one, is, since: now + wait });
}

/** Whether that member is seen as a ghost. */
export function isGhost(id, now = performance.now()) {
    const key = String(id), one = heartless.get(key);
    if (!one) return false;
    if (now < one.since) return !one.is;
    if (!one.is) heartless.delete(key);
    return one.is;
}

/** Forgets everyone but those: they left the map. */
export function onlyHaunted(userIds) {
    const kept = new Set([...userIds].map(String));
    for (const id of [...heartless.keys()]) if (!kept.has(id)) heartless.delete(id);
}

/**
 * The engine: draws a member who is a ghost in the place of their token, and
 * says whether it did. (centerX, centerY): the middle of the token on the
 * canvas, `x` where they are on the map, in tiles, `px` a tile, `texture` the
 * engine's record of their picture, or null.
 */
export function drawHaunted(ctx, id, texture, x, centerX, centerY, px, now = performance.now()) {
    if (!isGhost(id, now)) return false;
    const one = heartless.get(String(id)), seconds = (now - one.at) / 1000;
    if (one.x !== null && seconds > 0) {
        // How fast they go, for the hem to float after them. A door is no speed
        const pace = seconds < 0.25 && Math.abs(x - one.x) < 1 ? (x - one.x) / seconds : 0;
        one.vx += (pace - one.vx) * Math.min(1, seconds * 8);
    }
    one.x = x;
    one.at = now;
    ctx.save();
    ctx.globalAlpha = SEEN_THROUGH;
    drawGhost(ctx, centerX, centerY, px / GRID, ctx.getTransform().a || 1, {
        picture: texture?.loaded ? texture.image : null, way: Math.abs(one.vx) < 0.35 ? DOWN : one.vx > 0 ? RIGHT : LEFT,
        trail: Math.max(-1, Math.min(1, one.vx / SPEED)), beat: Math.floor(always(String(id)) * 64),
    }, now);
    ctx.restore();
    return true;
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
    const unit = px / GRID, ratio = ctx.getTransform().a || 1;
    for (const ghost of flying) {
        const x = (ghost.x + MIDDLE_X) * px - cameraX, y = (ghost.y + MIDDLE_Y) * px - cameraY;
        const texture = ghost.picture ? load(ghost.picture) : null;
        ctx.save();
        ctx.globalAlpha = shown(ghost, now) * SEEN_THROUGH;
        drawGhost(ctx, x, y, unit, ratio, {
            picture: texture?.loaded ? texture.image : null, way: facing(ghost, now), beat: ghost.beat,
            trail: Math.max(-1, Math.min(1, ghost.vx / SPEED)), talking: now < ghost.last + FACING_MS,
        }, now);
        ctx.globalAlpha = shown(ghost, now);
        drawName(ctx, ghost.name, x, y + (HIGH - HEAD_Y) * unit, px);
        ctx.restore();
    }
}
