import { LANGUAGE_PT } from "../constants";
import type { SlideEditing, TextPlace } from "../types";
import { slideAt } from "./slides";

/** The language in which the same text stands and can still change; null without one. */
export function otherLanguageOf(
  { server, slides }: Pick<SlideEditing, "server" | "slides">,
  { slide, language, path }: TextPlace,
): string | null {
  const texts = slideAt(slides, slide)?.texts;
  const found = server.languages.find((other) => {
    const isFinal = server.texts_final && other === LANGUAGE_PT;
    return other !== language && !isFinal && texts?.[other]?.[path]?.trim();
  });
  return found ?? null;
}
