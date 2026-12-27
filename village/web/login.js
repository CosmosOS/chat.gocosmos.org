/*
 * The page one signs in from on a phone, and out (login.html). What goes to
 * the homeserver and what is kept is account.js's; here are the form and its
 * words.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import {
    SERVER, accountNamed, forgetSession, homeserver, keepSession, ownSession, signIn, signOut,
} from "./account.js";

const $ = (id) => document.getElementById(id);
const VILLAGE = "./";

const WHY = {
    other: `Only accounts of ${SERVER} can sign in here.`,
    unproved: "Please complete the anti-bot check first.",
    robot: "Anti-bot check failed. Try again.",
    wrong: "Wrong username or password.",
    unreachable: "The chat's server does not answer. Try again.",
    refused: "Sign-in failed. Try again.",
    unkept: "This browser keeps nothing for this site, so you cannot stay signed in. A private window may be why.",
};

/** What to say of a homeserver that asks to wait. */
function tooFast(seconds) {
    const minutes = Math.ceil(seconds / 60);
    return "Too many tries. Wait " + (seconds < 60 ? `${seconds} second${seconds === 1 ? "" : "s"}`
        : `${minutes} minute${minutes === 1 ? "" : "s"}`) + ".";
}

/** Where the accounts are: the homeserver the page may talk to, as its own server names it (Caddyfile). Null without an answer. */
async function accountsAt() {
    try {
        const answer = await fetch("homeserver", { cache: "no-store" });
        return answer.ok ? homeserver((await answer.text()).trim()) : null;
    } catch {
        return null;
    }
}

/** Has the server of /join look at a solved captcha (join/join.py), and that alone: the password is not for it. What is wrong, or "". */
async function disproved(altcha) {
    try {
        const answer = await fetch("/join/check", {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ altcha }), cache: "no-store",
        });
        const said = await answer.json();
        return said.ok === true ? "" : said.error || WHY.robot;
    } catch {
        return WHY.unreachable;
    }
}

/** Signs in with what is typed. What went wrong, or "" once the session is kept. */
async function enter() {
    const user = accountNamed($("username").value);
    if (!user) return WHY.other;
    const altcha = new FormData($("form")).get("altcha");
    if (!altcha) return WHY.unproved;
    const wrong = await disproved(altcha) || await signInAs(user);
    // One try per solved challenge, as on /join: the widget starts over at
    // its form's reset event, and what is typed stays
    if (wrong) $("form").dispatchEvent(new Event("reset"));
    return wrong;
}

async function signInAs(user) {
    const server = await accountsAt();
    if (!server) return WHY.unreachable;
    const { session, why, seconds } = await signIn(server, user, $("password").value);
    if (why) return why === "slow" ? tooFast(seconds) : WHY[why];
    if (keepSession(session)) return "";
    // Nobody will hold that token: the homeserver forgets it too
    await signOut(session);
    return WHY.unkept;
}

/** Presses `button` for as long as `work` lasts, then goes to the village, or says in `note` why not. */
async function press(button, words, note, work) {
    const before = button.textContent;
    note.textContent = "";
    button.disabled = true;
    button.textContent = words;
    const wrong = await work();
    if (!wrong) return location.replace(VILLAGE);
    note.textContent = wrong;
    button.disabled = false;
    button.textContent = before;
}

$("username").addEventListener("input", () => {
    const user = accountNamed($("username").value);
    $("mxid").textContent = user ? `@${user}:${SERVER}` : "";
});

$("form").addEventListener("submit", (event) => {
    event.preventDefault();
    if (!$("submit").disabled) press($("submit"), "Signing in…", $("msg"), enter);
});

$("sign-out").addEventListener("click", () => press($("sign-out"), "Signing out…", $("sign-out-msg"), async () => {
    const session = ownSession();
    // Kept until the homeserver has forgotten it: a token thrown away here
    // alone would go on opening the account
    if (session && !await signOut(session)) return WHY.unreachable;
    forgetSession();
    return "";
}));

const signedIn = ownSession();
$("signed-in-as").textContent = signedIn?.userId ?? "";
$("signed-in").hidden = !signedIn;
$("form").hidden = !!signedIn;
