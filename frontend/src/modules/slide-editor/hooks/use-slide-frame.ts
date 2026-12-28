import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type RefObject,
} from "react";
import { addFonts } from "../lib/drawing";
import { watchPictures } from "../lib/frame-pictures";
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

/** Loads the fonts a person chose in the frame, once it is there. */
function useChosenFonts(
  ref: SlideFrame["ref"],
  loads: number,
  fonts: string[],
): void {
  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads > 0 && page) {
      addFonts(page, fonts);
    }
  }, [ref, loads, fonts]);
}

/** What was given last, for listeners that must not be set again. */
function useLatest<Value>(value: Value): RefObject<Value> {
  const latest = useRef(value);
  useEffect(() => {
    latest.current = value;
  }, [value]);
  return latest;
}

/** Lets a person edit the texts of a drawn slide, when it is `live`. */
function useLiveTexts(
  ref: SlideFrame["ref"],
  loads: number,
  { body, live }: { body: string; live: LiveDrawing | undefined },
): void {
  const latest = useLatest(live);
  const isLive = live !== undefined;

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page || !isLive) {
      return;
    }
    return listen(page, () => latest.current);
  }, [ref, latest, loads, isLive]);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page || !live) {
      return;
    }
    showContent(page, live);
    live.onMeasured(pixelsOf(page, live.selected));
  }, [ref, loads, body, live]);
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
  const [failedIn, setFailedIn] = useState<string | null>(null);
  const latest = useLatest(live);
  const body = drawing.bodies[position] ?? "";
  const { selector, fonts } = drawing;

  useChosenFonts(ref, loads, fonts);

  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (loads === 0 || !page) {
      return;
    }
    redraw(page, body, latest.current);
    const stopWatching = watchPictures(page, () => setFailedIn(body));
    const drawn = requestAnimationFrame(() => setBox(boxOf(page, selector)));
    return () => {
      cancelAnimationFrame(drawn);
      stopWatching();
    };
  }, [latest, loads, body, selector]);

  useLiveTexts(ref, loads, { body, live });

  return {
    ref,
    box,
    pictureFailed: failedIn === body,
    onLoad: useCallback(() => setLoads((n) => n + 1), []),
  };
}
