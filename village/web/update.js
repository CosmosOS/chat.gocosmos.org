/*
 * Whether the site has a newer village than the one this page runs.
 *
 * A page stays open for days, and a deploy does not reach it: it goes on with
 * the scripts and the world it was loaded with. So build.py names each build
 * by what is in it, in the page itself (data-build) and in a file beside it
 * (build.txt). The page asks for that file once a minute while it is shown,
 * and when one comes back to it. Another name there means that loading the
 * page again brings something else.
 *
 * It only says so: when to load it again is up to whoever is walking, or
 * writing, or watching a film.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
const EVERY_MS = 60000;
const NAME = /^[0-9a-f]{12}$/;

/**
 * Asks from now on. `mine`: the name of the build this page is of. `on(newer)`
 * is told each time the site has another one than before: false when that is
 * this page's own again, after a deploy that was taken back.
 */
export function watchBuild(mine, on) {
    if (!NAME.test(mine)) return;
    let last = mine;
    async function ask() {
        if (document.visibilityState !== "visible") return;
        // No answer, or an error in its place: the site is being deployed, or
        // the network is gone. The next minute asks again
        const name = await fetch(new URL("build.txt", import.meta.url), { cache: "no-store" })
            .then((answer) => (answer.ok ? answer.text() : "")).then((text) => text.trim()).catch(() => "");
        if (!NAME.test(name) || name === last) return;
        last = name;
        on(name !== mine);
    }
    setInterval(ask, EVERY_MS);
    document.addEventListener("visibilitychange", ask);
}
