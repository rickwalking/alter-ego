import {
  NO_LOOK,
  type SlideLook,
  type TextStyle,
  type WordStyle,
} from "@/schemas/slide-look";
import type { SlideWork } from "@/schemas/slide-editor";
import { NEW_BACKDROP, NEW_LABEL, PLAIN_TEXT } from "../look-constants";
import type { TextPart, TextPlace } from "../types";
import type { StyledWords, TextChange, WordChange } from "../types-look";
import { withoutBold } from "./inline-text";

/** A value as text, without what is null or empty and with its keys in order. */
function plain(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(plain);
  }
  if (value === null || typeof value !== "object") {
    return value;
  }
  const kept = Object.entries(value)
    .map(([key, each]) => [key, plain(each)] as const)
    .filter(([, each]) => !isNothing(each))
    .sort(([one], [other]) => one.localeCompare(other));
  return Object.fromEntries(kept);
}

function isNothing(value: unknown): boolean {
  return (
    value === null ||
    (typeof value === "object" && Object.keys(value).length === 0)
  );
}

/** A name for exactly this look; two that are drawn alike have the same one. */
export function lookKey(look: SlideLook): string {
  return JSON.stringify(plain(look));
}

export function sameLook(one: SlideLook, other: SlideLook): boolean {
  return one === other || lookKey(one) === lookKey(other);
}

/** Whether the person changed anything. */
export function hasLook(look: SlideLook): boolean {
  return !sameLook(look, NO_LOOK);
}

/** Whether a text may now lie on, or have, a colour the template did not pick. */
export function recolors({
  backdrop,
  shade,
  label,
  texts,
  words,
}: SlideLook): boolean {
  const styles = [
    ...Object.values(texts).flatMap((byPath) => Object.values(byPath)),
    ...Object.values(words).flatMap((byPath) => Object.values(byPath).flat()),
  ];
  return (
    [backdrop, shade, label].some((part) => part !== null) ||
    styles.some((style) => style.color !== null)
  );
}

/** Whether the background, shade or label is another than the template's. */
export function hasBackground({ backdrop, shade, label }: SlideLook): boolean {
  return [backdrop, shade, label].some((part) => part !== null);
}

const isAlike = (one: unknown, other: unknown): boolean =>
  JSON.stringify(plain(one)) === JSON.stringify(plain(other));

/** The look with some parts changed; a part back at its start is the template's. */
export function withParts(
  look: SlideLook,
  parts: Partial<SlideLook>,
): SlideLook {
  const next = { ...look, ...parts };
  return {
    ...next,
    backdrop: isAlike(next.backdrop, NEW_BACKDROP) ? null : next.backdrop,
    label: isAlike(next.label, NEW_LABEL) ? null : next.label,
  };
}

function withPath<Value>(
  byLanguage: Record<string, Record<string, Value>>,
  { language, path }: TextPlace,
  value: Value | null,
): Record<string, Record<string, Value>> {
  const others = Object.entries(byLanguage[language] ?? {}).filter(
    ([other]) => other !== path,
  );
  return {
    ...byLanguage,
    [language]: Object.fromEntries(
      value === null ? others : [...others, [path, value]],
    ),
  };
}

export function textStyle(
  look: SlideLook,
  { language, path }: TextPlace,
): TextStyle {
  return look.texts[language]?.[path] ?? PLAIN_TEXT;
}

/** The look with a whole text styled; a text back to the template has no style. */
export function withTextStyle(
  look: SlideLook,
  place: TextPlace,
  change: TextChange,
): SlideLook {
  const style = { ...textStyle(look, place), ...change };
  return {
    ...look,
    texts: withPath(look.texts, place, isNothing(plain(style)) ? null : style),
  };
}

/** What a reader sees of typed text: without its signs of emphasis. */
function seen(typed: string): string {
  return withoutBold(typed).replaceAll("`", "");
}

/** The words of a selection, and which of several equal ones they are. */
export function styledWords({ text, start, end }: TextPart): StyledWords {
  const raw = seen(text.slice(start, end));
  const words = raw.trim();
  const place =
    seen(text.slice(0, start)).length + raw.length - raw.trimStart().length;
  const all = seen(text);
  let nth = 1;
  let at = all.indexOf(words);
  while (at >= 0 && at < place) {
    nth += 1;
    at = all.indexOf(words, at + 1);
  }
  return { words, nth };
}

const isSameWords = (one: StyledWords, other: StyledWords): boolean =>
  one.words === other.words && one.nth === other.nth;

const plainWords = (words: StyledWords): WordStyle => ({
  ...words,
  bold: null,
  italic: null,
  color: null,
});

export function wordStyle(look: SlideLook, part: TextPart): WordStyle {
  const words = styledWords(part);
  const known = look.words[part.language]?.[part.path] ?? [];
  return known.find((one) => isSameWords(one, words)) ?? plainWords(words);
}

/** Whether the words are bold, by their style or by the signs around them. */
export function isBold(
  { bold }: WordStyle,
  { text, start }: TextPart,
): boolean {
  return bold ?? text.slice(0, start).split("**").length % 2 === 0;
}

/** The look with some words styled; styles of words that are gone are left behind. */
export function withWordStyle(
  look: SlideLook,
  part: TextPart,
  change: WordChange,
): SlideLook {
  const style = { ...wordStyle(look, part), ...change };
  const all = seen(part.text);
  const others = (look.words[part.language]?.[part.path] ?? []).filter(
    (one) => !isSameWords(one, style) && all.includes(one.words),
  );
  const { bold, italic, color } = style;
  const isPlain = [bold, italic, color].every((each) => each === null);
  const styles = isPlain ? others : [...others, style];
  return {
    ...look,
    words: withPath(look.words, part, styles.length > 0 ? styles : null),
  };
}

/** The background of `from` around the picture of another slide, which keeps its place. */
function backdropFor(slide: SlideWork, from: SlideWork): SlideLook["backdrop"] {
  const { focus_x, focus_y, zoom } = slide.look.backdrop ?? NEW_BACKDROP;
  const backdrop = from.look.backdrop ?? NEW_BACKDROP;
  return { ...backdrop, focus_x, focus_y, zoom };
}

/**
 * The slides with the background, filter and shade of one of them on all. Each keeps
 * the place and size of its own picture; those that change are approved again.
 */
export function withLookOnAll(
  slides: SlideWork[],
  from: SlideWork,
): SlideWork[] {
  const { shade } = from.look;
  return slides.map((slide) => {
    const backdrop = backdropFor(slide, from);
    const look = withParts(slide.look, { backdrop, shade });
    return slide.index === from.index || sameLook(look, slide.look)
      ? slide
      : { ...slide, look, approved: false };
  });
}
