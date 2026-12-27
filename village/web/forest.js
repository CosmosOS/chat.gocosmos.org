/*
 * The forest around the village, as the engine draws it.
 *
 * The build hands it over with the map (forest.py, `map.forest`): the ground
 * of each tile, what stands, where nobody walks, and a square of wood that
 * is repeated past the edge of the map for as far as one sees. So there is
 * no edge to see, however large the window and however far one zooms out.
 *
 * The engine asks here (build.py): how large to paint the ground it keeps,
 * what of the ground is the forest's, and what stands in sight. For a map
 * without a forest, a room, everything stays as upstream has it.
 *
 * Nothing here touches the page or the network. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

// The artwork's own pixels to a tile
const TILE = 16;
// What stands is looked up by squares of the map, this many tiles wide
const SQUARE = 8;
// How far a picture reaches from the first tile of its ground: up, to the
// right and downward. The tree house is the largest, eleven rows by nine
const UP = 11, RIGHT = 9, DOWN = 3;

const known = new WeakMap();    // the forest of a map -> what was worked out of it

const standingThere = (key, x, y, sizes) => ({
    id: "forest", kind: key, definitionKey: key, x, y, width: sizes[key][0], height: sizes[key][1], zIndex: 1, rotation: 0,
    color: "#2f6f45", textureUrl: null, blocksMovement: false, ownerMemberId: null, isOwnedByLocalMember: false,
});

function worked(forest) {
    let made = known.get(forest);
    if (made) return made;
    const squares = new Map();
    for (const [key, x, y] of forest.standing) {
        const at = Math.floor(x / SQUARE) + "," + Math.floor(y / SQUARE);
        if (!squares.has(at)) squares.set(at, []);
        squares.get(at).push(standingThere(key, x, y, forest.sizes));
    }
    const shut = new Set();
    for (const [x, y, many] of forest.shut) for (let dx = 0; dx < many; dx++) shut.add(x + dx + "," + y);
    made = { squares, shut, repeated: new Map(), floor: null };
    known.set(forest, made);
    return made;
}

/** One of the squares that are repeated: its trees, but for those where the plan of the map has its own. */
function repeated(forest, made, column, row) {
    const at = column + "," + row;
    let trees = made.repeated.get(at);
    if (!trees) {
        const [wide, high] = forest.beyond.size, [x0, y0, x1, y1] = forest.beyond.from;
        trees = forest.beyond.trees
            .map(([key, x, y]) => [key, x + column * wide, y + row * high])
            .filter(([, x, y]) => x < x0 || y < y0 || x >= x1 || y >= y1)
            .map(([key, x, y]) => standingThere(key, x, y, forest.sizes));
        made.repeated.set(at, trees);
    }
    return trees;
}

/**
 * The engine: what stands on a map, for it to draw what shows: the furniture
 * as it has it, and of the forest what is near the window, which goes from
 * (left, top) to (right, bottom), in tiles.
 */
export function standing(map, left, top, right, bottom) {
    const items = map.decorations ?? [], { forest } = map;
    if (!forest) return items;
    const made = worked(forest), near = [...items];
    const x0 = left - RIGHT, y0 = top - DOWN, x1 = right + 1, y1 = bottom + UP;
    for (let row = Math.floor(y0 / SQUARE); row <= Math.floor(y1 / SQUARE); row++) {
        for (let column = Math.floor(x0 / SQUARE); column <= Math.floor(x1 / SQUARE); column++) {
            const there = made.squares.get(column + "," + row);
            if (there) near.push(...there);
        }
    }
    const { from, size: [wide, high] } = forest.beyond;
    if (x0 < from[0] || y0 < from[1] || x1 >= from[2] || y1 >= from[3]) {
        for (let row = Math.floor(y0 / high); row <= Math.floor(y1 / high); row++) {
            for (let column = Math.floor(x0 / wide); column <= Math.floor(x1 / wide); column++) {
                for (const tree of repeated(forest, made, column, row)) {
                    if (tree.x >= x0 && tree.x <= x1 && tree.y >= y0 && tree.y <= y1) near.push(tree);
                }
            }
        }
    }
    return near;
}

/**
 * The engine: how large a tile of the ground is painted, on the picture it
 * keeps of it. As large as it shows on the screen, upstream, and a map too
 * large for one picture is then painted tile by tile at every drawing. With
 * the forest it is: in the artwork's own pixels it takes a tenth of that,
 * looks the same, and is not painted again at each zoom.
 */
export const floorSize = (map, px) => (map.forest ? TILE : px);

/**
 * The engine, painting that picture: the ground of the forest, over the
 * grass and under what members paint. sprite(key): where a picture is on
 * the atlas, or null while it is not there yet. Kept, since it never changes:
 * the engine paints its own again whenever somebody lays a rug.
 */
export function drawFloor(ctx, map, px, sprite) {
    const { forest } = map;
    if (!forest) return;
    const made = worked(forest);
    if (!made.floor) {
        const pictures = new Map(Object.entries(forest.floor.keys).map(([mark, key]) => [mark, sprite(key)]));
        if ([...pictures.values()].some((picture) => !picture)) return;
        const canvas = document.createElement("canvas");
        canvas.width = map.width * TILE;
        canvas.height = map.height * TILE;
        const paint = canvas.getContext("2d");
        for (const rows of forest.floor.layers) {
            rows.forEach((row, y) => {
                for (let x = 0; x < row.length; x++) {
                    const picture = row[x] === "." ? null : pictures.get(row[x]);
                    if (picture) paint.drawImage(picture.image, picture.sx, picture.sy, TILE, TILE, x * TILE, y * TILE, TILE, TILE);
                }
            });
        }
        made.floor = canvas;
    }
    ctx.drawImage(made.floor, 0, 0, map.width * px, map.height * px);
}

/** Whether a box of the map, in tiles, is on the thicket, on the water or on a stone: no piece stands there (bases.js). */
export function inThicket(map, x, y, width, height) {
    if (!map.forest) return false;
    const { shut } = worked(map.forest);
    for (let row = Math.floor(y); row < y + height; row++) for (let column = Math.floor(x); column < x + width; column++) if (shut.has(column + "," + row)) return true;
    return false;
}
