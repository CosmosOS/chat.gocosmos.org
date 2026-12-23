/*
 * Cosmos forum view for WizardChat: the Discord-style forum Element has
 * (element/modules/cosmos-forum/index.js), for the forum channels that
 * forum/forum.py mirrors (#cosmos-projects, #cosmos-help, #other-projects).
 *
 * WizardChat has no plugins, so hooks.py adds this file to the page before
 * the app's own script and gives it a few hooks in the app (see HOOKS):
 *
 *  - a forum's room (the index of post cards) shows the forum in the main
 *    panel instead of its timeline: every post of the Discord forum, active
 *    or archived, with search, tag filters, sorting and a New post form
 *  - a post opens in that same panel, as the room it is, under a bar that
 *    leads back to the forum. Its room is joined on open and left when you
 *    move on, unless you wrote there or chose Follow; posts that have no
 *    room yet are brought over from Discord on the spot by the forum mirror
 *  - post rooms never show in the room list. A followed post with new
 *    replies marks its forum unread instead, and the forum lists it first
 *
 * Nothing here may break the app: every hook answers "no opinion" when this
 * file fails, and the forum rooms then show as the plain rooms they are.
 *
 * Data comes from the forum mirror's API at /forum-api/, which checks who is
 * asking with a Matrix OpenID token. The session (server address, access
 * token) is read where WizardChat keeps it, and only ever sent to that
 * server.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
(() => {
    "use strict";
    if (globalThis.cosmosForum) return;

    const API = "/forum-api";
    const PAGE_SIZE = 40;
    const POSTS_TTL = 60 * 1000;
    const FORUMS_TTL = 5 * 60 * 1000;
    const FORUMS_RETRY = 30 * 1000;
    const ACCOUNTS_KEY = "wizardchat.accounts";   // WizardChat's own, read only
    const CACHE_KEY = "cosmos-forum";             // ours: room ids, no secret
    // The path the app is served under, from this file's own address: none
    // at the root of the site, where it is now
    const PREFIX = (() => {
        try {
            return new URL(document.currentScript.src).pathname.replace(/\/[^/]*$/, "");
        } catch (e) {
            return "";
        }
    })();

    // --- data -------------------------------------------------------------------

    const store = {
        user: null,           // whose data this is
        forums: [],
        byId: new Map(),
        byIndex: new Map(),
        rooms: {},            // post room id -> {forum, post}
        posts: new Map(),     // forum id -> {at, list, error, loading}
        loaded: false,
        down: false,          // the mirror does not answer: the app is left as it is published
        classic: null,        // index room the user chose to see as a chat room
        views: new Map(),     // forum id -> {query, tags, sort, shown, scroll, following}
        reading: new Map(),   // post room id -> "read" | "leave", see enterPost()
        token: null,          // {user, value: a promise of the token, expires}
        joined: new Map(),    // room id -> the app's summary of a joined room
        follow: new Map(),    // forum id -> {mentions, unread} of its followed posts
        listeners: new Set(),
    };
    const hidden = new Set();  // post room ids, kept out of the room list
    // Post rooms heard of since the mirror last listed them (a post just
    // opened or created): room id -> {forum, post}
    const learned = new Map();
    // Joined rooms named like a post that the mirror has not confirmed yet
    // (joined from a link, or created a moment ago): room id -> when seen.
    // Hidden meanwhile; `plain` holds those the mirror then did not know.
    const guessed = new Map();
    const plain = new Set();
    let roomsSetter = null;    // the app's own "set the room list", see HOOKS.rooms

    function changed() {
        for (const fn of [...store.listeners]) {
            try {
                fn();
            } catch (e) {
                console.error("cosmos-forum: listener failed", e);
            }
        }
    }

    let sessionText = null;
    let sessionRead = null;

    /** The signed-in account, from WizardChat's storage. */
    function session() {
        try {
            const text = localStorage.getItem(ACCOUNTS_KEY);
            if (text === sessionText) return sessionRead;
            sessionText = text;
            sessionRead = null;
            const state = JSON.parse(text || "null");
            const s = state && state.active && state.accounts && state.accounts[state.active]
                && state.accounts[state.active].session;
            if (s && s.userId && s.accessToken && s.homeserverUrl) {
                sessionRead = { user: s.userId, token: s.accessToken, server: String(s.homeserverUrl).replace(/\/+$/, "") };
            }
        } catch (e) {
            sessionRead = null;
        }
        return sessionRead;
    }

    async function matrix(path, method = "GET", body) {
        const s = session();
        if (!s) throw new Error("Not signed in.");
        const res = await fetch(s.server + "/_matrix/client/v3" + path, {
            method,
            headers: body
                ? { Authorization: "Bearer " + s.token, "Content-Type": "application/json" }
                : { Authorization: "Bearer " + s.token },
            body: body ? JSON.stringify(body) : undefined,
        });
        let data = {};
        try {
            data = await res.json();
        } catch (e) {
            // not JSON: an error page of a proxy
        }
        if (!res.ok) {
            const error = new Error(data.error || "Request failed (" + res.status + ").");
            error.status = res.status;
            throw error;
        }
        return data;
    }

    /** A token that proves to the forum mirror who is asking; one request for all who wait. */
    function openidToken() {
        const s = session();
        if (!s) return Promise.reject(new Error("Not signed in."));
        if (store.token && store.token.user === s.user && store.token.expires > Date.now()) return store.token.value;
        const asked = matrix("/user/" + encodeURIComponent(s.user) + "/openid/request_token", "POST", {})
            .then((res) => res.access_token);
        store.token = { user: s.user, value: asked, expires: Date.now() + 4 * 60 * 1000 };
        asked.catch(() => {
            if (store.token && store.token.value === asked) store.token = null;
        });
        return asked;
    }

    async function call(path, body, retry = true) {
        const token = await openidToken();
        let res;
        try {
            res = await fetch(API + path, {
                method: body ? "POST" : "GET",
                headers: body
                    ? { Authorization: "Bearer " + token, "Content-Type": "application/json" }
                    : { Authorization: "Bearer " + token },
                body: body ? JSON.stringify(body) : undefined,
            });
        } catch (e) {
            throw new Error("The forum service can't be reached right now.");
        }
        if (res.status === 401 && retry) {
            store.token = null;
            return call(path, body, false);
        }
        let data = {};
        try {
            data = await res.json();
        } catch (e) {
            // a proxy error page, not our JSON
        }
        if (!res.ok) {
            if (data.error) throw new Error(data.error);
            if (res.status >= 502) throw new Error("The forum service is restarting, try again in a minute.");
            throw new Error("Request failed (" + res.status + ").");
        }
        return data;
    }

    // What is kept between page loads, so that the room list is right from
    // its first paint: the forums, which rooms are posts, and the posts
    // joined only to read them
    function readCache() {
        try {
            const all = JSON.parse(localStorage.getItem(CACHE_KEY) || "{}");
            return (all && typeof all === "object" && all[store.user]) || {};
        } catch (e) {
            return {};
        }
    }

    function writeCache() {
        if (!store.user) return;
        try {
            localStorage.setItem(CACHE_KEY, JSON.stringify({
                [store.user]: { forums: store.forums, rooms: store.rooms, reading: [...store.reading] },
            }));
        } catch (e) {
            // storage full or blocked: only the first paint after a reload suffers
        }
    }

    function setForums(forums, rooms) {
        store.forums = Array.isArray(forums) ? forums.filter((f) => f && f.id && f.index) : [];
        store.byId = new Map(store.forums.map((f) => [f.id, f]));
        store.byIndex = new Map(store.forums.map((f) => [f.index, f]));
        store.rooms = { ...Object.fromEntries(learned), ...(rooms && typeof rooms === "object" ? rooms : {}) };
        const before = hidden.size;
        let same = true;
        for (const id of Object.keys(store.rooms)) {
            if (!hidden.has(id)) same = false;
            hidden.add(id);
        }
        for (const id of [...hidden]) {
            if (!store.rooms[id]) hidden.delete(id);
        }
        if (!same || hidden.size !== before) poke();
    }

    /** A post room the mirror just told us about; true when it is news. */
    function learn(room, forum, post) {
        if (!room || store.rooms[room]) return false;
        learned.set(room, { forum, post });
        store.rooms[room] = { forum, post };
        hidden.add(room);
        guessed.delete(room);
        return true;
    }

    /** Loads what the page kept for this account; true when it changed account. */
    function adopt(user) {
        if (store.user === user) return false;
        store.user = user;
        learned.clear();
        guessed.clear();
        plain.clear();
        store.posts = new Map();
        store.views = new Map();
        store.token = null;
        store.loaded = false;
        store.down = false;
        forumsAsked = 0;
        forumsFailed = 0;
        const cached = user ? readCache() : {};
        store.reading = new Map(Array.isArray(cached.reading) ? cached.reading : []);
        setForums(cached.forums, cached.rooms);
        return true;
    }

    let forumsAsked = 0;
    let forumsFailed = 0;
    let forumsLoading = null;

    /**
     * Asks the mirror which forums and post rooms exist; again after a while,
     * sooner while it fails. A mirror that fails twice in a row is down:
     * posts are then plain rooms in the room list again, where they can be
     * reached, until it answers.
     */
    function loadForums(force = false) {
        if (forumsLoading) return forumsLoading;
        if (!store.user) return Promise.resolve();
        const wait = store.loaded && !forumsFailed ? FORUMS_TTL : FORUMS_RETRY;
        if (!force && Date.now() - forumsAsked < wait) return Promise.resolve();
        const asked = forumsAsked = Date.now();
        const user = store.user;
        forumsLoading = call("/forums")
            .then((data) => {
                if (store.user !== user) return;
                forumsFailed = 0;
                if (store.down) {
                    store.down = false;
                    poke();
                }
                setForums(data.forums, data.rooms);
                store.loaded = true;
                writeCache();
                // a room guessed before this was asked, and not in the answer, is no post
                let settled = false;
                for (const [id, seen] of [...guessed]) {
                    if (!store.rooms[id] && seen >= asked) continue;
                    if (!store.rooms[id]) plain.add(id);
                    guessed.delete(id);
                    settled = true;
                }
                if (settled) poke();
                if (guessed.size) setTimeout(() => loadForums(true), 1000);
            })
            .catch((e) => {
                console.warn("cosmos-forum: could not load the forums", e);
                if (store.user !== user) return;
                forumsFailed++;
                if (forumsFailed >= 2 && !store.down) {
                    store.down = true;
                    guessed.clear();
                    poke();
                }
            })
            .finally(() => {
                forumsLoading = null;
                snapshot();
                changed();
            });
        return forumsLoading;
    }

    function loadPosts(fid, force = false) {
        const cached = store.posts.get(fid);
        if (cached && cached.loading) return cached.loading;
        if (!force && cached && cached.list && Date.now() - cached.at < POSTS_TTL) return Promise.resolve();
        const entry = cached || { at: 0, list: null, error: null };
        entry.loading = call("/posts?forum=" + encodeURIComponent(fid))
            .then((data) => {
                entry.list = data.posts || [];
                entry.at = Date.now();
                entry.error = null;
                // posts made since the forums were listed
                if (entry.list.filter((post) => learn(post.room, fid, post.id)).length) {
                    writeCache();
                    poke();
                }
            })
            .catch((e) => {
                entry.error = e.message;
            })
            .finally(() => {
                entry.loading = null;
                changed();
            });
        store.posts.set(fid, entry);
        changed();
        return entry.loading;
    }

    // --- hooks in the app -----------------------------------------------------------

    /** Makes the app work out its room list again, with what hides() now answers. */
    function poke() {
        if (!roomsSetter) return;
        try {
            roomsSetter((rooms) => rooms.slice());
        } catch (e) {
            console.error("cosmos-forum: could not refresh the room list", e);
        }
    }

    function unreadOf(room) {
        const mentions = room.unreadMentions || 0;
        return { mentions, unread: mentions > 0 || room.unreadMessages > 0 || !!room.markedUnread };
    }

    /**
     * Reads the app's room list: which posts are joined, and their unread
     * state. `drawn` says the app is about to draw this very list, so what
     * changes here needs no redraw of its own.
     */
    function snapshot(drawn = false) {
        if (!roomsSetter) return;
        let list = null;
        try {
            roomsSetter((rooms) => {
                list = rooms;
                return rooms;   // the same list: nothing changes for the app
            });
        } catch (e) {
            return;
        }
        if (!Array.isArray(list)) return;
        const joined = new Map();
        const follow = new Map();
        let guesses = false;
        for (const room of list) {
            if (!room || room.isInvite || room.isKnocked) continue;
            const link = store.rooms[room.id];
            if (!link) {
                if (!store.byIndex.has(room.id)) {
                    // the mirror names every post room "📌 title"
                    if (store.user && !store.down && typeof room.name === "string" && room.name.startsWith("📌 ")
                        && !guessed.has(room.id) && !plain.has(room.id)) {
                        guessed.set(room.id, Date.now());
                        guesses = true;
                    }
                    continue;
                }
                joined.set(room.id, room);
                continue;
            }
            joined.set(room.id, room);
            const state = unreadOf(room);
            const sum = follow.get(link.forum) || { mentions: 0, unread: false };
            follow.set(link.forum, { mentions: sum.mentions + state.mentions, unread: sum.unread || state.unread });
        }
        const sums = (m) => [...m].map(([id, v]) => `${id}:${v.mentions}:${v.unread}`).sort().join("|");
        const states = (m) => sums(new Map([...m].map(([id, room]) => [id, unreadOf(room)])));
        const moved = sums(follow) !== sums(store.follow);
        const differs = moved || states(joined) !== states(store.joined);
        store.joined = joined;
        store.follow = follow;
        // drawn before: the app has the forum's row with the old sums, and the guessed rooms
        if ((moved || guesses) && !drawn) poke();
        if (differs) changed();
        if (guesses) loadForums(true);
    }

    // What hooks.py wires into the app. Each is called by the app while it
    // draws, so each must be quick, change nothing, and never throw.
    const HOOKS = {
        /** A room the room list leaves out: the posts. */
        hides(roomId) {
            return !store.down && (hidden.has(roomId) || guessed.has(roomId));
        },
        /** The room whose row the room list marks as open: a post's forum, or undefined. */
        shown(roomId) {
            const link = roomId && !store.down ? store.rooms[roomId] : null;
            const forum = link ? store.byId.get(link.forum) : null;
            return forum ? forum.index : undefined;
        },
        /** The app stored a new room list, and will draw it; `set` is how it stores one. */
        rooms(set) {
            roomsSetter = set;
            try {
                snapshot(true);
            } catch (e) {
                console.error("cosmos-forum: could not read the room list", e);
            }
        },
        /**
         * A room's unread state, or undefined to let the app work it out. A
         * forum is unread while one of its followed posts is: they have no
         * row of their own. Only the mark: a post keeps its own state, so
         * its mentions are counted once (by its space and the inbox) and
         * the app's "Mark as read" of a space still reaches it.
         */
        unread(room) {
            try {
                if (!room || !room.id || store.down) return undefined;
                const forum = store.byIndex.get(room.id);
                const sum = forum ? store.follow.get(forum.id) : null;
                if (sum && sum.unread) return { mentions: unreadOf(room).mentions, unread: true };
            } catch (e) {
                // fall through
            }
            return undefined;
        },
    };
    Object.defineProperty(globalThis, "cosmosForum", { value: Object.freeze(HOOKS) });

    // --- navigation -------------------------------------------------------------------

    /** The room the app is showing, from the address. */
    function currentRoom() {
        let path = location.pathname;
        if (PREFIX && (path === PREFIX || path.startsWith(PREFIX + "/"))) path = path.slice(PREFIX.length);
        const match = /^\/r\/([^/?#]+)/.exec(path);
        if (!match) return null;
        try {
            return decodeURIComponent(match[1]);
        } catch (e) {
            return null;
        }
    }

    /**
     * Sends the app to a room. Its router reads the address and the history
     * entry on "popstate", so a new entry and that event are a navigation
     * like its own. The entry carries the space the user is in, as the
     * app's own links do: without it the app picks the space again from the
     * room, and a post's is its category, not the space being browsed.
     */
    function showRoom(roomId) {
        const state = history.state && typeof history.state === "object" ? history.state : {};
        const from = state.usr && typeof state.usr === "object" ? state.usr : null;
        const usr = from && (from.sidebarView !== undefined || from.currentSpaceId !== undefined)
            ? { sidebarView: from.sidebarView, currentSpaceId: from.currentSpaceId }
            : null;
        const entry = { usr, key: Math.random().toString(36).slice(2, 10), idx: (Number(state.idx) || 0) + 1 };
        history.pushState(entry, "", PREFIX + "/r/" + encodeURIComponent(roomId));
        window.dispatchEvent(new PopStateEvent("popstate", { state: entry }));
    }

    /** Resolves once the app has the room as joined (or after timeoutMs). */
    function waitForJoin(roomId, timeoutMs = 10000) {
        return new Promise((resolve) => {
            const deadline = Date.now() + timeoutMs;
            const tick = () => {
                snapshot();
                if (store.joined.has(roomId) || Date.now() > deadline) return resolve(store.joined.has(roomId));
                setTimeout(tick, 150);
            };
            tick();
        });
    }

    function setReading(roomId, how) {
        if (how) store.reading.set(roomId, how);
        else store.reading.delete(roomId);
        writeCache();
        changed();
    }

    /**
     * Open a post. The app only shows a room in full once it is joined, so a
     * post is joined on open, which also lets you reply at once, and left
     * again when you move on without having written there (leaveIfOnlyRead):
     * reading a post does not follow it, like on Discord.
     */
    async function enterPost(roomId) {
        snapshot();
        if (!store.joined.has(roomId)) {
            try {
                await matrix("/join/" + encodeURIComponent(roomId), "POST", {});
                setReading(roomId, "read");
                await waitForJoin(roomId);
            } catch (e) {
                // not allowed to join (not in the CosmosOS space): the app previews it
                console.warn("cosmos-forum: could not join " + roomId, e);
            }
        }
        showRoom(roomId);
    }

    /** A post joined only to read it, or unfollowed, left once the user is elsewhere. */
    async function leaveIfOnlyRead(roomId) {
        const how = store.reading.get(roomId);
        setReading(roomId, null);
        const s = session();
        if (!s || !how) return;
        try {
            if (how === "read") {
                const filter = JSON.stringify({ senders: [s.user], not_types: ["m.room.member"] });
                const mine = await matrix("/rooms/" + encodeURIComponent(roomId) + "/messages?dir=b&limit=1&filter="
                    + encodeURIComponent(filter));
                if (mine.chunk && mine.chunk.length) return;   // wrote or reacted: stays followed
            }
            if (currentRoom() === roomId) return setReading(roomId, how);   // came back meanwhile
            await matrix("/rooms/" + encodeURIComponent(roomId) + "/leave", "POST", {});
        } catch (e) {
            console.warn("cosmos-forum: could not leave " + roomId, e);
        }
    }

    function showForum(forum) {
        store.classic = null;
        showRoom(forum.index);
    }

    /** The forum's room shows post cards the forum view replaces: read them here. */
    const receipts = new Map();   // index room -> when we last marked it read

    async function markIndexRead(roomId) {
        const room = store.joined.get(roomId);
        if (!room || !(room.unreadMessages > 0 || room.unreadMentions > 0)) return;
        if (Date.now() - (receipts.get(roomId) || 0) < 60000) return;
        receipts.set(roomId, Date.now());
        try {
            const last = await matrix("/rooms/" + encodeURIComponent(roomId) + "/messages?dir=b&limit=1");
            const id = last.chunk && last.chunk[0] && last.chunk[0].event_id;
            // private: nobody needs to see who looked at the list of posts
            if (id) {
                await matrix("/rooms/" + encodeURIComponent(roomId) + "/read_markers", "POST",
                    { "m.fully_read": id, "m.read.private": id });
            }
        } catch (e) {
            // the unread mark stays: harmless
        }
    }

    // --- helpers ------------------------------------------------------------------

    const RELATIVE = typeof Intl !== "undefined" && Intl.RelativeTimeFormat
        ? new Intl.RelativeTimeFormat(undefined, { numeric: "auto" })
        : null;

    function ago(ms) {
        const seconds = (ms - Date.now()) / 1000;
        const units = [["year", 31536000], ["month", 2592000], ["week", 604800], ["day", 86400], ["hour", 3600], ["minute", 60]];
        for (const [unit, size] of units) {
            if (Math.abs(seconds) >= size) {
                const n = Math.round(seconds / size);
                return RELATIVE ? RELATIVE.format(n, unit) : `${Math.abs(n)} ${unit}(s) ago`;
            }
        }
        return RELATIVE ? RELATIVE.format(0, "minute") : "just now";
    }

    function tagLabel(tag) {
        return (tag.emoji ? tag.emoji + " " : "") + tag.name;
    }

    const SORTS = {
        activity: { label: "Recent activity", key: (p) => -p.activity },
        created: { label: "Newest posts", key: (p) => -p.created },
        replies: { label: "Most replies", key: (p) => -p.count },
    };

    /** Builds an element: h("div", {class, onclick, "aria-label", ...}, child, ...). */
    function h(tag, props, ...children) {
        const el = document.createElement(tag);
        for (const [key, value] of Object.entries(props || {})) {
            if (value === null || value === undefined || value === false) continue;
            if (key === "class") el.className = value;
            else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
            else if (key in el && !key.includes("-") && key !== "list") el[key] = value;
            else el.setAttribute(key, value === true ? "" : value);
        }
        for (const child of children.flat()) {
            if (child === null || child === undefined || child === false) continue;
            el.append(child);   // strings become text, never markup
        }
        return el;
    }

    // The app's icons are Phosphor's; these are drawn to sit next to them
    const ICONS = {
        hash: "M9 4 7 20M17 4l-2 16M4 9h17M3 15h17",
        back: "M20 12H5m6-7-7 7 7 7",
        search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm9 16-4.2-4.2",
        chat: "M4 5h16v11H9l-5 4V5Z",
        plus: "M12 5v14M5 12h14",
        check: "m5 12 5 5 9-10",
    };

    function icon(name, size = 16) {
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", "0 0 24 24");
        svg.setAttribute("width", size);
        svg.setAttribute("height", size);
        svg.setAttribute("fill", "none");
        svg.setAttribute("stroke", "currentColor");
        svg.setAttribute("stroke-width", "2");
        svg.setAttribute("stroke-linecap", "round");
        svg.setAttribute("stroke-linejoin", "round");
        svg.setAttribute("aria-hidden", "true");
        svg.classList.add("cf_icon");
        const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
        path.setAttribute("d", ICONS[name]);
        svg.append(path);
        return svg;
    }

    // --- the forum, in the app's main panel --------------------------------------------

    function view(forum) {
        if (!store.views.has(forum.id)) {
            store.views.set(forum.id, { query: "", tags: [], sort: "activity", shown: PAGE_SIZE, scroll: 0, following: false });
        }
        return store.views.get(forum.id);
    }

    /**
     * The forum of one index room. Built once per visit: the parts that
     * hold what the user is typing stay, and draw() only redoes the rest.
     */
    function ForumView(forum) {
        const state = view(forum);
        let composing = null;      // the New post form, while it is open
        let opening = null;        // post id being opened
        const failed = new Map();  // post id -> why it did not open
        let alive = true;
        let restored = false;

        const search = h("input", {
            class: "cf_input cf_search", type: "search", value: state.query, placeholder: "Search posts",
            "aria-label": "Search posts",
            oninput: () => {
                state.query = search.value;
                state.shown = PAGE_SIZE;
                draw();
            },
        });
        const sort = h("select", {
            class: "cf_input cf_sort", "aria-label": "Sort posts",
            onchange: () => {
                state.sort = sort.value;
                state.shown = PAGE_SIZE;
                draw();
            },
        }, Object.entries(SORTS).map(([id, s]) => h("option", { value: id }, s.label)));
        sort.value = state.sort;
        const following = h("button", {
            class: "cf_tag", type: "button", title: "Only the posts you follow",
            onclick: () => {
                state.following = !state.following;
                state.shown = PAGE_SIZE;
                draw();
            },
        }, "Following");
        const create = h("button", {
            class: "cf_button cf_primary", type: "button",
            onclick: () => {
                composing = NewPost(forum, {
                    cancel: () => {
                        composing = null;
                        draw();
                    },
                    done: (room) => {
                        loadPosts(forum.id, true);
                        loadForums(true);
                        if (alive) showRoom(room);
                    },
                });
                draw();
                composing.focus();
            },
        }, icon("plus", 14), "New post");
        const title = h("h1", { class: "cf_name" });
        const topic = h("span", { class: "cf_topic" });
        const tags = h("div", { class: "cf_tags", role: "group", "aria-label": "Filter by tag" });
        const form = h("div", null);
        const body = h("div", { class: "cf_body" });
        const page = h("div", { class: "cf_page" },
            h("div", { class: "cf_inner" },
                h("div", { class: "cf_toolbar" },
                    h("label", { class: "cf_searchbox" }, icon("search", 14), search), sort, create),
                form, tags, body));
        const root = h("section", { class: "cf_forum", "aria-label": "Forum" },
            h("header", { class: "cf_header" },
                h("div", { class: "cf_title" }, icon("hash"), title, h("span", { class: "cf_dot" }), topic),
                h("button", {
                    class: "cf_button cf_ghost", type: "button",
                    title: "Show this room's timeline of post cards",
                    onclick: () => {
                        store.classic = forum.index;
                        changed();
                    },
                }, "Chat view")),
            page);
        page.addEventListener("scroll", () => {
            if (restored) state.scroll = page.scrollTop;
        }, { passive: true });

        async function open(post) {
            if (opening) return;
            failed.delete(post.id);
            opening = post.id;
            draw();
            try {
                if (!post.room) {
                    const { room } = await call("/open", { post: post.id });
                    post.room = room;
                }
                if (learn(post.room, forum.id, post.id)) writeCache();
                if (alive) await enterPost(post.room);
            } catch (e) {
                failed.set(post.id, e.message);
            } finally {
                opening = null;
                if (alive) draw();
            }
        }

        function card(post, tagById) {
            const busy = opening === post.id;
            const disabled = opening !== null && !busy;
            const room = post.room && store.joined.get(post.room);
            const followed = room && !store.reading.has(post.room);
            const news = room ? unreadOf(room) : { mentions: 0, unread: false };
            const chips = post.tags.map((id) => tagById.get(id)).filter(Boolean);
            const error = failed.get(post.id);
            const activate = () => {
                if (!disabled && !busy) open(post);
            };
            return h("li", {
                class: "cf_card" + (busy ? " cf_busy" : "") + (disabled ? " cf_disabled" : "")
                    + (news.unread ? " cf_unread" : ""),
                role: "button", tabIndex: 0, "aria-busy": busy ? "true" : null,
                onclick: activate,
                onkeydown: (e) => {
                    if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        activate();
                    }
                },
            },
                h("div", { class: "cf_card_title" },
                    news.unread && h("span", { class: "cf_new", title: "New replies" }),
                    post.locked ? "🔒 " : "", post.title),
                chips.length > 0 && h("div", { class: "cf_card_tags" },
                    chips.map((t) => h("span", { class: "cf_chip" }, tagLabel(t)))),
                (post.author || post.excerpt) && h("div", { class: "cf_card_excerpt" },
                    post.author && h("strong", null, post.author), post.author && post.excerpt ? ": " : "", post.excerpt),
                h("div", { class: "cf_card_meta" },
                    h("span", { class: "cf_count" }, icon("chat", 14), String(post.count)),
                    h("span", null, ago(post.activity)),
                    followed && h("span", { class: "cf_following" }, icon("check", 12), "Following"),
                    news.mentions > 0 && h("span", { class: "cf_mentions" }, "@ " + news.mentions),
                    busy && h("span", { class: "cf_note" },
                        post.room ? "Opening…" : "Bringing this post over from Discord…")),
                error && h("div", { class: "cf_error" }, error));
        }

        function draw() {
            if (!alive) return;
            const current = store.byId.get(forum.id) || forum;
            title.textContent = current.name;
            topic.textContent = current.topic || "";
            topic.title = current.topic || "";
            topic.previousSibling.hidden = !current.topic;
            following.classList.toggle("cf_tag_on", state.following);
            following.setAttribute("aria-pressed", String(state.following));
            create.hidden = !!composing;
            form.replaceChildren(...(composing ? [composing.el] : []));
            const chips = current.tags.map((t) => h("button", {
                class: "cf_tag" + (state.tags.includes(t.id) ? " cf_tag_on" : ""), type: "button",
                "aria-pressed": String(state.tags.includes(t.id)),
                onclick: () => {
                    state.tags = state.tags.includes(t.id) ? state.tags.filter((x) => x !== t.id) : [...state.tags, t.id];
                    state.shown = PAGE_SIZE;
                    draw();
                },
            }, tagLabel(t)));
            tags.replaceChildren(following, ...(chips.length ? [h("span", { class: "cf_rule" }), ...chips] : []));

            const entry = store.posts.get(forum.id);
            const all = (entry && entry.list) || [];
            const parts = [];
            if (entry && entry.error) parts.push(h("div", { class: "cf_error" }, entry.error));
            if (!entry || (!entry.list && !entry.error)) {
                parts.push(h("div", { class: "cf_empty" }, "Loading posts…"));
            } else if (entry.list) {
                const words = state.query.toLowerCase().split(/\s+/).filter(Boolean);
                const key = SORTS[state.sort].key;
                const news = (p) => {
                    const room = p.room && store.joined.get(p.room);
                    return room && unreadOf(room).unread ? 0 : 1;
                };
                const visible = all.filter((p) => {
                    if (state.following && !(p.room && store.joined.has(p.room) && !store.reading.has(p.room))) return false;
                    if (state.tags.length && !state.tags.some((t) => p.tags.includes(t))) return false;
                    if (!words.length) return true;
                    const text = (p.title + " " + p.excerpt + " " + p.author).toLowerCase();
                    return words.every((w) => text.includes(w));
                // followed posts with new replies first: they have no row in the room list
                }).sort((a, b) => news(a) - news(b) || key(a) - key(b));
                const tagById = new Map(current.tags.map((t) => [t.id, t]));
                parts.push(h("div", { class: "cf_total" }, visible.length === all.length
                    ? `${all.length} post${all.length === 1 ? "" : "s"}`
                    : `${visible.length} of ${all.length} posts`));
                if (visible.length === 0) {
                    parts.push(h("div", { class: "cf_empty" },
                        state.following && !words.length && !state.tags.length
                            ? "You follow no post here yet. Writing in a post follows it."
                            : "No post matches."));
                }
                parts.push(h("ul", { class: "cf_list" }, visible.slice(0, state.shown).map((p) => card(p, tagById))));
                if (visible.length > state.shown) {
                    parts.push(h("button", {
                        class: "cf_button cf_more", type: "button",
                        onclick: () => {
                            state.shown += PAGE_SIZE;
                            draw();
                        },
                    }, `Show more (${visible.length - state.shown} left)`));
                }
            }
            // a card that has the focus keeps it across a redraw
            const focused = document.activeElement && body.contains(document.activeElement)
                ? [...body.querySelectorAll(".cf_card")].indexOf(document.activeElement) : -1;
            body.replaceChildren(...parts);
            if (focused >= 0) {
                const again = body.querySelectorAll(".cf_card")[focused];
                if (again) again.focus({ preventScroll: true });
            }
            // back from a post: the list where it was left (once it is in the page)
            if (!restored && entry && entry.list && page.isConnected) {
                restored = true;
                page.scrollTop = state.scroll;
            }
        }

        loadPosts(forum.id);
        const timer = setInterval(() => loadPosts(forum.id), POSTS_TTL);
        store.listeners.add(draw);
        draw();
        return {
            el: root,
            placed: draw,
            close() {
                alive = false;
                clearInterval(timer);
                store.listeners.delete(draw);
            },
        };
    }

    function NewPost(forum, { cancel, done }) {
        let chosen = [];
        let sending = false;
        const postable = forum.tags.filter((t) => t.postable);
        const title = h("input", {
            class: "cf_input", maxLength: 100, placeholder: "Title", "aria-label": "Title", oninput: () => draw(),
        });
        const text = h("textarea", {
            class: "cf_input cf_textarea", maxLength: 2000, rows: 5, "aria-label": "Description",
            placeholder: "What is your post about? You can add screenshots in its room once it is created.",
        });
        const tags = h("div", { class: "cf_tags", role: "group", "aria-label": "Tags" });
        const note = h("span", { class: "cf_note" });
        const error = h("div", { class: "cf_error", hidden: true });
        const submit = h("button", { class: "cf_button cf_primary", type: "submit" }, "Post");
        const el = h("form", {
            class: "cf_new_post",
            onsubmit: async (e) => {
                e.preventDefault();
                if (!ready()) return;
                sending = true;
                error.hidden = true;
                draw();
                try {
                    const { room, post } = await call("/new", { forum: forum.id, title: title.value, body: text.value, tags: chosen });
                    if (learn(room, forum.id, post || null)) writeCache();
                    await waitForJoin(room);
                    done(room);
                } catch (err) {
                    error.textContent = err.message;
                    error.hidden = false;
                    sending = false;
                    draw();
                }
            },
        },
            title, text, postable.length > 0 && tags,
            h("div", { class: "cf_new_footer" }, note,
                h("div", { class: "cf_actions" },
                    h("button", { class: "cf_button", type: "button", onclick: cancel }, "Cancel"), submit)),
            error);

        const missingTag = () => forum.require_tag && chosen.length === 0;
        const ready = () => title.value.trim() && !missingTag() && !sending;

        function draw() {
            tags.replaceChildren(...postable.map((t) => h("button", {
                class: "cf_tag" + (chosen.includes(t.id) ? " cf_tag_on" : ""), type: "button",
                "aria-pressed": String(chosen.includes(t.id)),
                onclick: () => {
                    chosen = chosen.includes(t.id) ? chosen.filter((x) => x !== t.id)
                        : chosen.length < 5 ? [...chosen, t.id] : chosen;
                    draw();
                },
            }, tagLabel(t))));
            note.textContent = missingTag() ? "Pick at least one tag." : "Posted on Discord too, under your Matrix name.";
            submit.disabled = !ready();
            submit.textContent = sending ? "Posting…" : "Post";
        }
        draw();
        return { el, focus: () => title.focus() };
    }

    /** The bar over a post's room, and over a forum's room seen as a chat. */
    function Bar(mode, forum, roomId) {
        const follow = h("button", { class: "cf_button cf_ghost cf_follow", type: "button" });
        const el = h("div", { class: "cf_bar", role: "navigation", "aria-label": "Forum" },
            mode === "post"
                ? h("button", {
                    class: "cf_button cf_ghost", type: "button", title: "Back to the forum",
                    onclick: () => showForum(forum),
                }, icon("back", 14), "#" + forum.name)
                : h("button", {
                    class: "cf_button cf_ghost", type: "button", title: "Show the forum: posts, search and tags",
                    onclick: () => {
                        store.classic = null;
                        changed();
                    },
                }, icon("back", 14), "Forum view"),
            h("span", { class: "cf_bar_note" },
                mode === "post" ? "Post in the forum" : "The forum's room: one card per post"),
            mode === "post" && follow);

        function draw() {
            if (mode !== "post") return;
            const joined = store.joined.has(roomId);
            const followed = joined && !store.reading.has(roomId);
            follow.hidden = !joined;
            follow.replaceChildren(...(followed ? [icon("check", 14), "Following"] : ["Follow"]));
            follow.classList.toggle("cf_on", followed);
            follow.setAttribute("aria-pressed", String(followed));
            follow.title = followed
                ? "You are told about new replies. Click to stop: you leave this post when you move on"
                : "Keep this post and be told about new replies. Writing here follows it too";
            follow.onclick = () => setReading(roomId, followed ? "leave" : null);
        }
        store.listeners.add(draw);
        draw();
        return {
            el,
            placed() {},
            close() {
                store.listeners.delete(draw);
            },
        };
    }

    // --- putting it in the page -------------------------------------------------------

    let mounted = null;   // {key, main, el, part}
    let awaited = false;  // a forum or post is on, and the app has not drawn its panel yet
    let syncQueued = false;
    let lastRoom = null;

    function queueSync() {
        if (syncQueued) return;
        syncQueued = true;
        // a timer, not an animation frame: a tab in the background has none,
        // and a post read there must still be left when the user moves on
        setTimeout(() => {
            syncQueued = false;
            try {
                sync();
            } catch (e) {
                console.error("cosmos-forum: could not show the forum", e);
            }
        }, 0);
    }

    function unmount() {
        if (!mounted) return;
        const old = mounted;
        mounted = null;
        old.part.close();
        old.el.remove();
        if (old.main.dataset.cosmosForum) delete old.main.dataset.cosmosForum;
    }

    function sync() {
        const s = session();
        adopt(s ? s.user : null);
        loadForums();
        const roomId = s ? currentRoom() : null;

        if (roomId !== lastRoom) {
            lastRoom = roomId;
            for (const id of [...store.reading.keys()]) {
                if (id !== roomId) leaveIfOnlyRead(id);
            }
        }

        const forum = roomId ? store.byIndex.get(roomId) : null;
        // the chat view lasts until the user leaves the room
        if (store.classic && (!forum || forum.index !== store.classic)) store.classic = null;
        const link = roomId ? store.rooms[roomId] : null;
        const of = forum || (link && store.byId.get(link.forum)) || null;
        const mode = store.down ? null : forum ? (store.classic === forum.index ? "chat" : "forum") : of ? "post" : null;
        // the app's main panel: the forum goes in it, next to the room list
        const main = mode ? document.querySelector("main") : null;
        const key = main ? mode + " " + roomId : null;

        if (mounted && (mounted.key !== key || mounted.main !== main || !mounted.el.isConnected)) unmount();
        awaited = !!mode && !main;
        if (!key) return;
        if (!mounted) {
            const part = mode === "forum" ? ForumView(of) : Bar(mode, of, roomId);
            const el = h("div", { class: "cf_mount cf_mount_" + mode }, part.el);
            main.append(el);
            main.dataset.cosmosForum = mode;
            mounted = { key, main, el, part };
            part.placed();
        }
        if (mode === "forum") markIndexRead(roomId);
    }

    // --- styles ----------------------------------------------------------------------

    // The app's own design tokens (--wz-*), so every theme of it applies.
    // The forum takes the place of the room in the app's main panel, which is
    // a column: `order` puts our part first without moving the app's own.
    const CSS = `
main[data-cosmos-forum="forum"] > :not(.cf_mount) { display: none !important; }
.cf_mount { order: -1; flex: none; min-width: 0; font-family: var(--wz-font-family-body); color: var(--wz-color-text-primary); }
.cf_mount_forum { flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; }
.cf_mount [hidden] { display: none !important; }
.cf_icon { flex: none; }
.cf_forum { flex: 1; min-height: 0; display: flex; flex-direction: column; }
.cf_header { display: flex; align-items: center; gap: 8px; padding: 0 16px; height: 49px; flex: none; box-sizing: border-box;
  background: var(--wz-backdrop-secondary, var(--wz-color-bg-surface)); border-bottom: 1px solid var(--wz-color-border-default); }
.cf_title { display: flex; align-items: center; gap: 6px; flex: 1; min-width: 0; color: var(--wz-color-text-muted); }
.cf_name { margin: 0; font-weight: 700; font-size: var(--wz-font-size-md); color: var(--wz-color-text-primary);
  white-space: nowrap; flex: none; }
.cf_dot { width: 3px; height: 3px; border-radius: 50%; background: var(--wz-color-text-muted); opacity: 0.5; flex: none; }
.cf_topic { font-size: var(--wz-font-size-sm); color: var(--wz-color-text-muted); overflow: hidden; text-overflow: ellipsis;
  white-space: nowrap; min-width: 0; }
.cf_page { flex: 1; min-height: 0; overflow-y: auto; background: var(--wz-backdrop-secondary, var(--wz-color-bg-surface)); }
.cf_inner { max-width: 960px; margin: 0 auto; padding: 16px 24px 48px; box-sizing: border-box; }
.cf_actions { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.cf_button { display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 8px 18px; cursor: pointer;
  border: none; border-radius: var(--wz-radius-sm); font-family: inherit; font-weight: 500; font-size: var(--wz-font-size-md);
  white-space: nowrap; flex: none; background: var(--wz-color-bg-raised); color: var(--wz-color-text-primary);
  box-shadow: inset 0 0 0 1px var(--wz-color-border-default);
  transition: background-color var(--wz-motion-duration-fast), color var(--wz-motion-duration-fast); }
.cf_button:hover:not(:disabled) { background: var(--wz-color-bg-hover); }
.cf_button:disabled { opacity: 0.5; cursor: not-allowed; }
.cf_button:focus-visible, .cf_tag:focus-visible, .cf_card:focus-visible { outline: 2px solid var(--wz-color-accent-default);
  outline-offset: 1px; }
.cf_primary { background: var(--wz-color-accent-default); color: var(--wz-color-text-on-accent); box-shadow: none; }
.cf_primary:hover:not(:disabled) { background: var(--wz-color-accent-hover); }
.cf_ghost { background: transparent; color: var(--wz-color-text-muted); box-shadow: none; padding: 5px 12px;
  font-size: var(--wz-font-size-sm); }
.cf_ghost:hover:not(:disabled) { color: var(--wz-color-text-primary); }
.cf_toolbar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.cf_input { padding: 9px 12px; background: var(--wz-color-bg-input); color: var(--wz-color-text-primary);
  border: 1px solid var(--wz-color-border-default); border-radius: var(--wz-radius-sm); font-size: var(--wz-font-size-md);
  font-family: inherit; outline: none; box-sizing: border-box; min-width: 0;
  transition: border-color var(--wz-motion-duration-fast); }
.cf_input::placeholder { color: var(--wz-color-text-muted); }
.cf_input:focus { border-color: var(--wz-color-accent-default); }
.cf_searchbox { position: relative; flex: 1 1 240px; min-width: 0; display: flex; color: var(--wz-color-text-muted); }
.cf_searchbox .cf_icon { position: absolute; top: 50%; inset-inline-start: 10px; transform: translateY(-50%); pointer-events: none; }
.cf_search { width: 100%; padding-inline-start: 32px; }
.cf_sort { cursor: pointer; }
.cf_tags { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-top: 12px; }
.cf_rule { width: 1px; height: 16px; margin: 0 4px; background: var(--wz-color-border-default); }
.cf_tag { font-family: inherit; font-size: var(--wz-font-size-sm); font-weight: 500; border-radius: var(--wz-radius-pill);
  padding: 4px 12px; cursor: pointer; border: 1px solid var(--wz-color-border-default); background: transparent;
  color: var(--wz-color-text-muted); transition: background-color var(--wz-motion-duration-fast), color var(--wz-motion-duration-fast); }
.cf_tag:hover { color: var(--wz-color-text-primary); background: var(--wz-color-bg-hover); }
.cf_tag_on, .cf_tag_on:hover { background: var(--wz-color-accent-default); color: var(--wz-color-text-on-accent);
  border-color: transparent; }
.cf_total { margin: 16px 0 8px; color: var(--wz-color-text-muted); font-size: var(--wz-font-size-sm); }
.cf_list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.cf_card { padding: 12px 16px; border-radius: var(--wz-radius-lg); cursor: pointer; min-width: 0;
  background: var(--wz-color-bg-raised); border: 1px solid var(--wz-color-border-default);
  transition: border-color var(--wz-motion-duration-fast), background-color var(--wz-motion-duration-fast); }
.cf_card:hover { border-color: var(--wz-color-border-strong); }
.cf_busy { cursor: progress; opacity: 0.8; }
.cf_disabled { cursor: default; opacity: 0.6; }
.cf_card_title { font-size: var(--wz-font-size-lg); font-weight: 600; overflow-wrap: anywhere; }
.cf_new { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-inline-end: 8px; vertical-align: middle;
  background: var(--wz-color-accent-default); }
.cf_card_tags { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 6px; }
.cf_chip { font-size: var(--wz-font-size-xs); padding: 2px 8px; border-radius: var(--wz-radius-pill);
  background: var(--wz-color-bg-active); color: var(--wz-color-text-secondary); }
.cf_card_excerpt { margin-top: 6px; color: var(--wz-color-text-muted); font-size: var(--wz-font-size-md); line-height: 1.4;
  overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.cf_card_excerpt strong { color: var(--wz-color-text-secondary); font-weight: 600; }
.cf_card_meta { display: flex; gap: 16px; flex-wrap: wrap; align-items: center; margin-top: 8px;
  color: var(--wz-color-text-muted); font-size: var(--wz-font-size-sm); }
.cf_card_meta > span { display: inline-flex; align-items: center; gap: 4px; }
.cf_following { color: var(--wz-color-accent-default); }
.cf_mentions { color: var(--wz-color-status-mention); font-weight: 600; }
.cf_note { color: var(--wz-color-text-muted); font-size: var(--wz-font-size-sm); }
.cf_error { margin-top: 8px; color: var(--wz-color-status-error); font-size: var(--wz-font-size-sm); }
.cf_empty { padding: 32px 0; text-align: center; color: var(--wz-color-text-muted); }
.cf_more { display: flex; margin: 16px auto 0; }
.cf_new_post { margin-top: 16px; padding: 16px; border-radius: var(--wz-radius-lg); background: var(--wz-color-bg-raised);
  border: 1px solid var(--wz-color-border-default); display: flex; flex-direction: column; gap: 10px; }
.cf_textarea { resize: vertical; min-height: 96px; line-height: 1.5; }
.cf_new_post .cf_tags { margin-top: 0; }
.cf_new_footer { display: flex; gap: 8px; justify-content: space-between; align-items: center; flex-wrap: wrap; }
.cf_bar { display: flex; align-items: center; gap: 8px; height: 36px; padding: 0 8px; box-sizing: border-box;
  background: var(--wz-backdrop-secondary, var(--wz-color-bg-surface)); border-bottom: 1px solid var(--wz-color-border-default); }
.cf_bar_note { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: var(--wz-color-text-muted); font-size: var(--wz-font-size-sm); }
.cf_follow.cf_on { color: var(--wz-color-accent-default); }
@media (max-width: 600px) { .cf_inner { padding: 16px 16px 32px; } .cf_topic, .cf_dot, .cf_bar_note { display: none; } }
`;

    function addStyle() {
        const style = document.createElement("style");
        style.id = "cosmos-forum-style";
        style.textContent = CSS;
        document.head.appendChild(style);
    }

    // --- start ------------------------------------------------------------------------

    function attempt(label, fn) {
        try {
            fn();
        } catch (e) {
            console.error("cosmos-forum: " + label + " disabled", e);
        }
    }

    // The room list is drawn before this file has asked anything: what the
    // page kept from the last visit already says which rooms are posts
    attempt("saved state", () => {
        const s = session();
        adopt(s ? s.user : null);
    });

    function start() {
        attempt("styles", addStyle);
        attempt("forum view", () => {
            store.listeners.add(queueSync);
            // the app moves between rooms through the history API
            for (const name of ["pushState", "replaceState"]) {
                const original = history[name];
                history[name] = function (...args) {
                    const result = original.apply(this, args);
                    queueSync();
                    return result;
                };
            }
            window.addEventListener("popstate", queueSync);
            // the app draws its main panel after sign-in, and again when it changes account
            new MutationObserver(() => {
                if (!awaited && !(mounted && !mounted.el.isConnected)) return;
                // now, before the page is painted with the timeline of cards
                try {
                    sync();
                } catch (e) {
                    console.error("cosmos-forum: could not show the forum", e);
                }
            }).observe(document.getElementById("root") || document.body, { childList: true, subtree: true });
            // signed in or out in another tab
            window.addEventListener("storage", (e) => {
                if (e.key === ACCOUNTS_KEY || e.key === null) queueSync();
            });
            setInterval(() => loadForums(), 60 * 1000);
            queueSync();
        });
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
    else start();
})();
