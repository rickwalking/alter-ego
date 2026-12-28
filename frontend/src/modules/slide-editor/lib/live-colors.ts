import type { SlideColors } from "@/schemas/slide-look";
import { NO_COLORS, PLAIN_TEXT } from "../look-constants";
import type { DrawingContent } from "../types";
import { addFonts } from "./drawing";

const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";

/** What both templates call the colours, so that a change shows before it is saved. */
const NAMES: Record<keyof SlideColors, string[]> = {
  text: ["--text", "--ink", "color"],
  accent: [
    "--accent",
    "--title-accent",
    "--text-accent",
    "--primary",
    "--number",
    "--goiaba-funda",
  ],
  boxes: ["--item-bg", "--boxes"],
  ground: ["--ground"],
};

function put(element: HTMLElement, name: string, value: string | null): void {
  if (value === null) {
    element.style.removeProperty(name);
  } else {
    element.style.setProperty(name, value, "important");
  }
}

/** The parts of the slide in their colours at once; the drawing that follows is exact. */
export function showColors(
  page: Document,
  { look: { colors } }: DrawingContent,
): void {
  const slide = page.querySelector<HTMLElement>(SLIDE);
  if (!slide) {
    return;
  }
  const chosen = colors ?? NO_COLORS;
  const parts = Object.keys(NAMES) as (keyof SlideColors)[];
  parts.forEach((part) =>
    NAMES[part].forEach((name) => put(slide, name, chosen[part])),
  );
}

/** A text in its font and colour at once. */
export function showStyle(
  element: HTMLElement,
  path: string,
  { look, language, fonts }: DrawingContent,
): void {
  const { family, color } = look.texts[language]?.[path] ?? PLAIN_TEXT;
  const font = fonts.find(({ name }) => name === family);
  if (font) {
    addFonts(element.ownerDocument, [font.address]);
  }
  put(element, "font-family", font ? `"${font.name}", sans-serif` : null);
  put(element, "color", color);
}
