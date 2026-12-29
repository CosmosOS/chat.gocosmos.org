/*
 * A picture sent in the room of a map, above the head of whoever sent it.
 *
 * Valour's bubbles hold words, so a picture was the words that name it. The
 * engine asks here before it writes a bubble (build.py): when the page has
 * the picture of that message, it is drawn in the bubble, with what was
 * written along under it. When it does not, the words are drawn, as upstream.
 *
 * The page hands over the image its log shows, once it has come: nothing is
 * asked of the network here. A canvas only ever draws the first picture of a
 * GIF. So for one that moves the page hands over what shows it behind the
 * canvas (host.js, `behind`). It is told here where, each time the bubble is
 * drawn, and the canvas is cut open there: what is drawn after the bubble goes
 * over the GIF, as over any other.
 *
 * Nothing here touches the page. So this file also runs under Node, where it
 * is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** The most a picture takes above a head, in tiles. */
export const WIDE = 4, HIGH = 3;
/**
 * And in pixels of the page. No less from afar, as on a phone, where it would
 * be a stamp. No more from near: it hides what is behind it, and a ghost
 * leaves 150 above its head (ghosts.js, sight).
 */
export const LESS_WIDE = 120, LESS_HIGH = 90, MOST_WIDE = 240, MOST_HIGH = 132;
/** The least of each side, in tiles: a strip is cut to it, from its middle. */
export const LEAST = 0.75;
/** Several from one person pile up: the last is whole, those before it smaller. */
export const BEFORE = 0.5;
/** A pixel of a small picture is no larger than one of the artwork, 16 to a tile. */
const GRID = 16;
/** Longer than any bubble stays (ms): past it a picture is let go at the next one. */
const KEPT_MS = 60000;

const pictures = new Map();     // message id -> { who, image, words, at }, the last sent last

/**
 * Has the bubble of a message show `image`, which is loaded, with `words`
 * under it. One with a `place` of its own is not drawn but told where it goes,
 * and shows through the canvas.
 */
export function keepPicture(id, who, image, words = "", now = performance.now()) {
    for (const [other, { at }] of pictures) {
        if (now - at > KEPT_MS) {
            pictures.delete(other);
        }
    }
    pictures.set(String(id), { who: String(who), image, words: String(words), at: now });
}

/** The room there is for a picture, and for the lines under it, at `px` pixels a tile. */
const room = (px) => [Math.min(MOST_WIDE, Math.max(LESS_WIDE, WIDE * px)), Math.min(MOST_HIGH, Math.max(LESS_HIGH, HIGH * px))];

/** The size a picture is drawn at, and the part of it that is: all but for a strip. */
export function fit(wide, high, px, share = 1) {
    const [most, highest] = room(px);
    const scale = Math.min(most * share / wide, highest * share / high, px / GRID);
    const width = Math.max(LEAST * share * px, wide * scale), height = Math.max(LEAST * share * px, high * scale);
    const cover = Math.max(width / wide, height / high);
    return { width, height, sw: width / cover, sh: height / cover };
}

/** A line that fits: `wrap` leaves whole a word longer than a line, as an address is. */
function cut(ctx, text, most) {
    if (ctx.measureText(text).width <= most) {
        return text;
    }
    const letters = Array.from(text);
    while (letters.length && ctx.measureText(letters.join("") + "…").width > most) {
        letters.pop();
    }
    return letters.join("") + "…";
}

/**
 * Draws the bubble of a message that has a picture, its foot at `bottom` and
 * its middle at `center`, and says how high it is. Draws nothing and says
 * null for any other message. `tail` for the bubble nearest the head, `wrap`
 * the engine's own way of cutting words into lines. The box is drawn as the
 * engine draws one of words (drawBubble).
 */
export function drawPictured(ctx, id, px, center, bottom, alpha, tail, wrap) {
    const picture = pictures.get(String(id));
    if (!picture) {
        return null;
    }
    const { who, image, words } = picture;
    const last = [...pictures.values()].findLast((other) => other.who === who) === picture;
    const { width, height, sw, sh } = fit(image.naturalWidth, image.naturalHeight, px, last ? 1 : BEFORE);

    ctx.save();
    ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
    const size = Math.min(15, Math.max(10, Math.round(px * 0.24)));
    ctx.font = `500 ${size}px sans-serif`;
    const [most] = room(px);
    const lines = words ? wrap(ctx, words, most).map((text) => cut(ctx, text, most)) : [];
    const edge = size * 0.35, line = size * 1.25;
    const boxWidth = Math.max(width, ...lines.map((text) => ctx.measureText(text).width)) + edge * 2;
    const boxHeight = height + edge * 2 + (lines.length ? lines.length * line + edge : 0);
    const left = center - boxWidth / 2, top = bottom - boxHeight;

    ctx.fillStyle = "rgba(16, 18, 26, 0.88)";
    ctx.strokeStyle = "rgba(255, 255, 255, 0.18)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(left, top, boxWidth, boxHeight, size * 0.5);
    ctx.fill();
    ctx.stroke();
    if (tail) {
        ctx.beginPath();
        ctx.moveTo(center - size * 0.32, bottom);
        ctx.lineTo(center, bottom + size * 0.45);
        ctx.lineTo(center + size * 0.32, bottom);
        ctx.closePath();
        ctx.fill();
    }

    ctx.fillStyle = "#f2f4f8";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (let i = 0; i < lines.length; i++) {
        ctx.fillText(lines[i], center, top + edge * 2 + height + i * line);
    }

    ctx.beginPath();
    ctx.roundRect(center - width / 2, top + edge, width, height, size * 0.3);
    if (image.place) {
        image.place(center - width / 2, top + edge, width, height);
        // Of a bubble that fades, the canvas is only half open
        ctx.globalCompositeOperation = "destination-out";
        ctx.fill();
    } else {
        // The engine draws its pixels sharp. A photograph made small so is noise
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.clip();
        ctx.drawImage(image, (image.naturalWidth - sw) / 2, (image.naturalHeight - sh) / 2, sw, sh,
            center - width / 2, top + edge, width, height);
    }
    ctx.restore();
    return boxHeight;
}
