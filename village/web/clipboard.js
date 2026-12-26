/*
 * A picture pasted on the page, to send in the room of the map.
 *
 * What is pasted rarely comes alone. A browser that copies a picture puts its
 * address beside it, a file manager the file's path or name, a spreadsheet a
 * picture of the cells beside their words. Here it is told which of the two
 * was meant: the picture, unless the words are more than where it is from.
 *
 * Nothing here touches the page: host.js does. So this file also runs under
 * Node, where it is tested.
 *
 * SPDX-License-Identifier: AGPL-3.0-or-later
 */
import { oneLine, PICTURE_TYPES } from "./account.js";

/** The longest name a picture is sent under, in characters. */
export const FILE_NAME_LENGTH = 120;

/** Whether the words beside `files` only say where they are from: addresses, paths, their own names. */
function whereFrom(words, files) {
    const names = files.map((file) => file.name.normalize());
    return words.split("\n").map((line) => line.trim()).filter(Boolean)
        .every((line) => /^(?:https?|file|data|blob):\S+$/i.test(line) || /^\/\S.*\.\w+$/u.test(line) || names.includes(line.normalize()));
}

/**
 * What a paste (`clipboardData`) brings to send as a picture:
 *
 *   null                     nothing: words, which the line's box takes itself
 *   { why: "kind" }          files, and none of a kind that is drawn here
 *   { file, name, others }   the first picture, the name it is sent under, and
 *                            whether other files came with it
 */
export function pasted(data) {
    const files = [...(data?.files ?? [])];
    if (!files.length || !whereFrom(data.getData("text/plain"), files)) return null;
    const file = files.find(({ type, size }) => PICTURE_TYPES.includes(type) && size > 0);
    if (!file) return { why: "kind" };
    // A lone half of a letter would be refused by the homeserver, name and all
    const name = oneLine(file.name.toWellFormed(), FILE_NAME_LENGTH) || "image." + file.type.slice("image/".length);
    return { file, name, others: files.length > 1 };
}
