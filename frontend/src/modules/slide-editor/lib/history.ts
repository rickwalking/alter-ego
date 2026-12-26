import type { SlideWork } from "@/schemas/slide-editor";
import { MAX_UNDO_STEPS, TYPING_PAUSE_MS } from "../constants";
import type { Change, History, HistoryStep } from "../types";

export function newHistory(slides: SlideWork[]): History {
  return { slides, past: [], future: [], typing: null };
}

/** Whether `change` goes on with the text typed a moment ago. */
function goesOn(history: History, change: Change): boolean {
  const { typing } = history;
  return (
    typing !== null &&
    typing.key === change.typing?.key &&
    change.typing.at - typing.at < TYPING_PAUSE_MS
  );
}

/** The history with a change on top of what is there; nothing is left to redo. */
export function changed(history: History, change: Change): History {
  const step: HistoryStep = { slides: history.slides, slide: change.slide };
  return {
    slides: change.slides,
    past: goesOn(history, change)
      ? history.past
      : [...history.past, step].slice(-MAX_UNDO_STEPS),
    future: [],
    typing: change.typing ?? null,
  };
}

export function undone(history: History): History {
  const step = history.past.at(-1);
  if (!step) {
    return history;
  }
  return {
    slides: step.slides,
    past: history.past.slice(0, -1),
    future: [...history.future, { slides: history.slides, slide: step.slide }],
    typing: null,
  };
}

export function redone(history: History): History {
  const step = history.future.at(-1);
  if (!step) {
    return history;
  }
  return {
    slides: step.slides,
    past: [...history.past, { slides: history.slides, slide: step.slide }],
    future: history.future.slice(0, -1),
    typing: null,
  };
}

/** The same step with other slides, for what the API corrects. */
export function corrected(history: History, slides: SlideWork[]): History {
  return { ...history, slides };
}
