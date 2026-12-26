/*
 * Build mode: the panel a member furnishes the village from.
 *
 * The engine does the rest (setBuildMode): it draws the piece under the
 * pointer, green where it fits and red where it does not, finds the one that
 * is clicked, and says which tile was chosen. The live server then decides
 * (live.py), and everyone's page shows the change, this one's included: it
 * is not drawn before the server said yes.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { resolveVillagePreviewImages } from "./engine/VillageAtlasProtection.js";

const $ = (id) => document.getElementById(id);

// The largest a piece is shown in the panel, in pixels
const PREVIEW = 56;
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
    free: "Nobody has that parcel yet: claim it to furnish it.",
    lost: "The village lost sight of you: close this and take a step.",
    "slow down": "Too fast: wait a moment.",
    "not kept": "The village could not keep that: nothing changed.",
    unreachable: "No answer: try again in a moment.",
};
const EVERY = "Everything";

/**
 *   engine, scene, canvas
 *   finger        whether the page is steered with one
 *   where()       the map one stands on: { id, outdoors }
 *   has(map, id)  whether that is a piece of furniture
 *   ask(question) asks the live server: a promise of {} or of { error }
 *   on.change()   the panel opened, closed, or another tool was taken
 */
export function makePalette({ engine, scene, canvas, finger, where, has, ask, on = {} }) {
    const catalog = scene.buildCatalog ?? [];
    const box = {
        open: $("village-build-open"), panel: $("village-build"), note: $("village-build-note"),
        kind: $("village-build-kind"), search: $("village-build-search"), items: $("village-build-items"),
        tools: [...document.querySelectorAll("#village-build [data-tool]")],
    };
    let opened = false, offered = false;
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
        // Whole times its size, or its pixels would not all be as large
        const scale = Math.max(1, Math.floor(PREVIEW / Math.max(width, height)));
        const fits = Math.min(1, PREVIEW / Math.max(width, height));
        canvasOf.width = width;
        canvasOf.height = height;
        canvasOf.style.width = Math.round(width * scale * fits) + "px";
        canvasOf.style.height = Math.round(height * scale * fits) + "px";
        canvasOf.getContext("2d").drawImage(image, piece.x * tile, piece.y * tile, width, height, 0, 0, width, height);
    }

    function list() {
        const words = box.search.value.trim().toLowerCase();
        // What is typed is looked for everywhere
        const pieces = catalog.filter((piece) => (words ? piece.name.toLowerCase().includes(words)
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

    function take(name, piece = null) {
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
        const outdoors = where().outdoors;
        const kind = catalog.some((piece) => piece.category === "Nature") && outdoors ? "Nature" : "Living room";
        box.kind.value = [...box.kind.options].some((option) => option.value === kind) ? kind : EVERY;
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

    const kinds = [...new Set(catalog.map((piece) => piece.category))].sort();
    for (const name of [EVERY, ...kinds]) {
        const option = document.createElement("option");
        option.value = option.textContent = name;
        box.kind.append(option);
    }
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
        /** The engine: that tile was chosen, with the piece there or the one in hand. */
        async chosen(x, y, id) {
            if (!opened) return;
            const map = where().id;
            const question = { map, do: "place", x, y, key: item?.key };
            if (tool === "Move") Object.assign(question, { do: "move", id: String(id), key: undefined });
            if (tool === "Erase") {
                if (!has(map, String(id))) return say(NOT_DONE.fixed, true);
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
