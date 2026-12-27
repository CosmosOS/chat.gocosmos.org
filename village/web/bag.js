/*
 * The bag: what a member carries, how they come by it, and what they do with
 * it.
 *
 * A click on what lies about walks the member up to it and picks it up; a
 * key picks up what is at hand. The panel shows the bag and what one has on,
 * what the one chosen is for, and what can be done with it: use it, hold it,
 * wear it, put it away, lay it down. What is in the hand is used by a key or
 * a button, wherever one stands, and at a piece of furniture by a click on it
 * (objects.js). The live server decides of all of them (live.py), and says
 * what the bag holds afterwards: nothing is shown before it did.
 *
 * A guest, whom the server does not know, sees what lies about and has no bag.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { SLOTS, deedAt, deedInHand, drawThing, heapNear, heapOf, kindOf, madeOf, onOf, sayGained } from "./items.js";

const $ = (id) => document.getElementById(id);

// A thing in the panel, in pixels: two for one of the artwork
const SIZE = 32;
const TAKE = "e", OPEN = "i", USE = "f";
// What takes a while, which a step ends (live.py): the member is seen at it from the start
const SLOW = ["fish", "grill"];
// What is said when nothing came of it
const NOTHING = { dig: "Nothing here", fish: "It got away" };
const FEELS = { fast: "Fast", small: "Small" };
// Why something was not picked up, laid down or put on (live.py)
const NOT_CARRIED = {
    gone: "Somebody was faster: it is gone.",
    far: "You cannot get to it from here.",
    full: "Your bag is full: lay something down first.",
    stack: "Your bag holds no more of those.",
    laid: "Too much of yours lies about already: pick some up first.",
    crowded: "Too much lies about here already.",
    unknown: "You no longer have that.",
    refused: "You may not carry anything in this village.",
    lost: "The village lost sight of you: take a step, then try again.",
    hand: "Take it in your hand first.",
    place: "Not here.",
    hard: "The ground is too hard here: try grass or earth.",
    theirs: "This land is not yours.",
    taken: "No room here: take a step.",
    tired: "Enough holes for now: yours fill up in a few minutes.",
    dry: "No flower here waits for water: plant one first.",
    "slow down": "Too fast: wait a moment.",
    "not kept": "The village could not keep that: nothing changed.",
    unreachable: "No answer: try again in a moment.",
};

/**
 *   canvas, room   the engine's canvas, and how many different things a bag holds
 *   where()        where the player stands: { map, x, y }
 *   ask(change)    the live server: a promise of {} or of { error }
 *   walk(map, find, then)   walks the player up to what find() gives
 *   say(words)     says for a moment what went wrong
 *   free()         whether the player walks: they do not build, nor look at a picture
 *   finger         whether the page is steered with one
 *   pieces()       the furniture of the map they are on
 *   on.open()      the panel opens
 *   on.change()    what is shown changed
 *   on.did(key)    the player uses that thing, for those who look at them
 *   on.feels(feels)    what they feel, and for how many seconds: { fast, small }
 */
export function makeBag({ canvas, room, where, ask, walk, say, free, finger, pieces, on = {} }) {
    const box = {
        open: $("village-bag-open"), all: $("village-bag"), close: $("village-bag-close"), on: $("village-bag-on"),
        things: $("village-bag-things"), name: $("village-bag-name"), use: $("village-bag-use"), lay: $("village-bag-lay"),
        every: $("village-bag-every"), note: $("village-bag-note"), hint: $("village-bag-hint"), hold: $("village-bag-hold"),
        deed: $("village-deed"), feels: $("village-feels"),
    };
    let bag = new Map(), worn = {};     // thing -> how many, and slot -> thing
    let chosen = null;                  // { key } of the bag, or { key, slot } of what one has on
    let opened = false, offered = false, asking = false;
    let busy = false;                   // fishing, or grilling: the rest of the bag stays theirs meanwhile
    let feels = {}, ticking = null;     // fast or small -> until when

    // --- the panel ---

    function note(words = "") {
        box.note.textContent = words;
    }

    /** One place of the panel: a thing in it, or none. `label` says what the place is for. */
    function place({ key, many = 1, slot, label }) {
        const made = document.createElement(key ? "button" : "span");
        made.className = "village-bag-place";
        if (label) made.dataset.label = label;
        if (!key) return made;
        const cut = document.createElement("canvas"), name = kindOf(key).name;
        made.type = "button";
        made.title = many > 1 ? `${name}, ${many} of them` : name;
        made.setAttribute("aria-label", made.title + (slot ? ", on you" : ""));
        made.setAttribute("aria-pressed", String(chosen?.key === key && chosen.slot === slot));
        made.dataset.thing = key;
        cut.width = cut.height = SIZE;
        const ctx = cut.getContext("2d");
        ctx.imageSmoothingEnabled = false;
        drawThing(ctx, key, 0, SIZE, SIZE);
        made.append(cut);
        if (many > 1) {
            const count = document.createElement("b");
            count.textContent = many;
            made.append(count);
        }
        made.addEventListener("click", () => {
            chosen = { key, slot };
            note();
            draw();
            canvas.focus({ preventScroll: true });
        });
        return made;
    }

    function draw() {
        box.open.hidden = !offered;
        box.open.setAttribute("aria-expanded", String(opened));
        box.all.hidden = !opened;
        // What was chosen may be gone, or on oneself by now
        if (chosen && (chosen.slot ? worn[chosen.slot] !== chosen.key : !bag.has(chosen.key))) chosen = null;
        if (opened) {
            box.on.replaceChildren(...["hand", "head", "face"].map((slot) => place({ key: worn[slot], slot, label: SLOTS[slot] })));
            const things = [...bag].map(([key, many]) => place({ key, many }));
            box.things.replaceChildren(...things, ...Array.from({ length: Math.max(0, room - things.length) }, () => place({})));
            const kind = chosen && kindOf(chosen.key), many = chosen && !chosen.slot ? bag.get(chosen.key) : 1;
            box.name.textContent = kind ? kind.name : bag.size || Object.keys(worn).length ? "Choose something" : "Nothing yet: pick up what lies about.";
            box.hint.textContent = kind?.hint ?? "";
            const does = kind && fromBag();
            box.use.hidden = !does;
            if (does) box.use.textContent = does.label;
            box.hold.hidden = box.lay.hidden = !kind;
            box.every.hidden = !kind || many < 2;
            if (kind) box.hold.textContent = chosen.slot ? "Put away" : kind.slot === "hand" ? "Hold" : "Wear";
            box.every.textContent = `Lay all ${many} down`;
            for (const button of [box.use, box.hold, box.lay, box.every]) button.disabled = asking;
        }
        drawDeed();
        on.change?.();
    }

    /** What can be done with the one chosen, right from the bag: { label, what } as the server takes it, or null. */
    function fromBag() {
        const made = madeOf(chosen.key, bag, worn), use = kindOf(chosen.key).use;
        if (made) return { label: "Make a " + kindOf(made).name.toLowerCase(), what: { do: "make", key: made } };
        // What is held for it, or done somewhere, is done from the hand
        return use && !use.held && !use.at.length ? { label: use.label, what: { do: "use", key: chosen.key } } : null;
    }

    /** The button of what is in the hand, where they stand. */
    function inHand() {
        if (!offered || busy || !worn.hand || !free()) return null;
        const { x, y } = where();
        return deedInHand(bag, worn, pieces(), x, y);
    }

    function drawDeed() {
        const deed = inHand();
        box.deed.hidden = !deed;
        if (deed) box.deed.textContent = deed.label + (finger ? "" : " (F)");
        const now = performance.now();
        const left = Object.keys(FEELS).filter((what) => feels[what] > now).map((what) => `${FEELS[what]} ${Math.ceil((feels[what] - now) / 1000)} s`);
        box.feels.hidden = !left.length;
        box.feels.textContent = left.join(", ");
        clearTimeout(ticking);
        if (left.length) ticking = setTimeout(drawDeed, 500);
    }

    function open() {
        if (!offered || opened) return;
        opened = true;
        note();
        on.open?.();
        draw();
    }

    function close() {
        if (!opened) return;
        opened = false;
        chosen = null;
        draw();
    }

    /** Asks the server for one change at a time. What went wrong, or null; undefined when another is still asked for. */
    async function change(what) {
        if (asking) return undefined;
        asking = true;
        draw();
        const { error, got } = await ask({ map: where().map, ...what });
        asking = false;
        draw();
        if (!error) gained(got, what.do === "use" ? kindOf(what.key)?.use : null);
        return error ? NOT_CARRIED[error] ?? NOT_CARRIED.unreachable : null;
    }

    async function pressed(what) {
        note();
        const wrong = await change(what);
        if (wrong) note(wrong);
        else if (wrong === null && what.do === "use" && kindOf(what.key).use.said) on.did?.(what.key);
    }

    // --- what one does with them ---

    /** What came of it is said over their head. */
    function gained(got, use) {
        if (!got) return;
        const words = Object.entries(got).filter(([key]) => kindOf(key)).map(([key, many]) => `+${many} ${kindOf(key).name}`);
        if (words.length || NOTHING[use?.do]) sayGained(words.join(", ") || NOTHING[use.do], !!use?.said);
    }

    /** Uses that thing, at a piece of furniture or where they stand. `hold`: it goes in the hand first. */
    async function perform({ key, piece = null, hold = false }) {
        const use = kindOf(key)?.use;
        if (!use || busy) return;
        if (hold) {
            const wrong = await change({ do: "wear", key });
            if (wrong !== null) return wrong && say(wrong);
        }
        const what = { do: "use", key, ...(piece ? { id: piece.id } : {}) };
        if (!SLOW.includes(use.do)) {
            const wrong = await change(what);
            if (wrong) say(wrong);
            else if (wrong === null && use.said) on.did?.(key);
            return;
        }
        busy = true;
        draw();
        on.did?.(key);
        const { error, got } = await ask({ map: where().map, ...what });
        busy = false;
        draw();
        // They walked off: they know
        if (error && error !== "moved") say(NOT_CARRIED[error] ?? NOT_CARRIED.unreachable);
        else if (!error) gained(got, use);
    }

    function useHand() {
        const deed = inHand();
        if (deed) perform(deed);
    }

    box.deed.addEventListener("click", useHand);

    box.open.addEventListener("click", () => (opened ? close() : open()));
    box.close.addEventListener("click", close);
    box.use.addEventListener("click", () => {
        const does = chosen && fromBag();
        if (does) pressed(does.what);
    });
    box.hold.addEventListener("click", () => {
        if (chosen) pressed(chosen.slot ? { do: "bare", slot: chosen.slot } : { do: "wear", key: chosen.key });
    });
    box.lay.addEventListener("click", () => {
        if (chosen) pressed(chosen.slot ? { do: "lay", slot: chosen.slot } : { do: "lay", key: chosen.key, many: 1 });
    });
    box.every.addEventListener("click", () => {
        if (chosen && !chosen.slot) pressed({ do: "lay", key: chosen.key, many: bag.get(chosen.key) });
    });

    // --- picking up ---

    async function take({ id, key }) {
        const before = bag.get(key) ?? 0;
        const wrong = await change({ do: "take", id });
        if (wrong) return say(wrong);
        const many = (bag.get(key) ?? 0) - before;
        if (wrong === null && many > 0) sayGained(`+${many} ${kindOf(key).name}`);
    }

    /** Walks up to that heap and picks it up. */
    function fetch(map, { id }) {
        walk(map, () => heapOf(map, id), take);
    }

    addEventListener("keydown", (event) => {
        const typing = event.target instanceof Element && event.target.closest("input, textarea, select, dialog, [contenteditable]");
        if (!offered || typing || event.repeat || event.ctrlKey || event.metaKey || event.altKey || !free()) return;
        const key = event.key.toLowerCase();
        if (key === OPEN) return opened ? close() : open();
        if (key === "escape") return close();
        if (key === USE) return useHand();
        if (key !== TAKE) return;
        const { map, x, y } = where(), heap = heapNear(map, x, y);
        if (heap) take(heap);
    });

    draw();
    return {
        open, close, fetch, draw,
        /** Whether there is a server that keeps a bag for the player. */
        offer(may) {
            offered = may;
            if (!may) opened = false;
            draw();
        },
        /** What the player does at that piece with what they carry: { label, run(piece) }, or null for nothing. */
        at(piece) {
            const deed = offered && deedAt(piece, bag, worn);
            if (!deed) return null;
            return { label: deed.label, run: (there) => (deed.not ? say(deed.not) : perform({ ...deed, piece: there })) };
        },
        /** They stand somewhere else: there may be something to do there with what they hold. */
        moved() {
            if (worn.hand && kindOf(worn.hand).use?.at.length) drawDeed();
        },
        /** The server: what the player carries, what they have on, and what they feel. */
        tell(said) {
            bag = new Map(Object.entries(said?.bag ?? {}).filter(([key, many]) => kindOf(key) && Number.isInteger(many) && many > 0));
            worn = onOf(said?.on);
            const now = performance.now();
            feels = Object.fromEntries(Object.keys(FEELS).filter((what) => said?.feels?.[what] > 0).map((what) => [what, now + said.feels[what] * 1000]));
            on.feels?.(said?.feels ?? {});
            draw();
        },
        get opened() { return opened; },
        /** For a test to read. */
        get state() {
            return {
                offered, open: opened, bag: Object.fromEntries(bag), on: { ...worn }, chosen: chosen && { ...chosen }, note: box.note.textContent,
                deed: box.deed.hidden ? null : box.deed.textContent, feels: box.feels.hidden ? "" : box.feels.textContent, busy,
            };
        },
    };
}
