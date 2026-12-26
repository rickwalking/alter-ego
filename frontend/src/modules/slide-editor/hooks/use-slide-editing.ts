import { useCallback, useMemo } from "react";
import type { SlideWork } from "@/schemas/slide-editor";
import {
  onTopOf,
  placeKey,
  putBack,
  withApproval,
  withStep,
  withText,
  workOf,
} from "../lib/slides";
import type { SlideEditing, TextPlace } from "../types";
import { useAutosave } from "./use-autosave";
import { useSlideHistory } from "./use-slide-history";
import type { Autosave, SlideEditingInput, SlideHistory } from "./types";

type SlideActions = Pick<
  SlideEditing,
  "type" | "replace" | "resize" | "setApproved"
>;
type DeckActions = Pick<SlideEditing, "putBack" | "loadNewer">;

/** The slide to look at after `slides` replaced what was there. */
function firstChanged(before: SlideWork[], slides: SlideWork[]): number {
  const found = slides.find((slide, at) => slide !== before[at]);
  return (found ?? slides[0])?.index ?? 1;
}

/** Changes of one slide. All but typing are saved at once, to be checked. */
function useSlideActions(
  { now, change }: SlideHistory,
  { save, forgetRefused }: Autosave,
): SlideActions {
  const type = useCallback(
    (place: TextPlace, text: string): void => {
      forgetRefused();
      const typing = { key: placeKey(place), at: Date.now() };
      const slides = withText(now(), place, text);
      change({ slides, slide: place.slide, typing });
    },
    [now, change, forgetRefused],
  );
  const apply = useCallback(
    (slides: SlideWork[], slide: number): void => {
      forgetRefused();
      change({ slides, slide });
      void save();
    },
    [change, save, forgetRefused],
  );
  const replace = useCallback(
    (place: TextPlace, text: string): void =>
      apply(withText(now(), place, text), place.slide),
    [apply, now],
  );
  const resize = useCallback(
    (place: TextPlace, step: number): void =>
      apply(withStep(now(), place, step), place.slide),
    [apply, now],
  );
  const setApproved = useCallback(
    (slide: number, approved: boolean): void =>
      apply(withApproval(now(), slide, approved), slide),
    [apply, now],
  );
  return { type, replace, resize, setApproved };
}

/** Changes of all slides at once; each can be undone. */
function useDeckActions(
  { now, change }: SlideHistory,
  { readNewer, forgetRefused, meetConflict }: Autosave,
): DeckActions {
  const replace = useCallback(
    (next: SlideWork[]): void => {
      forgetRefused();
      change({ slides: next, slide: firstChanged(now(), next) });
    },
    [now, change, forgetRefused],
  );
  const loadNewer = useCallback(
    async (keepMine: boolean): Promise<void> => {
      try {
        const { base, newer } = await readNewer();
        replace(keepMine ? onTopOf(newer, base, now()) : newer);
      } catch {
        meetConflict();
      }
    },
    [readNewer, replace, now, meetConflict],
  );
  return {
    putBack: useCallback(
      (version) => replace(putBack(now(), version)),
      [replace, now],
    ),
    loadNewer,
  };
}

/** The slides of a carousel on the page: changing, undoing, saving. */
export function useSlideEditing(input: SlideEditingInput): SlideEditing {
  const { projectId, initial, onBusy } = input;
  const first = useMemo(() => workOf(initial.slides), [initial]);
  const slides = useSlideHistory(first);
  const saving = useAutosave({ projectId, initial, slides, onBusy });
  const { history } = slides;
  return {
    server: saving.server,
    slides: history.slides,
    status: saving.status,
    refused: saving.refused,
    canUndo: history.past.length > 0,
    canRedo: history.future.length > 0,
    ...useSlideActions(slides, saving),
    ...useDeckActions(slides, saving),
    undo: slides.undo,
    redo: slides.redo,
    save: saving.save,
    meetConflict: saving.meetConflict,
    meetBusy: onBusy,
  };
}
