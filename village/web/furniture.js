/*
 * The furniture of the village, between the live server and the engine.
 *
 * The scene has the world as it was built. The live server (live.py) keeps
 * what members changed since, and says it as short entries, [id, key, x, y].
 * Here those become what the engine draws, and what it is handed to turn the
 * furniture it shows into the furniture there is (applyBuildResult).
 *
 * Nothing here touches the page or the network.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { isPlace } from "./bases.js";

// How deep a piece is drawn, by its layer: scene.py's LAYERS
const DEPTHS = { Floor: -10, Furniture: 0, Surface: 5 };

export function makeFurniture(scene) {
    const catalog = new Map((scene.buildCatalog ?? []).map((item) => [item.key, item]));
    const depth = (item) => DEPTHS[item.placementLayer] ?? 0;
    // map id -> its pieces by id: as built, and as shown now
    const built = new Map(), shown = new Map();
    for (const map of scene.maps) {
        const pieces = [...map.groundTiles, ...map.decorations].filter((item) =>
            catalog.has(item.definitionKey) && Object.values(DEPTHS).includes(item.zIndex));
        built.set(map.id, new Map(pieces.map((item) => [item.id, item])));
        shown.set(map.id, new Map(built.get(map.id)));
    }

    /** What the engine draws of an entry, or null for one that makes no sense here. */
    function drawn(mapId, entry) {
        if (!Array.isArray(entry)) return null;
        const [id, key, x, y] = entry;
        const item = catalog.get(key);
        if (typeof id !== "string" || !item || !isPlace(x) || !isPlace(y)) return null;
        // One of the world's own, moved: the same but for its place
        const before = built.get(mapId).get(id);
        if (before) return { ...before, x, y };
        return {
            id, kind: key, definitionKey: key, x, y, width: item.footprintWidth, height: item.footprintHeight,
            zIndex: depth(item), color: "#4e7a43", textureUrl: null, blocksMovement: item.blocksMovement,
            rotation: 0, ownerMemberId: null, isOwnedByLocalMember: false,
        };
    }

    return {
        /** A change made by somebody: what to hand the engine, or null when there is nothing to. */
        change({ map, put, gone } = {}) {
            const pieces = shown.get(map);
            if (!pieces) return null;
            const removedObjectIds = (Array.isArray(gone) ? gone : []).filter((id) => pieces.delete(id));
            const decorations = (Array.isArray(put) ? put : []).map((entry) => drawn(map, entry)).filter(Boolean);
            for (const piece of decorations) pieces.set(piece.id, piece);
            return removedObjectIds.length || decorations.length ? { mapId: map, removedObjectIds, decorations } : null;
        },
        /**
         * All that was changed since the world was built, map by map: a list
         * of what to hand the engine. Whatever is shown, this makes it right:
         * a connection that comes back has missed what was changed meanwhile.
         */
        all(maps) {
            const results = [];
            for (const [map, pieces] of shown) {
                const { put = [], gone = [] } = maps?.[map] ?? {};
                const wanted = new Map(built.get(map));
                for (const id of gone) wanted.delete(id);
                for (const piece of put.map((entry) => drawn(map, entry)).filter(Boolean)) wanted.set(piece.id, piece);
                const removedObjectIds = [...pieces.keys()].filter((id) => !wanted.has(id));
                const decorations = [...wanted.values()].filter((piece) => {
                    const now = pieces.get(piece.id);
                    return !now || now.definitionKey !== piece.definitionKey || now.x !== piece.x || now.y !== piece.y;
                });
                shown.set(map, wanted);
                if (removedObjectIds.length || decorations.length) results.push({ mapId: map, removedObjectIds, decorations });
            }
            return results;
        },
        /** Whether that is a piece of furniture on that map, and not its ground, a wall or a house. */
        has: (map, id) => shown.get(map)?.has(id) ?? false,
        /** That piece as it is shown now, or null: another object once it was moved. */
        piece: (map, id) => shown.get(map)?.get(id) ?? null,
        /** All of a map, as they are shown now. */
        of: (map) => [...(shown.get(map)?.values() ?? [])],
        /** How many pieces a map shows. */
        count: (map) => shown.get(map)?.size ?? 0,
    };
}
