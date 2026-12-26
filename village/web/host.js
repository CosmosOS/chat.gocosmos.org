/*
 * What stands around Valour's village engine in place of Valour.
 *
 * The engine (engine/village.js) draws the world and moves the player. It
 * asks for three things: a canvas, a scene, and an object it calls back with
 * `invokeMethodAsync(name, ...arguments)`. In Valour that object is a Blazor
 * component, which then talks to Valour's servers. Here it is `host` below,
 * and for now it talks to nobody: one player, alone in the bundled world.
 * Who that player is comes from the chat (account.js).
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { init } from "./engine/village.js";
import { ACCOUNTS_KEY, CHAT, identify, readSession } from "./account.js";

const $ = (id) => document.getElementById(id);

// How long the village waits for the homeserver before it starts without it
const ACCOUNT_WAIT_MS = 1500;

// What the page shows, and what a test can read. Never the token
const view = { mapId: null, x: null, y: null, facing: 0, zoom: null, building: null, plot: null, account: null, calls: [] };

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

/** Who the player is, beside the zoom: a member's name, or the way to the chat. */
function showAccount(who) {
    const box = $("village-account");
    const member = who.state === "member";
    const [words, why] = member ? [who.name, who.userId] : GUEST[who.state];
    const text = document.createElement(member || who.state === "unreachable" ? "span" : "a");
    text.textContent = words;
    if (text.localName === "a") text.href = CHAT;
    box.replaceChildren(text);
    box.title = why;
    box.dataset.state = who.state;
    box.hidden = false;
}

async function start() {
    // Asked now, beside the world: who the chat says the player is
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
        if ((event.key === ACCOUNTS_KEY || event.key === null) && changed()) location.reload();
    });
    addEventListener("pageshow", (event) => {
        if (event.persisted && changed()) location.reload();
    });

    const response = await fetch(new URL("scene.json", import.meta.url), { cache: "no-cache" });
    if (!response.ok) throw new Error("The world did not load (" + response.status + ").");
    const scene = await response.json();
    // The scene names its pictures from this directory. The engine is given
    // full addresses, the same ones it works out for the tileset's picture
    // (build.py, third rule), so the atlas is asked for once
    for (const wallSet of scene.buildWallSets ?? []) {
        if (wallSet.imageUrl) wallSet.imageUrl = new URL(wallSet.imageUrl, import.meta.url).href;
    }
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
    const maps = new Map(scene.maps.map((map) => [map.id, map]));
    const find = (mapId, list, id) => (maps.get(mapId)?.[list] ?? []).find((item) => item.id === id) ?? null;

    function drawPlace() {
        const building = find(view.mapId, "buildings", view.building);
        const plot = find(view.mapId, "plots", view.plot);
        const place = building ?? plot;
        $("village-place").hidden = !place;
        if (!place) return;
        $("village-place-name").textContent = place.name;
        $("village-place-hint").textContent = building ? building.hint : (plot.forSale ? "This parcel is free to claim." : "");
        $("village-place-hint").hidden = !$("village-place-hint").textContent;
        $("village-place-enter").hidden = !(building && building.interiorMapId);
    }

    // The engine's calls. Each name is the one Valour's component answers to;
    // those of the building tools are missing because nothing here turns
    // them on (the scene says the player may edit nothing).
    const calls = {
        OnZoomChanged(percent) {
            view.zoom = percent;
            $("village-zoom-reset").textContent = percent + "%";
        },
        // The player walked through a door. Answering false sends them back:
        // that is where a server will refuse a map
        OnMapChanged(mapId, x, y) {
            Object.assign(view, { mapId, x, y });
            $("village-map").textContent = maps.get(mapId)?.name ?? "";
            return true;
        },
        OnLocalMoved(x, y, facing, buildingId, mapId) {
            Object.assign(view, { x, y, facing, mapId });
        },
        OnBuildingSelected(buildingId, mapId) {
            view.building = buildingId;
            drawPlace();
        },
        OnPlotSelected(plotId, mapId) {
            view.plot = plotId;
            drawPlace();
        },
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
    $("village-map").textContent = maps.get(view.mapId)?.name ?? "";

    // The scene as built has a guest for player. A member takes their own
    // id, name and picture: the engine reads all three from `me` each time
    // it draws, so they can come once it runs
    function become(who) {
        view.account = { state: who.state, userId: who.userId ?? null, name: who.name ?? null, avatar: false };
        showAccount(who);
        if (who.state !== "member" || !me) return;
        Object.assign(me, { userId: who.userId, name: who.name });
        scene.localMemberId = who.userId;
        who.avatar.then((address) => {
            if (!address) return;
            me.avatarUrl = address;
            view.account.avatar = true;
        });
    }
    // The homeserver has answered before the world is read, as a rule, and
    // the player starts as themselves. A slow one does not hold the village
    // up: they start as a guest and change when it answers
    const early = await Promise.race([asked, new Promise((resolve) => setTimeout(resolve, ACCOUNT_WAIT_MS, null))]);
    if (early) become(early);
    else asked.then(become);

    // Whether the engine draws its resting joystick: on a phone, or where the
    // main pointer is a finger, the test village.css uses for its hint. Not
    // a count of touch points, which the engine asked upstream (build.py
    // takes that out): LibreWolf answers five on a desktop. A real touch
    // turns the joystick on in any case
    const phone = navigator.userAgentData?.mobile ?? /Android|iPhone|iPad|iPod/.test(navigator.userAgent);
    const touch = phone || matchMedia("(hover: none) and (pointer: coarse)").matches;
    const engine = init("village-canvas", host, scene, touch);

    $("village-zoom-in").addEventListener("click", () => engine.zoomIn());
    $("village-zoom-out").addEventListener("click", () => engine.zoomOut());
    $("village-zoom-reset").addEventListener("click", () => engine.resetZoom());
    $("village-place-enter").addEventListener("click", async () => {
        const building = find(view.mapId, "buildings", view.building);
        if (building?.interiorMapId) await engine.setMap(building.interiorMapId);
    });
    // Keys go to the engine through the window, but a click on a button
    // leaves the focus on it, where Space and Enter would press it again
    for (const button of document.querySelectorAll("button")) {
        button.addEventListener("click", () => $("village-canvas").focus({ preventScroll: true }));
    }
    $("village-canvas").focus({ preventScroll: true });

    globalThis.cosmosVillage = { engine, scene, view };
}

start().catch((error) => {
    console.error("village:", error);
    show(error.message || "The village did not start.");
});
