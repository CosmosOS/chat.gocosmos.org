/*
 * What stands around Valour's village engine in place of Valour.
 *
 * The engine (engine/village.js) draws the world and moves the player. It
 * asks for three things: a canvas, a scene, and an object it calls back with
 * `invokeMethodAsync(name, ...arguments)`. In Valour that object is a Blazor
 * component, which then talks to Valour's servers. Here it is `host` below,
 * and what it talks to is Matrix:
 *
 *   account.js   who the player is: the account the chat is signed in to, or on a
 *                phone the one signed in to from here (login.html, login.js)
 *   live.js      who else is on the map, through the village's live server
 *   rooms.js     the Matrix room said on each map, read and written as the member
 *   clipboard.js the picture in what is pasted on the page, to send there
 *   video.js     the YouTube video a line links to, played for whoever asks
 *   music.js     what plays in the club, its panel, and the lights (club.js)
 *   film.js      what plays in the cinema, on its screen, and the dark (cinema.js)
 *   castle.js    the door of the castle, its mist and its moon
 *   arcade.js    the cabinet one plays at, before the whole page
 *   links.js     the addresses in what is said there, to click
 *   speech.js    the lines of the room, said aloud
 *   stay.js      the page kept awake on a phone, while one is in another app
 *   ghosts.js    who speaks in the room without standing on the map, flying over it, and who has no heart left
 *   bubbles.js   the pictures sent there, above the head of whoever sent them
 *   voices.js    the pieces that answer: the old tree, the mushroom, the backpacks
 *   furniture.js what members changed of the furniture, for the engine to draw
 *   palette.js   the panel they do it from
 *   parcels.js   whose the parcels are, and the sign before each
 *   houses.js    the houses on them, and the room inside each
 *   paint.js     the ground and the walls members painted
 *   items.js     what lies about, what members hold and wear, and what is in the ground
 *   acts.js      what one sees of somebody who does something with a thing
 *   bag.js       the bag they carry it in
 *   body.js      their hearts, what they ate, and what they are good at
 *   animals.js   the animals: where each is, what it does (fauna-*.js: what is drawn of each besides)
 *   meet.js      what a click on one opens
 *   minimap.js   the map made small in the corner, and who is on it; before
 *                the whole page after a click on it
 *   update.js    whether the site has a newer village than this page
 *
 * A guest walks alone: all but the first need a member. They see the village
 * as it is furnished and painted when they come.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { init } from "./engine/village.js";
import {
    ACCOUNTS_KEY, CHAT, LOGIN, OWN_KEY, chatOpens, forgetSession, identify, oneLine, readSession, sentPicture, upload,
} from "./account.js";
import { goLive } from "./live.js";
import { bubble, watchRoom } from "./rooms.js";
import { pasted } from "./clipboard.js";
import { pieces } from "./links.js";
import { playerOf, stillOf, videoOf } from "./video.js";
import { makeSpeech, TOGETHER } from "./speech.js";
import { makeStay } from "./stay.js";
import * as ghosts from "./ghosts.js";
import { keepPicture } from "./bubbles.js";
import { knowBases } from "./bases.js";
import { makeFurniture } from "./furniture.js";
import { makePalette } from "./palette.js";
import { makeObjects } from "./objects.js";
import { makeParcels } from "./parcels.js";
import { makeHouses } from "./houses.js";
import { makeMusic } from "./music.js";
import { makeFilm } from "./film.js";
import { makeArcade } from "./arcade.js";
import { makePaint, paintAreas } from "./paint.js";
import * as seats from "./seats.js";
import * as acts from "./acts.js";
import * as items from "./items.js";
import * as animals from "./animals.js";
import { makeMeeting } from "./meet.js";
import { makeBag } from "./bag.js";
import { knowBody, makeBody, skillName } from "./body.js";
import { makeMinimap } from "./minimap.js";
import { hasten, starve } from "./stride.js";
import { setClock } from "./sky.js";
import { watchBuild } from "./update.js";
import { resolveVillagePreviewImages } from "./engine/VillageAtlasProtection.js";
import * as voices from "./voices.js";
import * as tileRules from "./engine/VillageTileRendering.js";
import * as wallRules from "./engine/VillageWallRendering.js";

const $ = (id) => document.getElementById(id);

// How long the village waits for the homeserver before it starts without it
const ACCOUNT_WAIT_MS = 1500;
// The map inside the cinema (cinema.py). The live server says what plays there, and on which (VILLAGE_FILM)
const HALL = "6";
// Lines of a room kept on the page
const LOG_LINES = 60;
// The most a picture takes in the log, in pixels, and what is kept for one
// whose size its sender did not say. village.css has less for a phone
const PICTURE_BOX = [200, 72], PICTURE_UNSAID = [96, 72];

// What the page shows, and what a test can read. Never the token
const view = {
    mapId: null, x: null, y: null, facing: 0, zoom: null, building: null, plot: null, account: null, calls: [],
    live: null, people: 0, room: null, manager: false,
    speech: { offered: false, on: false, ready: false, saying: false },
    build: { offered: false, open: false, tool: null, item: null },
    object: null, parcels: null, houses: 0, painted: 0, music: null, film: null, bag: null, body: null, arcade: null,
    minimap: null,
};

function show(message) {
    $("village-status").textContent = message;
    $("village-status").hidden = !message;
}

// What a guest reads beside the zoom, and why they are one. The token on the
// map already says "Guest"
const GUEST = {
    guest: ["Sign in", "Signed in to the chat, you walk here under your own name."],
    refused: ["Sign in again", "The chat no longer accepts the session kept in this browser."],
    unreachable: ["chat unreachable", "The chat's server did not answer. Reload the page to ask again."],
};
// What stands in the place of the room for whoever is not there as a member
const ALONE = {
    guest: "Sign in to the chat to meet the others here and talk with them.",
    refused: "Sign in to the chat again to meet the others here.",
    unreachable: "The chat's server did not answer: you walk alone for now.",
};
// What the page says of its connection to the live server, when it is not live
const LIVE = {
    connecting: "Looking for the others…",
    offline: "Connection lost. Trying again…",
    elsewhere: "The village is open in another tab or window.",
    refused: "The village could not check who you are.",
};
// Why the room of a map shows nothing
const ROOM = {
    loading: "…",
    closed: "This room cannot be read from here.",
    unreachable: "The chat's server does not answer.",
};
const NOT_SENT = {
    forbidden: "You may not write in this room.",
    slow: "Too fast: wait a moment.",
    unreachable: "Not sent: the chat's server does not answer.",
    refused: "Not sent.",
    large: "Not sent: the picture is too large.",
};
// What a paste came to, when it is not one picture ready to be sent
const NOT_HELD = {
    kind: "Only pictures can be pasted here: PNG, JPEG, GIF or WebP.",
    unread: "That picture cannot be read.",
    others: "One picture at a time: this is the first.",
    busy: "A picture is still being sent.",
};
// Why a room was not linked
const NOT_LINKED = {
    refused: "You may no longer change rooms here.",
    unknown: "That room is no longer one of the community's.",
    "not kept": "The village could not keep that: nothing changed.",
    "slow down": "Too fast: wait a moment.",
    unreachable: "No answer from the chat's server: try again.",
};
// Why a parcel was not claimed, or not given back, or its house not taken down
const NOT_CLAIMED = {
    taken: "Somebody was faster: it is taken.",
    one: "You have a parcel already.",
    refused: "You may not do that in this village.",
    unknown: "Nobody has it any more.",
    "not kept": "The village could not keep that: nothing changed.",
    "slow down": "Too fast: wait a moment.",
    unreachable: "No answer: try again in a moment.",
};

/**
 * Who the player is, beside the zoom: a member's name, or the way to sign in.
 * `own`: they signed in from here, and their name leads to where they sign out.
 */
function showAccount(who, own) {
    const box = $("village-account");
    const member = who.state === "member";
    const [words, why] = member ? [who.name, who.userId] : GUEST[who.state];
    const way = member ? own && LOGIN : who.state !== "unreachable" && (chatOpens() ? CHAT : LOGIN);
    const text = document.createElement(way ? "a" : "span");
    text.textContent = words;
    if (way) text.href = way;
    box.replaceChildren(text);
    box.title = why;
    box.dataset.state = who.state;
    box.hidden = false;
}

async function start() {
    // Asked now, beside the world: who the player is
    const session = readSession();
    const asked = identify(session);
    // The chat signed in, out, or to another account, in another tab or
    // before one came back to this one: the village starts again as whoever
    // is there now. A token renewed for the same member changes nothing
    const changed = () => {
        const now = readSession();
        if (view.account?.state === "member") return now?.userId !== view.account.userId;
        return !!now && (now.userId !== session?.userId || now.accessToken !== session?.accessToken);
    };
    addEventListener("storage", (event) => {
        if ([ACCOUNTS_KEY, OWN_KEY, null].includes(event.key) && changed()) location.reload();
    });
    addEventListener("pageshow", (event) => {
        if (event.persisted && changed()) location.reload();
    });

    // What members changed of the furniture. A member is told again when the
    // live server knows them; a guest only has this
    const changedFurniture = fetch(new URL("live?furniture", import.meta.url), { cache: "no-store" })
        .then((answer) => {
            // The hour of the village and its weather go by the server's clock (sky.js)
            setClock(Date.parse(answer.headers.get("date")));
            return answer.ok ? answer.json() : null;
        }).catch(() => null);
    const response = await fetch(new URL("scene.json", import.meta.url), { cache: "no-cache" });
    if (!response.ok) throw new Error("The world did not load (" + response.status + ").");
    const scene = await response.json();
    // The scene names its pictures from this directory. The engine is given
    // full addresses, the same ones it works out for the tileset's picture
    // (build.py, third rule), so the atlas is asked for once
    for (const wallSet of scene.buildWallSets ?? []) {
        if (wallSet.imageUrl) wallSet.imageUrl = new URL(wallSet.imageUrl, import.meta.url).href;
    }
    if (scene.buildCatalogImageUrl) scene.buildCatalogImageUrl = new URL(scene.buildCatalogImageUrl, import.meta.url).href;
    // Whose artwork it is, when there is artwork
    for (const credit of scene.artCredits ?? []) {
        if (!credit.author) continue;
        const link = document.createElement("a");
        link.textContent = "Art by " + credit.author;
        link.title = credit.name;
        if (/^https:\/\//.test(credit.url)) {
            link.href = credit.url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
        }
        $("village-art").append(link);
        $("village-art").hidden = false;
    }
    // The rooms of the houses are maps like the others from here on
    const houses = makeHouses(scene);
    const maps = new Map(scene.maps.map((map) => [map.id, map]));
    const find = (mapId, list, id) => (maps.get(mapId)?.[list] ?? []).find((item) => item.id === id) ?? null;
    const canvas = $("village-canvas");

    let engine = null;
    let member = null;      // who the player is, once the homeserver said a member
    let live = null;        // the connection to the live server
    let rooms = {};         // map id -> { room, name }, as the live server lists them
    let room = null;        // the room of the map one stands on: { id, name, state, watch }
    let speech = null;          // what says the lines of the room, where the live server has them said
    let stay = null;            // what keeps the page awake, on a phone
    let linking = null;         // the building whose room is being chosen, by its id
    knowBases(scene.buildCatalog);
    items.knowThings(scene.items);
    knowBody(scene.body);
    acts.knowWater(scene.maps);
    animals.knowAnimals(scene.animals);
    animals.loadFauna();
    const furniture = makeFurniture(scene);
    const parcels = makeParcels(scene);
    const paint = makePaint(scene, tileRules, wallRules);
    // Of the parcel shown: the question about it that waits for its answer,
    // what the last one came to, and what was asked once: "free" to give it
    // back, "raze" to take its house down
    const parcel = { asking: false, note: "", sure: null };
    let palette = null;         // the panel one furnishes from, once the engine runs
    let objects = null;         // what a click on a piece of furniture opens, as well
    let bag = null;             // what the player carries, as well
    let body = null;            // and how they are
    let meeting = null;         // what a click on an animal opens, as well
    let minimap = null;         // the map made small, in the corner, as well
    let nearer = 0.65;          // how near they looked before they took the binoculars: the engine's own to begin with
    let uses = 0;               // counted, to tell their bubbles apart
    const music = makeMusic({
        where: () => view.mapId,
        me: () => member?.userId ?? null,
        may: () => view.live === "live",
        ask: (change) => live?.music(change) ?? Promise.resolve({ error: "unreachable" }),
        lasts: (k, seconds) => live?.lasts(k, seconds),
        look: () => fetch(new URL("live?music", import.meta.url), { cache: "no-store" }).then((answer) => (answer.ok ? answer.json() : null)).catch(() => null),
        called: (id) => live?.called(id),
        back: () => canvas.focus({ preventScroll: true }),
        change() {
            view.music = music?.state ?? null;
        },
    });
    const film = makeFilm({
        hall: HALL,
        where: () => view.mapId,
        me: () => member?.userId ?? null,
        manager: () => view.manager,
        may: () => view.live === "live",
        ask: (change) => live?.film(change) ?? Promise.resolve({ error: "unreachable" }),
        lasts: (k, seconds) => live?.filmLasts(k, seconds),
        look: () => fetch(new URL("live?film", import.meta.url), { cache: "no-store" }).then((answer) => (answer.ok ? answer.json() : null)).catch(() => null),
        called: (id) => live?.called(id),
        back: () => canvas.focus({ preventScroll: true }),
        zoom: (to) => (to === undefined ? engine.targetZoom() : engine.zoomTo(to)),
        scale: () => maps.get(HALL).tileSize * tileRules.getVillageRenderScale(canvas.getBoundingClientRect().width, "Interior"),
        change() {
            view.film = film?.state ?? null;
        },
    });

    function drawPlace() {
        const building = find(view.mapId, "buildings", view.building);
        // A house a member built stands for its parcel, which it covers
        const lot = houses.plotOf(building?.id);
        const plot = lot ?? find(view.mapId, "plots", view.plot);
        // While one builds, a click is for the furniture. The bag opens where the card is, and so does what one is
        const place = palette?.opened || bag?.opened || body?.opened ? null : building ?? plot;
        $("village-place").hidden = !place;
        if (!place) return;
        $("village-place-name").textContent = lot ? called(lot) : place.name;
        const said = drawParcel(building && !lot ? null : plot, !!lot);
        $("village-place-hint").textContent = building && !lot ? building.hint : said;
        $("village-place-hint").hidden = !$("village-place-hint").textContent;
        // What a building opens, for a member: the room said inside
        const inside = building?.interiorMapId ? rooms[building.interiorMapId] : null;
        $("village-place-room").textContent = inside?.name ? "Inside, one talks in " + inside.name + "." : "";
        $("village-place-room").hidden = !inside?.name;
        $("village-place-enter").hidden = !(building && building.interiorMapId) || !!parcel.sure;
        // The form is of the building it was opened on, for who may still use it
        if (linking !== null && (linking !== building?.id || !view.manager)) linking = null;
        $("village-place-link").hidden = !(view.manager && building?.interiorMapId) || linking !== null || !!parcel.sure;
        $("village-link").hidden = linking === null;
    }

    // --- the parcels ---

    const deed = {
        claim: $("village-place-claim"), raze: $("village-place-raze"), free: $("village-place-free"), keep: $("village-place-keep"),
        note: $("village-place-note"),
    };

    /** What a member's house is called: by who lives there. */
    function called(plot) {
        const state = parcels.state(plot);
        if (state === "mine") return "Your house";
        if (state !== "theirs") return "Empty house";
        return parcels.named(plot) ? plot.ownerName + "'s house" : "Somebody's house";
    }

    /** The parcel the card is of: the one clicked, or that of the house clicked. */
    const shownParcel = () => houses.plotOf(view.building)?.id ?? view.plot;

    /** The buttons of a parcel, for who may press them. What the card says of it: "" for any other plot. `house`: of the house on it. */
    function drawParcel(plot, house = false) {
        const state = parcels.state(plot), live = view.live === "live";
        const mine = state === "mine", own = parcels.mine;
        const may = { free: live && (mine || (state === "theirs" && view.manager)), raze: live && house && !!state && (mine || view.manager) };
        if (!may[parcel.sure]) parcel.sure = null;
        const { sure } = parcel;
        deed.claim.hidden = !(live && state === "free" && !own) || !!sure;
        deed.raze.hidden = !may.raze || sure === "free";
        deed.raze.textContent = sure ? "Yes, take it down" : "Take it down";
        deed.free.hidden = !may.free || sure === "raze";
        deed.free.textContent = sure ? (mine ? "Yes, give it back" : "Yes, free it") : mine ? "Give it back" : "Free this parcel";
        deed.keep.hidden = !sure;
        for (const button of [deed.claim, deed.raze, deed.free, deed.keep]) button.disabled = parcel.asking;
        deed.note.textContent = state ? parcel.note : "";
        deed.note.hidden = !deed.note.textContent;
        if (!state) return "";
        const stands = houses.on(plot.id), loser = mine || state === "free" ? "" : plot.ownerName + " loses it. ";
        if (sure === "raze") return loser + "What is inside is kept for the next house built here.";
        if (sure === "free") return loser + (stands ? "Whoever claims it next has the house too, with what is in it." : "Anyone may then claim it, and take away what stands on it.");
        if (mine) return stands ? "Yours: only you furnish it, inside and around." : "Yours: only you furnish it. Press Build to put a house on it.";
        if (state === "theirs") {
            if (!member) return house ? "Somebody lives here." : "Somebody has it.";
            return house ? plot.ownerName + " lives here: only they furnish it." : plot.ownerName + " has it: only they furnish it.";
        }
        const nobody = stands ? "Nobody lives here." : "Nobody has it.";
        if (!member) return view.account?.state === "guest" ? nobody + " Sign in to the chat to claim it." : nobody;
        if (own) return nobody + " You have " + own.name + " already: give that one back to claim another.";
        return nobody + (stands ? " Claim it: the house is yours, with what is in it." : " Claim it, and only you furnish it.");
    }

    /** What the live server, or the page for a guest, was told of whose they are. */
    function tellParcels(owners) {
        parcels.tell(owners, member?.userId ?? null);
        if (member) parcels.name(member.userId, member.name);
        for (const id of parcels.owners) {
            if (id !== member?.userId) live?.called(id).then((name) => {
                parcels.name(id, name);
                drawPlace();
                drawMap();
            });
        }
        view.parcels = owners ? { mine: parcels.mine?.id ?? null, taken: Object.keys(owners).length } : null;
        // What one may do with a piece there may have changed with it, and
        // whether one may build
        offerPalette();
        palette.refresh();
        drawPlace();
        drawMap();
    }

    /** What the live server, or the page for a guest, was told of the houses that stand. */
    function tellHouses(list) {
        for (const mapId of houses.tell(list)) {
            // No furniture changed: the engine forgets where one could stand, and draws
            apply({ mapId, removedObjectIds: [], decorations: [] });
        }
        view.houses = houses.count;
        // The house one was looking at: its parcel is what is left of it
        if (view.building !== null && !find(view.mapId, "buildings", view.building)) {
            const plot = scene.maps.flatMap((map) => map.plots ?? []).find((item) => "house-" + item.id === view.building)?.id ?? null;
            engine.setSelection(null, plot);
            Object.assign(view, { building: null, plot });
            parcel.sure = null;
        }
        // Those who were in it are out, and those who stood where one was
        // built are before its door. The live server has them there already
        if (!houses.open(view.mapId)) engine.setMap(houses.outside(view.mapId));
        const aside = houses.aside(view.mapId, view.x, view.y);
        if (aside) engine.put(aside.x, aside.y);
        palette.refresh();
        objects.close();
        drawPlace();
        drawMap();
    }

    // --- the ground and the walls ---

    /** Puts what is painted on those maps. */
    function layPaint(ids) {
        for (const mapId of ids) {
            paint.lay(mapId);
            // The engine forgets where one could stand, and draws
            apply({ mapId, removedObjectIds: [], decorations: [] });
        }
        view.painted = paint.count;
    }

    /** What the live server, or the page for a guest, was told of all that was painted. */
    function tellPaint(list) {
        // A stroke being drawn put its own tiles on the map: those before it come back first
        engine.rollbackBuildPreview();
        layPaint(paint.all(list));
    }

    /** Where one may paint beside one's parcel: in one's house, and for a manager wherever nobody lives. */
    function offerPaint() {
        // A connection that dropped comes back: what was offered stays
        if (palette.opened && !live?.info) return;
        for (const map of maps.values()) {
            const plot = houses.plotOfRoom(map.id);
            map.paintable = !!live?.info?.paint && !map.closed && (plot ? parcels.state(plot) === "mine" : view.manager);
        }
        palette.refresh();
    }

    async function askParcel(question) {
        const plot = shownParcel();
        if (!live || parcel.asking || plot === null) return;
        parcel.asking = true;
        parcel.note = "";
        drawPlace();
        const { error } = await question(plot);
        parcel.asking = false;
        parcel.sure = null;
        // One may have clicked on another meanwhile
        if (shownParcel() === plot && error) parcel.note = NOT_CLAIMED[error] ?? NOT_CLAIMED.unreachable;
        drawPlace();
    }

    deed.claim.addEventListener("click", () => askParcel((id) => live.claim(id)));
    for (const what of ["free", "raze"]) {
        deed[what].addEventListener("click", () => {
            if (parcel.sure) return askParcel((id) => live[what](id));
            Object.assign(parcel, { sure: what, note: "" });
            drawPlace();
        });
    }
    deed.keep.addEventListener("click", () => {
        parcel.sure = null;
        drawPlace();
    });

    // --- the room of a building, for a manager ---

    const link = {
        form: $("village-link"), room: $("village-link-room"), note: $("village-link-note"), save: $("village-link-save"),
    };

    function linkNote(words) {
        link.note.textContent = words;
        link.note.hidden = !words;
    }

    function closeLink() {
        linking = null;
        drawPlace();
    }

    /** The rooms to choose from, under the space each is in, the building's own chosen. */
    function fillLink(choices, current) {
        const groups = new Map();
        const option = (value, words) => {
            const made = document.createElement("option");
            made.value = value;
            made.textContent = words;
            return made;
        };
        link.room.replaceChildren(option("", "No room"));
        for (const choice of choices) {
            let group = link.room;
            if (choice.under) {
                group = groups.get(choice.under);
                if (!group) {
                    group = document.createElement("optgroup");
                    group.label = choice.under;
                    groups.set(choice.under, group);
                    link.room.append(group);
                }
            }
            group.append(option(choice.room, choice.name));
        }
        // Linked, and not among those offered: by invitation, or gone from
        // the space. It is shown as it is and may be kept
        if (current && !choices.some((choice) => choice.room === current.room)) {
            const kept = option(current.room, (current.name || current.room) + " (no longer offered)");
            kept.disabled = true;
            link.room.prepend(kept);
        }
        link.room.value = current?.room ?? "";
    }

    $("village-place-link").addEventListener("click", async () => {
        const building = find(view.mapId, "buildings", view.building);
        if (!building?.interiorMapId || !live) return;
        const mine = linking = building.id;
        link.room.replaceChildren();
        link.room.disabled = link.save.disabled = true;
        linkNote("Reading the rooms…");
        drawPlace();
        const answer = await live.choices();
        if (linking !== mine) return;
        if (!Array.isArray(answer.rooms)) return linkNote(NOT_LINKED[answer.error] ?? NOT_LINKED.unreachable);
        fillLink(answer.rooms, rooms[building.interiorMapId]);
        link.room.disabled = link.save.disabled = false;
        linkNote("");
        link.room.focus({ preventScroll: true });
    });
    $("village-link-cancel").addEventListener("click", closeLink);
    link.form.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        closeLink();
        canvas.focus({ preventScroll: true });
    });
    link.form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const mine = linking;
        const map = find(view.mapId, "buildings", mine)?.interiorMapId;
        if (!map || link.save.disabled) return;
        // As it is already: nothing to ask
        if ((link.room.value || null) !== (rooms[map]?.room ?? null)) {
            link.save.disabled = true;
            linkNote("Saving…");
            const answer = await live.link(map, link.room.value || null);
            if (linking !== mine) return;
            link.save.disabled = false;
            linkNote(answer.error ? NOT_LINKED[answer.error] ?? NOT_LINKED.unreachable : "");
            if (answer.error) return;
        }
        closeLink();
        canvas.focus({ preventScroll: true });
    });

    function placeName() {
        const plot = houses.plotOfRoom(view.mapId);
        return plot ? called(plot) : maps.get(view.mapId)?.name ?? "";
    }

    function drawMap() {
        const name = placeName();
        const others = view.live === "live" ? view.people : 0;
        $("village-map").textContent = others ? `${name} · ${others + 1} here` : name;
    }

    // --- the room of the map ---

    const chat = {
        room: $("village-chat-room"), note: $("village-chat-note"), log: $("village-chat-log"),
        join: $("village-chat-join"), form: $("village-chat-form"), input: $("village-chat-input"),
    };
    // Whether the page is steered with a finger: on a phone, or where the
    // main pointer is one, the test village.css uses for its hint
    const phone = navigator.userAgentData?.mobile ?? /Android|iPhone|iPad|iPod/.test(navigator.userAgent);
    const finger = phone || matchMedia("(hover: none) and (pointer: coarse)").matches;
    let notice = "";        // what the last try to write came to, until the next one

    function drawChat() {
        const state = member ? view.live : null;
        const open = state === "live" && room?.state === "open";
        const name = room?.name || "";
        $("village-chat").dataset.state = !member ? "alone" : open ? "open" : state === "live" ? "live" : "waiting";
        chat.room.textContent = state === "live" ? name : "";
        chat.room.hidden = !chat.room.textContent;
        if (room) chat.room.href = CHAT + "r/" + encodeURIComponent(room.id);
        chat.room.title = name ? "Open " + name + " in the chat" : "";
        let note = "";
        if (!member) note = ALONE[view.account?.state] ?? "";
        else if (state !== "live") note = LIVE[state] ?? "";
        else if (notice) note = notice;
        else if (!room) note = "No room is linked to this place.";
        else if (room.state !== "open" && room.state !== "outside") note = ROOM[room.state] ?? "";
        chat.note.textContent = note;
        chat.note.hidden = !note;
        if (state === "elsewhere") {
            const back = document.createElement("a");
            back.textContent = "Use it here";
            back.href = location.href;
            chat.note.append(" ", back);
        }
        $("village-speech").hidden = !(view.speech.offered && open);
        $("village-stay").hidden = !(stay && open);
        chat.join.hidden = !(state === "live" && room?.state === "outside");
        chat.join.textContent = "Join " + (name || "this room") + " to talk here";
        chat.log.hidden = !open && !playing;
        chat.form.hidden = !open;
        drawHeld();
        drawPrompt();
        view.room = room ? { id: room.id, name, state: room.state, lines: chat.log.childElementCount } : null;
    }

    /** What the line's box says while it is empty. From the map, how to start a line. */
    function drawPrompt() {
        const name = room?.name || "";
        const writing = document.activeElement === chat.input;
        const what = held && !held.sending ? "Say something with it" : finger || writing ? "Say something" : "Enter to talk";
        chat.input.placeholder = what + (name ? " in " + name : "");
    }

    // --- a picture to send ---

    const holder = {
        box: $("village-chat-held"), image: $("village-chat-held-image"), name: $("village-chat-held-name"),
        note: $("village-chat-held-note"), drop: $("village-chat-held-drop"),
    };
    let held = null;        // the picture pasted: { file, name, address, size, mxc, sending }

    function drawHeld() {
        holder.box.hidden = !held || chat.form.hidden;
        holder.box.toggleAttribute("data-sending", !!held?.sending);
        holder.note.textContent = held?.sending ? "Sending…" : finger ? "Ready to send" : "Enter to send it";
    }

    function letGo() {
        if (held) URL.revokeObjectURL(held.address);
        held = null;
        holder.image.removeAttribute("src");
        holder.name.textContent = holder.image.alt = "";
    }

    /** Shows a picture over the line to write. It leaves the page when that line is sent, not before. */
    async function hold({ file, name, others }) {
        letGo();
        const mine = held = { file, name, address: URL.createObjectURL(file), size: null, mxc: null, sending: null };
        notice = others ? NOT_HELD.others : "";
        holder.name.textContent = holder.name.title = holder.image.alt = name;
        holder.image.src = mine.address;
        drawChat();
        // Its size, for the pages that keep its place before it comes. What
        // is no picture under its name is found out here
        mine.size = holder.image.decode().then(() => [holder.image.naturalWidth, holder.image.naturalHeight], () => null);
        if (await mine.size || held !== mine) return;
        letGo();
        notice = NOT_HELD.unread;
        drawChat();
    }

    /** Sends the picture held, with words or without: what `send` of a room gives. */
    async function sendHeld(target, words) {
        const mine = held;
        const { signal } = mine.sending = new AbortController();
        drawChat();
        const size = await mine.size;
        // One the homeserver has already is not handed over again
        const given = mine.mxc ? mine : size ? await upload(session, mine.file, mine.name, { signal }) : { why: "stopped" };
        let sent = { ok: false, why: given.why, most: given.most };
        if (signal.aborted) sent.why = "stopped";
        else if (given.mxc) {
            mine.mxc = given.mxc;
            const [width, height] = size;
            sent = await target.watch.sendPicture({ mxc: mine.mxc, type: mine.file.type, size: mine.file.size, width, height, name: mine.name }, words);
        }
        mine.sending = null;
        if (held === mine && (sent.ok || sent.why === "stopped")) letGo();
        return sent;
    }

    // From the line's box, or from the map, where nothing else takes a paste
    addEventListener("paste", (event) => {
        const box = event.target instanceof Element ? event.target.closest("input, textarea, select, [contenteditable]") : null;
        if (chat.form.hidden || large.box.open || (box ? box !== chat.input : palette?.opened)) return;
        const found = pasted(event.clipboardData);
        if (!found) return;
        event.preventDefault();
        chat.input.focus({ preventScroll: true });
        if (found.file && !held?.sending) return void hold(found);
        notice = found.file ? NOT_HELD.busy : NOT_HELD[found.why];
        drawChat();
    });
    // The keys stay in the line's box, as with the arrow that sends
    holder.drop.addEventListener("mousedown", (event) => event.preventDefault());
    holder.drop.addEventListener("click", () => {
        if (held?.sending) held.sending.abort();
        else letGo();
        notice = "";
        chat.input.focus({ preventScroll: true });
        drawChat();
    });

    /** What was written, its addresses made into links. */
    function wordsOf(text, links) {
        const words = document.createElement("span");
        for (const piece of pieces(text, links)) {
            if (!piece.href) {
                words.append(piece.text);
                continue;
            }
            const link = document.createElement("a");
            link.textContent = piece.text;
            link.href = link.title = piece.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            words.append(link);
        }
        return words;
    }

    // --- the pictures of the room ---

    const pictures = new Map();     // a line of the log -> the address of its picture, let go with the line
    const waiting = new WeakMap();  // a line with a picture -> what asks for it, once, and gives its image

    // A picture is asked for once its line shows: of the history, most lines
    // have left by the top before anyone sees them
    const seen = new IntersectionObserver((entries) => {
        for (const { target, isIntersecting } of entries) {
            if (isIntersecting) waiting.get(target)?.();
        }
    });

    /** What shows a picture: an image, or for a film what plays it, without a sound, over and over. */
    function frameOf({ name, film }) {
        const image = document.createElement(film ? "video" : "img");
        if (film) {
            image.muted = image.autoplay = image.loop = image.playsInline = true;
            image.preload = "auto";
            image.setAttribute("aria-label", name || "Picture");
        } else image.alt = name || "Picture";
        return image;
    }

    /** Puts there what is at an address: a promise of whether it can be drawn. */
    function put(image, address) {
        image.src = address;
        if (image.decode) return image.decode().then(() => true, () => false);
        return new Promise((done) => {
            image.addEventListener("loadeddata", () => done(true), { once: true });
            image.addEventListener("error", () => done(false), { once: true });
        });
    }

    // A browser may play no video by itself, silent or not, on a page nobody
    // has touched, as LibreWolf does: those that came before the first key or
    // click play from there on. The ones after it need nothing
    const TOUCHES = ["keydown", "pointerup", "click"];
    function playFilms() {
        if (navigator.userActivation?.hasBeenActive === false) return;
        for (const name of TOUCHES) removeEventListener(name, playFilms, true);
        for (const film of document.querySelectorAll(".village-chat-picture video, .village-moving video")) {
            if (film.paused) film.play().catch(() => {});
        }
    }
    for (const name of TOUCHES) addEventListener(name, playFilms, true);

    function addPicture(item, said) {
        const { mxc, width, height, name, moves, film } = said.picture;
        const [w, h] = width ? [width, height] : PICTURE_UNSAID;
        const scale = Math.min(1, PICTURE_BOX[0] / w, PICTURE_BOX[1] / h);
        const button = document.createElement("button");
        const image = frameOf(said.picture);
        let whole = false;      // the line has the picture as it was sent, not a small one of it
        button.type = "button";
        button.className = "village-chat-picture";
        button.title = name;
        // Its place is kept before it comes: the lines do not move when it does
        image.width = Math.max(1, Math.round(w * scale));
        image.height = Math.max(1, Math.round(h * scale));
        button.append(image);
        button.addEventListener("click", () => openPicture(said.picture, pictures.get(item), whole));
        item.append(button);
        async function ask() {
            seen.unobserve(item);
            // No homeserver makes a small one of a film
            const address = await sentPicture(session, mxc, { moving: film, film });
            if (!item.isConnected) {
                if (address) URL.revokeObjectURL(address);
                return null;
            }
            // One the homeserver does not hand out is named, as a file is
            if (!address) {
                button.replaceWith(said.picture.words ? " [picture]" : wordsOf(said.text, said.links));
                return null;
            }
            pictures.set(item, address);
            whole = film;
            return await put(image, address) ? { image, whole: moves && !film && bringWhole() } : null;
        }
        // The small one of a GIF is still. The GIF takes its place once it
        // has come, unless it is a heavy one, and tells whether it did
        async function bringWhole() {
            const address = await sentPicture(session, mxc, { moving: true });
            // Read before it is shown: the line does not blink
            const ready = address && await put(new Image(), address);
            if (!ready || !item.isConnected) {
                if (address) URL.revokeObjectURL(address);
                return false;
            }
            URL.revokeObjectURL(pictures.get(item));
            pictures.set(item, address);
            whole = true;
            image.src = address;
            return true;
        }
        let asked = null;
        waiting.set(item, () => asked ??= ask());
        seen.observe(item);
    }

    let placed = { now: null, count: 0 };   // of those shown in bubbles: the last frame's time, how many were put in it before the last

    /**
     * What shows in a bubble a picture that moves (`place` of bubbles.js), or
     * null. A canvas draws the first picture of a GIF, whatever the page shows
     * of it. So this one is of the page, behind the canvas: put where the
     * bubble has room for it each time that is drawn, and taken off when it no
     * longer is.
     */
    async function behind(picture, address) {
        const image = frameOf(picture);
        image.decoding = "sync";
        if (!address || !await put(image, address)) return null;
        let drawn = false;
        function follow() {
            if (!drawn) return image.remove();
            drawn = false;
            requestAnimationFrame(follow);
        }
        return {
            naturalWidth: image.naturalWidth || image.videoWidth, naturalHeight: image.naturalHeight || image.videoHeight,
            place(left, top, width, height) {
                drawn = true;
                // Two that meet are one over the other as their bubbles are:
                // the clock stands still while a frame is drawn
                const now = document.timeline.currentTime;
                placed = { now, count: placed.now === now ? placed.count + 1 : 0 };
                Object.assign(image.style, {
                    transform: `translate(${left}px, ${top}px)`, width: `${width}px`, height: `${height}px`, zIndex: placed.count,
                });
                if (image.isConnected) return;
                $("village-moving").append(image);
                requestAnimationFrame(follow);
            },
        };
    }

    /**
     * Above the head of whoever sent it: the picture once it has come, the
     * same the log shows, or the words that name it when it does not.
     */
    async function showPicture(item, said, from) {
        const { film, words } = said.picture;
        const moving = () => behind(said.picture, pictures.get(item));
        const keep = (image) => image && room === from && keepPicture(said.id, said.sender, image, bubble(words));
        const came = await waiting.get(item)();
        keep(came && (film ? await moving() : came.image));
        if (room !== from) return;
        engine.pushBubble(said.sender, bubble(said.text), said.id);
        // Until a GIF has come whole, its bubble has the small one
        if (await came?.whole) keep(await moving());
    }

    function dropLine(item) {
        seen.unobserve(item);
        if (pictures.has(item)) URL.revokeObjectURL(pictures.get(item));
        pictures.delete(item);
        item.remove();
    }

    // --- the videos of the room ---

    let playing = null;     // the video being watched: { item, card, box, left }, its line, its card, what plays it there

    /** The video a line links to, under its words: a card to press, for which nothing was asked of YouTube by this page. */
    function addVideo(item, video) {
        const card = document.createElement("button");
        const still = document.createElement("span");
        const name = document.createElement("span");
        card.type = "button";
        card.className = "village-chat-video";
        still.className = "village-chat-video-still";
        name.className = "village-chat-video-name";
        name.textContent = "YouTube video";
        card.title = "Play it here, from YouTube";
        card.append(still, name);
        card.addEventListener("click", () => watch(item, card, video, name.textContent));
        item.append(card);
        async function ask() {
            seen.unobserve(item);
            const { title, picture, error } = await live?.video(video.id) ?? {};
            if (!item.isConnected || playing?.item === item) return;
            // Nothing to play: the link is all there is. Without an answer
            // the card stays as it is, and plays
            if (error === "unknown") return card.remove();
            name.textContent = oneLine(title, 120) || name.textContent;
            const found = stillOf(picture);
            if (!found) return;
            const image = document.createElement("img");
            const address = URL.createObjectURL(found);
            pictures.set(item, address);
            image.alt = "";
            image.src = address;
            still.append(image);
        }
        let asked = null;
        waiting.set(item, () => asked ??= ask());
        seen.observe(item);
    }

    /** Plays a video in its line, in place of its card, and stops the one before. It goes on when one walks to another map. */
    function watch(item, card, video, title) {
        stopVideo();
        const box = document.createElement("div");
        const bar = document.createElement("p");
        const name = document.createElement("span");
        const close = document.createElement("button");
        const frame = document.createElement("iframe");
        box.className = "village-video";
        frame.title = name.textContent = name.title = title;
        close.type = "button";
        close.title = "Close the video";
        close.setAttribute("aria-label", close.title);
        // The cross of a large picture is the same one
        close.className = "village-bare";
        close.append(document.querySelector(".village-picture-close i").cloneNode(true));
        close.addEventListener("click", () => {
            stopVideo();
            // The keys stay in the line's box when they are there. From the
            // player, or the map, they go back to walking
            if (document.activeElement !== chat.input) canvas.focus({ preventScroll: true });
        });
        frame.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture";
        // YouTube plays nothing for a site that does not say its name. The
        // player may open a tab, and never move this page
        frame.referrerPolicy = "strict-origin-when-cross-origin";
        frame.sandbox = "allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-presentation";
        frame.src = playerOf(video);
        bar.append(name, close);
        box.append(bar, frame);
        card.hidden = true;
        item.append(box);
        item.dataset.playing = "";
        $("village-chat").dataset.playing = video.tall ? "tall" : "wide";
        playing = { item, card, box, left: false };
    }

    function stopVideo() {
        if (!playing) return;
        const { item, card, box, left } = playing;
        playing = null;
        delete $("village-chat").dataset.playing;
        delete item.dataset.playing;
        box.remove();
        card.hidden = false;
        // Its line was of a room one has left
        if (left) dropLine(item);
        drawChat();
    }

    const large = { box: $("village-picture"), image: $("village-picture-image"), name: $("village-picture-name"), note: $("village-picture-note") };
    let opened = null;      // the picture shown large: { address, film }, its address once it came whole, what plays it when it is a film

    /** A picture as it was sent, over the page. `small` stands for it until it comes, or is it already when `whole`. */
    async function openPicture(picture, small, whole) {
        if (opened) return;
        const { mxc, width, height, name, film } = picture;
        const mine = opened = { address: null, film: film ? frameOf(picture) : null };
        const image = mine.film ?? large.image;
        large.image.hidden = film;
        if (film) large.image.after(image);
        else image.alt = name || "Picture";
        large.name.textContent = name;
        large.note.textContent = whole ? "" : "Loading…";
        if (width) {
            const scale = Math.min(1, innerWidth * 0.94 / width, innerHeight * 0.82 / height);
            image.width = Math.max(1, Math.round(width * scale));
            image.height = Math.max(1, Math.round(height * scale));
        }
        if (small) image.src = small;
        large.box.showModal();
        if (whole) return;
        const address = await sentPicture(session, mxc, { whole: true, film });
        if (opened !== mine) return address && URL.revokeObjectURL(address);
        large.note.textContent = address ? "" : "The whole picture did not come.";
        if (address) image.src = mine.address = address;
    }

    large.box.addEventListener("close", () => {
        if (opened?.address) URL.revokeObjectURL(opened.address);
        opened?.film?.remove();
        large.image.hidden = false;
        opened = null;
        for (const name of ["src", "width", "height"]) large.image.removeAttribute(name);
    });
    // A click anywhere closes it, and Escape, which is the browser's own. The
    // keys pressed meanwhile do not walk: the engine listens to the window.
    // It still hears a key let go, or the player would walk on
    large.box.addEventListener("click", () => large.box.close());
    large.box.addEventListener("keydown", (event) => event.stopPropagation());
    // A press on a link or a picture leaves the keys where they are, in the
    // line's box or on the map
    chat.log.addEventListener("mousedown", (event) => {
        if (event.button === 0) event.preventDefault();
    });

    function addLine(said) {
        const item = document.createElement("li");
        const who = document.createElement("b");
        who.textContent = said.name;
        const image = said.picture;
        if (said.emote) item.append("* ");
        item.append(who, " ", wordsOf(image ? image.words : said.text, said.links));
        const video = image ? null : videoOf(said.links);
        if (image) addPicture(item, said);
        if (video) addVideo(item, video);
        if (said.mine) item.dataset.mine = "";
        item.title = said.sender;
        chat.log.append(item);
        while (chat.log.childElementCount > LOG_LINES) dropLine(chat.log.querySelector(":scope > li:not([data-playing])"));
        chat.log.scrollTop = chat.log.scrollHeight;
        return item;
    }

    /** The room of the map one stands on, when it is another than the one open. */
    function openRoom() {
        const entry = live?.info ? rooms[view.mapId] : null;
        if ((room?.id ?? null) === (entry?.room ?? null)) return drawChat();
        room?.watch.stop();
        room = null;
        notice = "";
        for (const item of [...chat.log.children]) {
            if (item !== playing?.item) dropLine(item);
        }
        // The video goes on, without what was said with it in the room left.
        // Its frame is not moved: it would start again
        if (playing) {
            playing.left = true;
            for (const part of [...playing.item.childNodes]) {
                if (part !== playing.box) part.remove();
            }
        }
        // The ghosts were of the room that is left
        ghosts.clear();
        if (entry) {
            const mine = room = { id: entry.room, name: entry.name || "", state: "loading", watch: null };
            mine.watch = watchRoom(session, entry.room, {
                visible: () => document.visibilityState === "visible",
                // Its lines are still heard while another tab or app is in front
                awake: () => !!(speech?.on && speech.ready),
                known: [[member.userId, member.name]],
                on: {
                    lines(list, fresh) {
                        if (room !== mine) return;
                        // Of what came at once the last ones are said aloud
                        // and bring a ghost, not a page of them
                        const last = fresh ? list.slice(-TOGETHER) : [];
                        for (const said of list) {
                            const item = addLine(said);
                            if (!fresh) continue;
                            // Above the head of whoever said it. They stand
                            // on this map, or they wrote from the chat and
                            // come as a ghost
                            const here = said.mine || live?.has(said.sender);
                            if (!here && !last.includes(said)) continue;
                            if (!here) {
                                ghosts.haunt(said.sender, said.name, view.mapId);
                                live?.face(said.sender).then((address) => ghosts.dress(said.sender, address));
                            }
                            if (said.picture) showPicture(item, said, mine);
                            else engine.pushBubble(said.sender, bubble(said.text), said.id);
                        }
                        // Said aloud, the member's own too
                        if (view.speech.offered) {
                            // Nobody talks during the film: what is said is only read
                            if (!film.hush) for (const said of last) speech?.say(said.sender, said.text);
                        }
                        drawChat();
                    },
                    state(name) {
                        if (room !== mine) return;
                        mine.state = name;
                        drawChat();
                    },
                    title(name) {
                        if (room !== mine) return;
                        mine.name = name;
                        drawChat();
                        drawPlace();
                    },
                },
            });
        }
        drawChat();
    }

    chat.form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const text = chat.input.value;
        const target = room;
        const picture = held && !held.sending;
        if (!target || !(picture || text.trim())) return;
        chat.input.value = "";
        notice = "";
        // The line's box keeps the keys, as in Valour: the next line is
        // typed without a click. Escape, or a click on the map, gives them
        // back to walking
        chat.input.focus({ preventScroll: true });
        const sent = await (picture ? sendHeld(target, text) : target.watch.send(text));
        if (sent.ok) {
            live?.said();
        } else if (room === target) {
            if (sent.why !== "stopped") notice = NOT_SENT[sent.why] ?? NOT_SENT.refused;
            if (sent.most) notice = `Not sent: the chat takes pictures of ${Math.floor(sent.most / (1 << 20))} MB at most.`;
            if (!chat.input.value) chat.input.value = text;
        }
        drawChat();
    });
    chat.input.addEventListener("keydown", (event) => {
        if (event.key === "Escape") canvas.focus({ preventScroll: true });
    });
    chat.input.addEventListener("focus", drawPrompt);
    chat.input.addEventListener("blur", drawPrompt);
    // A press on the arrow sends the line and leaves the focus where it is:
    // on a phone the keyboard would close and open again
    $("village-chat-send").addEventListener("mousedown", (event) => event.preventDefault());
    chat.join.addEventListener("click", async () => {
        const target = room;
        if (!target) return;
        chat.join.disabled = true;
        const joined = await target.watch.join();
        chat.join.disabled = false;
        if (!joined && room === target) notice = "The room did not let you in.";
        drawChat();
    });
    // Enter starts a line, from the map
    addEventListener("keydown", (event) => {
        const busy = event.target instanceof Element && event.target.matches("input, textarea, select, button, a, [contenteditable]");
        if (event.key !== "Enter" || busy || chat.form.hidden || event.ctrlKey || event.metaKey || event.altKey) return;
        event.preventDefault();
        chat.input.focus();
    });

    // --- lines said aloud ---

    function drawSpeech() {
        Object.assign(view.speech, { on: !!speech?.on, ready: !!speech?.ready, saying: !!speech?.saying });
        const button = $("village-speech");
        button.setAttribute("aria-pressed", String(view.speech.on));
        button.title = view.speech.on ? "What is written here is read aloud. Click to stop." : "Have what is written here read aloud.";
    }

    function readySpeech(offered) {
        view.speech.offered = !!offered;
        if (!offered || speech) return drawSpeech();
        speech = makeSpeech({ ask: (who, text) => live?.speak(who, text) ?? null, on: { change: drawSpeech } });
        $("village-speech").addEventListener("click", () => speech.turn(!speech.on));
        cosmosVillage.speech = speech;
        drawSpeech();
    }

    // --- the page kept awake, on a phone ---

    if (finger) {
        stay = makeStay({
            about: () => ({
                title: "Cosmos village", artist: placeName(),
                artwork: [{ src: "/branding/village-512.png", sizes: "512x512", type: "image/png" }],
            }),
            on: { change: drawStay, out: () => live?.rest(), back: () => live?.wake() },
        });
    }

    function drawStay() {
        const button = $("village-stay");
        button.setAttribute("aria-pressed", String(!!stay?.on));
        button.title = stay?.on
            ? "You stay in the village, and hear it, while you use another app. Touch to stop."
            : "Stay in the village, and hear it, while you use another app.";
        view.stay = stay && { on: stay.on, awake: stay.awake };
    }

    $("village-stay").addEventListener("click", () => stay?.turn(!stay.on));
    drawStay();
    // Shown again: what was said meanwhile, at once
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") room?.watch.poke();
    });

    // --- the furniture ---

    /** Puts what changed on a map: on the large one, and on the small one. */
    function apply(result) {
        engine.applyBuildResult(result);
        minimap?.changed(result.mapId);
    }

    /** Everything that was changed since the world was built, over whatever is shown. */
    function furnish(maps) {
        for (const result of furniture.all(maps)) apply(result);
        objects.changed();
    }

    function readyPalette() {
        palette = makePalette({
            engine, scene, canvas, finger,
            where: () => ({ id: view.mapId, outdoors: maps.get(view.mapId)?.mapKind === "Outdoor" }),
            has: furniture.has,
            ask: (question) => live?.furnish(question) ?? Promise.resolve({ error: "unreachable" }),
            // On the parcel one has, while it has none
            houses: () => (parcels.mine && !houses.on(parcels.mine.id) && maps.get(view.mapId)?.mapKind === "Outdoor" ? houses.looks : []),
            isHouse: (id) => houses.plotOf(id) !== null,
            build: (house) => live?.build(house) ?? Promise.resolve({ error: "unreachable" }),
            paint: {
                grounds: paint.grounds, wall: paint.wall,
                may: () => !!live?.info?.paint && paintAreas(maps.get(view.mapId), "Paint").length > 0,
                ask: (stroke) => live?.paint(stroke) ?? Promise.resolve({ error: "unreachable" }),
            },
            on: {
                change() {
                    Object.assign(view.build, { open: palette.opened, tool: palette.opened ? palette.tool : null, item: palette.item });
                    // The panel has the engine now: nothing else is in hand
                    if (palette.opened) {
                        objects.close();
                        meeting?.close();
                        objects.letGo();
                        bag?.close();
                        body?.close();
                    }
                    offerThings();
                    drawPlace();
                },
            },
        });
    }

    // --- the arcade cabinets ---

    const arcade = makeArcade({
        canvas,
        say: (words) => objects.say(words),
        on: {
            change() {
                view.arcade = arcade.state;
            },
        },
    });

    // --- a piece one clicks on ---

    function readyObjects() {
        objects = makeObjects({
            engine, scene, canvas, furniture, finger,
            who: () => me?.userId,
            where: () => ({ map: view.mapId, x: view.x, y: view.y }),
            kept(map, piece) {
                if (piece.rooted) return "rooted";
                if (maps.get(map)?.closed) return "closed";
                const plot = houses.plotOfRoom(map);
                if (plot) return { mine: null, theirs: "home", free: "empty" }[parcels.state(plot)] ?? null;
                return parcels.kept(map, piece) ? "parcel" : null;
            },
            server: () => (view.build.offered ? live : null),
            deed: (piece) => bag?.at(piece) ?? null,
            on: {
                act(piece, act) {
                    showUse(me.userId, act);
                    if (arcade.is(piece)) arcade.play(piece);
                },
                change() {
                    view.object = objects?.state ?? null;
                },
            },
        });
    }

    // --- what one carries ---

    function readyBag() {
        bag = makeBag({
            canvas, room: scene.items?.room ?? 0,
            where: () => ({ map: view.mapId, x: view.x, y: view.y }),
            ask: (change) => live?.item(change) ?? Promise.resolve({ error: "unreachable" }),
            // A thing that lies there takes a tile, as a member does
            walk: (map, find, then) => objects.walk(map, () => {
                const heap = find();
                return heap && { ...heap, width: 1, height: 1 };
            }, items.REACH, then),
            say: (words) => objects.say(words),
            free: () => !palette.opened && !objects.carrying && !large.box.open && !arcade.open,
            finger,
            pieces: () => furniture.of(view.mapId),
            wait: () => acts.untilShown(me?.userId),
            on: {
                feels({ fast = 0, small = 0 }) {
                    hasten(fast);
                    items.shrink(me?.userId, small);
                },
                open() {
                    palette.close();
                    objects.close();
                    body?.close();
                },
                change() {
                    view.bag = bag?.state ?? null;
                    drawPanels();
                },
            },
        });
        // The engine has decoded it already: this is the same address
        const address = scene.buildCatalogImageUrl;
        if (address) resolveVillagePreviewImages([address]).then(async (found) => {
            const image = new Image();
            image.src = found[address];
            await image.decode();
            items.showThings(image);
            animals.showAnimals(image);
            bag.draw();
            body.draw();
        }).catch(() => {});
    }

    /** The bag or what one is: one at a time, where the card of a place is. */
    function drawPanels() {
        $("village-canvas").parentElement.toggleAttribute("data-bag", !!bag?.opened || !!body?.opened);
        if (bag) drawPlace();
    }

    // --- how one is ---

    function readyBody() {
        body = makeBody({
            on: {
                open() {
                    palette.close();
                    objects.close();
                    bag?.close();
                },
                change() {
                    view.body = body?.state ?? null;
                    drawPanels();
                },
                empty(is) {
                    starve(is);
                    if (is) objects.say("Your stomach is empty: no sprint, and you lose hearts as you go. With none left you are a ghost.");
                },
                ghost(is) {
                    ghosts.become(me?.userId, is, is ? 0 : acts.untilEaten(me?.userId));
                    if (is) objects.say("You have no heart left: you are a ghost until you eat something.");
                },
            },
        });
    }

    /** Somebody got better at something: it is said over their head. */
    function showLevel({ id, skill, level }) {
        const name = skillName(skill);
        if (name && placeOf(id)) acts.rise(id, `${name} level ${level}`);
    }

    // --- the animals ---

    function readyMeeting() {
        meeting = makeMeeting({
            canvas,
            where: () => ({ map: view.mapId, x: view.x, y: view.y }),
            may: () => view.live === "live" && !!live?.info?.animals,
            has: (key) => !!bag && (bag.state.on.hand === key || key in bag.state.bag),
            held: () => bag?.state.on.hand ?? null,
            hold: async (key) => !(await live?.item({ map: view.mapId, do: "wear", key }))?.error,
            named: (key) => items.kindOf(key)?.name ?? key,
            ask: (change) => live?.animal(change) ?? Promise.resolve({ error: "unreachable" }),
            walk: (map, find, reach, then) => objects.walk(map, find, reach, then),
            say: (words) => objects.say(words),
            gained: (got) => items.sayGained(Object.entries(got).map(([key, many]) => `+${many} ${items.kindOf(key)?.name ?? key}`).join(", ")),
        });
    }

    /** Somebody did something with an animal: it is seen, and read when it answers. */
    function showTended(deed) {
        const one = animals.animalOf(deed.animal), seen = one && animals.look(one), who = placeOf(deed.id);
        animals.tendedAnimal(deed);
        if (!seen || one.map !== view.mapId) return;
        const near = [seen.x, seen.y].map((value) => Math.round(value * 4) / 4);
        if (deed.key && who) items.fly({ map: one.map, id: null, key: deed.key, from: [who.x, who.y], to: near, ms: 260 });
        if (!deed.says) return;
        const speaker = voices.speakerOf(one.id);
        voices.speak(speaker, one.map, () => {
            const there = animals.look(one);
            // Over all of its picture: some are taller than others
            return there && { x: there.x, y: Math.min(there.y - there.high, animals.topOf(there) - 0.1) };
        });
        engine.pushBubble(speaker, deed.says, "tended-" + ++uses);
    }

    /** What the player is told of what is at hand: they pick it up by a key, or by a finger on it. */
    function offerThings() {
        const may = view.live === "live" && !!live?.info?.items;
        bag?.offer(may);
        body?.offer(may && !!live.info.body);
        items.offerThings(may && !palette.opened ? (finger ? "" : "E") : null);
    }

    /** What the live server says the player carries, and has on. */
    function tellBag(mine) {
        items.dress(me?.userId, mine?.on);
        bag.tell(mine);
        look();
    }

    /** With binoculars in the hand one sees farther outdoors, and as before once they are put away. */
    function look() {
        const far = items.wornBy(me?.userId).hand === scene.items?.far && maps.get(view.mapId)?.mapKind === "Outdoor";
        const was = items.leastZoom(), zoom = engine.targetZoom();
        items.lookFar(far);
        const least = items.leastZoom();
        if (least < was) {
            if (zoom >= was) nearer = zoom;
            engine.zoomTo(least);
        } else if (zoom < least) {
            engine.zoomTo(nearer);
        }
    }

    /** Where a member of the map is, and the way they look: the player too. Null for one who is not there. */
    function placeOf(userId) {
        if (userId === me?.userId) return { map: view.mapId, x: view.x, y: view.y, f: view.facing };
        const there = live?.people.find((person) => person.userId === userId);
        return there ? { map: view.mapId, x: there.x, y: there.y, f: there.facing } : null;
    }

    /** Somebody does something with a thing: it is seen (acts.js). */
    function showDeed({ id, do: deed, key, piece, to, got }) {
        const at = placeOf(id);
        if (at) acts.act({ id, do: deed, key, ...at, to: to ?? [], got, piece: piece ? furniture.piece(at.map, piece) : null });
    }

    /** Something was picked up or laid down, by somebody or by itself. */
    function tellLying(change) {
        const who = change.by && change.map === view.mapId ? placeOf(change.by) : null;
        items.lie(change, who && [who.x, who.y]);
    }

    /** Above their head, as the emotes of the room are written. Nothing for a piece whose own words are enough. */
    function showUse(userId, act) {
        if (act.said) engine.pushBubble(userId, "* " + act.said, "use-" + ++uses);
    }

    /** The others who sit are drawn on their seat. */
    function seatOthers(list) {
        seats.only([me?.userId, ...list.map((person) => person.userId)]);
        for (const { userId, seat } of list) seats.seat(userId, seat && objects.placeOf(view.mapId, ...seat));
    }

    /** And they are drawn with what they have on. */
    function dressOthers(list) {
        const here = [me?.userId, ...list.map((person) => person.userId)];
        items.onlyDressed(here);
        acts.onlyActing(here);
        ghosts.onlyHaunted(here);
        for (const { userId, worn, small, ghost } of list) {
            ghosts.become(userId, ghost, ghost ? 0 : acts.untilEaten(userId));
            items.dress(userId, worn);
            items.shrink(userId, Math.max(0, small - performance.now()) / 1000);
        }
    }

    /** Whether the member may furnish: anyone the live server knows, where it can keep what they do. In a house, whoever lives there; in the dungeon of the castle, nobody. */
    function offerPalette() {
        view.build.offered = view.live === "live" && !!live?.info?.furniture;
        const theirs = (mapId) => {
            const plot = houses.plotOfRoom(mapId);
            return !maps.get(mapId)?.closed && (!plot || parcels.state(plot) === "mine");
        };
        // The engine lets a piece be put anywhere on a map one may edit
        for (const map of maps.values()) map.canEdit = (view.build.offered || palette.opened) && theirs(map.id);
        if (!theirs(view.mapId)) palette.close();
        palette.offer(view.build.offered && theirs(view.mapId));
        // Another tab has the village now. A connection that only dropped
        // comes back, and the panel stays for it
        if (view.live === "elsewhere" || view.live === "refused") {
            palette.close();
            objects.drop();
        }
        offerThings();
        // What the box offers is the server's to do
        objects.close();
        offerPaint();
    }

    // --- the others ---

    /** A member, and the engine running: the village is no longer walked alone. */
    function together() {
        const address = new URL("live", import.meta.url);
        address.protocol = address.protocol === "https:" ? "wss:" : "ws:";
        view.live = "connecting";
        stay?.begin();
        live = goLive(session, {
            address: address.href,
            start: { map: view.mapId, x: view.x, y: view.y, f: view.facing },
            on: {
                welcome(info) {
                    // Whether they manage is said again after each welcome
                    view.manager = false;
                    rooms = info.rooms;
                    readySpeech(info.speech);
                    if (info.furniture) furnish(info.furniture);
                    tellParcels(info.parcels);
                    tellHouses(info.houses);
                    tellPaint(info.paint);
                    music.tell(info.music);
                    film.tell(info.film);
                    if (info.items) {
                        items.lieAll(info.items.lying);
                        items.growAll(info.items.soil);
                    }
                    animals.tellAnimals(info.animals);
                    items.showBuried(info.items?.buried);
                    tellBag(info.items);
                    body.tell(info.body);
                    openRoom();
                    drawPlace();
                },
                furniture(change) {
                    const result = furniture.change(change);
                    if (result) apply(result);
                    objects.changed();
                },
                parcels: tellParcels,
                houses: tellHouses,
                painted(change) {
                    engine.rollbackBuildPreview();
                    const mapId = paint.change(change);
                    if (mapId) layPaint([mapId]);
                },
                music: music.tell,
                film: film.tell,
                lying: tellLying,
                bag: tellBag,
                body: (mine) => body.tell(mine),
                level: showLevel,
                animals: animals.tellAnimals,
                tended: showTended,
                soil: items.grow,
                buried: items.showBuried,
                thrown(flight) {
                    items.fly(flight);
                    if (flight.by) showDeed({ id: flight.by, do: "throw", key: flight.key, to: [flight.to] });
                },
                did: showDeed,
                done: (userId, got) => acts.endAct(userId, got),
                tells(userId, text) {
                    showDeed({ id: userId, do: "read", key: "book" });
                    voices.recite(userId, text);
                    engine.pushBubble(userId, text, "reads-" + ++uses);
                },
                stand: () => objects.stood(),
                used(userId, id) {
                    const piece = furniture.piece(view.mapId, id);
                    const act = piece && scene.buildCatalog.find((item) => item.key === piece.definitionKey)?.act;
                    if (act && live?.has(userId)) showUse(userId, act);
                },
                says(map, id, text, who) {
                    const kind = scene.buildCatalog.find((item) => item.key === furniture.piece(map, id)?.definitionKey);
                    if (!kind || map !== view.mapId) return;
                    const speaker = voices.speakerOf(id);
                    voices.speak(speaker, map, () => {
                        const piece = furniture.piece(map, id);
                        return piece && voices.mouthOf(piece, kind.height);
                    });
                    engine.pushBubble(speaker, text, "says-" + ++uses);
                    // The old tree is heard as whoever writes in the room is
                    if (who && view.speech.offered && !film.hush) speech?.say(who, text);
                },
                manager() {
                    view.manager = true;
                    film.draw();
                    offerPaint();
                    drawPlace();
                },
                rooms(list) {
                    // Those who stand in that house change room with it
                    rooms = list;
                    openRoom();
                    drawPlace();
                },
                people(list, indoors) {
                    // Whoever walked onto the map is no longer a ghost on it
                    for (const person of list) ghosts.leave(person.userId);
                    engine.setPresences(list);
                    minimap.people(list, indoors);
                    seatOthers(list);
                    dressOthers(list);
                    view.people = list.length;
                    drawMap();
                },
                here() {
                    objects.again();
                },
                said() {
                    room?.watch.poke();
                },
                state(name) {
                    view.live = name;
                    // The village moved to another tab, or the server does
                    // not know the member: the music ends. A connection that
                    // dropped comes back, and the music goes on meanwhile
                    if (name === "elsewhere" || name === "refused") {
                        music.leave();
                        film.leave();
                        stay?.end();
                    }
                    if (name !== "live") view.manager = false;
                    // A parcel is claimed from its card, while there is
                    // somebody to ask
                    drawPlace();
                    offerPalette();
                    music.draw();
                    film.draw();
                    openRoom();
                    drawMap();
                },
            },
        });
        cosmosVillage.live = live;
        drawChat();
    }

    // The engine's calls. Each name is the one Valour's component answers to;
    // that of the parcels is missing because nothing here turns its tool on.
    const calls = {
        OnZoomChanged(percent) {
            if (view.zoom !== null && view.zoom !== percent) objects?.close();
            view.zoom = percent;
            $("village-zoom-reset").textContent = percent + "%";
        },
        // The player walked through a door. Answering false sends them back
        OnMapChanged(mapId, x, y) {
            // The house was taken down while they walked in
            if (!houses.open(mapId)) return false;
            Object.assign(view, { mapId, x, y, people: 0 });
            palette?.close();
            objects?.drop();
            objects?.moved();
            if (palette && objects) offerPalette();
            if (bag) {
                bag.draw();
                look();
            }
            drawMap();
            minimap?.moved();
            live?.at(mapId, x, y, view.facing);
            openRoom();
            music.moved();
            film.moved();
            meeting?.close();
            return true;
        },
        OnLocalMoved(x, y, facing, buildingId, mapId) {
            Object.assign(view, { x, y, facing, mapId });
            live?.at(mapId, x, y, facing);
            minimap?.moved();
            objects?.moved();
            bag?.moved();
            meeting?.close();
        },
        // A click outside build mode: the piece it is on, or null. The place
        // of the click on the canvas, then on the map in tiles, `size` pixels each
        OnObjectSelected(objectId, mapId, left, top, x, y, size) {
            meeting?.close();
            // What lies there comes first: it is small, and whatever it lies on is not
            const heap = items.heapAt(mapId, x, y);
            const animal = heap || objects?.carrying || palette?.opened ? null : animals.animalAt(mapId, x, y);
            if (animal) {
                engine.setSelection(null, null);
                Object.assign(view, { building: null, plot: null });
                objects?.select(null, mapId, { left, top, x, y, size });
                drawPlace();
                return meeting?.select(animal.id, { left, top, size });
            }
            if (heap && !objects?.carrying) {
                engine.setSelection(null, null);
                Object.assign(view, { building: null, plot: null });
                objects?.select(null, mapId, { left, top, x, y, size });
                drawPlace();
                if (bag?.state.offered) bag.fetch(mapId, heap);
                else if (view.account?.state === "guest") objects?.say("Sign in to the chat to pick things up.");
                return;
            }
            // A sign stands before its parcel: a click on it is for that one
            const signed = objectId === null && view.building === null && view.plot === null ? parcels.signAt(mapId, x, y) : null;
            if (signed !== null) {
                engine.setSelection(null, signed);
                calls.OnPlotSelected(signed, mapId);
            }
            objects?.select(objectId, mapId, { left, top, x, y, size });
        },
        OnBuildingSelected(buildingId, mapId) {
            if (view.building !== buildingId) Object.assign(parcel, { note: "", sure: null });
            view.building = buildingId;
            if (buildingId !== null) bag?.close();
            drawPlace();
        },
        OnPlotSelected(plotId, mapId) {
            if (view.plot !== plotId) Object.assign(parcel, { note: "", sure: null });
            view.plot = plotId;
            if (plotId !== null) bag?.close();
            drawPlace();
        },
        // In build mode: a tile, with the piece on it or the one in hand
        OnBuildTileSelected(x, y, objectId) {
            return objects?.carrying ? objects.put(x, y) : palette?.chosen(x, y, objectId);
        },
        // A stroke of the ground, or of walls: its tiles, and which
        OnBuildTerrainStrokeSelected: (tiles, key) => palette?.painted(tiles, key),
        OnBuildWallStrokeSelected: (tiles, key) => palette?.painted(tiles, key),
    };
    const host = {
        async invokeMethodAsync(name, ...args) {
            view.calls.push(name);
            if (view.calls.length > 200) view.calls.shift();
            if (!calls[name]) {
                console.warn("village: the engine called " + name + ", which nothing answers here");
                return false;
            }
            return calls[name](...args);
        },
    };

    $("village-title").textContent = scene.title;
    const me = scene.characters.find((character) => character.isLocalPlayer);
    Object.assign(view, { mapId: scene.startingMapId, x: me?.x ?? null, y: me?.y ?? null });
    drawMap();
    // What a test reads; the engine joins it once it runs
    const cosmosVillage = globalThis.cosmosVillage = { engine: null, scene, view, ghosts, music, film, stay, items, acts, animals };

    // The scene as built has a guest for player. A member takes their own
    // id, name and picture: the engine reads all three from `me` each time
    // it draws, so they can come once it runs
    function become(who) {
        view.account = { state: who.state, userId: who.userId ?? null, name: who.name ?? null, avatar: false };
        showAccount(who, !!session?.own);
        // Over for good: the page to sign in would say one still is
        if (who.state === "refused" && session.own) forgetSession();
        drawChat();
        if (who.state !== "member" || !me) {
            film.begin();
            return music.begin();
        }
        Object.assign(me, { userId: who.userId, name: who.name });
        scene.localMemberId = who.userId;
        who.avatar.then((address) => {
            if (!address) return;
            me.avatarUrl = address;
            minimap?.moved();
            view.account.avatar = true;
        });
        member = who;
        if (engine) together();
    }
    // The homeserver has answered before the world is read, as a rule, and
    // the player starts as themselves. A slow one does not hold the village
    // up: they start as a guest and change when it answers
    const early = await Promise.race([asked, new Promise((resolve) => setTimeout(resolve, ACCOUNT_WAIT_MS, null))]);
    if (early) become(early);
    else asked.then(become);

    // Whether the engine draws its resting joystick: where the page is
    // steered with a finger (above). Not a count of touch points, which the
    // engine asked upstream (build.py takes that out): LibreWolf answers five
    // on a desktop. A real touch turns the joystick on in any case
    engine = cosmosVillage.engine = init("village-canvas", host, scene, finger);
    minimap = makeMinimap({
        engine, village: canvas,
        where: () => ({ map: maps.get(view.mapId) ?? null, name: placeName() }),
        player: () => ({ x: view.x, y: view.y, avatarUrl: me?.avatarUrl }),
        on: {
            change() {
                view.minimap = minimap?.state ?? null;
            },
        },
    });
    cosmosVillage.minimap = minimap;
    readyPalette();
    readyObjects();
    readyBag();
    readyBody();
    readyMeeting();
    changedFurniture.then((said) => {
        // Not over what the live server told since, which is newer
        if (live?.info) return;
        if (said?.maps) furnish(said.maps);
        if (Array.isArray(said?.taken)) tellParcels(Object.fromEntries(said.taken.map((id) => [id, ""])));
        if (said?.houses) tellHouses(said.houses);
        if (said?.paint) tellPaint(said.paint);
        if (said?.lying) items.lieAll(said.lying);
        if (said?.soil) items.growAll(said.soil);
        animals.tellAnimals(said?.animals);
    });
    if (member) together();

    $("village-zoom-in").addEventListener("click", () => engine.zoomIn());
    $("village-zoom-out").addEventListener("click", () => engine.zoomOut());
    $("village-zoom-reset").addEventListener("click", () => engine.resetZoom());
    $("village-place-enter").addEventListener("click", async () => {
        const building = find(view.mapId, "buildings", view.building);
        if (building?.interiorMapId) await engine.setMap(building.interiorMapId);
    });
    // Keys go to the engine through the window, but a click on a button
    // leaves the focus on it, where Space and Enter would press it again.
    // Not those of the line to write: the focus stays in its box. Nor the one
    // of a large picture, which gives it back to where it was
    for (const button of document.querySelectorAll("button[type=button]:not(dialog *, .village-chat-held *)")) {
        button.addEventListener("click", () => canvas.focus({ preventScroll: true }));
    }
    canvas.focus({ preventScroll: true });
}

// Apart from the village itself: one that did not start may be what a newer
// one repairs
watchBuild(document.documentElement.dataset.build, (newer) => {
    $("village-update").hidden = !newer;
});
$("village-update-reload").addEventListener("click", () => location.reload());
$("village-update-later").addEventListener("click", () => {
    $("village-update").hidden = true;
});

start().catch((error) => {
    console.error("village:", error);
    show(error.message || "The village did not start.");
});
