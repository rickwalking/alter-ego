import type { SlideWork } from "@/schemas/slide-editor";
import type { SlideLook } from "@/schemas/slide-look";
import { PALETTE_LENGTH } from "../look-constants";
import type { DrawnDeck } from "../types";

/** The colours a person chose on a slide. */
function chosenOn({
  backdrop,
  shade,
  label,
  colors,
  texts,
  words,
}: SlideLook): (string | null | undefined)[] {
  const isColored = backdrop !== null && backdrop.source !== "picture";
  return [
    ...(isColored ? [backdrop.color, backdrop.color_to] : []),
    shade?.color,
    label?.color,
    ...Object.values(colors ?? {}),
    ...Object.values(texts).flatMap((byPath) =>
      Object.values(byPath).map(({ color }) => color),
    ),
    ...Object.values(words).flatMap((byPath) =>
      Object.values(byPath).flatMap((styles) =>
        styles.map(({ color }) => color),
      ),
    ),
  ];
}

/** The template's colours and then those already chosen in this carousel, each once. */
export function paletteOf(
  drawing: DrawnDeck | null,
  slides: SlideWork[],
): string[] {
  const all = [
    ...(drawing?.palette ?? []),
    ...slides.flatMap(({ look }) => chosenOn(look)),
  ].filter((color) => typeof color === "string");
  return [...new Set(all)].slice(0, PALETTE_LENGTH);
}
