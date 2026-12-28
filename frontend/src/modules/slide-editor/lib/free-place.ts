import type { Move } from "@/schemas/slide-look";
import { ADDED_EDGE } from "../move-constants";
import type { Box } from "../types-move";
import { EDIT_ATTRIBUTE } from "../constants";

const LIVE_FRAME = "iframe[data-live-slide]";
const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";
const DRAWING =
  "[data-art], .art > .label, .art .box, .closing-card, .feature-item, .summary-item, .pov-check-item, .stat-card";
/** A picture narrower than this share of the slide is no background. */
const PORTRAIT_SHARE = 0.6;
/** The room of about two lines of a new text, and of one where there is no more. */
const HEIGHT = 130;
const ROOMS = [
  { height: HEIGHT, gap: 24 },
  { height: 60, gap: 12 },
];
const GAP = 24;
const STEP = 20;
/** How far below the last one the next text lies on a slide without room. */
const STAIR = 70;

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

/** The first height from one of `starts` on where nothing is, for two lines or one. */
function freeFrom(
  starts: number[],
  slide: Box,
  there: Box[],
): number | undefined {
  for (const { height, gap } of ROOMS) {
    const last = slide.bottom - ADDED_EDGE - height;
    for (const start of starts) {
      for (let top = start; top <= last; top += STEP) {
        const isFree = there.every(
          (each) => each.bottom + gap <= top || each.top >= top + height + gap,
        );
        if (isFree) {
          return top;
        }
      }
    }
  }
  return undefined;
}

/** What is drawn on the slide: its objects, labels and cards, and a picture of a person. */
function drawingsOn(area: Element, slide: DOMRect): Box[] {
  const portraits = [...area.querySelectorAll("img")].filter(
    (each) => each.getBoundingClientRect().width < slide.width * PORTRAIT_SHARE,
  );
  return [...area.querySelectorAll(DRAWING), ...portraits]
    .map((each) => each.getBoundingClientRect())
    .filter(({ height }) => height > 0);
}

/**
 * Where a new text lies on nothing else: below the texts of the slide, or anywhere,
 * beside the drawing if it can be. `taken` are the places of other added texts, which
 * may not be drawn yet; on a full slide each lies a little below the last. It starts in line with the first text of the slide.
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
  const written = [...area.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)]
    .map((each) => each.getBoundingClientRect())
    .filter(({ height }) => height > 0);
  const below = Math.max(start, ...written.map(({ bottom }) => bottom + GAP));
  const edge = slide.left + ADDED_EDGE;
  const left = written[0]?.left ?? edge;
  const words = [...texts, ...others];
  const all = [...words, ...drawingsOn(area, slide)];
  const top =
    freeFrom([below, start], slide, all) ??
    freeFrom([below, start], slide, words) ??
    start + taken.length * STAIR;
  return { x: Math.round(left - edge), y: Math.round(top - start) };
}
