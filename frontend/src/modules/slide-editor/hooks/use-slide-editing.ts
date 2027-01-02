import { useCallback, useMemo } from "react";
import type { SlideFont, SlideWork } from "@/schemas/slide-editor";
import {
  onTopOf,
  placeKey,
  putBack,
  withAllApproved,
  withApproval,
  withArranged,
  withLook,
  withPublished,
  withStep,
  withText,
  workOf,
} from "../lib/slides";
import { withFontOnAll } from "../lib/fonts";
import { withLookOnAll } from "../lib/look";
import type { Restyle, SlideEditing, TextPlace } from "../types";
import type { Rearranged } from "../types";
import { useAutosave } from "./use-autosave";
import { useSlideHistory } from "./use-slide-history";
import type { Autosave, SlideEditingInput, SlideHistory } from "./types";

type SlideActions = Pick<
  SlideEditing,
  "type" | "replace" | "resize" | "arrange" | "approve" | "reopen"
>;
type LookActions = Pick<SlideEditing, "restyle" | "restyleAll" | "fontOnAll">;
type DeckActions = Pick<
  SlideEditing,
  "approveAll" | "putBack" | "putPublishedBack" | "loadNewer"
>;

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
  const replace = useCallback<SlideActions["replace"]>(
    (place, text, other) => {
      const slides = withText(now(), place, text);
      const there = other && { ...place, language: other.language };
      apply(there ? withText(slides, there, other.text) : slides, place.slide);
    },
    [apply, now],
  );
  const resize = useCallback(
    (place: TextPlace, step: number): void =>
      apply(withStep(now(), place, step), place.slide),
    [apply, now],
  );
  const arrange = useCallback(
    (points: Rearranged): void =>
      apply(withArranged(now(), points), points.slide),
    [apply, now],
  );
  const approve = useCallback(
    (slide: number): void => apply(withApproval(now(), slide, true), slide),
    [apply, now],
  );
  const reopen = useCallback(
    (slide: number): void => apply(withApproval(now(), slide, false), slide),
    [apply, now],
  );
  return { type, replace, resize, arrange, approve, reopen };
}

/** Changes of how slides look; moving one slider is one step to undo. */
function useLookActions(
  { now, change }: SlideHistory,
  { save, forgetRefused }: Autosave,
): LookActions {
  const restyle = useCallback(
    ({ slide, change: styled, control }: Restyle): void => {
      forgetRefused();
      change({
        slides: withLook(now(), slide, styled),
        slide,
        ...(control && {
          typing: { key: ["look", slide, control].join(" "), at: Date.now() },
        }),
      });
      void save();
    },
    [now, change, save, forgetRefused],
  );
  const restyleAll = useCallback(
    (from: SlideWork, hasBackgrounds: boolean): void => {
      forgetRefused();
      const slides = withLookOnAll(now(), from, hasBackgrounds);
      change({ slides, slide: from.index });
      void save();
    },
    [now, change, save, forgetRefused],
  );
  const fontOnAll = useCallback(
    (slide: number, font: SlideFont | undefined): void => {
      forgetRefused();
      change({ slides: withFontOnAll(now(), font), slide });
      void save();
    },
    [now, change, save, forgetRefused],
  );
  return { restyle, restyleAll, fontOnAll };
}

/** Changes of all slides at once; each can be undone. */
function useDeckActions(
  { now, change, correct }: SlideHistory,
  { server, readNewer, forgetRefused, meetConflict }: Autosave,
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
  const approveAll = useCallback((): void => {
    forgetRefused();
    correct(withAllApproved(now()));
  }, [forgetRefused, correct, now]);
  return {
    approveAll,
    putBack: useCallback(
      (version) => replace(putBack(now(), version)),
      [replace, now],
    ),
    putPublishedBack: useCallback(
      () => replace(withPublished(server, now())),
      [replace, server, now],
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
    ...useLookActions(slides, saving),
    ...useDeckActions(slides, saving),
    undo: slides.undo,
    redo: slides.redo,
    save: saving.save,
    heldSlide: saving.heldSlide,
    meetConflict: saving.meetConflict,
    meetBusy: onBusy,
  };
}
