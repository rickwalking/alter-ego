import { useCallback, useRef, useState } from "react";
import type { SlideWork } from "@/schemas/slide-editor";
import { changed, corrected, newHistory, redone, undone } from "../lib/history";
import type { History } from "../types";
import type { SlideHistory } from "./types";

/** The slides on the page with undo and redo over texts, sizes and approvals. */
export function useSlideHistory(initial: SlideWork[]): SlideHistory {
  const [history, setHistory] = useState(() => newHistory(initial));
  const latest = useRef(history);
  const update = useCallback((next: History): void => {
    latest.current = next;
    setHistory(next);
  }, []);
  const step = useCallback(
    (move: (from: History) => History, side: "past" | "future") => {
      const slide = latest.current[side].at(-1)?.slide ?? null;
      update(move(latest.current));
      return slide;
    },
    [update],
  );

  return {
    history,
    now: useCallback(() => latest.current.slides, []),
    change: useCallback(
      (change) => update(changed(latest.current, change)),
      [update],
    ),
    correct: useCallback(
      (slides) => update(corrected(latest.current, slides)),
      [update],
    ),
    undo: useCallback(() => step(undone, "past"), [step]),
    redo: useCallback(() => step(redone, "future"), [step]),
  };
}
