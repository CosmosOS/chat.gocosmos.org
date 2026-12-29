/*
 * The others: the page's connection to the village's live server (live.py),
 * which tells every member where the members on their map stand.
 *
 * The server is shown who the member is with an OpenID token (account.js),
 * never with their access token. It then sends ids and tiles, nothing more:
 * the name and the picture of each id are asked of the homeserver here, as
 * the member's own are.
 *
 * One member has one connection: opened in a second tab, the village moves
 * there, and this one says so and stays quiet rather than take it back.
 *
 * Nothing here touches the page (host.js does), except for knowing whether
 * it is shown.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { isPlace } from "./bases.js";
import { onOf } from "./items.js";
import { openId, profile, shownName } from "./account.js";

// Before the second try, the third... and then the last one, again and again
const RETRY_MS = [1000, 2000, 5000, 10000, 30000];
const PROFILES_AT_ONCE = 4;
const PROFILES_KEPT = 400;
// How long the sound of a line is waited for
const SOUND_WAIT_MS = 20000;
// How long an answer about the rooms or the furniture is waited for: for
// the first the server asks the homeserver, page after page
const ANSWER_WAIT_MS = 30000;
// A step of the player, in tiles, and how many are kept while the server is
// told where they are: two seconds of sprint, under what it takes at once
const STEP = 0.25;
const TRAIL = 48;
// What is sent of a line to have it said: the server says less, and takes
// no message longer than a few of these
const SPOKEN_LENGTH = 240;

const whole = (value) => Number.isInteger(value);

/**
 * Starts, and keeps, the connection of a member.
 *
 *   address   the server's, ws: or wss:
 *   start     { map, x, y, f }: where the player stands now
 *   on        what the page is told, each optional:
 *               welcome({ you, rooms, speech, furniture, parcels, houses, paint, music, film, items })   the server knows the member
 *               people([{ userId, name, avatarUrl, x, y, facing, seat, worn, small, ghost }], [{ userId, name, avatarUrl, map }])
 *                                  who else is on the map, and from outdoors who is in the buildings, by the map
 *                                  of the inside of each, at each change. seat: [piece, place] for one who sits, else null. worn: { slot: thing }.
 *                                  small: until when, on the clock of performance.now(), or 0. ghost: they have no heart left
 *               here(mapId)        the server has the member on that map
 *               said(userId)       someone on the map just wrote in its room
 *               rooms(rooms)       a manager linked a room to a map: the whole list again
 *               manager()          this member may link rooms
 *               furniture(change)  somebody furnished: { map, put, gone }
 *               parcels(parcels)   somebody claimed a parcel or gave one back: the whole list again
 *               houses(houses)     somebody built a house or took one down: the whole list again
 *               painted(change)    somebody painted the ground or built walls: { map, ground, walls }
 *               stand()            the player is on no seat any more: it was taken away
 *               used(userId, piece)   someone on the map does something with that piece of furniture
 *               says(map, piece, text, who)   what that piece answers, to everyone there, and in whose voice: null when it is only read
 *               music(music)       what plays in the club changed: { map, now, next }
 *               film(film)         what plays in the cinema did: the same, and asked: [how many who sit there ask for the next one, how many it takes], or none
 *               lying(change)      something was picked up or laid down: { map, put, gone, by }
 *               soil(change)       something was planted or watered, or grew, or a hole was dug: { map, put, gone }
 *               buried(places)     what the player's hat shows them: [[map, x, y]]
 *               thrown(flight)     somebody threw something: { map, id, key, from, to, ms, by }
 *               did(deed)          somebody on the map, the player too, does something: { id, do, key, piece, to, got }
 *               done(userId, got)  and what came of what took them a while: { thing: how many }, or null when they left it
 *               tells(userId, text)   and reads that aloud, the player too
 *               animals(change)    what the animals of a map do instead of what the time says: { map, now, acts, fed }
 *               tended(deed)       somebody on the map did something with one, the player too: { id, animal, do, key, got, says }
 *               bag(mine)          what the player carries now, and has on: { bag, on }
 *               body(mine)         how they are now: { food, hearts, done: { skill: how often } }
 *               level(gain)        somebody on the map, the player too, got better at something: { id, skill, level }
 *               state(name)        connecting, live, offline, elsewhere (another tab took over), refused
 *
 * Returns { at(map, x, y, f), said(), speak(who, text), choices(), link(map, room), furnish(question),
 * claim(parcel), free(parcel), build(house), raze(parcel), paint(stroke), sit(map, piece, place), use(map, piece), video(id), music(change), lasts(k, seconds), film(change), filmLasts(k, seconds), item(change), stop(), has(id), face(id), called(id),
 * name(id), rest(), wake(), state, info }.
 */
export function goLive(session, { address, start, on = {} }) {
    const people = new Map();   // user id -> what the engine draws of them
    const indoors = new Map();  // user id -> the map of the building they are in, while the player is outdoors
    const known = new Map();    // user id -> { name, avatarUrl, called, face }, asked once
    const queue = [];           // ids whose profile is still to ask
    let asking = 0;
    let socket = null;
    let info = null;            // the welcome, while connected
    let last = { ...start };    // where the player stands
    let placed = false;         // true: the server has them there; "asking": it was just told where
    let asked = null;           // the place last told with a hello or a `map`
    let trail = null;           // the steps made since, or null when they do not all follow from it
    let asks = 0;               // the number of that question, which its answer carries
    let serverMap = null;
    let tries = 0;
    let timer = null;
    let over = false;           // nothing more to try: replaced, refused, stopped
    let resting = false;        // the member went out, and the page is still there: `wake` brings them back
    let state = "connecting";
    let pending = false;
    const sounds = new Map();   // the number of a line asked to be said -> what waits for its sound
    let spoken = 0;
    const questions = new Map();    // the number of a question (rooms, furniture) -> what waits for its answer
    let questioned = 0;

    function tell(next) {
        if (next === state) return;
        state = next;
        on.state?.(state);
    }

    // The list is handed over once a frame at most, however many moved
    function changed() {
        if (pending) return;
        pending = true;
        const hand = () => {
            pending = false;
            // Whoever just came out is on the map
            on.people?.([...people.values()], [...indoors].filter(([id]) => !people.has(id)).map(([id, map]) => {
                const { name, avatarUrl } = meet(id);
                return { userId: id, name, avatarUrl, map };
            }));
        };
        if (globalThis.document?.visibilityState === "visible" && globalThis.requestAnimationFrame) requestAnimationFrame(hand);
        else setTimeout(hand, 100);
    }

    // False when there is nobody to send it to
    function send(message) {
        if (socket?.readyState !== 1) return false;
        socket.send(JSON.stringify(message));
        return true;
    }

    // --- lines said aloud ---

    function sound(n, wav) {
        const waiting = sounds.get(n);
        if (!waiting) return;
        sounds.delete(n);
        clearTimeout(waiting.timer);
        waiting.resolve(wav);
    }

    /** Asks for a line by that writer to be said: a promise of its wav, an ArrayBuffer, or of null. */
    function speak(who, text) {
        if (!info?.speech || typeof who !== "string" || typeof text !== "string") return Promise.resolve(null);
        const n = ++spoken;
        if (!send({ t: "speak", n, who, text: text.slice(0, SPOKEN_LENGTH) })) return Promise.resolve(null);
        return new Promise((resolve) => {
            sounds.set(n, { resolve, timer: setTimeout(sound, SOUND_WAIT_MS, n, null) });
        });
    }

    // --- what the server answers: the rooms of the maps, for whoever may link them, and the furniture ---

    function answered(n, answer) {
        const waiting = questions.get(n);
        if (!waiting) return;
        questions.delete(n);
        clearTimeout(waiting.timer);
        waiting.resolve(answer);
    }

    function question(asked) {
        const n = ++questioned;
        if (!info || !send({ ...asked, n })) return Promise.resolve({ error: "unreachable" });
        return new Promise((resolve) => {
            questions.set(n, { resolve, timer: setTimeout(answered, ANSWER_WAIT_MS, n, { error: "unreachable" }) });
        });
    }

    // --- names and pictures ---

    function meet(id) {
        let entry = known.get(id);
        if (!entry) {
            entry = { name: shownName(null, id), avatarUrl: "", called: null, named: null, face: null, faced: null };
            entry.called = new Promise((resolve) => { entry.named = resolve; });
            entry.face = new Promise((resolve) => { entry.faced = resolve; });
            known.set(id, entry);
            queue.push(id);
            ask();
        }
        return entry;
    }

    function ask() {
        while (asking < PROFILES_AT_ONCE && queue.length) {
            const id = queue.shift();
            const entry = known.get(id);
            if (!entry) continue;
            asking++;
            profile(session, id).then(({ name, avatar }) => {
                entry.name = name;
                entry.named(name);
                show(id);
                return avatar;
            }).then((picture) => {
                // Still theirs to show: a profile dropped meanwhile keeps no picture
                if (picture && known.get(id) === entry) {
                    entry.avatarUrl = picture;
                    show(id);
                } else if (picture) {
                    URL.revokeObjectURL(picture);
                }
            }).catch(() => {}).finally(() => {
                entry.named(entry.name);
                entry.faced(entry.avatarUrl);
                asking--;
                ask();
            });
        }
    }

    function show(id) {
        const person = people.get(id);
        const entry = known.get(id);
        if (entry && indoors.has(id)) changed();
        if (!person || !entry) return;
        person.name = entry.name;
        person.avatarUrl = entry.avatarUrl;
        changed();
    }

    // A long visit meets many people: those who left are forgotten, their pictures with them
    function forget() {
        if (known.size <= PROFILES_KEPT) return;
        for (const [id, entry] of known) {
            if (people.has(id)) continue;
            if (entry.avatarUrl) URL.revokeObjectURL(entry.avatarUrl);
            known.delete(id);
            entry.named(entry.name);
            entry.faced("");
        }
    }

    function put(player) {
        if (!player || typeof player.id !== "string" || player.id === info?.you) return;
        if (!isPlace(player.x) || !isPlace(player.y)) return;
        const entry = meet(player.id);
        const [piece, place] = Array.isArray(player.s) ? player.s : [];
        people.set(player.id, {
            userId: player.id, name: entry.name, avatarUrl: entry.avatarUrl,
            x: player.x, y: player.y, facing: whole(player.f) ? player.f : 0, buildingId: null,
            seat: typeof piece === "string" && whole(place) ? [piece, place] : null,
            // Said when they come, and when it changes: not at each step
            worn: player.t === "move" ? people.get(player.id)?.worn ?? {} : onOf(player.w),
            small: player.t === "move" ? people.get(player.id)?.small ?? 0 : player.z > 0 ? performance.now() + player.z * 1000 : 0,
            ghost: player.t === "move" ? people.get(player.id)?.ghost ?? false : player.g === true,
        });
        changed();
    }

    // --- where the player is ---

    function say() {
        placed = "asking";
        asked = { ...last };
        trail = [];
        send({ t: "map", map: last.map, x: last.x, y: last.y, f: last.f, n: ++asks });
    }

    /** The player stands there now: a step, a door, or the first tile. */
    function at(map, x, y, f = 0) {
        const step = map === last?.map && Math.abs(x - last.x) <= STEP && Math.abs(y - last.y) <= STEP;
        last = { map, x, y, f };
        if (!info || socket?.readyState !== 1) return;
        // While the server is being told where, its answer is waited for:
        // `here` then says the steps made meanwhile, one by one
        if (placed === "asking") {
            trail = step && trail && trail.length < TRAIL ? [...trail, { x, y, f }] : null;
            return;
        }
        if (placed === true && map === serverMap) send({ t: "move", x, y, f });
        else say();
    }

    function hear(message) {
        switch (message.t) {
        case "welcome":
            tries = 0;
            info = {
                you: message.you, rooms: message.rooms ?? {}, speech: !!message.speech,
                // What was changed of it so far. Null where nobody may furnish
                furniture: message.furniture && typeof message.furniture === "object" ? message.furniture : null,
                // Whose each parcel is that somebody has. Null where there are none to claim
                parcels: message.parcels && typeof message.parcels === "object" ? message.parcels : null,
                // The houses that stand, by their parcel: [look, x, y]. Null where one builds none
                houses: message.houses && typeof message.houses === "object" ? message.houses : null,
                // What was painted so far, by map. Null where nobody may paint
                paint: message.paint && typeof message.paint === "object" ? message.paint : null,
                // What plays in the club, and since when. Null where there is none
                music: message.music && typeof message.music === "object" ? message.music : null,
                // The same of the cinema
                film: message.film && typeof message.film === "object" ? message.film : null,
                // What lies about, what the member carries and has on. Null where nobody carries anything
                items: message.items && typeof message.items === "object" ? message.items : null,
                // What the member has in their stomach, their hearts and what they are good at. Null where nobody is hungry
                body: message.body && typeof message.body === "object" ? message.body : null,
                // What the animals do that the time does not say. Null where there are none
                animals: message.animals && typeof message.animals === "object" ? message.animals : null,
            };
            on.welcome?.(info);
            break;
        case "here": {
            if (message.n !== asks) break;      // the answer to an older question
            people.clear();
            indoors.clear();        // said again after this when there is somebody
            for (const player of Array.isArray(message.players) ? message.players : []) put(player);
            placed = true;
            serverMap = message.map;
            forget();
            changed();
            tell("live");
            on.here?.(serverMap);
            // The player walked on while the answer came: the steps they
            // made, unless it was through a door or too far, said again then
            if (!trail) say();
            else for (const made of trail.splice(0)) send({ t: "move", ...made });
            break;
        }
        case "join":
        case "move":
            put(message);
            break;
        case "leave":
            if (people.delete(message.id)) changed();
            break;
        case "indoors":
            if (!info || !message.indoors || typeof message.indoors !== "object") break;
            indoors.clear();
            for (const [map, ids] of Object.entries(message.indoors)) {
                for (const id of Array.isArray(ids) ? ids : []) if (typeof id === "string" && id !== info.you) indoors.set(id, map);
            }
            changed();
            break;
        case "said":
            if (typeof message.id === "string") on.said?.(message.id);
            break;
        case "stand":
            on.stand?.();
            break;
        case "used":
            if (typeof message.id === "string" && typeof message.piece === "string") on.used?.(message.id, message.piece);
            break;
        case "says":
            if ([message.map, message.piece, message.text].every((said) => typeof said === "string")) {
                on.says?.(message.map, message.piece, message.text, typeof message.who === "string" ? message.who : null);
            }
            break;
        case "spoken":
            // The line will not be said, and why
            if (whole(message.n)) sound(message.n, null);
            break;
        case "manager":
            on.manager?.();
            break;
        case "rooms":
            if (!info || !message.rooms || typeof message.rooms !== "object") break;
            info.rooms = message.rooms;
            on.rooms?.(info.rooms);
            break;
        case "furniture":
            on.furniture?.(message);
            break;
        case "parcels":
            if (!info || !message.parcels || typeof message.parcels !== "object") break;
            info.parcels = message.parcels;
            on.parcels?.(info.parcels);
            break;
        case "houses":
            if (!info || !message.houses || typeof message.houses !== "object") break;
            info.houses = message.houses;
            on.houses?.(info.houses);
            break;
        case "painted":
            on.painted?.(message);
            break;
        case "music":
        case "film": {
            // The answer to a change asked for, or what everyone is told
            const told = message[message.t];
            if (whole(message.n)) answered(message.n, message);
            else if (info && told && typeof told === "object") on[message.t]?.(info[message.t] = told);
            break;
        }
        case "lying":
            on.lying?.(message);
            break;
        case "bag":
            on.bag?.(message);
            break;
        case "body":
            on.body?.(message);
            break;
        case "level":
            if (typeof message.id === "string" && typeof message.skill === "string" && whole(message.level)) on.level?.(message);
            break;
        case "animals":
            if (typeof message.map === "string") on.animals?.(message);
            break;
        case "tended":
            if (typeof message.id === "string" && typeof message.animal === "string") on.tended?.(message);
            break;
        case "soil":
            on.soil?.(message);
            break;
        case "buried":
            on.buried?.(message.at);
            break;
        case "thrown":
            on.thrown?.(message);
            break;
        case "did":
            if (typeof message.id === "string" && typeof message.do === "string") on.did?.(message);
            break;
        case "done":
            if (typeof message.id === "string") on.done?.(message.id, message.got ?? null);
            break;
        case "tells":
            if (typeof message.id === "string" && typeof message.text === "string") on.tells?.(message.id, message.text);
            break;
        case "small":
            if (!people.has(message.id) || !(message.for > 0)) break;
            people.get(message.id).small = performance.now() + message.for * 1000;
            changed();
            break;
        case "ghost":
            if (!people.has(message.id) || typeof message.is !== "boolean") break;
            people.get(message.id).ghost = message.is;
            changed();
            break;
        case "wears":
            if (!people.has(message.id)) break;
            people.get(message.id).worn = onOf(message.on);
            changed();
            break;
        case "item":
        case "animal":
        case "claim":
        case "free":
        case "build":
        case "raze":
        case "choices":
        case "link":
        case "furnish":
        case "paint":
        case "sit":
        case "video":
            if (whole(message.n)) answered(message.n, message);
            break;
        case "lost":
            // A step that was not taken, or the place just said: the next
            // step says where the player is. Not at once: a tile the server
            // will not take would be said again without end
            if (message.n === undefined ? placed === true : message.n === asks) placed = false;
            // But for a map they left while the answer came: the house they
            // were in was taken down
            if (message.n === asks && last.map !== asked.map) say();
            break;
        case "bye":
            if (message.why === "replaced" || message.why === "refused") {
                over = true;
                tell(message.why === "replaced" ? "elsewhere" : "refused");
            }
            break;
        }
    }

    function again() {
        if (over || resting || timer) return;
        const wait = RETRY_MS[Math.min(tries, RETRY_MS.length - 1)];
        tries++;
        timer = setTimeout(open, wait * (0.75 + Math.random() / 2));
    }

    async function open() {
        timer = null;
        if (over || resting || socket) return;
        const token = await openId(session);
        if (over || resting || socket) return;
        if (!token) return again();     // the homeserver did not answer, or no longer knows the session
        let made;
        try {
            made = new WebSocket(address);
        } catch {
            return again();
        }
        socket = made;
        made.binaryType = "arraybuffer";
        made.onopen = () => {
            placed = "asking";
            asked = { ...last };
            trail = [];
            send({ t: "hello", token, map: last.map, x: last.x, y: last.y, f: last.f, n: ++asks });
        };
        made.onmessage = (event) => {
            if (socket !== made) return;
            // The sound of a line: the number it was asked under, then the wav
            if (event.data instanceof ArrayBuffer) {
                if (event.data.byteLength > 4) sound(new DataView(event.data).getUint32(0), event.data.slice(4));
                return;
            }
            if (typeof event.data !== "string") return;
            let message;
            try {
                message = JSON.parse(event.data);
            } catch {
                return;
            }
            if (message && typeof message === "object") hear(message);
        };
        made.onclose = () => {
            if (socket !== made) return;
            gone();
            if (!over) {
                tell("offline");
                again();
            }
        };
    }

    // The connection is no more: nobody is known to stand anywhere
    function gone() {
        socket = null;
        info = null;
        placed = false;
        serverMap = null;
        for (const n of [...sounds.keys()]) sound(n, null);
        for (const n of [...questions.keys()]) answered(n, { error: "unreachable" });
        if (people.size || indoors.size) {
            people.clear();
            indoors.clear();
            changed();
        }
    }

    // A page one leaves for another may be kept by the browser, asleep, for
    // the way back, and its connection with it, which the browser goes on
    // answering for: the member would stand in the village while they read
    // something else. So it is closed when the page is left, and opened
    // again if the page comes back
    const left = () => {
        clearTimeout(timer);
        timer = null;
        if (over || !socket) return;
        const was = socket;
        gone();
        was.close();
        tell("offline");
    };
    const back = (event) => {
        if (event.persisted && !over && !socket && !timer) open();
    };

    /** The member goes out of the village and the page stays, until `wake`. */
    function rest() {
        resting = true;
        left();
    }

    function wake() {
        if (!resting) return;
        resting = false;
        tries = 0;
        if (!over && !socket && !timer) open();
    }
    globalThis.addEventListener?.("pagehide", left);
    globalThis.addEventListener?.("pageshow", back);

    // Back on a page that was waiting to try again: try now
    const seen = () => {
        if (globalThis.document?.visibilityState === "visible" && timer && !socket) {
            clearTimeout(timer);
            open();
        }
    };
    globalThis.document?.addEventListener("visibilitychange", seen);

    open();
    return {
        at,
        said: () => send({ t: "said" }),
        speak,
        /** The rooms one may link, for a manager: a promise of { rooms: [{ room, name, under }] } or of { error }. */
        choices: () => question({ t: "choices" }),
        /** Links a room to a map, or none with null: a promise of {} or of { error }. */
        link: (map, room) => question({ t: "link", map, room }),
        /** Places, moves or removes a piece: { map, do, ... } as live.py takes it, a promise of {} or of { error }. */
        furnish: (change) => question({ t: "furnish", ...change }),
        /** Asks for a parcel nobody has: a promise of {} or of { error }. */
        claim: (parcel) => question({ t: "claim", id: parcel }),
        /** Gives one back, or takes it from its member for a manager: a promise of {} or of { error }. */
        free: (parcel) => question({ t: "free", id: parcel }),
        /** Builds a house on one's own parcel, { look, x, y, clear }: a promise of {} or of { error }, with { count } for
         *  the pieces it takes the place of, and { walls }, until `clear` says they may go. */
        build: (house) => question({ t: "build", ...house }),
        /** Takes down the house of that parcel: a promise of {} or of { error }. */
        raze: (parcel) => question({ t: "raze", id: parcel }),
        /** Paints the ground, or builds walls: { map, do, key, at } as live.py takes it, a promise of {} or of { error }. */
        paint: (stroke) => question({ t: "paint", ...stroke }),
        /** Sits the player on a place of a piece beside them, or on none with null: a promise of {} or of { error }. */
        sit: (map, piece, place) => question({ t: "sit", map, id: piece, at: place }),
        /** The player does something with that piece: the others are told. */
        use: (map, piece) => send({ t: "use", map, id: piece }),
        /** What YouTube says of a video: a promise of { title, picture } or of { error }. The picture may be missing. */
        video: (id) => question({ t: "video", id }),
        /** Changes the music of the club: { do, ... } as live.py takes it, a promise of {} or of { error }. */
        music: (change) => question({ t: "music", ...change }),
        /** How long what plays there is, in whole seconds, 0 for a live one: the server cannot know. */
        lasts: (k, seconds) => send({ t: "music", do: "length", k, seconds }),
        /** The same two for the film of the cinema. */
        film: (change) => question({ t: "film", ...change }),
        filmLasts: (k, seconds) => send({ t: "film", do: "length", k, seconds }),
        /** Picks something up, lays it down, puts it on or away, makes or uses it: { map, do, ... } as live.py takes it, a promise of { got } or of { error }. */
        item: (change) => question({ t: "item", ...change }),
        /** Does something with an animal: { map, id, do }, a promise of { got } or of { error }. */
        animal: (change) => question({ t: "animal", ...change }),
        rest,
        wake,
        stop() {
            over = true;
            clearTimeout(timer);
            globalThis.document?.removeEventListener("visibilitychange", seen);
            globalThis.removeEventListener?.("pagehide", left);
            globalThis.removeEventListener?.("pageshow", back);
            socket?.close();
        },
        get state() { return state; },
        get info() { return info; },
        /** Who else is on the map, as last handed to on.people. */
        get people() { return [...people.values()].map((person) => ({ ...person })); },
        /** Whether that member stands on the map. */
        has: (id) => people.has(id),
        /** A promise of the address of anyone's picture, on the map or not: "" when they have none. */
        face: (id) => meet(id).face,
        /** A promise of anyone's name, on the map or not. */
        called: (id) => meet(id).called,
        /** The name they are drawn under, once known. */
        name: (id) => known.get(id)?.name ?? null,
    };
}
