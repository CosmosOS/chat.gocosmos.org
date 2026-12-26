/*
 * The addresses in what someone wrote, so that the page can make links of
 * them.
 *
 * Only http and https, written in full: a line is whatever its writer typed,
 * and no other kind of address is ever made into something to click. One that
 * carries a name before its host (https://known.example@other.example) reads
 * as another place than the one it goes to, and stays plain words.
 *
 * The words are left as they are. Markdown is not read: of [this](address)
 * the address alone is a link.
 *
 * Nothing here touches the page: host.js does. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

/** The longest address written out in the log, in characters. */
export const LABEL_LENGTH = 60;

// [https://a.example](https://a.example): the first one ends at the "]"
const ADDRESS = /(?<![\p{L}\p{N}])https?:\/\/(?:(?!\]\()[^\s<>"`])+/giu;
// What ends a sentence or closes an emphasis, and not an address
const AFTER = ".,;:!?'*~|…";
const PAIRS = { ")": "(", "]": "[", "}": "{" };

/**
 * An address as it was written, without what follows it in the sentence. A
 * message may be made of thousands of brackets: they are counted once.
 */
function trimmed(address) {
    const seen = {};
    for (const letter of "()[]{}") seen[letter] = address.split(letter).length - 1;
    let end = address.length;
    for (; end > 0; end--) {
        const last = address[end - 1];
        if (Object.hasOwn(PAIRS, last)) {
            // A bracket is the address's own when it was opened in it
            if (seen[last] <= seen[PAIRS[last]]) break;
            seen[last]--;
        } else if (!AFTER.includes(last)) break;
    }
    return address.slice(0, end);
}

/** Where an address leads, in full, or null for one that is not to be clicked. */
export function target(address) {
    let url;
    try {
        url = new URL(address);
    } catch {
        return null;
    }
    if (url.protocol !== "https:" && url.protocol !== "http:") return null;
    if (!url.hostname || url.username || url.password) return null;
    return url.href;
}

/**
 * The addresses of a text, in order: [{ at, end, href }], `at` and `end`
 * counted as `slice` counts.
 */
export function links(text) {
    const list = [];
    ADDRESS.lastIndex = 0;
    for (let found; (found = ADDRESS.exec(text));) {
        const address = trimmed(found[0]);
        const href = target(address);
        const end = found.index + address.length;
        if (href) list.push({ at: found.index, end, href });
        // Another may start in what was left out of this one
        ADDRESS.lastIndex = Math.max(end, found.index + 1);
    }
    return list;
}

/**
 * A line in pieces to show, in order: { text } for words, { text, href } for
 * a link. `found` are the links of the whole of what was written, of which
 * `text` may be the start only: an address cut with the line still leads
 * where it was meant to.
 */
export function pieces(text, found) {
    const list = [];
    let from = 0;
    for (const { at, end, href } of found) {
        // The last letter of a line that was cut is its "…"
        if (at >= text.length - (end > text.length ? 1 : 0)) break;
        if (at > from) list.push({ text: text.slice(from, at) });
        from = Math.min(end, text.length);
        const letters = Array.from(text.slice(at, from));
        list.push({ text: letters.length <= LABEL_LENGTH ? letters.join("") : letters.slice(0, LABEL_LENGTH - 1).join("") + "…", href });
    }
    if (from < text.length) list.push({ text: text.slice(from) });
    return list;
}
