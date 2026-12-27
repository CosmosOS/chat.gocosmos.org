/*
 * The pieces that say something: the old tree, the mushroom, the backpacks,
 * and what a member reads aloud from a book.
 *
 * The live server picks the line and tells everyone on the map (live.py,
 * Voices). The page pushes it as a bubble of the engine, whose speaker is no
 * member: the engine asks here where that one is, and has the bubble drawn
 * here too (build.py). Its own would cut a line after three rows, in letters
 * of 10 pixels, and these are there to be read.
 *
 * Nothing here touches the page. So this file also runs under Node, where it
 * is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** How high above its foot a piece speaks from, in tiles: a tree from its branches, a house from under its roof. */
export const MOUTH = 3.4;
// The engine puts the foot of a bubble this much above the place it is given
// (drawBubbles: 0.42 of a tile over the middle of a head, which is at 0.35)
const RAISED = 0.07;
/**
 * Its letters and its widest row, in pixels of the page whatever the zoom,
 * and how near it comes to the sides of the window, and to its top, where
 * the page's own bar is (village.css).
 */
export const SIZE = 13, WIDE = 250, EDGE = 8, UNDER = 72;

// How high a member's line may start over the window and still be kept in it, in tiles
const HEAD = 1;

const voices = new Map();   // speaker -> { map, where }
const readers = new Map();  // user id -> the lines they read aloud, the last one at the end

/** Who says it, for the engine: no Matrix id begins so. */
export const speakerOf = (id) => "piece " + id;

/**
 * The place the engine is given for a piece: over the middle of its ground,
 * at the top of its picture (`high` tiles) or at MOUTH when that is lower.
 */
export function mouthOf(piece, high) {
    return { x: piece.x + piece.width / 2 - 0.5, y: piece.y + piece.height - Math.min(high, MOUTH) + RAISED };
}

/** `where()` is asked at each picture, as a piece may be moved meanwhile: a place, or null once it is gone. */
export function speak(speaker, map, where) {
    voices.set(speaker, { map: String(map), where });
}

/** A member reads that line: it is drawn as a piece's, over them, whom the engine knows where to find. */
export function recite(userId, text) {
    readers.set(String(userId), [...(readers.get(String(userId)) ?? []).slice(-4), text]);
}

/** Where that speaker is on a map, for the engine. Null for anyone else. */
export function voiceAt(speaker, map) {
    const voice = voices.get(speaker);
    return voice?.map === String(map) ? voice.where() : null;
}

/** Words into rows, all of them: a row may be one word wider than `most`. */
function rowsOf(ctx, text, most) {
    const rows = [];
    for (const word of text.split(" ")) {
        const longer = rows.length ? rows.at(-1) + " " + word : word;
        if (!rows.length || ctx.measureText(longer).width > most) rows.push(word);
        else rows[rows.length - 1] = longer;
    }
    return rows;
}

/**
 * Draws what a piece says, the foot of its bubble at `bottom` and its middle
 * at `center`, and says how high it is. Null, and nothing drawn, for any
 * other speaker, and for what a member says that they do not read. A piece
 * says one thing at a time: only its `last` line shows, and of what a member
 * reads the last one too, whatever they said since. `across` is the width of the window: the bubble stays inside it, and
 * under the bar at its top for as long as the foot of the piece shows. The box is
 * drawn as the engine draws one (drawBubble).
 */
export function drawSaid(ctx, speaker, text, px, center, bottom, across, alpha, last) {
    const reads = readers.get(String(speaker));
    if (!voices.has(speaker) && !reads?.includes(text)) return null;
    if (reads ? reads.at(-1) !== text : !last) return 0;
    ctx.save();
    ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
    ctx.font = `500 ${SIZE}px sans-serif`;
    const beside = SIZE * 0.7, over = SIZE * 0.5, row = SIZE * 1.3;
    const rows = rowsOf(ctx, text, Math.min(WIDE, across - 2 * (EDGE + beside)));
    const width = Math.max(...rows.map((words) => ctx.measureText(words).width)) + 2 * beside;
    const height = rows.length * row + 2 * over;
    const seen = center >= 0 && center <= across && bottom + (reads ? HEAD : MOUTH) * px > 0;
    const left = seen ? Math.max(EDGE, Math.min(center - width / 2, across - EDGE - width)) : center - width / 2;
    const top = seen ? Math.max(UNDER, bottom - height) : bottom - height;

    ctx.fillStyle = "rgba(16, 18, 26, 0.88)";
    ctx.strokeStyle = "rgba(255, 255, 255, 0.18)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(left, top, width, height, SIZE * 0.5);
    ctx.fill();
    ctx.stroke();
    // Its tail, from the box to the piece, clear of the rounded corners
    const tail = Math.max(left + SIZE, Math.min(center, left + width - SIZE));
    ctx.beginPath();
    ctx.moveTo(tail - SIZE * 0.4, top + height);
    ctx.lineTo(tail, top + height + SIZE * 0.55);
    ctx.lineTo(tail + SIZE * 0.4, top + height);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = "#f2f4f8";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    rows.forEach((words, n) => ctx.fillText(words, left + width / 2, top + over + (row - SIZE) / 2 + n * row));
    ctx.restore();
    return height;
}
