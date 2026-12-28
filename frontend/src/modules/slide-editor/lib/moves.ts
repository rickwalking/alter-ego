import type { Move, SlideLook } from "@/schemas/slide-look";
import {
  ADDED_EDGE,
  FARTHEST,
  LOOSE_PARTS,
  MOVE_STEP,
  WAYS,
} from "../move-constants";
import type { Way } from "../types-move";
import { ADDED_LIST, EDIT_ATTRIBUTE } from "../constants";

const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";
const POINT = /^\w+\[(\d+)\]$/;
const POINTS = ".feature-item, .summary-item, .pov-check-item, .points > li";
const DRAWN_MOVES = 'style[data-moves=""]';
const PLACED = "data-placed";
const ADDED = "[data-added]";
/** What a move sets. A point of the paper template keeps the place it was drawn at. */
const PLACES = ["left", "top"];
const SHIFTS = ["transform", "translate", "overflow"];
const NOT_MOVED: Move = { x: 0, y: 0 };

/** The part a text moves with: its whole point, or itself. */
export function partOf(path: string): string {
  return path.split(".")[0] ?? path;
}

/** Whether a part is a whole point of a list. */
export function isPoint(part: string): boolean {
  return POINT.test(part);
}

/** Whether a part is a text a person added, which has no place of its own. */
export function isAdded(part: string): boolean {
  return part.startsWith(`${ADDED_LIST}[`);
}

/** Whether a part is no text: the label or the drawing. */
export function isLoose(part: string | null): part is string {
  return Object.values<string | null>(LOOSE_PARTS).includes(part);
}

export function moveOf(look: SlideLook, part: string): Move {
  return look.moves[part] ?? NOT_MOVED;
}

const within = (value: number, farthest: number): number =>
  Math.round(Math.min(farthest, Math.max(-farthest, value)));

/** The look with a part somewhere else; one back in its place is not kept. */
export function withMove(
  look: SlideLook,
  part: string,
  { x, y }: Move,
): SlideLook {
  const move = { x: within(x, FARTHEST.x), y: within(y, FARTHEST.y) };
  const others = Object.entries(look.moves).filter(([each]) => each !== part);
  const isBack = move.x === 0 && move.y === 0;
  return {
    ...look,
    moves: Object.fromEntries(isBack ? others : [...others, [part, move]]),
  };
}

/** `move` one step further, a larger one with Shift. */
export function stepped(move: Move, way: Way, isLarge = false): Move {
  const step = isLarge ? MOVE_STEP.large : MOVE_STEP.small;
  return { x: move.x + WAYS[way].x * step, y: move.y + WAYS[way].y * step };
}

type Drawn = HTMLElement | SVGElement;

/** What is drawn for a part; a point can have a label or box apart from its texts. */
export function elementsOf(page: Document, part: string): Drawn[] {
  if (part === LOOSE_PARTS.LABEL) {
    return [...page.querySelectorAll<Drawn>(".look-label")];
  }
  if (part === LOOSE_PARTS.DRAWING) {
    return [...page.querySelectorAll<Drawn>("[data-art]")];
  }
  const at = POINT.exec(part)?.[1];
  if (at === undefined) {
    const text = [
      ...page.querySelectorAll<HTMLElement>(`[${EDIT_ATTRIBUTE}]`),
    ].find((each) => each.getAttribute(EDIT_ATTRIBUTE) === part);
    return text?.parentElement ? [text.parentElement] : [];
  }
  const number = Number(at);
  if (isAdded(part)) {
    return [...page.querySelectorAll<Drawn>(`[data-added="${number}"]`)];
  }
  return [
    page.querySelectorAll<Drawn>(POINTS)[number],
    page.querySelectorAll<Drawn>(".art > .label")[number],
    page.querySelectorAll<Drawn>(".art .box")[number],
  ].filter((each) => each !== undefined);
}

/** The part a person pressed that is no text; null for anything else. */
export function looseAt(target: EventTarget | null): string | null {
  const pressed = target as Element | null;
  if (pressed?.closest(".look-label")) {
    return LOOSE_PARTS.LABEL;
  }
  return pressed?.closest("[data-art]") ? LOOSE_PARTS.DRAWING : null;
}

/** Put an added text where it goes; its lines end at the edge of the slide. */
function placeAdded(element: Drawn, { x, y }: Move): void {
  element.setAttribute(PLACED, "");
  for (const [side, by] of [
    ["left", x],
    ["top", y],
  ] as const) {
    element.style.setProperty(
      side,
      `calc(${ADDED_EDGE + by} * var(--px, 1px))`,
      "important",
    );
  }
}

/** Put a part where `move` says, and let nothing around it cut it off. */
export function place(page: Document, part: string, move: Move): void {
  if (isAdded(part)) {
    elementsOf(page, part).forEach((element) => placeAdded(element, move));
    return;
  }
  const { x, y } = move;
  const across = `calc(${x} * var(--px, 1px))`;
  const down = `calc(${y} * var(--px, 1px))`;
  for (const element of elementsOf(page, part)) {
    const hasOwnPlace = element.matches(".points > li");
    element.setAttribute(PLACED, "");
    element.style.setProperty(
      hasOwnPlace ? "transform" : "translate",
      hasOwnPlace ? `translate(${across}, ${down})` : `${across} ${down}`,
      "important",
    );
    let around = element.parentElement;
    while (around && !around.matches(SLIDE)) {
      around.setAttribute(PLACED, "");
      around.style.setProperty("overflow", "visible", "important");
      around = around.parentElement;
    }
  }
}

/** Show every part where it is now, whatever the drawing says. */
export function showMoves(page: Document, { moves }: SlideLook): void {
  page
    .querySelectorAll<HTMLStyleElement>(DRAWN_MOVES)
    .forEach((drawn) => drawn.setAttribute("media", "not all"));
  page.querySelectorAll<Drawn>(`[${PLACED}]`).forEach((element) => {
    const own = element.matches(ADDED) ? PLACES : SHIFTS;
    own.forEach((name) => element.style.removeProperty(name));
    element.removeAttribute(PLACED);
  });
  Object.entries(moves).forEach(([part, move]) => place(page, part, move));
}
