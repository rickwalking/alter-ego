/**
 * The per-locale emphasis convention of slide copy:
 * PT copy marks emphasis with ``**texto**``, EN copy with
 * ``<strong>text</strong>``. The content review shows the convention as a hint
 * and flags (and can convert) copy written with the other locale's markup.
 */
import type { PresentationLocaleKey } from "./presentation-slide-resolution";

const PT_LOCALE: PresentationLocaleKey = "presentation_pt";

/** The markup example shown in each locale's hint (an ICU variable, not text). */
export const EMPHASIS_EXAMPLE_BY_LOCALE: Readonly<
  Record<PresentationLocaleKey, string>
> = {
  presentation_pt: "**…**",
  presentation_en: "<strong>…</strong>",
};

const STRONG_TAG_PAIR = /<strong>([\s\S]*?)<\/strong>/gi;
const STRONG_TAG = /<\/?strong>/i;
const DOUBLE_STAR_PAIR = /\*\*([\s\S]+?)\*\*/g;
const DOUBLE_STAR = "**";

const EMPHASIS = /\*\*([\s\S]+?)\*\*|<strong>([\s\S]*?)<\/strong>/gi;

/** A run of copy, whether it is emphasized and where it starts in the text. */
export interface EmphasisRun {
  readonly text: string;
  readonly strong: boolean;
  readonly start: number;
}

/** The copy without its marks, as plain and emphasized runs. */
export function splitEmphasis(value: string): EmphasisRun[] {
  const runs: EmphasisRun[] = [];
  let end = 0;
  for (const match of value.matchAll(EMPHASIS)) {
    runs.push({
      text: value.slice(end, match.index),
      strong: false,
      start: end,
    });
    const text = match[1] ?? match[2] ?? "";
    runs.push({ text, strong: true, start: match.index });
    end = match.index + match[0].length;
  }
  runs.push({ text: value.slice(end), strong: false, start: end });
  return runs.filter((run) => run.text !== "");
}

/** True when ``value`` uses the OTHER locale's emphasis markup. */
export function emphasisConventionMismatch(
  locale: PresentationLocaleKey,
  value: string,
): boolean {
  return locale === PT_LOCALE
    ? STRONG_TAG.test(value)
    : value.includes(DOUBLE_STAR);
}

/** Rewrite balanced emphasis into the locale's convention (text unchanged). */
export function normalizeEmphasis(
  locale: PresentationLocaleKey,
  value: string,
): string {
  return locale === PT_LOCALE
    ? value.replace(STRONG_TAG_PAIR, "**$1**")
    : value.replace(DOUBLE_STAR_PAIR, "<strong>$1</strong>");
}
