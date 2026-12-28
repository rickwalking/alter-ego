import type { Move } from "@/schemas/slide-look";
import { EDIT_ATTRIBUTE } from "../constants";
import { DRAG_START, HANDLE_GAP, WAYS } from "../move-constants";
import type { DrawingActions, DrawingContent } from "../types";
import type { Box, Drag, Way } from "../types-move";
import { elementsOf, moveOf, partOf, place, stepped } from "./moves";
import { snapped } from "./snap";

const HANDLE = "data-move-handle";
const GUIDE = "data-move-guide";
const SLIDE = ".ig-slide-inner, [data-etiqueta-slide]";
const ARROWS =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3"/></svg>';

/** The handle and the lines a part snaps to, as large on every screen. */
export const HANDLE_STYLE = `
[${HANDLE}] { --size: calc(34px / var(--zoom, 1)); position: fixed; z-index: 99; display: grid; place-items: center; width: var(--size); height: var(--size); padding: 0; border: 0; border-radius: 50%; background: #2f9e80; color: #fff; cursor: grab; touch-action: none; }
[${HANDLE}]:active { cursor: grabbing; }
[${HANDLE}]:focus-visible { outline: calc(2px / var(--zoom, 1)) solid #fff; outline-offset: calc(2px / var(--zoom, 1)); }
[${HANDLE}] svg { width: 60%; height: 60%; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
@media (pointer: coarse) { [${HANDLE}] { --size: calc(44px / var(--zoom, 1)); } }
[${GUIDE}] { position: fixed; z-index: 98; background: #2f9e80; pointer-events: none; }
[${GUIDE}="across"] { top: 0; bottom: 0; width: calc(1.5px / var(--zoom, 1)); }
[${GUIDE}="down"] { left: 0; right: 0; height: calc(1.5px / var(--zoom, 1)); }
`;

function boxOf(element: Element): Box {
  const { left, top, right, bottom } = element.getBoundingClientRect();
  return { left, top, right, bottom };
}

/** The box of a part by what a reader sees: a block is wider than its words. */
function inkOf(page: Document, part: string): Box | null {
  const [element] = elementsOf(page, part);
  if (!element) {
    return null;
  }
  const texts = [...element.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)];
  const boxes = (texts.length > 0 ? texts : [element]).map(boxOf);
  return {
    left: Math.min(...boxes.map(({ left }) => left)),
    top: Math.min(...boxes.map(({ top }) => top)),
    right: Math.max(...boxes.map(({ right }) => right)),
    bottom: Math.max(...boxes.map(({ bottom }) => bottom)),
  };
}

function slideOf(page: Document): Box {
  const slide = page.querySelector(SLIDE);
  return boxOf(slide ?? page.body);
}

function handleIn(page: Document): HTMLButtonElement | null {
  return page.querySelector<HTMLButtonElement>(`[${HANDLE}]`);
}

export function isHandle(target: EventTarget | null): boolean {
  return (target as Element | null)?.closest(`[${HANDLE}]`) != null;
}

/** Outside the body, so that a new drawing leaves a drag alone. */
function newHandle(page: Document): HTMLButtonElement {
  const handle = page.createElement("button");
  handle.type = "button";
  handle.setAttribute(HANDLE, "");
  handle.innerHTML = ARROWS;
  page.documentElement.append(handle);
  return handle;
}

/** How large the slide is on the screen, so the handle can keep its size. */
function zoomOf(page: Document): number {
  const width = page.defaultView?.frameElement?.getBoundingClientRect().width;
  const full = page.documentElement.clientWidth;
  return width && full ? width / full : 1;
}

/** Put the handle above the part, on the slide. */
function putHandle(page: Document, handle: HTMLElement, box: Box): void {
  const slide = slideOf(page);
  const size = handle.offsetHeight;
  const above = box.top - size - HANDLE_GAP;
  const top = above < slide.top ? box.bottom + HANDLE_GAP : above;
  const left = Math.min(Math.max(box.left, slide.left), slide.right - size);
  handle.style.left = `${left}px`;
  handle.style.top = `${Math.min(top, slide.bottom - size)}px`;
}

/** Keep the handle as large as before when the slide got another size. */
export function fitHandle(page: Document): void {
  const handle = handleIn(page);
  const box = handle && inkOf(page, handle.dataset.part ?? "");
  if (handle && box) {
    page.documentElement.style.setProperty("--zoom", String(zoomOf(page)));
    putHandle(page, handle, box);
  }
}

/** Offer to move what is selected; nothing on a slide that takes no change. */
export function showHandle(page: Document, content: DrawingContent): void {
  const { selected, fixed } = content;
  const part = selected && !fixed ? partOf(selected) : null;
  if (part === null || !inkOf(page, part)) {
    handleIn(page)?.remove();
    return;
  }
  const handle = handleIn(page) ?? newHandle(page);
  handle.setAttribute("aria-label", content.moveName);
  handle.title = content.moveName;
  handle.dataset.part = part;
  fitHandle(page);
}

function showGuides(
  page: Document,
  lines: Record<string, number | null>,
): void {
  page.querySelectorAll(`[${GUIDE}]`).forEach((guide) => guide.remove());
  for (const [name, at] of Object.entries(lines)) {
    if (at !== null) {
      const guide = page.createElement("div");
      guide.setAttribute(GUIDE, name);
      guide.style.setProperty(name === "across" ? "left" : "top", `${at}px`);
      page.documentElement.append(guide);
    }
  }
}

/** The other texts of the slide, for a part to line up with. */
function othersOf(page: Document, part: string): Box[] {
  return [...page.querySelectorAll(`[${EDIT_ATTRIBUTE}]`)]
    .filter((each) => partOf(each.getAttribute(EDIT_ATTRIBUTE) ?? "") !== part)
    .map(boxOf);
}

type Live = DrawingContent & DrawingActions;

function startDrag(
  page: Document,
  live: Live,
  { clientX, clientY }: PointerEvent,
): Drag | null {
  const part = partOf(live.selected ?? "");
  const box = inkOf(page, part);
  return (
    box && {
      part,
      from: moveOf(live.look, part),
      pointer: { x: clientX, y: clientY },
      box,
      slide: slideOf(page),
      others: othersOf(page, part),
      move: null,
    }
  );
}

/** Where the part is now that the pointer is somewhere else. */
function dragged(page: Document, drag: Drag, event: PointerEvent): Drag {
  const by: Move = {
    x: event.clientX - drag.pointer.x,
    y: event.clientY - drag.pointer.y,
  };
  if (!drag.move && Math.hypot(by.x, by.y) < DRAG_START) {
    return drag;
  }
  const { move, across, down } = snapped(by, drag.box, drag);
  const next = { x: drag.from.x + move.x, y: drag.from.y + move.y };
  place(page, drag.part, next);
  showGuides(page, { across, down });
  return { ...drag, move: next };
}

type Handlers = {
  [Name in keyof DocumentEventMap]?: (event: DocumentEventMap[Name]) => void;
};

/** Listen to several events of a page at once; what is returned ends it. */
export function onPage(page: Document, handlers: Handlers): () => void {
  const all = Object.entries(handlers) as [string, EventListener][];
  all.forEach(([name, handle]) => page.addEventListener(name, handle));
  return () =>
    all.forEach(([name, handle]) => page.removeEventListener(name, handle));
}

/** Drag the handle; the slide keeps the place where it is let go. */
function listenToHandle(
  page: Document,
  latest: () => Live | undefined,
): () => void {
  let drag: Drag | null = null;
  const start = (event: PointerEvent): void => {
    const live = latest();
    if (live && isHandle(event.target)) {
      event.preventDefault();
      handleIn(page)?.focus();
      handleIn(page)?.setPointerCapture(event.pointerId);
      drag = startDrag(page, live, event);
    }
  };
  const go = (event: PointerEvent): void => {
    const handle = handleIn(page);
    if (drag && handle) {
      drag = dragged(page, drag, event);
      putHandle(page, handle, inkOf(page, drag.part) ?? drag.box);
    }
  };
  const finish = (keep: boolean): void => {
    const live = latest();
    const ended = drag;
    drag = null;
    showGuides(page, {});
    if (live && ended?.move) {
      const move = keep ? ended.move : ended.from;
      place(page, ended.part, move);
      showHandle(page, live);
      if (keep) {
        live.move(ended.part, move);
      }
    }
  };
  return onPage(page, {
    pointerdown: start,
    pointermove: go,
    pointerup: () => finish(true),
    pointercancel: () => finish(false),
  });
}

/** An arrow moves the part one step while the handle has the focus. */
function listenToArrows(
  page: Document,
  latest: () => Live | undefined,
): () => void {
  const press = (event: KeyboardEvent): void => {
    const live = latest();
    if (!live?.selected || !isHandle(event.target) || !(event.key in WAYS)) {
      return;
    }
    event.preventDefault();
    const part = partOf(live.selected);
    const from = moveOf(live.look, part);
    live.move(part, stepped(from, event.key as Way, event.shiftKey));
  };
  return onPage(page, { keydown: press });
}

/** Move what is selected, by dragging its handle or with the arrows on it. */
export function listenToMoves(
  page: Document,
  latest: () => Live | undefined,
): () => void {
  const stops = [listenToHandle(page, latest), listenToArrows(page, latest)];
  return () => stops.forEach((stop) => stop());
}
