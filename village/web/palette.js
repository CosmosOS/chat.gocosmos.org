/*
 * Build mode: the panel a member furnishes the village from.
 *
 * The engine does the rest (setBuildMode): it draws the piece under the
 * pointer, green where it fits and red where it does not, finds the one that
 * is clicked, and says which tile was chosen. The live server then decides
 * (live.py), and everyone's page shows the change, this one's included: it
 * is not drawn before the server said yes.
 *
 * Whoever has a parcel without a house finds the houses there too. One is
 * placed as a piece is, on that parcel alone (houses.js), and takes the place
 * of what stands there: the server counts it, and it is asked once.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { resolveVillagePreviewImages } from "./engine/VillageAtlasProtection.js";

const $ = (id) => document.getElementById(id);

// The largest a piece is shown in the panel, in pixels. A house is shown at
// half its size, whatever that is: they compare
const PREVIEW = 56, HOUSE = 0.5;
// The engine's names of the tools, and what is said of each
const HINTS = {
    Pan: "Choose a piece, then click where it goes. Drag the map to look around.",
    Furnish: "Click where it goes. Hold Space and drag to look around.",
    Move: "Click a piece, then where it goes. Escape lets go of it.",
    Erase: "Click a piece to remove it.",
};
// With a finger there is no Space, no Escape and no pointer to follow
const TOUCHED = {
    Pan: "Choose a piece, then tap where it goes. Drag the map to look around.",
    Furnish: "Tap where it goes.",
    Move: "Tap a piece, then where it goes.",
    Erase: "Tap a piece to remove it.",
};
// Why a piece was not placed, moved or removed (live.py)
export const NOT_DONE = {
    refused: "You may not furnish this village.",
    unknown: "That piece is no longer there.",
    fixed: "Only furniture can be moved or removed.",
    outside: "It does not fit on the map.",
    taken: "There is something there already.",
    people: "Somebody stands there.",
    way: "That would block the way in.",
    desk: "That goes on a desk or a table.",
    loaded: "Something stands on it: take that away first.",
    seated: "Somebody sits on it.",
    full: "This place holds no more furniture.",
    parcel: "Somebody has that parcel: only they furnish it.",
    home: "Only whoever lives here furnishes this house.",
    empty: "Nobody lives here: claim the parcel to furnish its house.",
    free: "Nobody has that parcel yet: claim it to furnish it.",
    lost: "The village lost sight of you: close this and take a step.",
    "slow down": "Too fast: wait a moment.",
    "not kept": "The village could not keep that: nothing changed.",
    unreachable: "No answer: try again in a moment.",
};
// Why a house was not built (live.py). For the rest, NOT_DONE has the words
const NOT_BUILT = {
    refused: "You may not build in this village.",
    parcel: "A house goes on your own parcel.",
    house: "A house stands there already: take it down first.",
    unknown: "There is no such house.",
    standing: "Press Done, then click on the house to take it down.",
    outside: "It does not fit there.",
    way: "Something stands before its door: take that away, or put it elsewhere.",
};
const EVERY = "Everything", HOUSES = "Houses";

/**
 *   engine, scene, canvas
 *   finger        whether the page is steered with one
 *   where()       the map one stands on: { id, outdoors }
 *   has(map, id)  whether that is a piece of furniture
 *   ask(question) asks the live server: a promise of {} or of { error }
 *   houses()      those one may build now, as pieces: none without a parcel
 *   isHouse(id)   whether that is one a member built
 *   build(house)  asks it for one, { look, x, y, clear }: { error: "pieces", count } while some stand there
 *   on.change()   the panel opened, closed, or another tool was taken
 */
export function makePalette({ engine, scene, canvas, finger, where, has, ask, houses, isHouse, build, on = {} }) {
    const catalog = scene.buildCatalog ?? [];
    const box = {
        open: $("village-build-open"), panel: $("village-build"), note: $("village-build-note"),
        kind: $("village-build-kind"), search: $("village-build-search"), items: $("village-build-items"),
        tools: [...document.querySelectorAll("#village-build [data-tool]")], sure: $("village-build-sure"),
    };
    let opened = false, offered = false;
    let lots = [];          // the houses among the pieces, as last asked
    let pending = null;     // the house that waits for a yes: some pieces go with it
    let tool = "Pan", item = null;
    let atlas = null;       // a promise of the picture all pieces are cut from, or of null

    // --- the pieces ---

    function picture() {
        const address = scene.buildCatalogImageUrl;
        // The engine has decoded it already: this is the same address
        return atlas ??= !address ? Promise.resolve(null) : resolveVillagePreviewImages([address]).then(async (found) => {
            const image = new Image();
            image.src = found[address];
            await image.decode();
            return image;
        }).catch(() => null);
    }

    async function draw(canvasOf, piece) {
        const image = await picture();
        if (!image) return canvasOf.remove();
        const tile = scene.buildCatalogTileSize;
        const width = piece.width * tile, height = piece.height * tile;
        if (piece.house) canvasOf.dataset.house = "";
        // Whole times its size, or its pixels would not all be as large
        const scale = Math.max(1, Math.floor(PREVIEW / Math.max(width, height)));
        const fits = piece.house ? HOUSE : Math.min(1, PREVIEW / Math.max(width, height));
        canvasOf.width = width;
        canvasOf.height = height;
        canvasOf.style.width = Math.round(width * scale * fits) + "px";
        canvasOf.style.height = Math.round(height * scale * fits) + "px";
        canvasOf.getContext("2d").drawImage(image, piece.x * tile, piece.y * tile, width, height, 0, 0, width, height);
    }

    function list() {
        const words = box.search.value.trim().toLowerCase();
        // What is typed is looked for everywhere
        const pieces = [...lots, ...catalog].filter((piece) => (words ? piece.name.toLowerCase().includes(words)
            : box.kind.value === EVERY || piece.category === box.kind.value));
        box.items.replaceChildren(...pieces.map((piece) => {
            const button = document.createElement("button"), cut = document.createElement("canvas"), name = document.createElement("span");
            button.type = "button";
            button.className = "village-build-item";
            button.title = name.textContent = piece.name;
            button.dataset.key = piece.key;
            button.setAttribute("aria-pressed", String(piece === item));
            cut.setAttribute("aria-hidden", "true");
            button.append(cut, name);
            draw(cut, piece);
            button.addEventListener("click", (event) => {
                // The same again lets go of it
                if (piece === item) take("Pan");
                else take("Furnish", piece);
                // Clicked, the keys go back to the map; pressed with a key, they stay
                if (event.detail) canvas.focus({ preventScroll: true });
            });
            return button;
        }));
        if (!pieces.length) box.items.textContent = "Nothing by that name.";
        box.items.scrollTop = 0;
    }

    // --- the tools ---

    function say(words, wrong = false) {
        box.note.textContent = words;
        box.note.toggleAttribute("data-wrong", wrong);
    }

    function wait(house) {
        pending = house;
        box.sure.hidden = !house;
    }

    function take(name, piece = null) {
        wait(null);
        tool = name;
        item = piece;
        engine.setBuildMode({ enabled: opened, tool, definition: piece, selectionKey: piece?.key ?? "" });
        for (const button of box.tools) button.setAttribute("aria-pressed", String(button.dataset.tool === tool));
        for (const button of box.items.children) button.setAttribute?.("aria-pressed", String(!!item && button.dataset.key === item.key));
        say((finger ? TOUCHED : HINTS)[tool]);
        on.change?.();
    }

    function open() {
        if (opened || !offered) return;
        opened = true;
        // A house is entered to live in, the village to walk in
        lots = houses();
        fill(lots.length ? HOUSES : where().outdoors ? "Nature" : "Living room");
        box.search.value = "";
        box.panel.hidden = false;
        box.panel.parentElement.toggleAttribute("data-building", true);
        list();
        show();
        take("Pan");
    }

    function close() {
        if (!opened) return;
        opened = false;
        box.panel.hidden = true;
        box.panel.parentElement.removeAttribute("data-building");
        box.items.replaceChildren();
        show();
        take("Pan");
    }

    function show() {
        box.open.hidden = opened || !offered;
        box.open.setAttribute("aria-expanded", String(opened));
    }

    /** The kinds to choose from, that one chosen where it is among them. */
    function fill(kind) {
        const kinds = [...new Set(catalog.map((piece) => piece.category))].sort();
        const names = [EVERY, ...(lots.length ? [HOUSES] : []), ...kinds];
        box.kind.replaceChildren(...names.map((name) => {
            const option = document.createElement("option");
            option.value = option.textContent = name;
            return option;
        }));
        box.kind.value = names.includes(kind) ? kind : names.includes("Nature") ? "Nature" : EVERY;
    }

    /** Asks for the house in hand on that tile, or for the one that waits for a yes. */
    async function raise(house) {
        wait(null);
        const answer = await build(house);
        if (!opened) return;
        if (answer.error === "pieces" && item?.key === house.look) {
            wait({ ...house, clear: true });
            const some = answer.count === 1 ? "1 piece stands" : answer.count + " pieces stand";
            say(`${some} there or behind it. They go if you build here.`, true);
        } else if (answer.error) say(NOT_BUILT[answer.error] ?? NOT_DONE[answer.error] ?? NOT_DONE.unreachable, true);
        else say("Your house stands. Press Done, then walk in by its door.");
    }

    box.sure.addEventListener("click", () => {
        if (pending) raise(pending);
    });
    box.kind.addEventListener("change", () => {
        box.search.value = "";
        list();
    });
    box.search.addEventListener("input", list);
    box.open.addEventListener("click", open);
    $("village-build-close").addEventListener("click", close);
    for (const button of box.tools) button.addEventListener("click", () => take(button.dataset.tool));
    // Escape lets go of what one holds, then leaves. In the line of the
    // room's box it is that box's own
    addEventListener("keydown", (event) => {
        if (!opened || event.key !== "Escape") return;
        if (event.target instanceof Element && event.target.closest("form, dialog, input") && event.target !== box.search) return;
        if (event.target === box.search && box.search.value) {
            box.search.value = "";
            return list();
        }
        if (tool !== "Pan") take("Pan");
        else close();
        canvas.focus({ preventScroll: true });
    });

    return {
        /** Whether the member may furnish, as far as the page knows. */
        offer(may) {
            offered = !!may && catalog.length > 0;
            show();
        },
        open, close,
        /** One may build a house now, or no longer. */
        refresh() {
            const now = opened ? houses() : [];
            if (!opened || now.length === lots.length) return;
            lots = now;
            fill(box.kind.value);
            list();
            if (item?.house && !lots.length) take("Pan");
        },
        /** The engine: that tile was chosen, with the piece there or the one in hand. */
        async chosen(x, y, id) {
            if (!opened) return;
            if (item?.house) return raise({ look: item.key, x, y });
            const map = where().id;
            const question = { map, do: "place", x, y, key: item?.key };
            if (tool === "Move") Object.assign(question, { do: "move", id: String(id), key: undefined });
            if (tool === "Erase") {
                if (!has(map, String(id))) return say(isHouse(String(id)) ? NOT_BUILT.standing : NOT_DONE.fixed, true);
                Object.assign(question, { do: "erase", id: String(id), key: undefined });
            }
            const answer = await ask(question);
            if (!opened) return;
            // Somebody else took away the piece one had in hand
            if (answer.error === "unknown" && tool === "Move") take("Move");
            if (answer.error) say(NOT_DONE[answer.error] ?? NOT_DONE.unreachable, true);
            else say((finger ? TOUCHED : HINTS)[tool]);
        },
        get opened() { return opened; },
        get tool() { return tool; },
        get item() { return item?.key ?? null; },
    };
}
