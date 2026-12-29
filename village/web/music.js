/*
 * The music of the club: the panel one opens in the Studio, YouTube's player
 * in it, and the lights (club.js) while something plays.
 *
 * What plays is the live server's to say (live.py): which video, how long
 * ago it began, and what comes next. Each page plays it by itself from where
 * it is by now, so that everyone hears the same thing at the same time, or
 * within a second or two of it. Nothing is asked of YouTube before a member
 * presses Listen or adds a video: until then YouTube does not know they are
 * there. Its player stays in sight, as YouTube asks of whoever shows one.
 *
 * A page speaks to the player with messages, those YouTube's own script
 * sends; that script itself is not loaded, the page's policy has no room for
 * one from elsewhere. The page cannot hear the sound: the lights keep a beat
 * of their own.
 *
 * The cinema has the same panel and the same player (film.js): what differs
 * between the two is said by CLUB here, and by its own there.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { light, unlight } from "./club.js";
import { videoOf } from "./video.js";

const SITE = "https://www.youtube-nocookie.com";
/** Further than that from the others (s), the player is sent to where they are. */
export const APART = 1.5;
/** And not again before (ms): it takes a moment to load, and an advertisement goes on whatever it is told. */
export const AGAIN_MS = 8000;
// A guest has no connection: how often their page asks what plays, while they are there
const GUEST_MS = 5000;
// How long the player is given to start before the page says how to help it
const START_MS = 9000;
// The error of a player that stumbled, as when YouTube's servers leave it without an answer: a new one
// often plays. How many are tried for one video, and how long before each. The other errors are for good
const STUMBLED = 5, TRIES = 3, RETRY_MS = 3000;
// The states YouTube gives its player
const ENDED = 0, PLAYING = 1, PAUSED = 2, LOADING = 3;

/** The id of the video somebody pasted the address of, with or without its https://, or null. */
export function trackOf(text) {
    const words = String(text ?? "").trim();
    if (!words) return null;
    for (const href of [words, "https://" + words]) {
        if (!/^https?:\/\//i.test(href)) continue;
        try {
            return videoOf([{ href }])?.id ?? null;
        } catch {
            // Not an address
        }
    }
    return null;
}

/** The address of the player for a video, `into` milliseconds after it began. It takes whole seconds, and about one to load. */
export function playerFor(id, into, origin) {
    return `${SITE}/embed/${id}?autoplay=1&playsinline=1&rel=0&controls=0&disablekb=1&enablejsapi=1&origin=${encodeURIComponent(origin)}`
        + (into >= 1000 ? `&start=${Math.floor(into / 1000) + 1}` : "");
}

/**
 * Where the player is to be sent, in seconds, or null to leave it alone.
 * `heard` is what it last said: { state, time, at, duration, live }, `at`
 * when it said so; `began` when the video began for everyone; `sent` when it
 * was last sent somewhere.
 */
export function catchUp(heard, began, sent, now) {
    if (heard.state !== PLAYING || heard.live || !Number.isFinite(heard.time)) return null;
    if (now - sent < AGAIN_MS) return null;
    const wanted = (now - began) / 1000, is = heard.time + (now - heard.at) / 1000;
    if (Math.abs(wanted - is) <= APART) return null;
    // Others are at its end: there is nothing left to go to
    if (heard.duration && wanted > heard.duration - 1) return null;
    return Math.max(0, wanted);
}

function kept(key) {
    try {
        return localStorage.getItem(key);
    } catch {
        return null;    // a browser that keeps nothing
    }
}

function keep(key, value) {
    try {
        localStorage.setItem(key, value);
    } catch {
        // The choice lasts as long as the page
    }
}

/**
 * YouTube's player in `holder`, there only while something is played. It is
 * given what plays as the live server says it: { k, id, seconds }.
 *
 *   on.lasts(k, seconds)   how long that one is, once, 0 for a live one
 *   on.change()            it plays, stops, or cannot: `trouble` says what
 */
export function makePlayer({ holder, volume, on, make = () => document.createElement("iframe"), origin = location.origin, now = () => performance.now() }) {
    let frame = null, track = null, began = 0, started = false, sent = 0, said = 0, calling = null, late = null, trouble = "";
    let tried = { k: null, times: 0 };
    let heard = {};

    const post = (message) => frame?.contentWindow?.postMessage(JSON.stringify({ id: 1, channel: "village", ...message }), SITE);
    const tell = (func, ...args) => post({ event: "command", func, args });

    /** How far it is by now (ms). One known to be live is joined where it is: it is nowhere else. */
    const into = () => (track.seconds === 0 ? 0 : Math.max(0, now() - began));

    /** Has the frame there is play the track, from where it is by now. */
    function load() {
        sent = now();
        tell("loadVideoById", track.id, Math.floor(into() / 1000));
    }

    function wrong(what) {
        if (trouble === what) return;
        trouble = what;
        on.change();
    }

    /** It is given a while to start: a browser may hold the sound back until one presses play in the player itself. */
    function wait() {
        clearTimeout(late);
        late = setTimeout(() => {
            if (frame && !trouble && heard.state !== PLAYING) wrong(heard.state === PAUSED ? "paused" : "silent");
        }, START_MS);
    }

    function failed(code) {
        clearTimeout(late);
        if (code !== STUMBLED) return wrong("refused");
        if (tried.k !== track.k) tried = { k: track.k, times: 0 };
        if (tried.times >= TRIES) return wrong("broken");
        tried.times++;
        late = setTimeout(() => {
            frame.remove();
            frame = null;
            start(track, began);
        }, RETRY_MS);
        wrong("stumbled");
    }

    function start(next, when) {
        const same = frame && track;
        // It says which video it has when that changes, and only then
        heard = same && track.id === next.id && heard.id === next.id ? { id: heard.id, live: heard.live, duration: heard.duration } : {};
        track = next;
        began = when;
        started = false;
        trouble = "";
        if (same) {
            load();
        } else {
            sent = now();
            frame = make();
            frame.first = track.id;
            frame.title = "YouTube player";
            frame.allow = "autoplay; encrypted-media";
            // As for the videos of the chat (host.js)
            frame.referrerPolicy = "strict-origin-when-cross-origin";
            frame.sandbox = "allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation";
            frame.src = playerFor(track.id, into(), origin);
            holder.append(frame);
            // It answers once its own script runs: called until it does
            clearInterval(calling);
            calling = setInterval(() => post({ event: "listening" }), 300);
        }
        wait();
        on.change();
    }

    function stop() {
        clearInterval(calling);
        clearTimeout(late);
        calling = null;
        frame?.remove();
        frame = track = null;
        heard = {};
        trouble = "";
    }

    /** A message of the window: the player's, or nobody's this one knows. */
    function hear(event) {
        if (event.origin !== SITE || !frame || event.source !== frame.contentWindow) return;
        let message;
        try {
            message = JSON.parse(event.data);
        } catch {
            return;
        }
        if (!message || typeof message !== "object") return;
        if (calling !== null) {
            clearInterval(calling);
            calling = null;
            tell("addEventListener", "onError");
            loud(volume);
            // It heard nothing until now: neither that another one plays since
            if (frame.first !== track.id) load();
        }
        if (message.event === "onError") return failed(message.info);
        const { info } = message;
        if (!info || typeof info !== "object") return;
        const { videoData } = info;
        if (videoData && typeof videoData === "object" && typeof videoData.video_id === "string") {
            // What it said of the one before is not of this one
            if (heard.id !== videoData.video_id) heard = { id: videoData.video_id };
            heard.live = !!videoData.isLive;
        }
        const before = heard.state;
        if (Number.isFinite(info.duration)) heard.duration = info.duration;
        if (Number.isInteger(info.playerState)) heard.state = info.playerState;
        if (Number.isFinite(info.currentTime)) Object.assign(heard, { time: info.currentTime, at: now() });
        if (heard.id !== track.id) {
            // Still at the one before, long after it was told
            if (heard.id && now() - sent > AGAIN_MS) load();
            return;
        }
        if (said !== track.k && (heard.live || heard.duration >= 1)) {
            said = track.k;
            on.lasts(track.k, heard.live ? 0 : Math.ceil(heard.duration));
        }
        // It took a moment to load: it is sent after the others at once
        if (heard.state === PLAYING && !started) {
            started = true;
            sent = -Infinity;
        }
        const to = catchUp(heard, began, sent, now());
        if (to !== null) {
            sent = now();
            tell("seekTo", to, true);
        }
        if (heard.state === before) return;
        if (heard.state === PLAYING) {
            trouble = "";
            tried.times = 0;
            clearTimeout(late);
        } else if (heard.state === PAUSED) {
            trouble = "paused";
        } else if (heard.state !== LOADING && heard.state !== ENDED) {
            wait();
        }
        on.change();
    }

    function loud(next) {
        volume = next;
        tell(volume > 0 ? "unMute" : "mute");
        tell("setVolume", volume);
    }

    return {
        /** Plays that one, { k, id }, which began for everyone at `when`. The one it plays already goes on. */
        play(next, when) {
            if (track?.k === next.k) began = when;
            else start(next, when);
        },
        stop,
        hear,
        set volume(next) { loud(next); },
        get volume() { return volume; },
        get frame() { return frame; },
        get trouble() { return trouble; },
        get playing() { return !!track && heard.id === track.id && heard.state === PLAYING; },
        /** How far from the others it is (s), for a test. */
        get apart() { return heard.state === PLAYING && !heard.live ? heard.time + (now() - heard.at) / 1000 - (now() - began) / 1000 : null; },
    };
}

/** Why a list was not changed, wherever it is of. */
export const NOT_CHANGED = {
    unknown: "YouTube has no such video, or it may not be played on other sites.",
    full: "The list is full: take one off, or wait for the next.",
    "slow down": "Too fast: wait a moment.",
    unreachable: "No answer: try again in a moment.",
};
/**
 * The club of the Studio, as makePanel takes it:
 *
 *   box                the id of the panel, and how those of its parts begin
 *   volumeKey, volume  where the browser keeps how loud, and how loud at first
 *   lightsKey          where it keeps whether the lights are on, for a panel with a button for them
 *   begins(map, when), ends()   something plays there, or nothing
 *   listen, stop       each the button and what it says on hover
 *   guest              what is said to a guest
 *   notChanged         why the list was not changed
 *   outside            how often a guest elsewhere asks what plays (ms), if they do
 *   takes(entry)       whether the member may take that one off
 *   skips(now)         { text, title } of the button that goes on to the next
 *   drawn(state)       once it is drawn
 */
const CLUB = {
    box: "village-music", volumeKey: "village.music.volume", volume: 50, lightsKey: "village.music.lights",
    begins: light, ends: () => unlight(),
    listen: ["Listen", "Hear what plays, from YouTube"],
    stop: ["Stop", "Stop the sound here. The others go on listening"],
    guest: "Sign in to the chat to choose the music.",
    notChanged: { ...NOT_CHANGED, refused: "You may not change the music in this village.", lost: "Only from inside the Studio.", off: "There is no music in this village." },
};
const TROUBLE = {
    refused: "YouTube does not play this one here. Skip goes on to the next, for everyone.",
    paused: "Paused for you. Press play in the player to be with the others again.",
    silent: "Not started? Press play in the player.",
    stumbled: "YouTube stopped sending this one. Trying again…",
    broken: "YouTube stopped sending this one. In some browsers it does so after a minute: another browser may play it whole.",
};

/**
 * The panel, filled in and followed.
 *
 *   where()        the map one stands on
 *   me()           the member's id, or null for a guest
 *   may()          whether the live server is there to be asked
 *   ask(change)    asks it for a change: a promise of {} or of { error }
 *   lasts(k, s)    tells it how long that one is
 *   look()         what a guest reads of the music: a promise of it, or of null
 *   called(id)     a promise of a member's name
 *   back()         gives the keys back to the map
 *   change()       something of it changed
 */
export const makeMusic = (page) => makePanel(CLUB, page);

/** The same for the place `as` says, a table like CLUB. */
export function makePanel(as, { where, me, may, ask, lasts, look, called, back, change }) {
    const $ = (id) => document.getElementById(as.box + id);
    const box = $(""), fold = $("-fold"), brief = $("-brief"), holder = $("-player"), body = $("-body"), title = $("-title"), who = $("-who");
    const listen = $("-listen"), skip = $("-skip"), volume = $("-volume"), waiting = $("-next"), form = $("-form"), link = $("-link"), add = $("-add");
    const note = $("-note"), lights = $("-lights");

    let state = null;           // what the live server says: { map, now, next }
    let began = 0;              // when what plays began, on performance.now()
    let open = !matchMedia("(max-width: 760px)").matches;
    // Whether one listens: null until they said so or added a video
    let listening = null;
    let asking = false, words = "", polling = null, drawn = "";
    const names = new Map();    // a member's id -> their name, once known
    // Unless they chose, nothing moves for who asked their system for less movement
    let lit = !as.lightsKey || (kept(as.lightsKey) !== null ? kept(as.lightsKey) === "on" : !matchMedia("(prefers-reduced-motion: reduce)").matches);
    const first = Number(kept(as.volumeKey) ?? as.volume);
    volume.value = Number.isFinite(first) ? Math.min(100, Math.max(0, Math.round(first))) : as.volume;

    const player = makePlayer({
        holder, volume: Number(volume.value),
        on: {
            lasts,
            change: () => draw(),
        },
    });
    addEventListener("message", player.hear);
    // A click in the player takes the keys, which it has no use for: they go
    // back to the map, once the click is over. Whoever came there with the
    // Tab key stays
    addEventListener("blur", () => setTimeout(() => {
        if (player.frame && document.activeElement === player.frame && holder.matches(":hover")) back();
    }, 250));

    const here = () => !!state && where() === state.map;
    const nameOf = (entry) => entry.title || "YouTube video";
    const takes = (entry) => !!me() && (as.takes?.(entry) ?? true);

    function by(entry) {
        if (!entry.by) return "";
        if (entry.by === me()) return "added by you";
        if (!names.has(entry.by)) {
            names.set(entry.by, null);
            called(entry.by)?.then((name) => {
                names.set(entry.by, name);
                draw();
            });
        }
        return names.get(entry.by) ? "added by " + names.get(entry.by) : "";
    }

    /** One that waits, with a cross to take it off for whoever may. */
    function row(entry) {
        const item = document.createElement("li"), name = document.createElement("span"), added = document.createElement("small");
        name.textContent = item.title = nameOf(entry);
        added.textContent = by(entry);
        name.append(added);
        item.append(name);
        if (takes(entry)) {
            const off = document.createElement("button");
            off.type = "button";
            off.title = "Take it off the list";
            off.setAttribute("aria-label", "Take " + nameOf(entry) + " off the list");
            off.disabled = asking || !may();
            off.className = "village-bare";
            off.append(document.querySelector(".village-picture-close i").cloneNode(true));
            off.addEventListener("click", () => {
                back();
                request({ do: "drop", k: entry.k });
            });
            item.append(off);
        }
        return item;
    }

    function draw() {
        const shown = here(), now = state?.now ?? null;
        box.hidden = !shown;
        if (shown && now && listening) player.play(now, began);
        else player.stop();
        if (now && lit) as.begins(state.map, began);
        else as.ends();
        holder.hidden = !player.frame;
        fold.setAttribute("aria-expanded", String(open));
        body.hidden = !open;
        brief.textContent = open || !now ? "" : nameOf(now);
        title.textContent = title.title = now ? nameOf(now) : "Nothing plays";
        who.textContent = now ? by(now) : me() ? "Paste a YouTube link to start." : "";
        who.hidden = !who.textContent;
        [listen.textContent, listen.title] = listening ? as.stop : as.listen;
        listen.hidden = !now;
        skip.hidden = !me() || !now;
        skip.disabled = add.disabled = asking || !may();
        if (now && as.skips) ({ text: skip.textContent, title: skip.title } = as.skips(now));
        form.hidden = !me();
        lights?.setAttribute("aria-pressed", String(lit));
        const trouble = listening && player.trouble ? TROUBLE[player.trouble] : "";
        note.textContent = words || trouble || (me() ? "" : as.guest);
        note.hidden = !note.textContent;
        note.toggleAttribute("data-wrong", !!words);
        // The list is made again only when it changed: a cross keeps the keys while others add
        const list = JSON.stringify([state?.next, state?.next.map(takes), asking, may(), [...names]]);
        if (list !== drawn) {
            drawn = list;
            waiting.replaceChildren(...(state?.next ?? []).map(row));
        }
        waiting.hidden = !waiting.childElementCount;
        as.drawn?.(state);
        change();
    }

    async function request(what) {
        if (asking) return { error: "slow down" };
        asking = true;
        words = "";
        draw();
        const answer = await ask(what);
        asking = false;
        // Somebody else did it first: what one wanted is done
        if (answer.error && answer.error !== "gone") words = as.notChanged[answer.error] ?? as.notChanged.unreachable;
        draw();
        return answer;
    }

    function tell(next) {
        const before = state?.now?.k;
        state = next && typeof next === "object" && typeof next.map === "string"
            ? { map: next.map, now: next.now ?? null, next: Array.isArray(next.next) ? next.next : [], asked: Array.isArray(next.asked) ? next.asked : null } : null;
        const start = performance.now() - (state?.now?.into ?? 0);
        // The same one again: told a moment sooner or later, it did not move
        if (state?.now && (state.now.k !== before || Math.abs(start - began) > 1000)) began = start;
        draw();
    }

    async function poll() {
        clearTimeout(polling);
        const read = await look();
        if (me()) return;
        // No answer: what one heard goes on
        if (read) tell(read);
        clearTimeout(polling);
        polling = here() || as.outside ? setTimeout(poll, here() ? GUEST_MS : as.outside) : null;
    }

    fold.addEventListener("click", () => {
        open = !open;
        draw();
    });
    function turn() {
        listening = !listening;
        draw();
    }
    listen.addEventListener("click", turn);
    skip.addEventListener("click", () => state?.now && request({ do: "skip", k: state.now.k }));
    volume.addEventListener("input", () => {
        player.volume = Number(volume.value);
        keep(as.volumeKey, volume.value);
    });
    volume.addEventListener("change", back);
    lights?.addEventListener("click", () => {
        lit = !lit;
        keep(as.lightsKey, lit ? "on" : "off");
        draw();
    });
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const id = trackOf(link.value);
        if (!link.value.trim()) return;
        if (!id) {
            words = "That is not the link of a YouTube video.";
            return draw();
        }
        const answer = await request({ do: "add", id });
        if (answer.error) return;
        link.value = "";
        back();
        // Whoever adds one means to hear it, unless they had stopped the sound
        listening ??= true;
        draw();
    });
    link.addEventListener("input", () => {
        if (!words) return;
        words = "";
        draw();
    });
    box.addEventListener("keydown", (event) => {
        if (event.key === "Escape") back();
    });

    return {
        /** What the live server says of the music, or null where there is none. */
        tell,
        /** One walked to another map: the sound stays in the club, and goes on for who comes back. */
        moved() {
            words = "";
            draw();
            if (!me() && here()) poll();
        },
        /** Who the player is is known: a guest asks by themselves, a member is told. */
        begin() {
            if (!me()) poll();
            draw();
        },
        /** The village went to another tab, and the sound with it. */
        leave() {
            listening = null;
            draw();
        },
        draw,
        /** Starts or stops it here, as its button does. */
        turn,
        get state() {
            return {
                map: state?.map ?? null, now: state?.now?.k ?? null, id: state?.now?.id ?? null, next: state?.next.map((entry) => entry.k) ?? [], asked: state?.asked ?? null, shown: !box.hidden,
                listening: !!listening, playing: player.playing, apart: player.apart, trouble: player.trouble, lit,
            };
        },
    };
}
