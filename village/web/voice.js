/*
 * Voice: the call of the map one stands on, heard as far as one stands.
 *
 * Each map has a call on LiveKit, the media server of the chat's voice rooms
 * (livekit/README.md). A member who joins gets a token for the call of the
 * map they are on from the village's live server (live.py), which hands one
 * out for that map only and takes them out of the call when they leave it.
 *
 * What makes it the voice of a village is Valour's engine, untouched: it is
 * told who is in the call (`setVoicePeers`), finds each one's sound by the
 * id of its <audio> element, and plays it from where that member stands:
 * whole within two tiles, fading to nothing at sixteen, to the left or the
 * right as they are. This file is the call layer the engine expects: it
 * connects, sends the microphone, and keeps one <audio> element per member
 * heard.
 *
 * LiveKit's client is loaded when a member first joins a call, never before:
 * a page nobody talks on asks for nothing.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { getCallAudioElementId } from "./engine/VillageTileRendering.js";

const ANSWER_MS = 12000;    // a token, or a connection, that does not come
const AGAIN_MS = 1500;      // after a call that ended by itself

const WHY = {
    off: "Voice is not set up on this server.",
    lost: "The village does not know where you are yet. Take a step and try again.",
    unreachable: "The voice server does not answer.",
    "slow down": "Too many tries. Wait a moment.",
};

/**
 * The voice of one page.
 *
 *   engine    the village engine (setVoicePeers, resumeSpatialAudio)
 *   holder    the element the <audio> elements are kept in
 *   client    the address of LiveKit's client module
 *   ask()     asks the live server for a token: its answer is given to answer().
 *             False when the server is not there to be asked
 *   where()   the map the player stands on
 *   on.state(name, why)    off, starting, on, failed (with why, to show)
 *   on.people(count)       how many are in the call, the member included
 *   on.mic(live, why)      whether the microphone is sent; why not: "muted", "blocked", "none"
 *   on.speaking(ids)       who is talking now
 *
 * Returns { join(), leave(), mute(flag), answer(message), follow(mapId), offline(), wanted, muted }.
 */
export function makeVoice({ engine, holder, client, ask, where, on = {} }) {
    const heard = new Map();    // user id -> their <audio> element
    let kit = null;             // LiveKit's module, once loaded
    let room = null;            // the call one is in, or connecting to
    let callMap = null;
    let wanted = false;
    let muted = false;
    let timer = null;
    let state = "off";
    let talking = [];           // ids of those talking now, as last said
    let asked = false;          // a token was asked for, and its answer has not come
    let stale = false;          // the live server went away since the call started: it knows nothing of it

    function tell(next, why = "") {
        state = next;
        on.state?.(next, why);
    }

    function peers() {
        engine.setVoicePeers([...heard.keys()].map((id) => ({ userId: id, peerId: id })));
    }

    function drop(id) {
        const element = heard.get(id);
        if (!element) return;
        heard.delete(id);
        element.srcObject = null;
        element.remove();
        peers();
    }

    function count() {
        if (room) on.people?.(room.remoteParticipants.size + 1);
    }

    function speak(ids) {
        talking = ids;
        on.speaking?.(talking);
    }

    /** Out of the call one is in, if any. The wish to be in one stays. */
    async function hangUp() {
        const left = room;
        room = null;
        callMap = null;
        for (const id of [...heard.keys()]) drop(id);
        speak([]);
        if (left) {
            try {
                await left.disconnect();
            } catch {
                // Already gone
            }
        }
    }

    function fail(why) {
        clearTimeout(timer);
        wanted = false;
        hangUp();
        tell("failed", why);
    }

    function request() {
        clearTimeout(timer);
        tell("starting");
        asked = ask() !== false;
        // Nobody to ask for now: follow() asks again once the server is back
        if (!asked) return;
        timer = setTimeout(() => {
            if (wanted && state === "starting") fail("The call did not start.");
        }, ANSWER_MS);
    }

    async function microphone(call) {
        try {
            await call.localParticipant.setMicrophoneEnabled(!muted);
            if (room === call) on.mic?.(!muted, muted ? "muted" : "");
        } catch (error) {
            // Heard all the same: one can listen without a microphone
            if (room === call) on.mic?.(false, error?.name === "NotFoundError" ? "none" : "blocked");
        }
    }

    /** The live server's answer to ask(): a token for the call of a map, or why not. */
    async function answer(message) {
        asked = false;
        if (!wanted || !kit) return;
        if (message.error || typeof message.token !== "string" || typeof message.url !== "string") {
            return fail(WHY[message.error] ?? "The call did not start.");
        }
        // A token asked for on one side of a door and answered on the other
        // is for the map just left: ask again, from here
        if (message.map !== where()) return request();
        await hangUp();
        if (!wanted) return;
        const { Room, RoomEvent, Track } = kit;
        // Sound comes out of the <audio> elements kept here, which the engine
        // then takes over one by one; nothing of video is asked for
        const call = new Room({ adaptiveStream: false, dynacast: false, webAudioMix: false });
        room = call;
        callMap = message.map ?? null;
        call.on(RoomEvent.TrackSubscribed, (track, publication, participant) => {
            if (room !== call || track.kind !== Track.Kind.Audio) return;
            drop(participant.identity);
            const element = track.attach();
            // The id the engine looks for: it plays this member's sound from
            // where they stand, and mutes the element once it does
            element.id = getCallAudioElementId(participant.identity);
            holder.append(element);
            heard.set(participant.identity, element);
            peers();
        });
        call.on(RoomEvent.TrackUnsubscribed, (track, publication, participant) => {
            if (room === call && track.kind === Track.Kind.Audio) drop(participant.identity);
        });
        call.on(RoomEvent.ParticipantConnected, () => room === call && count());
        call.on(RoomEvent.ParticipantDisconnected, (participant) => {
            if (room !== call) return;
            drop(participant.identity);
            count();
            // Who leaves mid-sentence is not said to have stopped talking
            if (talking.includes(participant.identity)) speak(talking.filter((id) => id !== participant.identity));
        });
        call.on(RoomEvent.ActiveSpeakersChanged, (speakers) => {
            if (room !== call) return;
            // LiveKit's list keeps whoever left while talking, and hands
            // them out again at each change: only those still in the call
            const here = (id) => id === call.localParticipant.identity || call.remoteParticipants.has(id);
            speak(speakers.map((speaker) => speaker.identity).filter(here));
        });
        call.on(RoomEvent.Disconnected, () => {
            if (room !== call) return;
            // Ended from the other side: the server took the member out of
            // a map they left, or the call broke. follow() asks for the new
            // map's call; if nothing does, this asks once more
            hangUp();
            if (!wanted) return;
            tell("starting");
            clearTimeout(timer);
            timer = setTimeout(() => wanted && !room && !asked && request(), AGAIN_MS);
        });
        try {
            await call.connect(message.url, message.token);
        } catch {
            if (room === call) fail("The call did not connect.");
            return;
        }
        if (room !== call) {
            call.disconnect();
            return;
        }
        clearTimeout(timer);
        tell("on");
        count();
        await microphone(call);
    }

    return {
        answer,
        /** Joins the call of the map one stands on. Must come from a click: the browser asks for the microphone. */
        async join() {
            if (wanted) return;
            wanted = true;
            stale = false;
            tell("starting");
            engine.resumeSpatialAudio?.();
            try {
                kit ??= await import(client);
            } catch {
                return fail("The voice client did not load.");
            }
            if (wanted) request();
        },
        leave() {
            clearTimeout(timer);
            wanted = false;
            asked = false;
            hangUp();
            tell("off");
        },
        /**
         * The live server is gone for now (a restart, a network that dropped).
         * A call one is in goes on, as it is LiveKit's; a token asked for
         * will not come. follow() takes it up again once the server is back.
         */
        offline() {
            if (!wanted) return;
            clearTimeout(timer);
            asked = false;
            stale = true;
            if (!room) tell("starting");
        },
        mute(flag) {
            muted = !!flag;
            if (room && state === "on") microphone(room);
        },
        /** The live server has the member on that map: the call follows. */
        follow(mapId) {
            if (!wanted) return;
            // In that map's call already, and the server knows it
            if (room && mapId === callMap && !stale) return;
            // A token already on its way is looked at when it comes (answer)
            if (asked) return;
            stale = false;
            hangUp();
            request();
        },
        get wanted() { return wanted; },
        get muted() { return muted; },
        get state() { return state; },
        get heard() { return [...heard.keys()]; },
    };
}
