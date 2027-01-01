import type { PartColors, SlideColors, SlideLook } from "@/schemas/slide-look";
import {
  ITEM_COLORS,
  NO_COLORS,
  PLAIN_ITEM,
  PLAIN_TEXT,
} from "../look-constants";
import type { DrawingContent } from "../types";
import { addFonts } from "./drawing";
import { elementsOf, isAdded } from "./moves";

const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";

type Names = Record<keyof SlideColors, string[]>;

/** The slides of the paper template, which has names of its own for its colours. */
const ON_PAPER = "[data-etiqueta-slide]";

/**
 * What the API calls the colours on a slide of the paper template and on every other one,
 * so that a change shows before it is saved. Only these are ever set or taken away: any
 * other name in the style of a slide, as the `--ink` of a design, is part of its drawing.
 */
const PAPER_NAMES: Names = {
  text: ["--ink"],
  accent: ["--goiaba-funda"],
  boxes: ["--boxes"],
  ground: ["--ground"],
};
const NAMES: Names = {
  text: ["--text", "color"],
  accent: [
    "--accent",
    "--title-accent",
    "--text-accent",
    "--primary",
    "--number",
  ],
  boxes: ["--item-bg"],
  ground: [],
};

type Drawn = HTMLElement | SVGElement;

const TINTED = "data-tinted";

function put(element: Drawn, name: string, value: string | null): void {
  if (value === null) {
    element.style.removeProperty(name);
  } else {
    element.style.setProperty(name, value, "important");
  }
}

function tint(each: Drawn, own: PartColors): void {
  for (const part of ITEM_COLORS) {
    [...NAMES[part], ...PAPER_NAMES[part]].forEach((name) =>
      put(each, name, own[part]),
    );
  }
}

/** The items with colours of their own; an added text gets a box under it. */
function showItems(page: Document, { parts }: SlideLook): void {
  for (const each of page.querySelectorAll<Drawn>(`[${TINTED}]`)) {
    tint(each, PLAIN_ITEM);
    put(each, "background", null);
    each.removeAttribute(TINTED);
  }
  for (const [item, own] of Object.entries(parts)) {
    for (const each of elementsOf(page, item)) {
      each.setAttribute(TINTED, "");
      tint(each, own);
      put(each, "background", isAdded(item) ? own.boxes : null);
    }
  }
}

/** The parts of the slide in their colours at once; the drawing that follows is exact. */
export function showColors(page: Document, { look }: DrawingContent): void {
  const slide = page.querySelector<HTMLElement>(SLIDE);
  if (!slide) {
    return;
  }
  const chosen = look.colors ?? NO_COLORS;
  const names = slide.matches(ON_PAPER) ? PAPER_NAMES : NAMES;
  const parts = Object.keys(names) as (keyof SlideColors)[];
  parts.forEach((part) =>
    names[part].forEach((name) => put(slide, name, chosen[part])),
  );
  showItems(page, look);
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
