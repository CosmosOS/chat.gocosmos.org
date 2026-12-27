/*
 * The page kept awake on a phone, while its member is in another app.
 *
 * A phone puts a page one has left to sleep after a minute or two: its
 * connection goes dead, the member is out of the village, and no line of the
 * room is said any more. A page that plays sound is left awake, as a music
 * player is. So this one plays a sound nobody hears: a hum of 40 Hz, a
 * thousandth as loud as it could be. Not silence, which Firefox takes for no
 * sound at all.
 *
 * It starts with a touch, muted, because Chromium starts no sound on a page
 * one has left. Muted, it takes nothing from the music of another app. That
 * music stops when the member leaves the page and the hum is let out: a
 * phone has one app play at a time.
 *
 * The phone shows it as it shows music, with a pause button. That one takes
 * the member out of the village, until they come back to the page.
 *
 * Whether the page stays awake is the member's choice, kept in this browser.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** Where the choice is kept: "off", or nothing. */
export const CHOICE_KEY = "village.stay";
const RATE = 8000;          // samples a second
const SECONDS = 12;         // under five, a browser takes it for a mere noise, and shows no player
const PITCH = 40;           // whole turns in SECONDS: the end meets the start
const LEVEL = 30;           // of 32767

function kept() {
    try {
        return localStorage.getItem(CHOICE_KEY);
    } catch {
        return null;
    }
}

/** The hum, as the bytes of a wav. */
export function hum() {
    const many = RATE * SECONDS;
    const data = new DataView(new ArrayBuffer(44 + many * 2));
    const words = (at, text) => [...text].forEach((letter, i) => data.setUint8(at + i, letter.charCodeAt(0)));
    words(0, "RIFF");
    data.setUint32(4, 36 + many * 2, true);
    words(8, "WAVEfmt ");
    data.setUint32(16, 16, true);
    data.setUint16(20, 1, true);            // plain samples
    data.setUint16(22, 1, true);            // one channel
    data.setUint32(24, RATE, true);
    data.setUint32(28, RATE * 2, true);
    data.setUint16(32, 2, true);
    data.setUint16(34, 16, true);
    words(36, "data");
    data.setUint32(40, many * 2, true);
    for (let i = 0; i < many; i++) data.setInt16(44 + i * 2, Math.round(LEVEL * Math.sin(2 * Math.PI * PITCH * i / RATE)), true);
    return data.buffer;
}

/**
 * Makes what keeps the page awake.
 *
 *   about()       what the phone shows of it: { title, artist, artwork }, as MediaMetadata takes it
 *   on.out()      the member pressed pause there: they leave the village
 *   on.back()     and came back to the page, or pressed play
 *   on.change()   something a page shows changed
 *
 * Returns { begin(), end(), turn(on), on, awake }.
 */
export function makeStay({ about, on = {}, make = () => new Audio(URL.createObjectURL(new Blob([hum()], { type: "audio/wav" }))) }) {
    let wanted = kept() !== "off";
    let inside = false;         // the member is in the village, from this page
    let sound = null;           // made at the first touch
    let out = false;            // they left by the pause button
    const shown = () => document.visibilityState === "visible";
    const media = globalThis.navigator?.mediaSession;

    function play() {
        // Refused, it is tried again at the next touch
        sound.play().catch(() => {});
    }

    function touched() {
        if (!inside || !wanted || (sound && !sound.paused)) return;
        if (!sound) {
            sound = make();
            sound.loop = true;
            sound.onplaying = sound.onpause = () => on.change?.();
        }
        sound.muted = shown();
        play();
    }

    /** What the phone's own buttons do, or nothing any more. */
    function buttons(press) {
        for (const name of ["pause", "stop", "play"]) {
            try {
                media?.setActionHandler(name, press && (() => press(name)));
            } catch {
                // A button this browser does not know
            }
        }
    }

    function pressed(name) {
        if (name === "play") {
            play();
            if (out) {
                out = false;
                on.back?.();
            }
        } else {
            sound.pause();
            if (!out) {
                out = true;
                on.out?.();
            }
        }
    }

    function left() {
        if (!sound || !inside || !wanted) return;
        if (media && globalThis.MediaMetadata) media.metadata = new MediaMetadata(about());
        buttons(pressed);
        sound.muted = false;
        if (sound.paused) play();
        on.change?.();
    }

    function back() {
        if (!sound) return;
        sound.muted = true;
        buttons(null);
        if (media) media.metadata = null;
        // Another app had the sound, or it was paused
        if (sound.paused && inside && wanted) play();
        if (out) {
            out = false;
            on.back?.();
        }
        on.change?.();
    }

    document.addEventListener("visibilitychange", () => (shown() ? back() : left()));
    // The end of a touch: a browser does not count its start as one
    for (const name of ["pointerup", "click", "keydown"]) globalThis.addEventListener(name, touched, true);

    return {
        /** The member is in the village: the next touch is what lets the page stay awake. */
        begin() {
            inside = true;
        },
        /** They are no longer, or from elsewhere: the page may sleep. */
        end() {
            inside = false;
            sound?.pause();
            buttons(null);
            on.change?.();
        },
        /** The page stays awake from now on, or no longer. */
        turn(next) {
            wanted = !!next;
            try {
                if (wanted) localStorage.removeItem(CHOICE_KEY);
                else localStorage.setItem(CHOICE_KEY, "off");
            } catch {
                // A browser that keeps nothing: the choice lasts as long as the page
            }
            if (wanted) touched();
            else sound?.pause();
            on.change?.();
        },
        get on() { return wanted; },
        /** Whether the page is out of sight and held awake. */
        get awake() { return !!sound && !sound.paused && !shown(); },
        /** What is played, for whoever looks into it. */
        get sound() { return sound; },
    };
}
