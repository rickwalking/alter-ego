import { useCallback, useMemo, useRef, useState } from "react";
import type {
  SlideEditorState,
  SlideIssue,
  SlideWork,
} from "@/schemas/slide-editor";
import { REFUSAL_CODES, SAVE_STATUS } from "../constants";
import { isBusy, isDraftChanged, refusalCode, refusalOf } from "../lib/refusal";
import {
  adopted,
  changedSlides,
  newlyApproved,
  nextSave,
  withApproval,
  workOf,
} from "../lib/slides";
import type { SaveStatus } from "../types";
import { saveSlides, useStoreSlides } from "./use-slide-queries";
import type { SaveLoopInput, SavedSlides } from "./types";

/** Whether the page has something the API does not. */
export function isUnsaved(
  server: SlideEditorState,
  slides: SlideWork[],
): boolean {
  return changedSlides(server.slides, slides).length > 0;
}

/** What the API has, and how the last save went. */
export function useSavedSlides({
  projectId,
  initial,
}: SaveLoopInput): SavedSlides {
  const [server, setServer] = useState(initial);
  const [status, setStatus] = useState<SaveStatus>(SAVE_STATUS.SAVED);
  const [refused, setRefusedNow] = useState<SlideIssue[]>([]);
  const held = useRef<number | null>(null);
  const latest = useRef(initial);
  const store = useStoreSlides(projectId);
  const keep = useCallback(
    (state: SlideEditorState): void => {
      latest.current = state;
      setServer(state);
      store(state);
    },
    [store],
  );
  const known = useCallback(() => latest.current, []);
  const setRefused = useCallback((issues: SlideIssue[]): void => {
    held.current = issues[0]?.slide_index ?? null;
    setRefusedNow(issues);
  }, []);
  const heldSlide = useCallback(() => held.current, []);
  return useMemo(
    () => ({
      server,
      known,
      keep,
      status,
      setStatus,
      refused,
      setRefused,
      heldSlide,
    }),
    [server, known, keep, status, refused, setRefused, heldSlide],
  );
}

/** Take back the approvals the checks refused; the texts stay as they are. */
function withoutRefused(
  server: SlideEditorState,
  slides: SlideWork[],
): SlideWork[] {
  return newlyApproved(server.slides, slides).reduce(
    (open, slide) => withApproval(open, slide.index, false),
    slides,
  );
}

/** How a save that did not work ended. */
function endOf(error: unknown): SaveStatus {
  if (isDraftChanged(error)) {
    return SAVE_STATUS.CONFLICT;
  }
  return refusalCode(error) === REFUSAL_CODES.FONTS_UNREACHABLE
    ? SAVE_STATUS.WITHOUT_FONT
    : SAVE_STATUS.FAILED;
}

/** Deals with a refused save; true when saving can go on. */
function useRecover(
  { slides, onBusy }: SaveLoopInput,
  { known, setStatus, setRefused }: SavedSlides,
): (error: unknown) => boolean {
  const { now, correct } = slides;
  return useCallback(
    (error) => {
      const refusal = refusalOf(error);
      const open = withoutRefused(known(), now());
      const reopens = changedSlides(now(), open).length > 0;
      if (refusal?.code === REFUSAL_CODES.HELD && reopens) {
        setRefused(refusal.issues);
        correct(open);
        return true;
      }
      setStatus(endOf(error));
      if (isBusy(error)) {
        onBusy();
      }
      return false;
    },
    [now, correct, known, setStatus, setRefused, onBusy],
  );
}

/** Saves until nothing is left, one request at a time; null when it did not work. */
export function useSaveLoop(
  input: SaveLoopInput,
  saved: SavedSlides,
): () => Promise<SlideEditorState | null> {
  const { projectId, slides } = input;
  const { now, correct } = slides;
  const { known, keep, setStatus } = saved;
  const recover = useRecover(input, saved);
  const running = useRef<Promise<SlideEditorState | null> | null>(null);

  const saveAll = useCallback(async (): Promise<SlideEditorState | null> => {
    while (isUnsaved(known(), now())) {
      setStatus(SAVE_STATUS.SAVING);
      try {
        const sent = workOf(nextSave(known().slides, now()));
        const state = await saveSlides(projectId, known(), sent);
        keep(state);
        correct(adopted(now(), sent, state));
      } catch (error) {
        if (!recover(error)) {
          return null;
        }
      }
    }
    setStatus(SAVE_STATUS.SAVED);
    return known();
  }, [projectId, now, correct, known, keep, setStatus, recover]);

  return useCallback(() => {
    running.current ??= saveAll().finally(() => {
      running.current = null;
    });
    return running.current;
  }, [saveAll]);
}
