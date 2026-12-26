import { useCallback, useEffect } from "react";
import { AUTOSAVE_DELAY_MS, SAVE_STATUS } from "../constants";
import { workOf } from "../lib/slides";
import { isUnsaved, useSavedSlides, useSaveLoop } from "./use-save-loop";
import { readSlides } from "./use-slide-queries";
import type { Autosave, SaveLoopInput } from "./types";

/** Ask before the browser leaves with a change that is not saved. */
function useWarnBeforeLeaving(unsaved: boolean): void {
  useEffect(() => {
    if (!unsaved) {
      return;
    }
    const warn = (event: BeforeUnloadEvent): void => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [unsaved]);
}

/**
 * Saves a moment after the last change, each time naming the draft it started from.
 * Leaving the page saves what is left.
 */
export function useAutosave(input: SaveLoopInput): Autosave {
  const { projectId } = input;
  const { now, history } = input.slides;
  const saved = useSavedSlides(input);
  const save = useSaveLoop(input, saved);
  const { server, known, keep, status, setStatus, setRefused } = saved;

  const readNewer = useCallback(async () => {
    const base = known().slides;
    const state = await readSlides(projectId);
    keep(state);
    setStatus(SAVE_STATUS.SAVED);
    return { base, newer: workOf(state.slides) };
  }, [projectId, known, keep, setStatus]);

  const unsaved = isUnsaved(server, history.slides);
  const waiting = unsaved && status !== SAVE_STATUS.CONFLICT;
  useEffect(() => {
    if (!waiting) {
      return;
    }
    const timer = setTimeout(() => void save(), AUTOSAVE_DELAY_MS);
    return () => clearTimeout(timer);
  }, [waiting, history.slides, save]);
  useEffect(
    () => () => {
      if (isUnsaved(known(), now())) {
        void save();
      }
    },
    [known, now, save],
  );
  useWarnBeforeLeaving(unsaved);

  return {
    server,
    status:
      unsaved && status === SAVE_STATUS.SAVED ? SAVE_STATUS.SAVING : status,
    refused: saved.refused,
    save,
    readNewer,
    forgetRefused: useCallback(() => setRefused([]), [setRefused]),
    meetConflict: useCallback(
      () => setStatus(SAVE_STATUS.CONFLICT),
      [setStatus],
    ),
  };
}
