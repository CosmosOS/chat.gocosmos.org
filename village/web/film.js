/*
 * The film of the cinema: its panel, and YouTube's player on the screen of
 * the hall. What plays is the live server's to say, as in the club: the panel
 * and the player are those of music.js, with other words, and this besides:
 *
 *   - the player is not in the panel. It is a box of the page over the canvas,
 *     put where the screen is at each picture (cinema.js), which moves by its
 *     style alone: a frame moved in the document would start again. Nothing
 *     is drawn over it, nor stands before it, as YouTube asks.
 *   - until a member presses Watch it holds that button instead, and YouTube
 *     does not know they are there.
 *   - whoever sits sees the screen whole: the view goes there, as near as it
 *     fits, and comes back when they get up.
 *   - one does not go on to the next for the others alone: who added it does,
 *     or a manager, and the rest ask for it (live.py).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { announce, dim, lighten, openHall, sizeFor } from "./cinema.js";
import { lookWide } from "./items.js";
import { makePanel, NOT_CHANGED } from "./music.js";

// How often the page of a guest who is not in the hall asks what the canopy says
const OUTSIDE_MS = 60_000;
// Up to that width of window the panel goes across it, and above, down its right side
const NARROW = 760;

/**
 *   page       what makePanel is given of the page, and besides:
 *   hall       the id of the map of the cinema
 *   manager()  whether the member is a manager
 *   zoom()     how near they look, zoom(to) to look so
 *   scale()    how large a tile is drawn at a zoom of 1 (px)
 */
export function makeFilm({ hall, manager, zoom, scale, ...page }) {
    const $ = (id) => document.getElementById("village-film" + id);
    const screen = $("-screen"), watch = $("-watch"), full = $("-full"), box = $(""), fold = $("-fold"), title = document.querySelector(".village-topbar > *"), ways = document.querySelector(".village-ways");
    const { where, me } = page;
    let playing = null;             // what the live server says plays, or null
    let at = "";                    // where the screen was last put
    let row = null, before = 1;     // the row they sit at, and how near they looked until then

    const mine = (entry) => entry.by === me() || manager();
    const panel = makePanel({
        box: "village-film", volumeKey: "village.film.volume", volume: 70,
        begins: (map, began) => dim(began), ends: () => lighten(),
        listen: ["Watch", "Watch it here, from YouTube, with the others"],
        stop: ["Stop", "Stop it here. The others go on watching"],
        guest: "Sign in to the chat to choose the film.",
        notChanged: {
            ...NOT_CHANGED, refused: "You may not choose the film in this village.", lost: "Only from inside the cinema.", off: "There is no film in this village.",
            stands: "Sit down first: those who sit here ask for the next one.", theirs: "Only who added it takes it off, or a manager.",
        },
        outside: OUTSIDE_MS,
        takes: mine,
        skips(now) {
            if (mine(now)) return { text: "Skip", title: "Go on to the next one, for everyone" };
            const { asked } = panel.state;
            return { text: asked ? `Skip ${asked[0]}/${asked[1]}` : "Skip", title: "Ask for the next one: it takes half of those who sit here" };
        },
        drawn(state) {
            playing = state?.now ?? null;
            announce(playing && (playing.title ?? ""), playing?.seconds === 0);
            const { listening } = panel.state;
            watch.hidden = listening;
            full.hidden = !document.fullscreenEnabled || !playing || !listening;
            if (!playing || where() !== hall) put(null);
        },
    }, page);

    /** Puts the screen there on the canvas, or away with null. Shut, the curtain is before it. */
    function put(place) {
        const next = place && playing ? Object.values(place).join() : "";
        if (next === at) return;
        at = next;
        screen.hidden = !next;
        if (!next) return;
        for (const side of ["left", "top", "width", "height"]) screen.style[side] = place[side] + "px";
        // Not `hidden`: the player loads meanwhile
        screen.style.visibility = place.open ? "" : "hidden";
    }

    /** What the panel takes of the window over the screen, or beside it, the name of the place in the corner, and the hearts and the buttons at the bottom. */
    function taken() {
        const under = ways.getBoundingClientRect(), bottom = under.height ? innerHeight - under.top + 4 : 0;
        if (box.hidden) return { top: 0, right: 0, bottom, clear: 0 };
        if (innerWidth <= NARROW) return { top: fold.getBoundingClientRect().bottom + 12, right: 0, bottom, clear: 0 };
        return { top: 0, right: innerWidth - box.getBoundingClientRect().left + 8, bottom, clear: title.getBoundingClientRect().bottom + 6 };
    }

    /** As near as the whole screen fits in the window. */
    const fit = () => row !== null && zoom(sizeFor(innerWidth, innerHeight, row, taken()) / scale());

    /** They sit at that row of the hall, or got up. */
    function sits(next) {
        if (next === row) return;
        if (row === null) before = zoom();
        row = next;
        lookWide(row !== null);
        if (row === null) zoom(before);
        else fit();
    }

    openHall(hall, { place: put, sits });
    addEventListener("resize", fit);
    watch.addEventListener("click", () => {
        panel.turn();
        page.back();
    });
    full.addEventListener("click", () => screen.requestFullscreen?.().catch(() => {}));

    return {
        ...panel,
        moved() {
            if (where() !== hall) {
                sits(null);
                put(null);
            }
            panel.moved();
        },
        /** Whether one is in the hall while something plays: nobody talks there. */
        get hush() { return !!playing && where() === hall; },
        get state() { return { ...panel.state, hush: !!playing && where() === hall, row, screen: at }; },
    };
}
