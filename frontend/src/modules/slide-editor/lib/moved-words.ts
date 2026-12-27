import type { SlideLook, WordStyle } from "@/schemas/slide-look";
import type { TextPlace } from "../types";
import { withoutBold } from "./inline-text";

/** The most characters and equal words a style can tell apart, as the API takes them. */
const WORDS_MAX_LENGTH = 120;
const NTH_MAX = 20;

/** The first place where a text changed, what left there and what came. */
interface Edit {
  /** The same change can often be read from several places: from `first` to `last`. */
  first: number;
  last: number;
  removed: number;
  added: number;
}

interface Stretch {
  start: number;
  end: number;
}

/** What a reader sees of typed text: without its signs of emphasis. */
export function seen(typed: string): string {
  return withoutBold(typed).replaceAll("`", "");
}

/** Where each of the equal `words` starts in `text`. */
export function placesOf(text: string, words: string): number[] {
  const places: number[] = [];
  let at = words ? text.indexOf(words) : -1;
  while (at >= 0) {
    places.push(at);
    at = text.indexOf(words, at + 1);
  }
  return places;
}

function sharedStart(one: string, other: string): number {
  const most = Math.min(one.length, other.length);
  let count = 0;
  while (count < most && one[count] === other[count]) {
    count += 1;
  }
  return count;
}

function sharedEnd(one: string, other: string): number {
  const most = Math.min(one.length, other.length);
  let count = 0;
  while (count < most && one.at(-1 - count) === other.at(-1 - count)) {
    count += 1;
  }
  return count;
}

function editBetween(before: string, after: string): Edit {
  const last = sharedStart(before, after);
  const ending = sharedEnd(before, after);
  const shorter = Math.min(before.length, after.length);
  if (last + ending >= shorter) {
    return {
      first: shorter - ending,
      last,
      removed: before.length - shorter,
      added: after.length - shorter,
    };
  }
  const kept = last + ending;
  return {
    first: last,
    last,
    removed: before.length - kept,
    added: after.length - kept,
  };
}

/** Where the change is read from: beside the words, when it can be. */
function placeOf(edit: Edit, { start, end }: Stretch): number {
  const beside = [start - edit.removed, end].find(
    (at) => at >= edit.first && at <= edit.last,
  );
  return beside ?? edit.last;
}

/**
 * The stretch after the change: moved, grown by what was typed in it, or what is left.
 * New text over one of its ends is another text, so nothing of it is left.
 */
function moved({ start, end }: Stretch, edit: Edit): Stretch | null {
  const at = placeOf(edit, { start, end });
  const until = at + edit.removed;
  const shift = edit.added - edit.removed;
  if (until <= start) {
    return { start: start + shift, end: end + shift };
  }
  if (at >= end) {
    return { start, end };
  }
  if (at >= start && until <= end) {
    return { start, end: end + shift };
  }
  return edit.added > 0
    ? null
    : { start: Math.min(start, at), end: Math.max(end - edit.removed, at) };
}

function follow(style: WordStyle, before: string, after: string): WordStyle[] {
  const start = placesOf(before, style.words)[style.nth - 1];
  if (start === undefined) {
    return [];
  }
  const stretch = { start, end: start + style.words.length };
  const next = moved(stretch, editBetween(before, after));
  if (!next) {
    return [];
  }
  const raw = after.slice(next.start, next.end);
  const words = raw.trim();
  const place = next.start + raw.length - raw.trimStart().length;
  const nth = placesOf(after, words).indexOf(place) + 1;
  const isKept = nth > 0 && nth <= NTH_MAX && words.length <= WORDS_MAX_LENGTH;
  return isKept ? [{ ...style, words, nth }] : [];
}

/**
 * The look after a text changed: each style stays on the words it was given to, and
 * goes when they do.
 */
export function withMovedWords(
  look: SlideLook,
  { language, path }: Omit<TextPlace, "slide">,
  [before, after]: [string, string],
): SlideLook {
  const own = look.words[language];
  const styles = own?.[path];
  const [was, is] = [seen(before), seen(after)];
  if (!styles || was === is) {
    return look;
  }
  const others = Object.fromEntries(
    Object.entries(own).filter(([other]) => other !== path),
  );
  const kept = styles.flatMap((style) => follow(style, was, is));
  return {
    ...look,
    words: {
      ...look.words,
      [language]: kept.length > 0 ? { ...others, [path]: kept } : others,
    },
  };
}
