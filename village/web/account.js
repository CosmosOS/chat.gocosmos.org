/*
 * Who the player is: the account the chat is signed in to, in this browser.
 *
 * The village has no sign-in of its own. On the chat's site it shares the
 * browser's origin with WizardChat, which keeps its session in localStorage
 * (wizardchat/forum-view.js reads it the same way). That text is read here,
 * never written, and three things are taken from it: who (a Matrix user id),
 * where (their homeserver) and the access token.
 *
 * The token is the member's whole account. Here it
 *   - goes to the homeserver of its own session, in the Authorization header
 *     of the requests made through `ask` below, and nowhere else: not into
 *     an address, a log, or anything the page keeps or shows. Those requests
 *     are: who am I, a member's profile and picture, the rooms of the maps
 *     (rooms.js), the pictures sent there and those the member sends, and
 *     `openId`
 *   - never goes to the village's own server (live.js). That one is shown a
 *     token of another kind, which the homeserver makes for this and which
 *     proves a name and opens nothing (`openId`)
 *   - is never renewed: a token the homeserver refuses makes a guest.
 *     Renewing is the chat's to do, and a second renewal would sign it out
 *
 * Nothing here touches the page: host.js does. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** Where WizardChat keeps its accounts. Its key, not ours. */
export const ACCOUNTS_KEY = "wizardchat.accounts";
/** Where one signs in: the chat, at the root of the site the village is on. */
export const CHAT = "/";
/** The longest name drawn under a token, in characters. */
export const NAME_LENGTH = 32;

const ANSWER_MS = 10000;        // who am I and my profile, together
const PICTURE_MS = 15000;
const PICTURE_BYTES = 1 << 20;  // a thumbnail of 96 pixels is a few thousand
/** The kinds of picture drawn here, and sent from here. */
export const PICTURE_TYPES = ["image/png", "image/jpeg", "image/webp", "image/gif"];
const PICTURE_SIZE = 96;        // a size every Synapse has ready, cropped square
const ORIGINAL_MS = 60000;      // a picture as it was sent
const ORIGINAL_BYTES = 32 << 20;
const UPLOAD_MS = 300000;       // 20 MB at half a megabit a second

const USER_ID = /^@[^\s:]+:[^\s]+$/u;
const TOKEN = /^[\x21-\x7e]+$/;   // what a header can carry
const MXC = /^mxc:\/\/([A-Za-z0-9.-]+(?::\d{1,5})?|\[[0-9A-Fa-f:.]+\](?::\d{1,5})?)\/([A-Za-z0-9_-]+)$/;
// Not drawn, or drawn to mislead: controls, the marks that turn the
// direction of text around, the space of no width. The joiners that scripts
// and emoji need (U+200C, U+200D) stay
const UNSEEN = /[\u0000-\u001f\u007f-\u009f\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]/gu;

const isObject = (value) => typeof value === "object" && value !== null && !Array.isArray(value);

/**
 * The address a session gives for its homeserver, as one to ask, or null.
 * A token only travels encrypted: https, or this machine itself (a lab).
 */
export function homeserver(value) {
    if (typeof value !== "string") return null;
    let url;
    try {
        url = new URL(value);
    } catch {
        return null;
    }
    const here = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
    if (url.protocol !== "https:" && !(url.protocol === "http:" && here)) return null;
    if (url.username || url.password || url.search || url.hash) return null;
    return url.origin + url.pathname.replace(/\/+$/, "");
}

/**
 * The session of the chat's active account, from the text it stores, or
 * null. The shape is WizardChat's:
 *   { active: <user id>, accounts: { <user id>: { session: { userId, accessToken, homeserverUrl } } } }
 * Anything else is no session: a chat that changes its storage makes guests,
 * not errors.
 */
export function sessionFrom(text) {
    if (typeof text !== "string") return null;
    let state;
    try {
        state = JSON.parse(text);
    } catch {
        return null;
    }
    if (!isObject(state) || typeof state.active !== "string" || !isObject(state.accounts)) return null;
    if (!Object.hasOwn(state.accounts, state.active)) return null;
    const session = state.accounts[state.active]?.session;
    if (!isObject(session)) return null;
    const { userId, accessToken } = session;
    if (typeof userId !== "string" || userId.length > 255 || !USER_ID.test(userId)) return null;
    if (typeof accessToken !== "string" || !TOKEN.test(accessToken)) return null;
    const server = homeserver(session.homeserverUrl);
    if (!server) return null;
    return { userId, accessToken, homeserver: server };
}

/** The session the chat keeps in this browser, or null. */
export function readSession(storage = globalThis.localStorage) {
    try {
        return sessionFrom(storage.getItem(ACCOUNTS_KEY));
    } catch {
        return null;    // a browser that keeps nothing for this site
    }
}

/**
 * The name drawn under a token: the display name, or the first part of the
 * user id when there is none. A display name is whatever its owner typed,
 * of any length, so it is cleaned and cut here.
 */
export function shownName(displayName, userId) {
    const clean = (value) => (typeof value === "string" ? value : "")
        .replace(/\s+/gu, " ").replace(UNSEEN, "").replace(/ {2,}/g, " ").trim();
    const name = clean(displayName) || clean(String(userId).slice(1).split(":")[0]) || "?";
    const letters = Array.from(name);
    return letters.length <= NAME_LENGTH ? name : letters.slice(0, NAME_LENGTH - 1).join("").trimEnd() + "…";
}

/** One line of what someone wrote, cleaned as a name is and cut to `length` characters. */
export function oneLine(value, length) {
    const text = (typeof value === "string" ? value : "")
        .replace(/\s+/gu, " ").replace(UNSEEN, "").replace(/ {2,}/g, " ").trim();
    const letters = Array.from(text);
    return letters.length <= length ? text : letters.slice(0, length - 1).join("").trimEnd() + "…";
}

/**
 * Where a homeserver hands out a small picture of something it stores
 * (`mxc://server/id`), or null for anything else. A profile's picture is an
 * address its owner chose: only that form is ever asked for, and only of
 * the homeserver.
 */
export function thumbnail(server, mxc, { width = PICTURE_SIZE, height = PICTURE_SIZE, method = "crop" } = {}) {
    const parts = typeof mxc === "string" ? MXC.exec(mxc) : null;
    if (!parts) return null;
    return `${server}/_matrix/client/v1/media/thumbnail/${parts[1]}/${parts[2]}`
        + `?width=${width}&height=${height}&method=${method}`;
}

/** Where it hands out the thing itself, or null: `thumbnail`'s rule. */
export function original(server, mxc) {
    const parts = typeof mxc === "string" ? MXC.exec(mxc) : null;
    return parts ? `${server}/_matrix/client/v1/media/download/${parts[1]}/${parts[2]}` : null;
}

/** One request to the session's homeserver, with its token. The only place the token is used. */
function ask(session, address, options) {
    return fetch(address, {
        ...options,
        headers: { ...options?.headers, Authorization: "Bearer " + session.accessToken },
        credentials: "omit",
        referrerPolicy: "no-referrer",
        // A homeserver answers these itself. An answer that sends elsewhere
        // is not followed, with or without the token
        redirect: "error",
    });
}

/**
 * A picture of the homeserver's, as an address of this page for an image to
 * load, or null: for no address, an answer that is not one of the kinds
 * drawn here, or one of more than `most` bytes. Never fails.
 */
async function load(session, address, timeout, most) {
    if (!address) return null;
    try {
        const response = await ask(session, address, { signal: AbortSignal.timeout(timeout) });
        if (!response.ok || Number(response.headers.get("Content-Length")) > most) return null;
        const blob = await response.blob();
        const type = blob.type.split(";")[0].trim().toLowerCase();
        if (!PICTURE_TYPES.includes(type) || blob.size === 0 || blob.size > most) return null;
        return URL.createObjectURL(blob);
    } catch {
        return null;
    }
}

/** The address of a member's picture, for an image to load, or null. Never fails. */
const picture = (session, mxc, timeout) => load(session, thumbnail(session.homeserver, mxc), timeout, PICTURE_BYTES);

/**
 * A picture sent in a room, small (a size every Synapse has ready, whole) or
 * as it was sent: the address of a copy this page holds, or null. Whoever
 * asked lets it go with URL.revokeObjectURL. Never fails.
 */
export function sentPicture(session, mxc, { whole = false } = {}) {
    return whole
        ? load(session, original(session.homeserver, mxc), ORIGINAL_MS, ORIGINAL_BYTES)
        : load(session, thumbnail(session.homeserver, mxc, { width: 320, height: 240, method: "scale" }), PICTURE_MS, PICTURE_BYTES);
}

/**
 * Who the homeserver says a session is.
 *
 *   { state: "guest" }         no session
 *   { state: "refused" }       a session the homeserver does not accept
 *   { state: "unreachable" }   a session, and no answer about it
 *   { state: "member", userId, name, avatar }
 *
 * `avatar` is a promise of the address of their picture, or of null: the
 * name does not wait for it. Never fails.
 */
export async function identify(session, { answer = ANSWER_MS, pictureWait = PICTURE_MS } = {}) {
    if (!session) return { state: "guest" };
    const signal = AbortSignal.timeout(answer);
    const client = session.homeserver + "/_matrix/client/v3";
    let who;
    try {
        const response = await ask(session, client + "/account/whoami", { signal, cache: "no-store" });
        if (response.status === 401 || response.status === 403) return { state: "refused" };
        if (!response.ok) return { state: "unreachable" };
        who = await response.json();
    } catch {
        return { state: "unreachable" };
    }
    // The storage names one account and the token belongs to another
    if (!isObject(who) || who.user_id !== session.userId) return { state: "refused" };

    let profile = {};
    try {
        const response = await ask(session, client + "/profile/" + encodeURIComponent(session.userId),
            { signal, cache: "no-store" });
        const body = response.ok ? await response.json() : null;
        if (isObject(body)) profile = body;
    } catch {
        // A member whose profile did not come is a member all the same
    }
    return {
        state: "member",
        userId: session.userId,
        name: shownName(profile.displayname, session.userId),
        avatar: picture(session, profile.avatar_url, pictureWait),
    };
}

/**
 * A request to the client API of the session's homeserver, with the member's
 * token: { status, body }. `path` is what follows /_matrix/client/. Status 0
 * when nothing answered, body null when the answer is not a JSON object.
 * Never fails.
 */
export async function call(session, path, { method = "GET", body, wait = ANSWER_MS } = {}) {
    try {
        const response = await ask(session, session.homeserver + "/_matrix/client/" + path, {
            method,
            cache: "no-store",
            signal: AbortSignal.timeout(wait),
            ...(body === undefined ? {} : { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }),
        });
        let answer = null;
        try {
            answer = await response.json();
        } catch {
            // An answer that is not JSON has its status all the same
        }
        return { status: response.status, body: isObject(answer) ? answer : null };
    } catch {
        return { status: 0, body: null };
    }
}

/**
 * Hands a picture to the homeserver, for a message to carry: { mxc }, or
 * { why }: large (with `most`, the bytes it takes, when it says), forbidden,
 * slow, refused, unreachable, or stopped, by `signal`. Never fails.
 */
export async function upload(session, blob, name, { signal, wait = UPLOAD_MS } = {}) {
    // Asked first: one too large is told at once, not after minutes on the way
    const { status, body } = await call(session, "v1/media/config");
    const most = status === 200 ? body?.["m.upload.size"] : null;
    if (Number.isFinite(most) && blob.size > most) return { why: "large", most };
    try {
        const response = await ask(session, `${session.homeserver}/_matrix/media/v3/upload?filename=${encodeURIComponent(name)}`, {
            method: "POST",
            cache: "no-store",
            signal: AbortSignal.any([AbortSignal.timeout(wait), ...(signal ? [signal] : [])]),
            body: blob,     // which says its own kind
        });
        if (!response.ok) return { why: { 403: "forbidden", 413: "large", 429: "slow" }[response.status] ?? "refused" };
        const mxc = (await response.json())?.content_uri;
        return typeof mxc === "string" && MXC.test(mxc) ? { mxc } : { why: "refused" };
    } catch {
        return { why: signal?.aborted ? "stopped" : "unreachable" };
    }
}

/** What the village's own server may be shown: the letters of a token, and not too many. */
const OPEN_ID = /^[A-Za-z0-9._~+/=-]{1,512}$/;

/**
 * A token that proves the member's name to the village's own server, or
 * null. Matrix calls it an OpenID token: whoever holds it can ask the
 * homeserver whose it is, and nothing else. It opens no room and reads no
 * message, and the homeserver forgets it within the hour.
 */
export async function openId(session) {
    const { status, body } = await call(session,
        "v3/user/" + encodeURIComponent(session.userId) + "/openid/request_token", { method: "POST", body: {} });
    const token = status === 200 ? body?.access_token : null;
    return typeof token === "string" && OPEN_ID.test(token) ? token : null;
}

/**
 * The name and the picture of another member, as the homeserver gives them:
 * { name, avatar }, `avatar` a promise as in `identify`. Never fails: a
 * member whose profile did not come has the first part of their id for name.
 */
export async function profile(session, userId, { pictureWait = PICTURE_MS } = {}) {
    const { body } = await call(session, "v3/profile/" + encodeURIComponent(userId));
    return { name: shownName(body?.displayname, userId), avatar: picture(session, body?.avatar_url, pictureWait) };
}
