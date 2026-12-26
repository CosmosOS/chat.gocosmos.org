/*
 * The wind in what grows: trees and bushes lean with it.
 *
 * Not Valour's, whose village holds every plant still, and not drawn by
 * LimeZu, whose packs have no tree in the wind: a plant is one picture, and
 * this draws that picture leaning. Its foot stands (the trunk, the planter)
 * and the rows above it move to the side, the top one the most and each row
 * under it less, by whole pixels of the picture: every row shown is a row
 * LimeZu drew, moved.
 *
 * Which pictures, and which of their rows, is said by the tileset's manifest
 * (`sway`, written by build.py). The engine asks here for each of them, at
 * each picture of the screen (build.py, the rule on drawDecoration).
 *
 * Worked out from the page's clock and the place of the plant: two members
 * do not see the same gust at the same instant, and nothing is sent.
 *
 * Nothing here touches the page. So this file also runs under Node, where it
 * is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** What the wind is made of: how strong, how fast (radians a second), from where in its turn. */
const GUSTS = [[0.95, 1.5, 0], [0.5, 3.3, 1.3], [0.25, 6.1, 4.1]];

/**
 * How hard the wind pushes on a tile at a moment of the page's clock (ms):
 * from -1, all the way to the left, to 1, all the way to the right.
 */
export function wind(now, x, y) {
    // It comes from the left and a little from above: a gust takes five
    // seconds to cross the commons, so a row of trees leans one after another
    const at = now / 1000 - x * 0.09 - y * 0.035;
    let push = 0;
    for (const [strength, pace, from] of GUSTS) {
        push += strength * Math.sin(at * pace + from);
    }
    // It rises and falls over twenty seconds and never quite drops, and a
    // plant leans no further than all the way
    return Math.max(-1, Math.min(1, push * (0.8 + 0.2 * Math.sin(at * 0.31))));
}

/**
 * A picture of `height` rows as bands, from its top down: [first row, the
 * row after its last, pixels to the right]. `sway` says which rows lean
 * (`top` to `rows`, counted from the picture's top) and how far the top one
 * goes at most (`reach`, in pixels of the picture). The last band is the
 * foot, which never moves; it is the only one when nothing leans.
 */
export function bands(sway, lean, height) {
    const span = sway.rows - sway.top;
    const far = Math.min(1, Math.abs(lean)) * sway.reach;
    const side = lean < 0 ? -1 : 1;
    const out = [];
    let from = 0;
    for (let shift = Math.round(far); shift >= 1; shift--) {
        // The middle of row r leans far * (rows - r - 0.5) / span: this is
        // the last row to go `shift` pixels or more
        const to = Math.min(sway.rows, Math.floor(sway.rows - 0.5 - (shift - 0.5) * span / far) + 1);
        // Above `top` the picture is empty: no band for those rows alone
        if (to > sway.top && to > from) {
            out.push([from, to, side * shift]);
            from = to;
        }
    }
    out.push([from, height, 0]);
    return out;
}

/**
 * Draws a picture that sways, where the engine would draw it still (`x`,
 * `y`, `width`, `height`, in the canvas's own units; `ratio` is how many
 * pixels of the screen one of them is). Answers false when nothing leans at
 * this moment: the picture is then left to the engine, drawn as any other.
 *
 * Each band is the whole picture, as the engine draws it, seen through a
 * slit and moved to the side by whole pixels of the screen. So the foot is
 * the engine's own drawing, pixel for pixel, and no band is scaled apart
 * from the others, which would show as a line between two of them.
 */
export function drawSwaying(ctx, sprite, x, y, width, height, sway, lean, ratio) {
    const parts = bands(sway, lean, sprite.sh);
    if (parts.length < 2) {
        return false;
    }
    const scale = height / sprite.sh;
    // The first row of the screen that shows row `row` of the picture
    const edge = row => Math.ceil((y + row * scale) * ratio - 0.5) / ratio;
    for (const [from, to, shift] of parts) {
        const top = from === 0 ? Math.floor(y) - 1 : edge(from);
        const bottom = to === sprite.sh ? Math.ceil(y + height) + 1 : edge(to);
        if (bottom <= top) {
            continue;
        }
        ctx.save();
        ctx.beginPath();
        ctx.rect(x - width, top, width * 3, bottom - top);
        ctx.clip();
        ctx.drawImage(sprite.image, sprite.sx, sprite.sy, sprite.sw, sprite.sh,
            x + Math.round(shift * scale * ratio) / ratio, y, width, height);
        ctx.restore();
    }
    return true;
}
