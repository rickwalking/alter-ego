import type { Move } from "@/schemas/slide-look";
import { ADDED_EDGE } from "../move-constants";
import type { Box } from "../types-move";
import { EDIT_ATTRIBUTE } from "../constants";

const LIVE_FRAME = "iframe[data-live-slide]";
const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";
const DRAWING = "[data-art]";
/** About two lines of a new text. */
const HEIGHT = 130;
const GAP = 24;
const STEP = 20;

/** The slide a person is working on, as it is drawn now. */
export function livePage(): Document | null {
  return (
    document.querySelector<HTMLIFrameElement>(LIVE_FRAME)?.contentDocument ??
    null
  );
}

function hasWords(element: Element): boolean {
  return [...element.childNodes].some(
    (node) => node.nodeType === Node.TEXT_NODE && node.textContent?.trim(),
  );
}

/** The first height from `from` on where nothing is; null when there is none. */
function freeFrom(from: number, slide: Box, there: Box[]): number | null {
  const last = slide.bottom - ADDED_EDGE - HEIGHT;
  for (let top = from; top <= last; top += STEP) {
    const isFree = there.every(
      (each) => each.bottom + GAP <= top || each.top >= top + HEIGHT + GAP,
    );
    if (isFree) {
      return top;
    }
  }
  return null;
}

/**
 * Where a new text lies on nothing else: below the texts of the slide, or anywhere,
 * beside the drawing if it can be. `taken` are the places of other added texts, which
 * may not be drawn yet. It starts in line with the first text of the slide.
 */
export function freePlace(page: Document | null, taken: Move[]): Move {
  const area = page?.querySelector(SLIDE);
  if (!area) {
    return { x: 0, y: 0 };
  }
  const slide = area.getBoundingClientRect();
  const start = slide.top + ADDED_EDGE;
  const texts: Box[] = [...area.querySelectorAll("*")]
    .filter(hasWords)
    .map((each) => each.getBoundingClientRect())
    .filter(({ height }) => height > 0);
  const others = taken.map(({ y }) => ({
    left: slide.left,
    right: slide.right,
    top: start + y,
    bottom: start + y + HEIGHT,
  }));
  const drawings: Box[] = [...area.querySelectorAll(DRAWING)].map((each) =>
    each.getBoundingClientRect(),
  );
  const written = [...area.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)]
    .map((each) => each.getBoundingClientRect())
    .filter(({ height }) => height > 0);
  const below = Math.max(start, ...written.map(({ bottom }) => bottom + GAP));
  const edge = slide.left + ADDED_EDGE;
  const left = written[0]?.left ?? edge;
  const words = [...texts, ...others];
  const all = [...words, ...drawings];
  const top =
    freeFrom(below, slide, all) ??
    freeFrom(start, slide, all) ??
    freeFrom(below, slide, words) ??
    freeFrom(start, slide, words) ??
    start;
  return { x: Math.round(left - edge), y: Math.round(top - start) };
}
