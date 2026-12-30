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
 * A click on it opens the same before the whole page, as large as fits.
 * Close, Escape or a click beside it, and one walks again. A finger opens it
 * by a tap, and still steers from it by a drag.
 *
 * Whether the small one is shown is the member's choice, kept in this browser.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** Where the choice is kept: "off", or nothing. */
export const CHOICE_KEY = "village.minimap";
// The artwork's own pixels to a tile: the map is drawn so, then made smaller
const TILE = 16;
// The most room it takes, in pixels of the page: in a window that has some
// to spare, in another, and in one as narrow as a phone. The outdoors, 220
// tiles by 82, fills each
const ROOMS = [[1600, 440, 164], [761, 330, 123], [0, 220, 82]];
// A member, in pixels of the page: half of what they take across. On the large
// map there is room to see who it is, and in a room, whose tiles are large
// there, they are at least as wide as in the village: so much of a tile
const RADIUS = 7, LARGE_RADIUS = 12, OF_A_TILE = 0.36;
// Those in one building stand side by side on it, this far apart for members of
// that size, and so many at most: of more, the last one says how many the
// others are
const APART = 6, ON_A_BUILDING = 3;
// A building is drawn that many tiles high, whatever its ground: the middle is halfway
const HIGH = 13;
// How long what changed waits to be drawn: one who furnishes changes a lot
const LATER_MS = 1500;
// The pictures of the village are not there yet: how long until the next try, and how many
const AGAIN_MS = 400, TRIES = 50;
// How far a finger goes, in pixels of the page, before it steers: as in the engine
const STEERS = 18;

/** How many pixels a tile takes, for the whole of that map to be seen in a window that wide. By halves, or some of its pixels would be larger than others. */
export function scaleFor(map, wide) {
    const [, across, down] = ROOMS.find(([least]) => wide >= least);
    return Math.max(0.5, Math.floor(2 * Math.min(across / map.width, down / map.height)) / 2);
}

/**
 * The same for the large one, in that much room, on a screen that dense. Each
 * pixel of the artwork is a whole number of the screen's where that costs a
 * tenth of the size at most. Elsewhere the map takes all there is.
 */
export function largeScaleFor(map, across, down, dense) {
    const most = Math.min(across / map.width, down / map.height) * dense, whole = Math.floor(most / TILE) * TILE;
    return (whole >= 0.9 * most ? whole : Math.max(0.5, Math.floor(2 * most) / 2)) / dense;
}

/** Where a member is drawn, in pixels: in the middle of where they stand, and never cut by the edge. */
export function spotOf({ x, y }, map, scale, radius = RADIUS) {
    const inside = (at, size) => Math.min(Math.max(at, radius), size - radius);
    return [inside((x + 0.5) * scale, map.width * scale), inside((y + 0.5) * scale, map.height * scale)];
}

/**
 * Where those in the buildings of that map are drawn, in pixels, the first
 * under the others: [{ person, x, y }], or { many, x, y } for the rest of them.
 */
export function onBuildings(indoors, map, scale, radius = RADIUS) {
    const spots = [], apart = APART * radius / RADIUS;
    for (const building of map.buildings ?? []) {
        const there = building.interiorMapId ? indoors.filter((person) => person.map === building.interiorMapId) : [];
        const drawn = Math.min(there.length, ON_A_BUILDING), wide = (drawn - 1) * apart / 2;
        const inside = (at, size, edge) => Math.min(Math.max(at, edge), size - edge);
        const middle = inside((building.x + building.width / 2) * scale, map.width * scale, radius + wide);
        const y = inside((building.y + building.height - HIGH / 2) * scale, map.height * scale, radius);
        for (let i = 0; i < drawn; i++) {
            const x = middle - wide + i * apart;
            spots.push(there.length > drawn && i === drawn - 1 ? { many: there.length - i, x, y } : { person: there[i], x, y });
        }
    }
    return spots;
}

/** The rest of those in a building, as one of them: how many they are. */
function drawMany(ctx, { many, x, y }, radius) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fillStyle = "#1c1a26";
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = '12px "Fusion Pixel", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(Math.min(many, 99), Math.round(x), Math.round(y));
}

/** Draws them there, the first under the others: [{ person, x, y }]. `faceOf(address)`: their picture, or null while there is none. */
export function drawPeople(ctx, spots, faceOf, radius = RADIUS) {
    const edge = radius / RADIUS;
    for (const spot of spots) {
        if (spot.many) {
            drawMany(ctx, spot, radius);
            continue;
        }
        const { person, x, y } = spot, face = faceOf(person.avatarUrl);
        ctx.save();
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fillStyle = "#1c1a26";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x, y, radius - edge, 0, Math.PI * 2);
        ctx.fillStyle = person.me ? "#ffffff" : "#4780d9";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(x, y, radius - 2.5 * edge, 0, Math.PI * 2);
        if (face) {
            // Not square: cut, as the engine does, not squashed
            const side = Math.min(face.width, face.height);
            ctx.clip();
            ctx.drawImage(face, (face.width - side) / 2, (face.height - side) / 2, side, side, x - radius, y - radius, 2 * radius, 2 * radius);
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
 * Makes the small map, and the large one it opens.
 *
 *   engine       what draws a map, whole
 *   village      the canvas of the village, where a finger steers
 *   where()      the map one stands on, as the scene has it, and what it is called: { map, name }
 *   player()     where the player is: { x, y, avatarUrl }
 *   on.change()  something a page shows changed
 *
 * Returns { moved(), people(list, indoors), changed(mapId), state }.
 */
export function makeMinimap({ engine, village, where, player, on = {} }) {
    const $ = (id) => document.getElementById(id);
    const box = $("village-minimap"), way = $("village-minimap-open"), wider = $("village-minimap-wider");
    const sheet = { box: $("village-atlas"), room: $("village-atlas-room"), head: $("village-atlas-head"), name: $("village-atlas-name"), frame: $("village-atlas-frame") };
    // The two of them, each with the map as it was drawn for it: { id, scale, dense, canvas }
    const small = { canvas: $("village-minimap-picture"), base: null }, large = { canvas: $("village-atlas-picture"), base: null };
    const faces = new Map();    // the address of a picture -> its image, or null while it is not there
    let open = kept() !== "off";
    let others = [], indoors = [];
    let shown = null;           // the map the others were said to be on
    let stale = null, tries = 0, asked = 0;
    let finger = null, steered = false, pressed = null;

    /**
     * The map made small by halves: each pixel is then made of all those it
     * stands for. Where it is to be larger than the artwork, its pixels are
     * repeated first, so many times that it is made small as well.
     */
    function shrink(map, dense, scale) {
        const wanted = dense * scale;
        let size = TILE, from = null;
        const next = (to, smooth) => {
            const made = document.createElement("canvas"), ctx = made.getContext("2d");
            made.width = Math.round(map.width * to);
            made.height = Math.round(map.height * to);
            ctx.imageSmoothingEnabled = smooth;
            if (from) {
                ctx.drawImage(from, 0, 0, made.width, made.height);
                // Millions of pixels, given back now and not when the browser thinks of it
                from.width = from.height = 0;
            }
            size = to;
            from = made;
            return ctx;
        };
        const drawn = engine.drawWhole(next(TILE, false), map.id, TILE);
        if (wanted > TILE) next(Math.ceil(wanted / TILE) * TILE, false);
        while (size > wanted) next(Math.max(size / 2, wanted), true);
        return { drawn, canvas: from };
    }

    /** Draws the map again, now or a moment later. */
    function redraw(ms = 0) {
        if (stale !== null && ms) return;
        clearTimeout(stale);
        stale = setTimeout(() => {
            stale = null;
            small.base = large.base = null;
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

    /** One of the two, on its canvas: the map, drawn again only when it has to be, and everyone over it. */
    function show(one, { map, name }, scale, radius) {
        const { canvas } = one, dense = Math.max(1, devicePixelRatio || 1);
        if (one.base?.id !== map.id || one.base.scale !== scale || one.base.dense !== dense) {
            const { drawn, canvas: picture } = shrink(map, dense, scale);
            one.base = { id: map.id, scale, dense, canvas: picture };
            if (drawn) tries = 0;
            else if (++tries < TRIES) redraw(AGAIN_MS);
            canvas.width = picture.width;
            canvas.height = picture.height;
            canvas.style.width = map.width * scale + "px";
            canvas.style.height = map.height * scale + "px";
        }
        const ctx = canvas.getContext("2d");
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.drawImage(one.base.canvas, 0, 0);
        ctx.setTransform(dense, 0, 0, dense, 0, 0);
        const there = shown === map.id ? others : [], within = shown === map.id ? indoors : [];
        const spots = [...there].sort((a, b) => a.y - b.y).concat({ ...player(), me: true }).map((person) => {
            const [x, y] = spotOf(person, map, scale, radius);
            return { person, x, y };
        });
        drawPeople(ctx, [...onBuildings(within, map, scale, radius), ...spots], faceOf, radius);
        const words = name + ", from above: you" + (there.length ? there.length === 1 ? " and 1 other" : ` and ${there.length} others` : "")
            + (within.length ? `, ${within.length} in the buildings` : "");
        if (canvas.getAttribute("aria-label") !== words) canvas.setAttribute("aria-label", words);
    }

    function draw() {
        cancelAnimationFrame(asked);
        asked = 0;
        const at = where(), { map } = at;
        box.hidden = !open || !map;
        way.hidden = open || !map;
        if (!map && sheet.box.open) sheet.box.close();
        if (!box.hidden) show(small, at, scaleFor(map, innerWidth), RADIUS);
        if (sheet.box.open) {
            sheet.name.textContent = at.name;
            // What its frame and its head leave of the window
            const { frame, head, room } = sheet;
            const scale = largeScaleFor(map, room.clientWidth - frame.offsetWidth + frame.clientWidth, room.clientHeight - frame.offsetHeight + frame.clientHeight - head.offsetHeight, Math.max(1, devicePixelRatio || 1));
            show(large, at, scale, Math.max(LARGE_RADIUS, scale * OF_A_TILE));
        }
        on.change?.();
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

    // The large one. A finger that goes on from the small one steers, as from
    // anywhere on the map: the village gets the touch where it began, and
    // takes hold of it (the engine's own pointer capture)
    wider.addEventListener("pointerdown", (event) => {
        steered = false;
        finger = event.pointerType === "mouse" ? null : event;
    });
    wider.addEventListener("pointermove", (event) => {
        if (event.pointerId !== finger?.pointerId || Math.hypot(event.clientX - finger.clientX, event.clientY - finger.clientY) < STEERS) return;
        const from = finger;
        finger = null;
        steered = true;
        for (const [type, { pointerId, pointerType, isPrimary, clientX, clientY }] of [["pointerdown", from], ["pointermove", event]]) {
            village.dispatchEvent(new PointerEvent(type, { pointerId, pointerType, isPrimary, clientX, clientY, bubbles: true, cancelable: true }));
        }
    });
    wider.addEventListener("click", (event) => {
        // Not at the end of that. A key that presses it has no detail
        if (steered && event.detail) return;
        sheet.box.showModal();
        draw();
    });
    $("village-atlas-close").addEventListener("click", () => sheet.box.close());
    // Beside it, where the press began there too
    const beside = (target) => target === sheet.box || target === sheet.room;
    sheet.box.addEventListener("mousedown", (event) => {
        pressed = event.target;
    });
    sheet.box.addEventListener("click", (event) => {
        if (beside(event.target) && beside(pressed)) sheet.box.close();
    });
    sheet.box.addEventListener("close", () => {
        // As many pixels as the screen has, given back
        for (const canvas of [large.base?.canvas, large.canvas]) if (canvas) canvas.width = canvas.height = 0;
        large.base = null;
        village.focus({ preventScroll: true });
        on.change?.();
    });
    // Nobody walks meanwhile: the engine listens to the window. It still
    // hears a key let go, or the player would walk on
    addEventListener("keydown", (event) => {
        if (sheet.box.open) event.stopPropagation();
    }, true);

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
            const { id = null, scale = null } = small.base ?? {};
            return { open, map: id, scale, others: shown === id ? others.length : 0, indoors: shown === id ? indoors.length : 0, large: large.base && { map: large.base.id, scale: large.base.scale } };
        },
    };
}
