/*
 * What is painted in the village: the ground, and the walls.
 *
 * The scene has the world as it was built. The live server (live.py) keeps
 * what members painted since, and says it by name: which ground a tile has,
 * which style of wall stands on it. Which picture that makes, where two
 * grounds meet or a wall turns, is worked out here with the engine's own
 * rules (its modules, handed over by host.js), so that a stroke looks the
 * same when it is drawn and once it is kept.
 *
 * The engine shows a stroke before it is kept, and changes the tiles of the
 * map for it. So the world as built is a copy here, and what goes on the map
 * is another.
 *
 * Nothing here touches the page or the network.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// How deep the engine draws them. A ground tile under that was set by hand:
// it is of no ground, and nothing joins it
const GROUND = -100, WALL = 10;

/** Tiles as the server is told them: short rows, [x, y, how many, ...]. */
export function rowsOf(tiles) {
    const rows = [];
    for (const { x, y } of [...tiles].sort((a, b) => a.y - b.y || a.x - b.x)) {
        const last = rows.length - 3;
        if (last >= 0 && rows[last + 1] === y && rows[last] + rows[last + 2] === x) rows[last + 2]++;
        else rows.push(x, y, 1);
    }
    return rows;
}

/** And back: the tiles of such rows that are on a map, by their number on it. */
function tilesOf(rows, { width, height }) {
    const tiles = [];
    if (!Array.isArray(rows) || !rows.every(Number.isInteger)) return tiles;
    for (let i = 0; i + 2 < rows.length; i += 3) {
        const [x, y, many] = rows.slice(i, i + 3);
        if (y < 0 || y >= height) continue;
        for (let at = Math.max(0, x); at < Math.min(width, x + many); at++) tiles.push(y * width + at);
    }
    return tiles;
}

/**
 * tiles, walls: the engine's modules (VillageTileRendering, VillageWallRendering).
 * To be called once the rooms of the houses are among the maps (houses.js).
 */
export function makePaint(scene, tiles, walls) {
    const given = scene.paint ?? { grounds: [], terrains: [], tiles: [] };
    const definitions = tiles.normalizeTileDefinitions(given.tiles);
    const index = tiles.buildTerrainIndex(tiles.normalizeTerrainDefinitions(given.terrains), definitions);
    const terrain = new Map(definitions.map((tile) => [tile.key, tile.terrainKey]));
    const styles = new Set((scene.buildWallSets ?? []).map((set) => set.key));
    const styleOf = (item) => walls.parseWallDefinitionKey(item.definitionKey)?.wallSetKey ?? null;

    // map id -> the map, its ground and walls as built, and what was painted
    // over them, all by the number of the tile: a ground, a style, "" for a
    // wall that is gone
    const places = new Map();
    for (const map of scene.maps) {
        const ground = new Map(), standing = new Map();
        for (const item of [...map.groundTiles].sort((a, b) => a.zIndex - b.zIndex)) {
            if (item.zIndex > GROUND) continue;
            const at = item.y * map.width + item.x;
            ground.set(at, [...(ground.get(at) ?? []), { ...item }]);
        }
        for (const item of map.decorations) if (styleOf(item)) standing.set(item.y * map.width + item.x, item);
        places.set(map.id, { map, ground, standing, painted: new Map(), walled: new Map() });
    }

    const made = (id, key, x, y, zIndex, blocksMovement) => ({
        id, kind: key, definitionKey: key, x, y, width: 1, height: 1, zIndex, color: "#4e7a43", textureUrl: null,
        blocksMovement, rotation: 0, ownerMemberId: null, isOwnedByLocalMember: false,
    });

    /** The ground of a map as it is drawn: what was painted, and the tiles beside it that meet it. */
    function groundOf({ map, ground, painted }) {
        if (!painted.size) return [...ground.values()].flat();
        const { width, height } = map;
        const grid = new Array(width * height).fill(map.mapKind === "Outdoor" ? "grass" : "");
        for (const [at, [first]] of ground) grid[at] = first.zIndex === GROUND ? terrain.get(first.definitionKey) ?? "" : "";
        for (const [at, key] of painted) grid[at] = key;
        const near = new Set();
        for (const at of painted.keys()) {
            const x = at % width, y = Math.floor(at / width);
            for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
                if (x + dx >= 0 && x + dx < width && y + dy >= 0 && y + dy < height) near.add((y + dy) * width + x + dx);
            }
        }
        const drawn = [];
        for (const [at, items] of ground) if (!near.has(at)) drawn.push(...items);
        for (const at of near) {
            const x = at % width, y = Math.floor(at / width), items = ground.get(at) ?? [];
            // None where there was none: the grass outdoors is no tile
            const tile = painted.has(at) || items.length ? tiles.resolveTerrainCell(grid, width, height, x, y, index) : null;
            if (!tile) drawn.push(...items);
            else if (painted.has(at)) drawn.push(made(`p${x}.${y}`, tile.key, x, y, GROUND, false));
            else drawn.push({ ...items[0], kind: tile.key, definitionKey: tile.key }, ...items.slice(1));
        }
        return drawn;
    }

    /** The walls of a map: each drawn by which others are around it. */
    function wallsOf({ map, standing, walled }) {
        const { width } = map, now = new Map([...standing].map(([at, item]) => [at, styleOf(item)]));
        for (const [at, style] of walled) {
            if (style) now.set(at, style);
            else now.delete(at);
        }
        const has = (x, y) => x >= 0 && x < width && now.has(y * width + x);
        return [...now].map(([at, style]) => {
            const x = at % width, y = Math.floor(at / width);
            const key = walls.makeWallDefinitionKey(style, walls.resolveWallFrame(walls.getWallNeighborMask(has, x, y)));
            return made(standing.get(at)?.id ?? `w${x}.${y}`, key, x, y, WALL, true);
        });
    }

    /** Takes in what is told of some tiles of a map. */
    function take(place, { ground, walls: walled } = {}) {
        for (const [key, rows] of Object.entries(ground ?? {})) {
            for (const at of tilesOf(rows, place.map)) {
                if (index.has(key)) place.painted.set(at, key);
                else place.painted.delete(at);
            }
        }
        for (const [key, rows] of Object.entries(walled ?? {})) {
            for (const at of tilesOf(rows, place.map)) {
                if (key ? styles.has(key) : place.standing.has(at)) place.walled.set(at, key);
                // None now, and none was built
                else if (!key) place.walled.delete(at);
            }
        }
    }

    return {
        /** What one may paint the ground with. */
        grounds: given.grounds,
        /** Somebody painted: the map it is of, or null for one there is not. */
        change({ map, ...told } = {}) {
            if (!places.has(map)) return null;
            take(places.get(map), told);
            return map;
        },
        /**
         * All that was painted since the world was built: the maps that have
         * some, or had until now. Whatever is shown, this makes it right.
         */
        all(maps) {
            const changed = [];
            for (const [id, place] of places) {
                const had = place.painted.size + place.walled.size;
                place.painted.clear();
                place.walled.clear();
                if (maps?.[id]) take(place, maps[id]);
                if (had + place.painted.size + place.walled.size) changed.push(id);
            }
            return changed;
        },
        /** Puts on a map of the scene what it now shows. The rugs and the furniture stay as they are. */
        lay(id) {
            const place = places.get(id), { map } = place;
            map.groundTiles = [...groundOf(place).map((item) => ({ ...item })), ...map.groundTiles.filter((item) => item.zIndex > GROUND)];
            map.decorations = [...map.decorations.filter((item) => !styleOf(item)), ...wallsOf(place)];
        },
        /** How many tiles are not as they were built. */
        get count() { return [...places.values()].reduce((sum, { painted, walled }) => sum + painted.size + walled.size, 0); },
        /** The tile of the wall that has that id, or null for anything else. */
        wall(mapId, id) {
            const item = places.get(mapId)?.map.decorations.find((piece) => piece.id === id && styleOf(piece));
            return item ? { x: item.x, y: item.y } : null;
        },
    };
}

const own = (map) => (map?.plots ?? []).filter((plot) => plot.claimable && plot.isOwnedByLocalMember);
const strokes = (tool) => tool === "Paint" || tool === "Walls";

/**
 * The engine: whether one may paint that tile, as far as the page knows. A
 * parcel is its member's; everything else is of whoever the map says
 * (`paintable`, host.js). True for any other tool.
 */
export function paintFits(map, tool, x, y) {
    if (!strokes(tool)) return true;
    const plot = (map.plots ?? []).find((item) => item.claimable && x >= item.x && y >= item.y && x < item.x + item.width && y < item.y + item.height);
    return plot ? !!plot.isOwnedByLocalMember : !!map.paintable;
}

/** The engine: the land that shows as one's to paint, or null for any other tool. */
export function paintAreas(map, tool) {
    if (!strokes(tool)) return null;
    return map.paintable ? [{ x: 0, y: 0, width: map.width, height: map.height }] : own(map);
}
