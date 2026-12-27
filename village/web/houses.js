/*
 * The houses members build on their parcels, and the room inside each.
 *
 * The scene says what houses there are to build and what the room is like
 * (houses.py). The live server says which stand and where (live.py). Here
 * that becomes the buildings the engine draws and walks into, and a room for
 * each parcel: the same map for all, furnished by whoever lives there.
 *
 * The rooms are there from the start, whatever stands: what was furnished in
 * them is told with the rest, and outlives the house. One without a house has
 * no door that leads to it.
 *
 * Nothing here touches the page or the network.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { feetAt } from "./bases.js";

const cells = (house, list) => list.map(([dx, dy]) => ({ x: house.x + dx, y: house.y + dy }));
// Whether whoever stands at that place has a foot on that tile
const treads = (cell, x, y) => {
    const feet = feetAt(x, y);
    return feet.x < cell.x + 1 && feet.x + feet.width > cell.x && feet.y < cell.y + 1 && feet.y + feet.height > cell.y;
};

/** To be called before anything reads the maps of the scene: it adds the rooms. */
export function makeHouses(scene) {
    const given = scene.houses ?? { looks: [], inside: null, parcels: {} };
    const looks = new Map(given.looks.map((look) => [look.key, look]));
    const rooms = new Map();        // the id of a room -> { plot, map, room }
    for (const map of [...scene.maps]) {
        for (const plot of map.plots ?? []) {
            const parcel = given.parcels[plot.id];
            if (!parcel) continue;
            plot.houseTop = parcel.top;
            const room = structuredClone(given.inside);
            Object.assign(room, { id: parcel.inside, parentBuildingId: "house-" + plot.id, portals: [] });
            scene.maps.push(room);
            rooms.set(room.id, { plot, map, room });
        }
    }
    const built = new Map();        // the id of a building -> { room, look, x, y }
    const of = (buildingId) => rooms.get(built.get(buildingId)?.room) ?? null;

    /** What the engine draws and walks around, as scene.py makes the buildings of the world. */
    function building(id, look, x, y, { plot, room }) {
        const kind = look.house, at = { x, y };
        return {
            id, name: look.name, x, y, width: kind.w, height: kind.h, frontY: y + kind.front, color: "#d7c29d", roofColor: "#8d6049",
            hint: "", spriteKey: look.key, interiorMapId: room.id, plotId: plot.id,
            entranceTile: cells(at, [kind.door])[0], entranceTiles: cells(at, kind.doors),
            collisionRects: cells(at, kind.solid).map((cell) => ({ ...cell, width: 1, height: 1 })),
        };
    }

    return {
        /** What one may build, as pieces for the panel. */
        looks: given.looks,
        /**
         * Which stand: { the id of a parcel: [look, x, y] }. The ids of the
         * maps they stand on that changed: the engine is to look at them
         * again.
         */
        tell(houses) {
            const changed = new Set();
            for (const place of rooms.values()) {
                const { plot, map, room } = place, id = room.parentBuildingId;
                const [key, x, y] = Array.isArray(houses?.[plot.id]) ? houses[plot.id] : [];
                const look = looks.get(key);
                const now = look && Number.isInteger(x) && Number.isInteger(y) ? { room: room.id, look, x, y } : null;
                const was = built.get(id) ?? null;
                if (now ? was && was.look === look && was.x === x && was.y === y : !was) continue;
                changed.add(map.id);
                map.buildings = (map.buildings ?? []).filter((item) => item.id !== id);
                if (!now) {
                    // The way out stays: whoever is inside leaves by it
                    built.delete(id);
                    continue;
                }
                built.set(id, now);
                map.buildings.push(building(id, look, x, y, place));
                const [out] = cells(now, [look.house.back]);
                room.portals = [{ kind: "Exit", x: room.spawnTile.x, y: room.spawnTile.y, targetMapId: map.id, targetX: out.x, targetY: out.y, buildingId: id, color: "#c9f0ff" }];
            }
            return [...changed];
        },
        /** The parcel a building stands on, or null for one of the world's own. */
        plotOf: (buildingId) => of(buildingId)?.plot ?? null,
        /** The parcel whose room that map is, or null. */
        plotOfRoom: (mapId) => rooms.get(mapId)?.plot ?? null,
        /** Whether one may be on that map: any but the room of a house that does not stand. */
        open: (mapId) => !rooms.has(mapId) || built.has(rooms.get(mapId).room.parentBuildingId),
        /** The map the house of that room stood on. */
        outside: (mapId) => rooms.get(mapId)?.map.id ?? null,
        /** Whether a house stands on that parcel. */
        on: (plotId) => built.has("house-" + plotId),
        /** Where somebody goes who stands where a house does: before its door. Null for anyone else. */
        aside(mapId, x, y) {
            for (const [id, house] of built) {
                if (of(id).map.id !== mapId || !cells(house, house.look.house.solid).some((cell) => treads(cell, x, y))) continue;
                return cells(house, [house.look.house.back])[0];
            }
            return null;
        },
        get count() { return built.size; },
    };
}

const within = (plot, x, y) => x >= plot.x && y >= plot.y && x < plot.x + plot.width && y < plot.y + plot.height;
const own = (map) => (map?.plots ?? []).find((plot) => plot.claimable && plot.isOwnedByLocalMember) ?? null;
const clamp = (value, least, most) => Math.max(least, Math.min(value, most));
// The rows its first one may be, on that parcel: houses.py, `rows`
const highest = (plot, kind) => Math.max(plot.y, plot.houseTop + kind.tall - kind.h);
const lowest = (plot, kind) => plot.y + plot.height - kind.h;

/**
 * The engine: the pointer is on that tile with that in hand. Where it goes:
 * the first tile of the ground of a house held by its middle, which stays on
 * one's own parcel while the pointer is there. Anything else goes on the tile.
 */
export function housePlace(map, definition, x, y) {
    const kind = definition?.house;
    if (!kind) return { x, y };
    const plot = own(map), left = x - Math.floor(kind.w / 2), top = y - Math.floor(kind.h / 2);
    if (!plot || !within(plot, x, y)) return { x: left, y: top };
    return { x: clamp(left, plot.x, plot.x + plot.width - kind.w), y: clamp(top, highest(plot, kind), lowest(plot, kind)) };
}

/** The engine: whether it may go there, as far as the page knows. Null for what is no house. `people`: the others on the map. */
export function houseFits(map, definition, x, y, people) {
    const kind = definition?.house;
    if (!kind) return null;
    const plot = own(map);
    if (!plot || (map.buildings ?? []).some((building) => building.plotId === plot.id)) return false;
    if (x < plot.x || x > plot.x + plot.width - kind.w || y < highest(plot, kind) || y > lowest(plot, kind)) return false;
    return !cells({ x, y }, kind.solid).some((cell) => people.some((person) => treads(cell, person.tileX, person.tileY)));
}
