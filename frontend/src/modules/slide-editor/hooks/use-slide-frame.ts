import { useCallback, useEffect, useRef, useState } from "react";
import { addFonts } from "../lib/drawing";
import { findText, listen, redraw, showContent } from "../lib/live-texts";
import type { DrawnDeck, LiveDrawing } from "../types";
import type { FrameBox, SlideFrame } from "./types";

function boxOf(page: Document, selector: string): FrameBox | null {
  const drawn = page.querySelector(selector)?.getBoundingClientRect();
  if (!drawn || drawn.width === 0) {
    return null;
  }
  const { left, top, width, height } = drawn;
  return { left, top, width, height };
}

function pixelsOf(page: Document, path: string | null): number | null {
  const element = path === null ? null : findText(page, path);
  const view = page.defaultView;
  if (!element || !view) {
    return null;
  }
  return (
    Math.round(parseFloat(view.getComputedStyle(element).fontSize)) || null
  );
}

/** Draws one slide of a deck in a frame without scripts; with `live`, to be edited. */
export function useSlideFrame(
  drawing: DrawnDeck,
  position: number,
  live?: LiveDrawing,
): SlideFrame {
  const ref = useRef<HTMLIFrameElement>(null);
  const [loads, setLoads] = useState(0);
  const [box, setBox] = useState<FrameBox | null>(null);
  const latest = useRef(live);
  const body = drawing.bodies[position] ?? "";
  const { selector, fonts } = drawing;
  const isLive = live !== undefined;

  useEffect(() => {
    latest.current = live;
  }, [live]);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads > 0 && page) {
      addFonts(page, fonts);
    }
  }, [loads, fonts]);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page) {
      return;
    }
    redraw(page, body, latest.current);
    const drawn = requestAnimationFrame(() => setBox(boxOf(page, selector)));
    return () => cancelAnimationFrame(drawn);
  }, [loads, body, selector]);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page || !isLive) {
      return;
    }
    return listen(page, () => latest.current);
  }, [loads, isLive]);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page || !live) {
      return;
    }
    showContent(page, live);
    live.onMeasured(pixelsOf(page, live.selected));
  }, [loads, body, live]);

  return { ref, box, onLoad: useCallback(() => setLoads((n) => n + 1), []) };
}
