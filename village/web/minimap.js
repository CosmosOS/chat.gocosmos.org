/*
 * The small map in the corner: the whole of the map one stands on, and
 * where everybody on it is.
 *
 * The map is the engine's own drawing of it (build.py, `drawWhole`), made
 * small: what members furnished, built and painted is on it as it is on the
 * large one. It is drawn once, and again when any of that changes. The
 * members go over it as they are drawn in the village: round, their picture
 * inside, the player ringed in white and above the others.
 *
 * Those in a building are on another map, the one of its inside. From
 * outdoors they are drawn on the building itself: the live server says who is
 * in each (live.py, `indoors`), and not where in it.
 *
 * Whether it is shown is the member's choice, kept in this browser.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** Where the choice is kept: "off", or nothing. */
export const CHOICE_KEY = "village.minimap";
// The artwork's own pixels to a tile: the map is drawn so, then made smaller
const TILE = 16;
// The most room it takes, in pixels of the page: in a window that has some
// to spare, in another, and in one as narrow as a phone. The outdoors, 166
// tiles by 82, fills each
const ROOMS = [[1600, 332, 164], [761, 249, 123], [0, 166, 82]];
// A member, in pixels of the page: half of what they take across
const RADIUS = 7;
// Those in one building stand side by side on it, this far apart, and so many
// at most: of more, the last one says how many the others are
const APART = 6, ON_A_BUILDING = 3;
// A building is drawn that many tiles high, whatever its ground: the middle is halfway
const HIGH = 13;
// How long what changed waits to be drawn: one who furnishes changes a lot
const LATER_MS = 1500;
// The pictures of the village are not there yet: how long until the next try, and how many
const AGAIN_MS = 400, TRIES = 50;

/** How many pixels a tile takes, for the whole of that map to be seen in a window that wide. By halves, or some of its pixels would be larger than others. */
export function scaleFor(map, wide) {
    const [, across, down] = ROOMS.find(([least]) => wide >= least);
    return Math.max(0.5, Math.floor(2 * Math.min(across / map.width, down / map.height)) / 2);
}

/** Where a member is drawn, in pixels: in the middle of where they stand, and never cut by the edge. */
export function spotOf({ x, y }, map, scale) {
    const inside = (at, size) => Math.min(Math.max(at, RADIUS), size - RADIUS);
    return [inside((x + 0.5) * scale, map.width * scale), inside((y + 0.5) * scale, map.height * scale)];
}

/**
 * Where those in the buildings of that map are drawn, in pixels, the first
 * under the others: [{ person, x, y }], or { many, x, y } for the rest of them.
 */
export function onBuildings(indoors, map, scale) {
    const spots = [];
    for (const building of map.buildings ?? []) {
        const there = building.interiorMapId ? indoors.filter((person) => person.map === building.interiorMapId) : [];
        const drawn = Math.min(there.length, ON_A_BUILDING), wide = (drawn - 1) * APART / 2;
        const inside = (at, size, edge) => Math.min(Math.max(at, edge), size - edge);
        const middle = inside((building.x + building.width / 2) * scale, map.width * scale, RADIUS + wide);
        const y = inside((building.y + building.height - HIGH / 2) * scale, map.height * scale, RADIUS);
        for (let i = 0; i < drawn; i++) {
            const x = middle - wide + i * APART;
            spots.push(there.length > drawn && i === drawn - 1 ? { many: there.length - i, x, y } : { person: there[i], x, y });
        }
    }
    return spots;
}

/** The rest of those in a building, as one of them: how many they are. */
function drawMany(ctx, { many, x, y }) {
    ctx.beginPath();
    ctx.arc(x, y, RADIUS, 0, Math.PI * 2);
    ctx.fillStyle = "#1c1a26";
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = '12px "Fusion Pixel", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(Math.min(many, 99), Math.round(x), Math.round(y));
}

/** Draws them there, the first under the others: [{ person, x, y }]. `faceOf(address)`: their picture, or null while there is none. */
export function drawPeople(ctx, spots, faceOf) {
    for (const spot of spots) {
        if (spot.many) {
            drawMany(ctx, spot);
            continue;
        }
        const { person, x, y } = spot, face = faceOf(person.avatarUrl);
        ctx.save();
        ctx.beginPath();
        ctx.arc(x, y, RADIUS, 0, Math.PI * 2);
        ctx.fillStyle = "#1c1a26";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x, y, RADIUS - 1, 0, Math.PI * 2);
        ctx.fillStyle = person.me ? "#ffffff" : "#4780d9";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x, y, RADIUS - 2.5, 0, Math.PI * 2);
        if (face) {
            // Not square: cut, as the engine does, not squashed
            const side = Math.min(face.width, face.height);
            ctx.clip();
            ctx.drawImage(face, (face.width - side) / 2, (face.height - side) / 2, side, side, x - RADIUS, y - RADIUS, 2 * RADIUS, 2 * RADIUS);
        } else {
            ctx.fillStyle = "#4780d9";
            ctx.fill();
        }
        ctx.restore();
    }
}

function kept() {
    try {
        return localStorage.getItem(CHOICE_KEY);
    } catch {
        return null;    // a browser that keeps nothing
    }
}

function keep(open) {
    try {
        if (open) localStorage.removeItem(CHOICE_KEY);
        else localStorage.setItem(CHOICE_KEY, "off");
    } catch {
        // The choice lasts as long as the page
    }
}

/**
 * Makes the small map.
 *
 *   engine       what draws a map, whole
 *   where()      the map one stands on, as the scene has it, and what it is called: { map, name }
 *   player()     where the player is: { x, y, avatarUrl }
 *   on.change()  something a page shows changed
 *
 * Returns { moved(), people(list, indoors), changed(mapId), state }.
 */
export function makeMinimap({ engine, where, player, on = {} }) {
    const $ = (id) => document.getElementById(id);
    const box = $("village-minimap"), canvas = $("village-minimap-picture"), way = $("village-minimap-open");
    const faces = new Map();    // the address of a picture -> its image, or null while it is not there
    let open = kept() !== "off";
    let others = [], indoors = [];
    let small = null;           // the map, drawn: { id, scale, dense, canvas }
    let shown = null;           // the map the others were said to be on
    let stale = null, tries = 0, asked = 0;

    /** The map made small by halves: each pixel is then made of all those it stands for. */
    function shrink(map, dense, scale) {
        const sheet = (size) => {
            const made = document.createElement("canvas");
            made.width = Math.round(map.width * size);
            made.height = Math.round(map.height * size);
            return made;
        };
        let size = TILE, from = sheet(size);
        const paint = from.getContext("2d");
        paint.imageSmoothingEnabled = false;
        const drawn = engine.drawWhole(paint, map.id, TILE);
        do {
            size = Math.max(size / 2, dense * scale);
            const to = sheet(size), ctx = to.getContext("2d");
            ctx.imageSmoothingEnabled = true;
            ctx.drawImage(from, 0, 0, to.width, to.height);
            // Millions of pixels, given back now and not when the browser thinks of it
            from.width = from.height = 0;
            from = to;
        } while (size > dense * scale);
        return { drawn, canvas: from };
    }

    /** Draws the map again, now or a moment later. */
    function redraw(ms = 0) {
        if (stale !== null && ms) return;
        clearTimeout(stale);
        stale = setTimeout(() => {
            stale = null;
            small = null;
            draw();
        }, ms);
    }

    function faceOf(address) {
        if (!address) return null;
        if (!faces.has(address)) {
            const image = new Image();
            faces.set(address, null);
            image.src = address;
            image.decode().then(() => {
                faces.set(address, image);
                draw();
            }, () => {});
        }
        return faces.get(address);
    }

    function draw() {
        cancelAnimationFrame(asked);
        asked = 0;
        const { map, name } = where();
        box.hidden = !open || !map;
        way.hidden = open || !map;
        on.change?.();
        if (box.hidden) return;
        const scale = scaleFor(map, innerWidth), dense = Math.max(1, devicePixelRatio || 1);
        if (small?.id !== map.id || small.scale !== scale || small.dense !== dense) {
            const { drawn, canvas: picture } = shrink(map, dense, scale);
            small = { id: map.id, scale, dense, canvas: picture };
            if (drawn) tries = 0;
            else if (++tries < TRIES) redraw(AGAIN_MS);
            canvas.width = picture.width;
            canvas.height = picture.height;
            canvas.style.width = map.width * scale + "px";
            canvas.style.height = map.height * scale + "px";
        }
        const ctx = canvas.getContext("2d");
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.drawImage(small.canvas, 0, 0);
        ctx.setTransform(dense, 0, 0, dense, 0, 0);
        const there = shown === map.id ? others : [], within = shown === map.id ? indoors : [];
        const spots = [...there].sort((a, b) => a.y - b.y).concat({ ...player(), me: true }).map((person) => {
            const [x, y] = spotOf(person, map, scale);
            return { person, x, y };
        });
        drawPeople(ctx, [...onBuildings(within, map, scale), ...spots], faceOf);
        const words = name + ", from above: you" + (there.length ? there.length === 1 ? " and 1 other" : ` and ${there.length} others` : "")
            + (within.length ? `, ${within.length} in the buildings` : "");
        if (canvas.getAttribute("aria-label") !== words) canvas.setAttribute("aria-label", words);
    }

    /** Once a picture of the screen at most, however many moved. */
    function soon() {
        asked ||= requestAnimationFrame(draw);
    }

    function turn(wanted) {
        open = wanted;
        keep(open);
        draw();
    }
    way.addEventListener("click", () => turn(true));
    $("village-minimap-close").addEventListener("click", () => turn(false));
    addEventListener("resize", soon);
    draw();

    return {
        /** The player made a step, or went through a door. */
        moved: soon,
        /** Who else is on the map one stands on, and in its buildings: { userId, avatarUrl, map }. */
        people(list, inBuildings = []) {
            others = list;
            indoors = inBuildings;
            shown = where().map?.id ?? null;
            // The pictures of those who left are let go
            const worn = new Set([player().avatarUrl, ...[...list, ...indoors].map((person) => person.avatarUrl)]);
            for (const address of faces.keys()) if (!worn.has(address)) faces.delete(address);
            soon();
        },
        /** Something on that map is no longer as it was. */
        changed(mapId) {
            if (mapId === where().map?.id) redraw(LATER_MS);
        },
        get state() {
            return { open, map: small?.id ?? null, scale: small?.scale ?? null, others: shown === small?.id ? others.length : 0, indoors: shown === small?.id ? indoors.length : 0 };
        },
    };
}
