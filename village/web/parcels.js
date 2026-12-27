/*
 * The parcels of the village: whose they are, and the sign before each.
 *
 * The live server (live.py) says who has which. Here that becomes what the
 * engine draws of a parcel, green for one's own, yellow for one nobody has,
 * and what it asks to tell where one may furnish (build.py). The sign is
 * drawn here too, when the engine asks for it at each drawing: a board in
 * the artwork's own pixels, with a name on it.
 *
 * Nothing here touches the page or the network.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { basesOf } from "./bases.js";

// What a sign says of a parcel nobody has, and of one whose member has no
// name here: a guest is told that it is taken, not by whom
const FREE = "Free", TAKEN = "Taken";
// Pixels of the artwork to a tile, and the sign in those: the board, its
// feet, and how far from the parcel it stands
const GRID = 16, BOARD = 8, FEET = 2, OFF = 1, SIDE = 3;
// From which column of its parcel, right of the way that leads to a door
const COLUMN = 5.25;
const WOOD = { edge: "#5b3a22", board: "#b98352", light: "#d3a06b", words: "#2e1a0c" };

const drawn = new Map();    // plot id -> its sign as last drawn, in tiles: { x, y, width, height }

const overlap = (a, b) => a.x < b.x + b.width && a.x + a.width > b.x && a.y < b.y + b.height && a.y + a.height > b.y;

export function makeParcels(scene) {
    const parcels = new Map();      // id -> { map, plot }: those a member may claim
    for (const map of scene.maps) {
        for (const plot of map.plots ?? []) {
            if (!plot.claimable) continue;
            parcels.set(plot.id, { map: map.id, plot });
            // Nothing is said of them before somebody told whose they are
            Object.assign(plot, { forSale: false, kept: false });
        }
    }
    let known = false;

    return {
        /** Whose they are: { id: user id }, "" for somebody without saying who. `me`: the player's own id, or null. */
        tell(owners, me) {
            known = !!owners && typeof owners === "object";
            for (const [id, { plot }] of parcels) {
                const owner = known && typeof owners[id] === "string" ? owners[id] : null;
                const mine = !!owner && owner === me;
                Object.assign(plot, {
                    forSale: known && owner === null, kept: owner !== null && !mine, isOwnedByLocalMember: mine,
                    // The name stays while it is the same member's
                    ownerName: owner === null ? null : owner && owner === plot.ownerMemberId ? plot.ownerName : TAKEN,
                    ownerMemberId: owner || null,
                });
            }
        },
        /** The name of a member, for the sign of theirs. */
        name(userId, name) {
            for (const { plot } of parcels.values()) if (plot.ownerMemberId === userId && name) plot.ownerName = name;
        },
        /** Whether its member's name is known here. */
        named: (plot) => !!plot.ownerMemberId && plot.ownerName !== TAKEN,
        /** Those who have one, by their id. */
        get owners() { return [...new Set([...parcels.values()].map(({ plot }) => plot.ownerMemberId).filter(Boolean))]; },
        /** The player's own, or null. */
        get mine() { return [...parcels.values()].find(({ plot }) => plot.isOwnedByLocalMember)?.plot ?? null; },
        /** "free", "mine", "theirs", or null for a plot nobody claims, or while nothing was told. */
        state(plot) {
            if (!known || !parcels.has(plot?.id)) return null;
            return plot.forSale ? "free" : plot.isOwnedByLocalMember ? "mine" : "theirs";
        },
        /** Whether that piece stands on the parcel of another. */
        kept: (map, piece) => [...parcels.values()].some((parcel) => parcel.map === map && parcel.plot.kept && basesOf(piece).some((box) => overlap(box, parcel.plot))),
        /** The parcel whose sign is at that place of a map, in tiles, or null. */
        signAt(map, x, y) {
            for (const [id, sign] of drawn) {
                if (parcels.get(id)?.map === map && overlap({ x, y, width: 0, height: 0 }, sign)) return id;
            }
            return null;
        },
    };
}

/**
 * The engine, once the ground is drawn and before what stands on it: the
 * signs, and while one furnishes a shade over the parcels that are not one's
 * own. `px` is a tile, in pixels of the page.
 */
export function drawParcels(ctx, map, px, cameraX, cameraY, width, height, furnishing) {
    drawn.clear();
    for (const plot of map.plots ?? []) {
        if (!plot.claimable) continue;
        const left = plot.x * px - cameraX, top = plot.y * px - cameraY;
        const right = left + plot.width * px, bottom = top + plot.height * px;
        if (right < 0 || left > width || bottom + px < 0 || top > height) continue;
        if (furnishing && (plot.kept || plot.forSale)) {
            ctx.fillStyle = "rgba(24, 27, 32, 0.34)";
            ctx.fillRect(left, top, right - left, bottom - top);
        }
        const words = plot.forSale ? FREE : plot.ownerName;
        if (words) drawn.set(plot.id, sign(ctx, words, plot, px, cameraX, cameraY));
    }
}

function sign(ctx, words, plot, px, cameraX, cameraY) {
    const dot = px / GRID;
    // As the engine writes the name of a member
    const size = Math.max(9, Math.round(px * 0.26));
    ctx.save();
    ctx.font = `600 ${size}px system-ui, sans-serif`;
    // A whole number of the artwork's pixels, and never out of its parcel: a
    // name too long for that is cut
    const board = (text) => Math.ceil(ctx.measureText(text).width / dot) + 2 * SIDE;
    const letters = Array.from(words);
    while (board(words) > plot.width * GRID && letters.length > 1) {
        letters.pop();
        words = letters.join("").trimEnd() + "…";
    }
    const wide = board(words);
    const from = Math.max(0, Math.min(COLUMN * GRID, plot.width * GRID - wide));
    const x = plot.x * GRID + Math.round(from), y = (plot.y + plot.height) * GRID + OFF;
    // Each edge on a whole pixel of the screen: a pixel of the board is then
    // as sharp as those of the artwork, whatever the zoom
    const fill = (color, dx, dy, w, h) => {
        const a = Math.round((x + dx) * dot - cameraX), b = Math.round((y + dy) * dot - cameraY);
        ctx.fillStyle = color;
        ctx.fillRect(a, b, Math.round((x + dx + w) * dot - cameraX) - a, Math.round((y + dy + h) * dot - cameraY) - b);
    };
    fill(WOOD.edge, 2, BOARD, 2, FEET);
    fill(WOOD.edge, wide - 4, BOARD, 2, FEET);
    // Its corners are left out
    fill(WOOD.edge, 1, 0, wide - 2, BOARD);
    fill(WOOD.edge, 0, 1, wide, BOARD - 2);
    fill(WOOD.board, 1, 1, wide - 2, BOARD - 2);
    fill(WOOD.light, 1, 1, wide - 2, 1);
    ctx.fillStyle = WOOD.words;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(words, (x + wide / 2) * dot - cameraX, (y + BOARD / 2 + 0.4) * dot - cameraY);
    ctx.restore();
    return { x: x / GRID, y: y / GRID, width: wide / GRID, height: (BOARD + FEET) / GRID };
}
