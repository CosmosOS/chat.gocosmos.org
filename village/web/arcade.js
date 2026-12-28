/*
 * The arcade cabinet one plays at: a click on one, Play, and it stands before
 * the whole page with a game on, one of wasm4.org's taken at random.
 *
 * The game is not ours and is not here. games.json (games.py) says which
 * there are, and the screen is a frame that holds wasm4.org's own player: it
 * reads nothing of this page, and is asked for by whoever plays, not before.
 * What a game keeps, a high score, it keeps there.
 *
 * The keys are the game's while one plays, Escape too: a frame of another
 * site tells this page nothing of them. One leaves by the button, or by a
 * click beside the cabinet.
 *
 * On a touch screen that player draws a pad of its own, beside or under the
 * game, and the cabinet is what is left around it.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const $ = (id) => document.getElementById(id);

const SITE = "https://wasm4.org";
// A game is a square of so many pixels
const GAME = 160;
// What stands around the screen, in pixels of the drawing: the sides, the
// top, the lit sign with the name of the game, the edge of the screen, and
// the panel with the stick. On a touch screen there is no panel
const DESK = { side: 12, top: 3, sign: 26, edge: 5, panel: 30, foot: 0 };
const TOUCH = { side: 3, top: 2, sign: 20, edge: 2, panel: 0, foot: 2 };
// Three times its size is a game one sees well. A size over the first that is
// as large leaves this much of the window: a third over the cabinet, the rest
// for the slot of the coins
const LARGE = 3, SPARE = 48;
// The room wasm4.org's pad takes: across, and under a game that stands above
// it. It goes under when the frame is this much higher than wide
const PAD = 300, PAD_UNDER = 220, UPRIGHT = 2 / 3;
// What its screen says behind the game, which hides it. Without WebGL that
// player ends before it draws anything, and says so to nobody: LibreWolf, for
// one, asks its user first, by an icon that is all one sees of it
const LOADING = "Loading…";
const NOTHING = "Nothing to see? The games are drawn with WebGL, which your browser keeps off. "
    + "Allow it for wasm4.org, from the icon in the address bar, then play again.";
const NOTHING_MS = 1500;
// The two of LimeZu's pack: the stripes of each, its ball and its button
const LOOKS = {
    red: { stripes: ["#ed931e", "#4995e3", "#f8d239", "#e63f38", "#50a7e8"], ball: ["#ff8575", "#e63f38", "#a8323c"], button: ["#fff59a", "#f8d239", "#ed931e"] },
    green: { stripes: ["#568d61", "#f2b22b", "#b8d040", "#50a7e8", "#9bc246"], ball: ["#95e3e3", "#50a7e8", "#3d56d2"], button: ["#b8d040", "#9bc246", "#568d61"] },
};

/** Any game but the one before. `random`: a number from 0 up to 1. */
export function pick(games, last = null, random = Math.random()) {
    const others = games.filter((game) => game !== last);
    return others[Math.floor(random * others.length)] ?? null;
}

/** The address of wasm4.org's player for a game, as its own pages write it. */
export function playerOf([name]) {
    return `${SITE}/embed/#?url=${encodeURIComponent(`/carts/${name}.wasm`)}&disk-prefix=${encodeURIComponent(name)}`;
}

/** The page wasm4.org has for a game. */
export function pageOf([name]) {
    return `${SITE}/play/${encodeURIComponent(name)}`;
}

/**
 * Where all of it goes in a window, in its pixels: the cabinet, the sign, the
 * screen and the panel (null without one), each { left, top, width, height },
 * and `art`, how many a pixel of the drawing takes. A pixel of the game is a
 * whole number of those of the screen, of which there are `ratio` to one: of
 * the page's too when that is a whole number, which a browser may make up.
 * `shrink`: what the frame is made smaller by, on a phone its pad is too
 * large for.
 */
export function fit(width, height, touch, ratio = 1) {
    const parts = touch ? TOUCH : DESK;
    const across = 2 * (parts.side + parts.edge), down = parts.top + parts.sign + 2 * parts.edge + parts.panel + parts.foot;
    let art = 2, shrink = 1, wide, high;
    if (touch) {
        const room = [width - across * art, height - down * art];
        const small = Math.min(1, room[0] / PAD, room[1] / (PAD + PAD_UNDER));
        const upright = Math.floor(Math.min(room[0], room[1] - PAD_UNDER * small, room[1] * UPRIGHT)), lying = Math.min(room[1], room[0] - PAD);
        // Whichever makes the game larger
        [wide, high, shrink] = upright >= lying ? [upright, room[1], small] : [...room, 1];
    } else {
        const dense = Number.isInteger(ratio) ? 1 : ratio;
        for (let step = Math.max(1, Math.floor(Math.min(width, height) / GAME * dense)); ; step--) {
            const scale = step / dense;
            wide = high = Math.round(GAME * scale);
            art = Math.max(2, Math.floor(scale * 2 / 3));
            const spare = (step - 1) / dense >= LARGE ? SPARE : 0;
            if (step <= 1 || (wide + across * art <= width && high + (down + spare) * art <= height)) break;
        }
    }
    // Whole pixels of the drawing around it: the screen may hide one of its edge
    const all = Math.ceil(wide / art) + across;
    const left = Math.max(0, Math.floor((width - all * art) / 2)), top = Math.max(0, Math.floor((height - high - down * art) / 3));
    const box = (x, y, w, h) => ({ left: left + x * art, top: top + y * art, width: w * art, height: h * art });
    const under = parts.top + parts.sign + 2 * parts.edge + Math.ceil(high / art);
    return {
        art, touch, shrink,
        // It stands on the ground, which is under the window
        cabinet: box(0, 0, all, Math.ceil((height - top) / art)),
        sign: box(parts.side, parts.top, all - 2 * parts.side, parts.sign),
        screen: { ...box(parts.side + parts.edge, parts.top + parts.sign + parts.edge, 0, 0), width: wide, height: high },
        panel: parts.panel ? box(parts.side, under, all - 2 * parts.side, parts.panel) : null,
    };
}

/** Draws a cabinet as `fit` laid it out, a pixel of the canvas for one of the drawing. */
export function draw(canvas, plan, look) {
    const { art, cabinet, sign, screen, panel } = plan, ctx = canvas.getContext("2d");
    const wide = canvas.width = cabinet.width / art, high = canvas.height = cabinet.height / art;
    // In pixels of the drawing, from the corner of the cabinet
    const at = (box) => [(box.left - cabinet.left) / art, (box.top - cabinet.top) / art, Math.ceil(box.width / art), Math.ceil(box.height / art)];
    const fill = (colour, x, y, w, h) => {
        ctx.fillStyle = colour;
        ctx.fillRect(x, y, w, h);
    };
    const [left, over, inside, lit] = at(sign), [, screenTop, screenWide, screenHigh] = at(screen);
    const edge = screenTop - over - lit, under = screenTop + screenHigh + edge;

    /** Two rows of blocks of colour, as long as they are wide. */
    const stripes = (x, y, w, size) => {
        for (let row = 0; row < 2; row++) {
            for (let n = 0, from = 0; from < w; n++) {
                const long = Math.min(w - from, size * (7 + (n * 7 + row * 5) % 11));
                fill(look.stripes[(n + row * 2) % look.stripes.length], x + from, y + row * size, long, size);
                from += long;
            }
        }
    };
    /** A round thing seen from above, lit from the left. */
    const round = ([light, plain, dark], x, y, w, h) => {
        fill(plain, x + 2, y, w - 4, h);
        fill(plain, x + 1, y + 1, w - 2, h - 2);
        fill(plain, x, y + 2, w, h - 4);
        fill(dark, x + 2, y + h - 1, w - 4, 1);
        fill(dark, x + w - 2, y + h - 3, 1, 2);
        fill(light, x + 2, y + 1, Math.max(2, w >> 2), 2);
    };

    fill("#3a3a50", 0, 0, wide, high);
    // The two sides, each lit on its left, from the top to the ground
    const side = left - 2;
    for (const x of [1, wide - 1 - side]) {
        fill("#6c6e85", x, 1, side, high);
        fill("#b1bac8", x, 1, Math.max(1, side >> 2), high);
        fill("#8b8bab", x + Math.max(1, side >> 2), 1, Math.max(1, side >> 2), high);
        fill("#565972", x + side - 1, 1, 1, high);
    }
    // The sign: lit from behind
    fill("#ebe4f2", left, over, inside, lit);
    fill("#f8f8f8", left, over, inside, Math.ceil(lit / 3));
    fill("#d8d0e0", left, over, 1, lit);
    fill("#d8d0e0", left, over + lit - 1, inside, 1);
    if (panel) stripes(left, over + lit - 5, inside, 2);
    // Around the screen, darker towards it
    fill("#46465e", left, over + lit, inside, under - over - lit);
    fill("#3a3a50", left, over + lit, inside, 1);
    fill("#26263a", left + edge - 1, screenTop - 1, screenWide + 2, screenHigh + 2);
    fill("#202020", left + edge, screenTop, screenWide, screenHigh);
    if (!panel) return;

    // The panel, with the stick and two buttons on it
    const [, top, , deep] = at(panel);
    fill("#3a3a50", left, top - 1, inside, 1);
    fill("#9da3b7", left, top, inside, deep);
    fill("#d4e0e8", left, top, inside, 1);
    fill("#8b8bab", left, top + deep - 9, inside, 3);
    stripes(left, top + deep - 6, inside, 2);
    fill("#3a3a50", left, top + deep - 2, inside, 2);
    fill("#565972", left + 8, top + 16, 14, 4);
    fill("#3a3a50", left + 9, top + 15, 12, 4);
    fill("#ebe4f2", left + 14, top + 9, 2, 8);
    round(look.ball, left + 10, top + 2, 10, 9);
    for (const [n, colours] of [["#ffffff", "#ebe4f2", "#b1b7c9"], look.button].entries()) {
        const x = left + 27 + n * 14;
        round(["#46465e", "#3a3a50", "#3a3a50"], x - 1, top + 9, 12, 10);
        round(colours, x, top + 8, 10, 8);
    }

    // And what is under it, with the slot for the coins, as far as one sees
    const rest = top + deep;
    fill("#62647b", left, rest, inside, high - rest);
    fill("#50536c", left, rest, inside, 3);
    fill("#6c6e85", left + 6, rest + 8, inside - 12, high - rest);
    const door = left + (inside >> 1) - 15;
    fill("#3a3a50", door, rest + 14, 30, 34);
    fill("#565972", door + 1, rest + 15, 28, 32);
    for (const x of [door + 5, door + 17]) {
        fill("#3a3a50", x, rest + 19, 8, 11);
        fill(look.stripes[3], x + 1, rest + 20, 6, 9);
        fill("#26263a", x + 3, rest + 21, 2, 7);
    }
    fill("#3a3a50", door + 5, rest + 35, 20, 8);
    fill("#26263a", door + 7, rest + 37, 16, 6);
}

/**
 *   canvas          the map, which gets the keys back
 *   say(words)      what went wrong, over the map
 *   on.change()     one began to play, or left
 */
export function makeArcade({ canvas, say, on = {} }) {
    const box = $("village-arcade"), room = $("village-arcade-room"), cabinet = $("village-arcade-cabinet"), sign = $("village-arcade-sign");
    const name = $("village-arcade-name"), by = $("village-arcade-by"), page = $("village-arcade-page"), screen = $("village-arcade-screen"), note = $("village-arcade-note"), panel = $("village-arcade-panel");
    // What wasm4.org's player asks before it draws its pad, in the same words
    const touch = matchMedia("(hover: none) or (pointer: coarse)");
    let games = null;       // once they were asked for: [name, title, authors] each
    let asking = false;
    let game = null;        // the one on, or the one before
    let look = LOOKS.red;
    let frame = null;

    async function list() {
        try {
            const answer = await fetch(new URL("games.json", import.meta.url));
            if (answer.ok) games = (await answer.json()).games;
        } catch {
            // Said by play(), and asked again the next time
        }
        return games;
    }

    function put(element, { left, top, width, height }) {
        Object.assign(element.style, { left: left + "px", top: top + "px", width: width + "px", height: height + "px" });
    }

    /** All of it, for the window as it is. The frame stays: made again, the game would start over. */
    function lay() {
        if (!box.open) return;
        const plan = fit(room.clientWidth, room.clientHeight, touch.matches, devicePixelRatio || 1);
        box.toggleAttribute("data-touch", plan.touch);
        for (const [element, place] of [[cabinet, plan.cabinet], [sign, plan.sign], [screen, plan.screen], [panel, plan.panel ?? plan.sign]]) put(element, place);
        draw(cabinet, plan, look);
        if (frame) Object.assign(frame.style, { width: 100 / plan.shrink + "%", height: 100 / plan.shrink + "%", transform: plan.shrink < 1 ? `scale(${plan.shrink})` : "" });
        // As large as it goes: the font is drawn at 12 or at 24
        name.removeAttribute("data-small");
        name.toggleAttribute("data-small", name.scrollWidth > name.clientWidth);
    }

    addEventListener("resize", lay);
    box.addEventListener("close", () => {
        // The game ends with its frame, its sound too
        frame?.remove();
        frame = null;
        canvas.focus({ preventScroll: true });
        on.change?.();
    });
    $("village-arcade-quit").addEventListener("click", () => box.close());
    box.addEventListener("click", (event) => {
        if (event.target === box || event.target === room) box.close();
        // The keys stay the game's, whatever of the cabinet one touches
        else frame?.focus();
    });
    box.addEventListener("mousedown", (event) => {
        if (!event.target.closest("a, button")) event.preventDefault();
    });
    // Nobody walks meanwhile: the engine listens to the window. It still
    // hears a key let go, or the player would walk on
    addEventListener("keydown", (event) => {
        if (box.open) event.stopPropagation();
    }, true);

    return {
        /** Whether that piece is one to play at. */
        is: (piece) => piece.definitionKey.startsWith("recreation.arcade."),
        async play(piece) {
            if (box.open || asking) return;
            asking = true;
            await (games ?? list());
            asking = false;
            const next = games && pick(games, game);
            if (!next) return say("The machine does not start: try again in a moment.");
            game = next;
            look = LOOKS[piece.definitionKey.split(".").pop()] ?? LOOKS.red;
            name.textContent = name.title = game[1];
            by.textContent = by.title = `by ${game[2]}, on`;
            page.href = pageOf(game);
            frame = document.createElement("iframe");
            frame.title = game[1];
            // Sound without a click in it, and a pad plugged in. Not the full
            // screen: it takes it at the first touch, and hides the way out
            frame.allow = "autoplay; gamepad";
            frame.referrerPolicy = "no-referrer";
            // It may neither move this page nor open another
            frame.sandbox = "allow-scripts allow-same-origin";
            const mine = frame;
            note.textContent = LOADING;
            frame.addEventListener("load", () => {
                if (mine !== frame) return;
                if (document.activeElement !== $("village-arcade-quit")) frame.focus();
                setTimeout(() => {
                    if (mine === frame) note.textContent = NOTHING;
                }, NOTHING_MS);
            });
            frame.src = playerOf(game);
            box.showModal();
            screen.append(frame);
            lay();
            frame.focus();
            on.change?.();
        },
        get open() { return box.open; },
        /** What is on, for a test to read. */
        get state() { return box.open ? { game: game[0], title: game[1] } : null; },
    };
}
