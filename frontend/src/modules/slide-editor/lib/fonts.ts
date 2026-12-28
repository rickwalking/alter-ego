import type { SlideFont, SlideWork } from "@/schemas/slide-editor";
import type { SlideLook, TextStyle } from "@/schemas/slide-look";
import { WEIGHTS } from "../look-constants";
import type { EditorView, TextPlace } from "../types";
import type { TextChange } from "../types-look";
import { sameLook, textStyle, withTextStyle } from "./look";

type Weight = (typeof WEIGHTS)[number];

/** The weights the letters of a text can have. */
export function weightsOf(font: SlideFont | undefined): Weight[] {
  const { lightest, heaviest } = font ?? { lightest: 0, heaviest: Infinity };
  return WEIGHTS.filter(
    (each) => Number(each) >= lightest && Number(each) <= heaviest,
  );
}

/** The family chosen for a text; undefined when it has the template's own. */
export function fontOf(
  { slide, editing }: EditorView,
  place: TextPlace,
): SlideFont | undefined {
  const { family } = textStyle(slide.look, place);
  return editing.server.fonts.find(({ name }) => name === family);
}

/** Whether the letters of a text have a slanted form. */
export function hasItalic(view: EditorView, place: TextPlace): boolean {
  return fontOf(view, place)?.italic ?? true;
}

/** The family, and the template's own weight and slant where it lacks the present ones. */
export function fontChange(
  { weight, italic }: TextStyle,
  font: SlideFont | undefined,
): TextChange {
  const keepsWeight =
    weight === null || weightsOf(font).some((each) => Number(each) === weight);
  const keepsSlant = font === undefined || font.italic;
  return {
    family: font?.name ?? null,
    weight: keepsWeight ? weight : null,
    italic: keepsSlant ? italic : null,
  };
}

function withFont(slide: SlideWork, font: SlideFont | undefined): SlideLook {
  const places = Object.entries(slide.texts).flatMap(([language, texts]) =>
    Object.keys(texts).map((path) => ({ slide: slide.index, language, path })),
  );
  return places.reduce(
    (look, place) =>
      withTextStyle(look, place, fontChange(textStyle(look, place), font)),
    slide.look,
  );
}

/** The slides with one family for all texts; those that change are approved again. */
export function withFontOnAll(
  slides: SlideWork[],
  font: SlideFont | undefined,
): SlideWork[] {
  return slides.map((slide) => {
    const look = withFont(slide, font);
    return sameLook(look, slide.look)
      ? slide
      : { ...slide, look, approved: false };
  });
}
