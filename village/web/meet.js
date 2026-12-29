/*
 * A click on an animal: what it is up to, and what one can do with it.
 *
 * A small box opens where one clicked, as for a piece of furniture
 * (objects.js). Its buttons walk the member up to the animal, which may move
 * meanwhile, and ask the live server, which decides (live.py, approach).
 *
 * A guest, whom the server does not know, reads the box and has no button.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { animalOf, isHungry, isWary, kindOf, look, stateAt, tellAnimals } from "./animals.js";

const $ = (id) => document.getElementById(id);

const GAP = 10, EDGE = 8;
// How long one waits for an animal to make up its mind, and to arrive, in ms
const DECIDES = 1200, ARRIVES = 10000, LOOKS = 100;
// Why nothing came of it (live.py)
const NOT_DONE = {
    far: "It is too far away.",
    away: "It is gone.",
    scared: "It is scared: leave it alone for a moment.",
    asleep: "It is not to be disturbed now.",
    fed: "It is not hungry.",
    later: "Not again so soon.",
    wary: "It does not know you yet: feed it first.",
    nothing: "You have nothing it likes.",
    full: "Your bag is full: lay something down first.",
    stack: "Your bag holds no more of those.",
    refused: "You may not do that in this village.",
    lost: "The village lost sight of you: take a step, then try again.",
    "slow down": "Too fast: wait a moment.",
    "not kept": "The village could not keep that: nothing changed.",
    unreachable: "No answer: try again in a moment.",
};
const DOES = { sleep: "Asleep.", shelter: "Out of the rain.", flee: "Leaving.", fled: "It keeps its distance for now.", come: "On its way to somebody.", hungry: "Looks hungry." };

/**
 *   canvas
 *   where()        where the player stands: { map, x, y }
 *   may()          whether the live server knows them
 *   has(key)       whether they carry that thing, in the hand or in the bag
 *   held()         what is in their hand, or null
 *   hold(key)      puts that thing there: a promise of whether it is
 *   named(key)     what a thing is called
 *   ask(change)    the live server: a promise of { got } or of { error }
 *   walk(map, find, reach, then)   walks the player up to what find() gives
 *   say(words)     says for a moment what went wrong
 *   gained(got)    what they got is shown
 */
export function makeMeeting({ canvas, where, may, has, held, hold, named, ask, walk, say, gained }) {
    const box = { all: $("village-animal"), name: $("village-animal-name"), note: $("village-animal-note"), does: $("village-animal-do") };
    let shown = null;       // the id of the animal the box is of

    function close() {
        shown = null;
        box.all.hidden = true;
    }

    /** What is read of it: what its file says, or what every animal does. */
    function words(one, seen) {
        const kind = kindOf(one), quiet = ["sleep", "shelter"].includes(seen.doing);
        const hungry = isHungry(one) && !["flee", "fled"].includes(seen.doing) && (!quiet || kind.tempted);
        const does = kind.words[seen.doing] ?? DOES[seen.doing] ?? kind.words.rest ?? "", wants = hungry ? kind.words.hungry ?? DOES.hungry : "";
        // Asleep, and what would get it up
        const line = quiet ? [does, wants].filter(Boolean).join(" ") : wants || does;
        if (!may()) return [line, "Sign in to the chat to get to know it."].filter(Boolean).join(" ");
        const wary = isWary(one) && kind.deeds.feed ? "It does not know you yet." : "";
        const likes = hungry && kind.deeds.feed && !kind.likes.some(has) ? "It likes: " + kind.likes.map(named).join(", ").toLowerCase() + "." : "";
        // Or whoever holds its food out to it wonders why it does not come
        const full = kind.likes.includes(held()) && !isHungry(one) ? NOT_DONE.fed : "";
        return [line, wary, likes, full].filter(Boolean).join(" ");
    }

    /** Until it is beside them, when it comes for what they hold: one does not walk into it. Whether they stayed for it. */
    async function comes(one) {
        const from = where(), since = performance.now();
        for (;;) {
            const { doing } = stateAt(one), here = where(), waited = performance.now() - since;
            if (here.map !== from.map || here.x !== from.x || here.y !== from.y) return false;
            if (waited > (doing === "come" ? ARRIVES : DECIDES) || doing === "called" || doing === "fed") return true;
            await new Promise((then) => setTimeout(then, LOOKS));
        }
    }

    async function go(one, deed) {
        close();
        const kind = kindOf(one), { map } = where();
        const find = () => {
            const seen = look(one);
            return seen && { id: one.id, x: Math.round(seen.x * 4) / 4, y: Math.round(seen.y * 4) / 4, width: 1, height: 1 };
        };
        if (!find()) return say(NOT_DONE.away);
        // What it likes is held out to it: it comes then, instead of leaving
        if (deed === "feed" && !kind.likes.includes(held()) && !await hold(kind.likes.find(has))) return say(NOT_DONE.nothing);
        if (deed === "feed" && kind.comes && !kind.lands && !await comes(one)) return;
        walk(map, find, kind.reach - 0.25, async () => {
            const { error, got, mine } = await ask({ map, id: one.id, do: deed });
            if (mine) tellAnimals({ map, mine });
            // A thief did not wait to be asked
            if (error && deed === "feed" && kind.steals && !kind.likes.includes(held())) return;
            if (error) return say(NOT_DONE[error] ?? NOT_DONE.unreachable);
            if (got) gained(got);
        });
    }

    /** That animal was clicked. `at`: where on the canvas (left, top). */
    function select(id, at) {
        const one = animalOf(id), seen = one && look(one);
        if (!seen) return close();
        shown = id;
        const kind = kindOf(one);
        box.name.textContent = kind.name;
        box.note.textContent = words(one, seen);
        box.note.hidden = !box.note.textContent;
        const quiet = ["sleep", "shelter"].includes(seen.doing);
        const deeds = may() ? Object.entries(kind.deeds).filter(([deed, { asleep }]) => (!quiet || asleep) && (deed === "feed" ? kind.likes.some(has) && isHungry(one) : !isWary(one))) : [];
        box.does.replaceChildren(...deeds.map(([deed, { label }], n) => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = label;
            button.dataset.deed = deed;
            if (!n) button.className = "village-main";
            button.addEventListener("click", () => {
                go(one, deed);
                canvas.focus({ preventScroll: true });
            });
            return button;
        }));
        box.does.hidden = !deeds.length;
        box.all.hidden = false;
        const { offsetWidth: width, offsetHeight: height } = box.all, room = canvas.getBoundingClientRect();
        const above = at.top - at.size * 0.6 - GAP - height;
        box.all.style.left = Math.round(Math.max(EDGE, Math.min(at.left - width / 2, room.width - width - EDGE))) + "px";
        box.all.style.top = Math.round(above >= EDGE ? above : Math.min(at.top + at.size * 0.6 + GAP, room.height - height - EDGE)) + "px";
    }

    addEventListener("keydown", (event) => {
        if (event.key === "Escape") close();
    });
    addEventListener("resize", close);
    return {
        select, close,
        /** For a test to read. */
        get state() {
            return shown && { id: shown, name: box.name.textContent, note: box.note.textContent, deeds: [...box.does.children].map((button) => button.dataset.deed) };
        },
    };
}
