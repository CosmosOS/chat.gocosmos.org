/*
 * Lines said aloud: what is written in the room of a map, read by a voice,
 * as on loult-ng. And what the old tree answers (sayings.py).
 *
 * The sound is made on the server (speech.py, with voxpopuli) and comes
 * through the live server: one wav per line, in the voice that server gives
 * its writer, always the same. Here it is only played, each line as soon as
 * its sound is there: none waits for another, and lines that come close
 * together are said over one another, as on loult-ng.
 *
 * A browser plays no sound on a page nobody has touched yet: the first key
 * or click starts it, and what was written before that is not said.
 *
 * Whether lines are read is the member's choice, kept in this browser.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** Of lines that come together, how many are said: the last ones (host.js). */
export const TOGETHER = 3;
/** Where the choice is kept: "off", or nothing. */
export const CHOICE_KEY = "village.speech";
const VOLUME = 0.8;

function kept() {
    try {
        return localStorage.getItem(CHOICE_KEY);
    } catch {
        return null;
    }
}

/**
 * Makes what says lines.
 *
 *   ask(who, text)   asks for the sound of a line by that writer: a promise of
 *                    its wav as an ArrayBuffer, or of null (live.js)
 *   on.change()      something a page shows changed: on, off, a line started or ended
 *
 * Returns { say(who, text), turn(on), on, ready, saying, counts, out }.
 */
export function makeSpeech({ ask, on = {} }) {
    const counts = { asked: 0, said: 0, passed: 0, failed: 0 };
    let wanted = kept() !== "off";
    let context = null;         // made at the first key or click
    let out = null;             // what every line is played into
    const voices = new Set();   // the lines being played, each a source of its own

    function wake() {
        if (!context) {
            const Context = globalThis.AudioContext ?? globalThis.webkitAudioContext;
            if (!Context) return;
            context = new Context();
            out = context.createGain();
            out.gain.value = VOLUME;
            out.connect(context.destination);
            context.onstatechange = () => on.change?.();
            on.change?.();
        }
        if (context.state === "suspended") context.resume().catch(() => {});
    }
    globalThis.addEventListener?.("pointerdown", wake, true);
    // The end of a touch: a browser does not count its start as one
    globalThis.addEventListener?.("pointerup", wake, true);
    globalThis.addEventListener?.("keydown", wake, true);

    function play(sound) {
        return new Promise((resolve) => {
            const source = context.createBufferSource();
            let timer = null;
            const ended = () => {
                clearTimeout(timer);
                voices.delete(source);
                on.change?.();
                resolve();
            };
            source.buffer = sound;
            source.connect(out);
            source.onended = ended;
            // A browser that stops the sound says nothing of it: the line is not taken as being said for good
            timer = setTimeout(ended, sound.duration * 1000 + 2000);
            voices.add(source);
            source.start();
            on.change?.();
        });
    }

    /** Says a line by that writer, as soon as its sound is there. */
    function say(who, text) {
        if (!wanted || context?.state !== "running") {
            counts.passed++;
            return;
        }
        counts.asked++;
        const asked = Promise.resolve(ask(who, text)).catch(() => null);
        asked.then(async (wav) => {
            if (!wav || !wanted) {
                counts.passed++;
                return;
            }
            const sound = await context.decodeAudioData(wav);
            if (!wanted) return;
            await play(sound);
            counts.said++;
        }).catch(() => {
            counts.failed++;
        });
    }

    return {
        say,
        /** Lines are read from now on, or no longer: what is being said stops. */
        turn(next) {
            wanted = !!next;
            try {
                if (wanted) localStorage.removeItem(CHOICE_KEY);
                else localStorage.setItem(CHOICE_KEY, "off");
            } catch {
                // A browser that keeps nothing: the choice lasts as long as the page
            }
            if (!wanted) {
                for (const source of [...voices]) {
                    try {
                        source.stop();
                    } catch {
                        // Already ended
                    }
                }
            }
            on.change?.();
        },
        get on() { return wanted; },
        /** Whether the browser lets the page play sound yet. */
        get ready() { return context?.state === "running"; },
        get saying() { return voices.size > 0; },
        counts,
        /** What every line is played into, for whoever measures it. */
        get out() { return out; },
    };
}
