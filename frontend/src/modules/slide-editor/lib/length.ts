import { toTyped } from "./inline-text";

const MARKS = /\*\*|`/g;

/** How many characters a text takes on the slide. */
export function lengthOf(text: string): number {
  return toTyped(text).replace(MARKS, "").trim().length;
}
