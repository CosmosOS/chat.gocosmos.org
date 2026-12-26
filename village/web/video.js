/*
 * The YouTube video a line of the room links to.
 *
 * The page asks YouTube nothing by itself: the title and the picture of a
 * video come from the village's own server (live.py), and YouTube's player is
 * loaded for whoever presses play, not before. It is the one of
 * youtube-nocookie.com, the only other site this page may frame (Caddyfile).
 *
 * Only an id and a time are taken out of a link, and an address is made anew
 * from them: nothing else of what someone wrote reaches YouTube.
 *
 * Nothing here touches the page: host.js does. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

const HOSTS = /^(?:(?:www|m|music)\.)?(youtu\.be|youtube\.com|youtube-nocookie\.com)$/;
const ID = /^[A-Za-z0-9_-]{11}$/;
// youtube.com/<one of these>/<id>
const PATHS = ["shorts", "live", "embed", "v"];

/** A time as YouTube writes it, 90, 90s or 1h2m3s, in seconds. 0 for anything else. */
function seconds(time) {
    const found = /^(?:(\d{1,2})h)?(?:(\d{1,3})m)?(?:(\d{1,5})s?)?$/.exec(time ?? "");
    if (!found) return 0;
    const [hours, minutes, rest] = found.slice(1).map((number) => Number(number ?? 0));
    return hours * 3600 + minutes * 60 + rest;
}

/** The video an address leads to: { id, from, tall }, or null. */
function videoAt(href) {
    const url = new URL(href);
    const host = HOSTS.exec(url.hostname)?.[1];
    if (!host) return null;
    const [, first, second] = url.pathname.split("/");
    const id = host === "youtu.be" ? first : first === "watch" ? url.searchParams.get("v") : PATHS.includes(first) ? second : null;
    // embed/videoseries is a playlist, and as long as an id
    if (!ID.test(id ?? "") || id === "videoseries") return null;
    return { id, from: seconds(url.searchParams.get("t") ?? url.searchParams.get("start")), tall: first === "shorts" };
}

/**
 * The first video among the links of a line (`links` of links.js), or null:
 * { id, from, tall }, `from` in seconds, `tall` for a short.
 */
export function videoOf(links) {
    for (const { href } of links) {
        const video = videoAt(href);
        if (video) return video;
    }
    return null;
}

/** The address of YouTube's player for a video, which starts by itself. */
export function playerOf({ id, from }) {
    return `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&playsinline=1&rel=0` + (from ? `&start=${from}` : "");
}

/** The picture of a video as live.py hands it, a JPEG in base64, or null. */
export function stillOf(picture) {
    if (typeof picture !== "string" || !picture) return null;
    try {
        return new Blob([Uint8Array.from(atob(picture), (letter) => letter.charCodeAt(0))], { type: "image/jpeg" });
    } catch {
        return null;
    }
}
