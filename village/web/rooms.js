/*
 * The room of a map: what is said in a Matrix room, read and written as the
 * member, straight from their homeserver.
 *
 * Each map of the village has a room (rooms.json, which the live server
 * hands to the page). Standing on the map, a member reads that room's last
 * lines, then the new ones as they come, and writes there. What they write
 * is an ordinary message of the room: the chat shows it, and whatever
 * bridges the room carries it on.
 *
 * Read with `/messages` only, a page of history and then what came after it,
 * asked again every few seconds. Never with `/sync`: the member's session is
 * the chat's, and a second reader of its sync would take the keys and the
 * messages sent to that device before the chat saw them.
 *
 * Only plain messages are shown, as plain text: the `body` of an event, never
 * its HTML. The addresses in it are told apart (links.js), and so is the
 * picture a message carries: the page makes links and an image of them. An
 * edit, a reaction or a state change is passed by, an encrypted room shows
 * nothing.
 *
 * Nothing here touches the page: host.js does. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { call, oneLine, shownName } from "./account.js";
import { links } from "./links.js";

/** The longest line of the log, in characters. */
export const LINE_LENGTH = 400;
/** The longest text above a head: the engine folds it over three lines. */
export const BUBBLE_LENGTH = 120;
/** The longest message sent, in characters. */
export const SENT_LENGTH = 2000;

const HISTORY = 30;         // lines read when the room opens
const NEWS = 50;            // lines read at once after that
const EVERY_MS = 4000;      // how often the room is asked for news
const AWAY_MS = 12000;      // and on a page that is not shown, where its lines are only heard
const AGAIN_MS = 15000;     // after an answer that was none
const LOG = 200;            // event ids remembered, so a line is shown once
const FILTER = encodeURIComponent(JSON.stringify({ types: ["m.room.message"], lazy_load_members: true }));
const FILES = { "m.image": "picture", "m.video": "video", "m.audio": "sound", "m.file": "file" };

const isObject = (value) => typeof value === "object" && value !== null && !Array.isArray(value);

/**
 * The picture a message carries, as { mxc, width, height, name, words, moves,
 * film }, or null: another kind of message, or a picture sealed for an
 * encrypted room.
 * Its size is what its sender says of it, null when that is not a size.
 * `words` is what they wrote with it: the `body`, unless that is its file's
 * name, which is all an older client puts there. `moves` for a GIF, and for
 * another kind its sender says is animated. `film` for a GIF chosen in
 * Discord's own list: the bridge hands over the silent video Discord made of
 * it, and says so.
 */
function picture(content, body) {
    const film = content.msgtype === "m.video" && content.info?.["fi.mau.gif"] === true;
    if (!(film || content.msgtype === "m.image") || typeof content.url !== "string") return null;
    const moves = film || content.info?.mimetype === "image/gif"
        || content.info?.is_animated === true || content.info?.["org.matrix.msc4230.is_animated"] === true;
    const side = (value) => (Number.isInteger(value) && value > 0 && value <= 100000 ? value : null);
    const width = side(content.info?.w), height = side(content.info?.h);
    const named = typeof content.filename === "string" && content.filename !== content.body;
    return {
        mxc: content.url, width: height && width, height: width && height,
        name: oneLine(named ? content.filename : body, LINE_LENGTH), words: named ? oneLine(body, LINE_LENGTH) : "",
        moves, film,
    };
}

/**
 * What an event of a room says, as { id, sender, text, at, emote, links,
 * picture }, or null for anything that is not a message to show: another
 * kind of event, an edit, a message taken back. `links` are those of all
 * that was written, `text` may be the start of it only (`pieces` of links.js
 * takes both). With a picture, `text` is what stands for it in words, and
 * `links` are those of `picture.words`, or of `text` for a film without any:
 * its body is the page it was found on.
 */
export function line(event) {
    if (!isObject(event) || event.type !== "m.room.message") return null;
    if (typeof event.event_id !== "string" || typeof event.sender !== "string") return null;
    const content = event.content;
    if (!isObject(content) || typeof content.body !== "string") return null;
    const relation = content["m.relates_to"];
    // An edit comes as a message of its own, about an earlier one
    if (isObject(relation) && relation.rel_type === "m.replace") return null;
    let body = content.body;
    // A reply starts with the lines it answers, each after "> ", then an empty one
    if (isObject(relation) && isObject(relation["m.in_reply_to"])) body = body.replace(/^(?:> ?[^\n]*\n)+\n?/u, "");
    const kind = content.msgtype;
    let words;
    if (kind === "m.text" || kind === "m.notice" || kind === "m.emote") words = body;
    else if (Object.hasOwn(FILES, kind)) words = `[${FILES[kind]}] ${body}`;
    else return null;
    const text = oneLine(words, LINE_LENGTH);
    if (!text) return null;
    const at = Number(event.origin_server_ts);
    const image = picture(content, body);
    return {
        id: event.event_id, sender: event.sender, text, at: Number.isFinite(at) ? at : 0, emote: kind === "m.emote",
        links: links(oneLine(image && (image.words || !image.film) ? (image.words && body) : words, Infinity)), picture: image,
    };
}

/** What a line becomes above its speaker's head. */
export function bubble(text) {
    return oneLine(text, BUBBLE_LENGTH);
}

/**
 * Opens a room and keeps reading it.
 *
 *   on.lines(list, fresh)   lines to add, oldest first, each what `line` gives and { name, mine }.
 *                           `fresh` is false for the history read at the start
 *   on.state(name)          loading, open, outside (the member is not in the room),
 *                           closed (the homeserver refuses it), unreachable
 *   on.title(name)          the room's name, when it has one
 *   visible()               false while the page is not shown: the room is then left alone,
 *   awake()                 unless this says its lines are still listened to
 *   known                   [[user id, name]] to start with: the member's own, whose first
 *                           line is shown before the room has said what they go by in it
 *
 * Returns { send(text), sendPicture(picture, text), join(), poke(), stop(), state }.
 */
export function watchRoom(session, roomId, { on = {}, visible = () => true, awake = () => false, known = [], every = EVERY_MS, away = AWAY_MS } = {}) {
    const room = "v3/rooms/" + encodeURIComponent(roomId);
    const names = new Map(known);   // user id -> the name they go by in this room
    const shown = [];           // ids of the lines shown, oldest first
    let from = null;            // where the next read starts
    let timer = null;
    let stopped = false;
    let reading = false;
    let poked = false;
    let state = "loading";

    function tell(next) {
        if (stopped || next === state) return;
        state = next;
        on.state?.(state);
    }

    function learn(events) {
        for (const event of Array.isArray(events) ? events : []) {
            if (isObject(event) && event.type === "m.room.member" && typeof event.state_key === "string" && isObject(event.content)) {
                names.set(event.state_key, shownName(event.content.displayname, event.state_key));
            }
        }
    }

    function show(events, fresh) {
        const list = [];
        for (const event of Array.isArray(events) ? events : []) {
            const said = line(event);
            if (!said || shown.includes(said.id)) continue;
            shown.push(said.id);
            if (shown.length > LOG) shown.shift();
            list.push({ ...said, name: names.get(said.sender) ?? shownName(null, said.sender), mine: said.sender === session.userId });
        }
        if (list.length) on.lines?.(list, fresh);
    }

    function later(wait) {
        clearTimeout(timer);
        if (!stopped) timer = setTimeout(read, wait);
    }

    async function start() {
        const { status, body } = await call(session, `${room}/messages?dir=b&limit=${HISTORY}&filter=${FILTER}`);
        if (stopped) return;
        if (status === 403) return tell("outside");
        if (status === 0 || status === 429 || status >= 500) {
            tell("unreachable");
            return later(AGAIN_MS);
        }
        if (status !== 200 || !body) return tell("closed");
        learn(body.state);
        from = typeof body.start === "string" ? body.start : null;
        show([...(Array.isArray(body.chunk) ? body.chunk : [])].reverse(), false);
        tell("open");
        later(every);
        // Its name, for the page: the list handed out by the server has one
        // too, which this one replaces when the room gives it
        call(session, `${room}/state/m.room.name`).then((answer) => {
            const name = oneLine(answer.body?.name, 60);
            if (!stopped && answer.status === 200 && name) on.title?.(name);
        });
    }

    async function read() {
        if (stopped) return;
        if (state !== "open") return start();
        if (!visible() && !awake() && !poked) return later(every);
        if (reading) {
            poked = true;
            return;
        }
        reading = true;
        poked = false;
        // What came after `from`; without one, the last page again, where
        // the lines already shown are passed by
        const { status, body } = from
            ? await call(session, `${room}/messages?dir=f&from=${encodeURIComponent(from)}&limit=${NEWS}&filter=${FILTER}`)
            : await call(session, `${room}/messages?dir=b&limit=${HISTORY}&filter=${FILTER}`);
        reading = false;
        if (stopped) return;
        if (status === 200 && body) {
            learn(body.state);
            const events = Array.isArray(body.chunk) ? body.chunk : [];
            show(from ? events : [...events].reverse(), true);
            if (from && typeof body.end === "string") from = body.end;
        } else if (status === 403) {
            return tell("outside");     // put out of the room meanwhile
        }
        if (poked) return read();
        later(status !== 200 ? AGAIN_MS : visible() || !awake() ? every : away);
    }

    const written = (text) => (typeof text === "string" ? text : "").trim().slice(0, SENT_LENGTH);

    async function put(content) {
        if (state !== "open") return { ok: false, why: state };
        const once = "village." + Date.now().toString(36) + "." + Math.random().toString(36).slice(2, 10);
        const { status, body } = await call(session, `${room}/send/m.room.message/${once}`, { method: "PUT", body: content });
        if (status === 200 && typeof body?.event_id === "string") {
            // Shown at once: the next read brings it back and passes it by
            show([{ type: "m.room.message", event_id: body.event_id, sender: session.userId, origin_server_ts: Date.now(), content }], true);
            return { ok: true, id: body.event_id };
        }
        return { ok: false, why: status === 403 ? "forbidden" : status === 429 ? "slow" : status === 0 ? "unreachable" : "refused" };
    }

    start();
    return {
        /** Says something in the room: { ok, id } or { ok: false, why }. */
        async send(text) {
            const words = written(text);
            return words ? put({ msgtype: "m.text", body: words }) : { ok: false, why: "empty" };
        },
        /**
         * Sends a picture the homeserver was handed (`upload` of account.js),
         * { mxc, type, size, width, height, name }, with words or without:
         * what `send` gives. The words are the message's `body`, as `picture`
         * above reads them, and the name is there when there are none.
         */
        async sendPicture({ mxc, type, size, width, height, name }, text) {
            const info = { mimetype: type, size, ...(width && height ? { w: width, h: height } : {}) };
            return put({ msgtype: "m.image", body: written(text) || name, filename: name, url: mxc, info });
        },
        /** Joins the room, for a member who is not in it: true once in. */
        async join() {
            const { status } = await call(session, "v3/join/" + encodeURIComponent(roomId), { method: "POST", body: {} });
            if (stopped || status !== 200) return false;
            state = "loading";
            on.state?.(state);
            await start();
            return state === "open";
        },
        /** Someone just wrote: read now rather than at the next turn. */
        poke() {
            if (stopped || state !== "open") return;
            poked = true;
            clearTimeout(timer);
            read();
        },
        stop() {
            stopped = true;
            clearTimeout(timer);
        },
        get state() { return state; },
    };
}
