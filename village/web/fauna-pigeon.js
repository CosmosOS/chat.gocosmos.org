/*
 * What the pictures of a pigeon do not show: that it eats.
 *
 * Crumbs lie before its feet and go one after another. Its own picture nods
 * enough for that. Its hops are the system's (animals.js, `hop`), and what is
 * read when one pets it is said by fauna/pigeon.py: nothing is drawn for it.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */

export const lasts = 3800;

const CRUMBS = { bread: ["#e8b36a", "#c98a45"], donut: ["#f0a6c0", "#c98a45"] };
// Where each falls, in pixels of the artwork, in the order they are eaten
const LIE = [[-1, 2], [4, 1], [-5, 1], [2, 3], [-3, 3]];
// How long the food takes from a hand to the ground, when the first crumb goes, and each after it (ms)
const LANDS = 260, FIRST = 1100, EACH = 620;

export function tended(pen, state, one, deed, since) {
    if (deed.do !== "feed" || since < LANDS) return;
    const colours = CRUMBS[deed.key] ?? CRUMBS.bread, eaten = Math.floor((since - FIRST) / EACH) + 1;
    LIE.forEach(([x, y], n) => {
        if (n >= eaten) pen.dot(x, y, 1, 1, colours[n % 2]);
    });
}
