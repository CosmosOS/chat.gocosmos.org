/*
 * Who sits, and where. Nobody does in Valour's village: a member stands on a
 * tile, and a chair is a tile one cannot stand on.
 *
 * Here whoever sits keeps the tile they came from, for the engine and for
 * the live server: that is where a step starts again. They are only drawn on
 * the seat instead, and what they say is shown above it. The page says who
 * sits (objects.js for the player, host.js for the others), the engine asks
 * at each drawing (build.py).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// How long it takes to sit down, or to get up
const GLIDE_MS = 160;
// Drawn right before the seat, or right after it. What stands on a desk is
// a hundredth after the desk: nothing comes in between
const APART = 0.005;

const held = new Map();     // user id -> { place, on: sitting or getting up, since }

const same = (a, b) => a.map === b.map && a.x === b.x && a.y === b.y;

/**
 * That member sits there, or gets up with null. `place`: { map, x, y, front,
 * behind }, where x and y are those of a member drawn there, `front` the row
 * the seat is drawn at, and `behind` whether it hides them.
 */
export function seat(userId, place) {
    const id = String(userId), was = held.get(id);
    if (place) {
        if (!was?.on || !same(was.place, place)) held.set(id, { place, on: true, since: performance.now() });
    } else if (was?.on) {
        Object.assign(was, { on: false, since: performance.now() });
    }
}

/** Forgets everyone but those: they left the map. */
export function only(userIds) {
    const kept = new Set([...userIds].map(String));
    for (const id of [...held.keys()]) if (!kept.has(id)) held.delete(id);
}

/** Whether that member sits. */
export const sits = (userId) => held.get(String(userId))?.on ?? false;

function now(userId, mapId, x, y) {
    const id = String(userId), entry = held.get(id);
    if (!entry || entry.place.map !== mapId) return null;
    const { place, on, since } = entry;
    const part = Math.min(1, Math.max(0, (performance.now() - since) / GLIDE_MS));
    if (!on && part === 1) {
        held.delete(id);
        return null;
    }
    const down = on ? part : 1 - part;
    return { place, down, x: x + (place.x - x) * down, y: y + (place.y - y) * down };
}

/** Where a member who stands at x, y is drawn: there, or on their seat. */
export function seatedAt(userId, mapId, x, y) {
    const at = now(userId, mapId, x, y);
    return at ? { x: at.x, y: at.y } : { x, y };
}

/**
 * Adds a member who sits to what the engine is about to draw, in its order.
 * False for one who does not: the engine then draws them itself. `leaving`
 * is for the player, whose step takes them off the seat as it starts.
 */
export function drawSeated(drawables, userId, mapId, x, y, leaving, body, name) {
    if (leaving) seat(userId, null);
    const at = now(userId, mapId, x, y);
    if (!at) return false;
    const { front, behind } = at.place;
    const there = at.down >= 0.5;
    drawables.push({ sort: there ? front + (behind ? -APART : APART) : at.y + 1, draw: () => body(at.x, at.y) });
    // The back of the seat would cover their name
    if (there && behind) drawables.push({ sort: front + APART, draw: () => name(at.x, at.y) });
    return true;
}
