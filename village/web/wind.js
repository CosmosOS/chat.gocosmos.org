/*
 * The wind in what grows: trees and bushes lean with it, and in a storm what
 * stands outside is shaken too.
 *
 * Not Valour's, whose village holds every plant still, and not drawn by
 * LimeZu, whose packs have no tree in the wind: a plant is one picture, and
 * this draws that picture leaning. Its foot stands (the trunk, the planter)
 * and the rows above it move to the side, the top one the most and each row
 * under it less, by whole pixels of the picture: every row shown is a row
 * LimeZu drew, moved.
 *
 * Which pictures, and which of their rows, is said by the tileset's manifest
 * (`sway`, written by build.py from sky.py). The engine asks here for each of
 * them, at each picture of the screen (build.py, the rule on drawDecoration).
 *
 * Where the wind goes and how hard it pushes is the sky's (sky.js), the same
 * for everyone. The gusts are of the page's clock and of the place of the
 * plant: two members do not see the same one at the same instant, and
 * nothing is sent.
 *
 * Nothing here touches the page but the canvases it draws on. So this file
 * also runs under Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { sky } from "./sky.js";

/** How fast the gusts come (radians a second), from where in their turn. How strong they are is the weather's. */
const GUSTS = [[1.5, 0], [3.3, 1.3], [6.1, 4.1]];
/** The furthest a row goes, in pixels of the picture. */
export const FURTHEST = 12;

/**
 * How hard the wind pushes on a tile at a moment of the page's clock (ms),
 * and where to: above 0 to the right, under it to the left. 1 is as hard as
 * on a fine day, a storm goes to 4.
 */
export function wind(now, x, y, { side, push, gusts } = sky()) {
    // It comes from where it blows, and a little from above: a gust takes five
    // seconds to cross the commons, so a row of trees leans one after another
    const at = now / 1000 - side * x * 0.09 - y * 0.035;
    let blows = push;
    GUSTS.forEach(([pace, from], n) => {
        blows += gusts[n] * Math.sin(at * pace + from);
    });
    // It rises and falls over twenty seconds and never quite drops
    return side * blows * (0.85 + 0.15 * Math.sin(at * 0.31));
}

/**
 * A picture of `height` rows as bands, from its top down: [first row, the
 * row after its last, pixels to the right]. `sway` says which rows lean
 * (`top` to `rows`, counted from the picture's top), how far the top one
 * goes (`reach`, in pixels of the picture, when the wind pushes by 1), from
 * which push on (`least`), and how far the whole of it is shoved (`slide`).
 * The last band is the foot. It never moves, unless the picture is shoved.
 */
export function bands(sway, lean, height) {
    const push = Math.max(0, Math.abs(lean) - (sway.least ?? 0));
    const side = lean < 0 ? -1 : 1;
    const span = sway.rows - sway.top;
    // By quarters of a pixel, so that a picture leans in few enough ways to be kept
    const far = Math.min(FURTHEST, Math.round(push * sway.reach * 4) / 4);
    const shoved = Math.min(3, Math.round(push * (sway.slide ?? 0)));
    const out = [];
    let from = 0;
    for (let shift = Math.round(far); shift >= 1; shift--) {
        // The middle of row r leans far * (rows - r - 0.5) / span: this is
        // the last row to go `shift` pixels or more
        const to = Math.min(sway.rows, Math.floor(sway.rows - 0.5 - (shift - 0.5) * span / far) + 1);
        // Above `top` the picture is empty: no band for those rows alone
        if (to > sway.top && to > from) {
            out.push([from, to, side * (shift + shoved)]);
            from = to;
        }
    }
    out.push([from, height, shoved ? side * shoved : 0]);
    return out;
}

// The pictures as they lean, each drawn once: a storm leans two hundred trees
// at every picture of the screen, and there are only so many ways to lean
const KEPT = 1500;
const leaning = new Map();
let of = null;          // the atlas they were cut from

function leaned(sprite, parts) {
    if (of !== sprite.image || leaning.size > KEPT) {
        leaning.clear();
        of = sprite.image;
    }
    const key = sprite.sx + "," + sprite.sy + ":" + parts.map(([from, , shift]) => from + ">" + shift).join();
    let canvas = leaning.get(key);
    if (!canvas) {
        const width = sprite.sw + 2 * (FURTHEST + 3);
        canvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(width, sprite.sh)
            : Object.assign(document.createElement("canvas"), { width, height: sprite.sh });
        const ctx = canvas.getContext("2d");
        for (const [from, to, shift] of parts) {
            ctx.drawImage(sprite.image, sprite.sx, sprite.sy + from, sprite.sw, to - from, FURTHEST + 3 + shift, from, sprite.sw, to - from);
        }
        leaning.set(key, canvas);
    }
    return canvas;
}

/**
 * Draws a picture that sways, where the engine would draw it still (`x`,
 * `y`, `width`, `height`, in the canvas's own units). Answers false when
 * nothing leans at this moment: the picture is then left to the engine, drawn
 * as any other.
 *
 * It is drawn whole, its rows moved beforehand in the picture's own pixels:
 * its foot is where the engine puts it, and no band is scaled apart from the
 * others, which would show as a line between two of them.
 */
export function drawSwaying(ctx, sprite, x, y, width, height, sway, lean) {
    const parts = bands(sway, lean, sprite.sh);
    if (parts.length < 2 && !parts[0][2]) return false;
    const pixel = width / sprite.sw, more = (FURTHEST + 3) * pixel;
    ctx.drawImage(leaned(sprite, parts), x - more, y, width + 2 * more, height);
    return true;
}

/** How far what lies on the ground is shoved, in pixels of the artwork: it rolls with the gusts of a storm, and back. */
export function shoved(now, x, y) {
    const lean = wind(now, x, y);
    return Math.sign(lean) * Math.min(3, Math.round(Math.max(0, Math.abs(lean) - 1.1) * 1.3));
}
