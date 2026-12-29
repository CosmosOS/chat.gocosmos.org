/*
 * How the player is: their hearts, what is left of their last meals, and what
 * they are good at.
 *
 * Five hearts and five drumsticks stand beside the ways into build mode and
 * the bag. A click on them opens a panel with the skills, the level of each and
 * what it is good for. The live server counts all of it (live.py, Body) and
 * says it to its member alone; this file shows it, and works out a level from
 * how often a thing was done, as body.py does.
 *
 * A guest, whom the server does not know, is never hungry and sees none of it.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { drawThing } from "./items.js";

const $ = (id) => document.getElementById(id);

// Drawn for this village, a letter a pixel, as in drawings.py. Here and not in
// the atlas: they are of the page, not of the map
const INKS = {
    k: "#3a3a50", r: "#e2453c", h: "#ff9a80", d: "#a82c3c", b: "#c9763d", l: "#efb070", m: "#8f4a2c", w: "#ffffff",
};
const HEART = [
    ".kkk.kkk.",
    "krrrkrrrk",
    "krhrrrrrk",
    "krrrrrrdk",
    ".krrrrdk.",
    "..krrdk..",
    "...kdk...",
    "....k....",
    ".........",
];
const FOOD = [
    "...kkkkk.",
    "..kbbbbbk",
    ".kblbbbbk",
    ".kbbbbbmk",
    ".kbbbbmmk",
    "..kbbmmk.",
    ".kwkkkk..",
    "kwwk.....",
    ".kk......",
];
// What one no longer has, inside its outline
const EMPTY = "#6b6478";
const MANY = 5, WIDE = 9, STEP = 10;
// The pictures of the panel, in pixels: two for one of the artwork
const SIZE = 32;

// The rules, as body.py says them. `mends`: from how much food on the hearts come back
let rules = { full: 100, hearts: 10, mends: 50, steps: [0], skills: [] };

/** To be called with `body` of the scene, before the engine starts. */
export function knowBody(said) {
    if (said) rules = said;
}

/** The level of whoever did it that many times. */
export const levelOf = (many) => rules.steps.filter((step) => many >= step).length;

/** What a skill is called, or null for none there is. */
export const skillName = (key) => rules.skills.find((skill) => skill.key === key)?.name ?? null;

/** The pictures of a row that are full, by halves: some food left is never shown as none. */
export const rowOf = (value, full) => Math.ceil(2 * MANY * value / full) / 2;

/**
 * What is shown of the skills of whoever did each so often: { key, name,
 * thing, level, part: how far to the next one, from 0 to 1, says }, and the
 * level of them all together, one more for each level of any.
 */
export function skillsOf(done) {
    const skills = rules.skills.map(({ key, name, thing, least, more, says }) => {
        const many = done?.[key] ?? 0, level = levelOf(many), from = rules.steps[level - 1], to = rules.steps[level];
        return { key, name, thing, level, part: to === undefined ? 1 : (many - from) / (to - from), says: says.replace("{}", Math.round(least + more * (level - 1))) };
    });
    return { skills, level: skills.reduce((sum, { level }) => sum + level - 1, 1) };
}

/** What the panel says of it, in a line. */
export function wordsOf({ food, hearts }) {
    if (!hearts) return "You are a ghost: eat something to come back.";
    if (!food) return "Your stomach is empty: eat, or you lose hearts as you go.";
    if (hearts >= rules.hearts) return "Walking, digging and fishing make you hungry.";
    return food >= rules.mends ? "Your hearts are coming back." : "Your hearts come back once you are half full.";
}

/** A row of five, of which so many are full: a canvas. */
function row(rows, full) {
    const cut = document.createElement("canvas"), ctx = cut.getContext("2d");
    cut.width = MANY * STEP - 1;
    cut.height = rows.length;
    cut.className = "village-row";
    for (let n = 0; n < MANY; n++) {
        rows.forEach((line, y) => [...line].forEach((ink, x) => {
            if (ink === ".") return;
            ctx.fillStyle = ink === "k" || x < (full - n) * WIDE ? INKS[ink] : EMPTY;
            ctx.fillRect(n * STEP + x, y, 1, 1);
        }));
    }
    return cut;
}

/**
 *   on.open()      the panel opens
 *   on.change()    what is shown changed
 *   on.empty(is)   their stomach is empty, or no longer
 *   on.ghost(is)   they have no heart left, or one again
 */
export function makeBody({ on = {} } = {}) {
    const box = {
        open: $("village-you-open"), all: $("village-you"), close: $("village-you-close"), name: $("village-you-name"),
        rows: $("village-you-rows"), note: $("village-you-note"), skills: $("village-you-skills"),
    };
    let now = null;             // { food, hearts, done }, as the server says it
    let offered = false, opened = false;

    function skill({ name, thing, level, part, says }) {
        const made = document.createElement("li"), picture = document.createElement("canvas"), called = document.createElement("strong");
        const at = document.createElement("span"), bar = document.createElement("i"), done = document.createElement("b"), good = document.createElement("p");
        picture.width = picture.height = SIZE;
        const ctx = picture.getContext("2d");
        ctx.imageSmoothingEnabled = false;
        drawThing(ctx, thing, 0, SIZE, SIZE);
        called.textContent = name;
        at.textContent = level;
        at.setAttribute("aria-label", "level " + level);
        done.style.width = Math.round(100 * part) + "%";
        bar.append(done);
        good.textContent = says;
        made.append(picture, called, at, bar, good);
        return made;
    }

    function draw() {
        const shown = offered && !!now;
        if (!shown) opened = false;
        box.open.hidden = !shown;
        box.open.setAttribute("aria-expanded", String(opened));
        box.all.hidden = !opened;
        if (shown) {
            const rows = () => [row(HEART, rowOf(now.hearts, rules.hearts)), row(FOOD, rowOf(now.food, rules.full))];
            const words = `Hearts: ${now.hearts / 2} of ${rules.hearts / 2}. Food: ${now.food} of ${rules.full}`;
            box.open.replaceChildren(...rows());
            box.open.title = words;
            box.open.setAttribute("aria-label", words);
            if (opened) {
                const { skills, level } = skillsOf(now.done);
                box.name.textContent = "You, level " + level;
                box.rows.replaceChildren(...rows());
                box.note.textContent = wordsOf(now);
                box.note.toggleAttribute("data-wrong", !now.food);
                box.skills.replaceChildren(...skills.map(skill));
            }
        }
        on.change?.();
    }

    function open() {
        if (!offered || !now || opened) return;
        opened = true;
        on.open?.();
        draw();
    }

    function close() {
        if (!opened) return;
        opened = false;
        draw();
    }

    box.open.addEventListener("click", () => (opened ? close() : open()));
    box.close.addEventListener("click", close);
    addEventListener("keydown", (event) => {
        const typing = event.target instanceof Element && event.target.closest("input, textarea, select, dialog, [contenteditable]");
        if (opened && !typing && event.key === "Escape") close();
    });

    draw();
    return {
        open, close, draw,
        /** Whether there is a server that counts for the player. */
        offer(may) {
            offered = may;
            draw();
        },
        /** The server: how they are, or null where nobody is hungry. */
        tell(said) {
            const was = !!now && !now.food, haunted = !!now && !now.hearts;
            now = said && Number.isInteger(said.food) && Number.isInteger(said.hearts) ? { food: said.food, hearts: said.hearts, done: said.done ?? {} } : null;
            const is = !!now && !now.food, haunts = !!now && !now.hearts;
            if (is !== was) on.empty?.(is);
            if (haunts !== haunted) on.ghost?.(haunts);
            draw();
        },
        get opened() { return opened; },
        /** For a test to read. */
        get state() {
            return { offered, open: opened, ...(now ? { food: now.food, hearts: now.hearts, done: { ...now.done }, level: skillsOf(now.done).level } : {}) };
        },
    };
}
