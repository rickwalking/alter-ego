import { useCallback, useMemo } from "react";
import { useTranslations } from "next-intl";
import { toStored } from "../lib/inline-text";
import { withMove } from "../lib/moves";
import type { EditorView, LiveDrawing } from "../types";
import { useTextName } from "./use-text-name";

/** Put a part of the slide on the page somewhere else; one way there is one step. */
function useMove({ slide, editing }: EditorView): LiveDrawing["move"] {
  const { index } = slide;
  const { restyle } = editing;
  return useCallback(
    (part, move) =>
      restyle({
        slide: index,
        change: (before) => withMove(before, part, move),
        control: `move ${part}`,
      }),
    [index, restyle],
  );
}

/** The slide on the page as its drawing needs it, to be typed on. */
export function useLiveDrawing(
  view: EditorView,
  onMeasured: (pixels: number | null) => void,
): LiveDrawing {
  const names = useTextName();
  const moveName = useTranslations("slideEditor.move")("handle");
  const { slide, language, selected, textsLocked, readOnly } = view;
  const { select, choose, undo, redo } = view;
  const { type, server } = view.editing;
  const move = useMove(view);
  const { fonts } = server;
  return useMemo(
    () => ({
      texts: slide.texts[language] ?? {},
      names,
      selected,
      look: slide.look,
      language,
      fonts,
      locked: textsLocked,
      fixed: readOnly,
      moveName,
      select,
      choose,
      undo,
      redo,
      onMeasured,
      move,
      type: (path, text) =>
        type({ slide: slide.index, language, path }, toStored(text, language)),
    }),
    [
      slide,
      language,
      fonts,
      names,
      selected,
      textsLocked,
      readOnly,
      moveName,
      select,
      choose,
      undo,
      redo,
      onMeasured,
      type,
      move,
    ],
  );
}
