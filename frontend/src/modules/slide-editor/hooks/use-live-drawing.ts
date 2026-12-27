import { useMemo } from "react";
import { toStored } from "../lib/inline-text";
import type { EditorView, LiveDrawing } from "../types";
import { useTextName } from "./use-text-name";

/** The slide on the page as its drawing needs it, to be typed on. */
export function useLiveDrawing(
  view: EditorView,
  onMeasured: (pixels: number | null) => void,
): LiveDrawing {
  const names = useTextName();
  const { slide, language, selected, readOnly, select, choose, undo, redo } =
    view;
  const { type } = view.editing;
  return useMemo(
    () => ({
      texts: slide.texts[language] ?? {},
      names,
      selected,
      look: slide.look,
      locked: readOnly || slide.approved,
      select,
      choose,
      undo,
      redo,
      onMeasured,
      type: (path, text) =>
        type({ slide: slide.index, language, path }, toStored(text, language)),
    }),
    [
      slide,
      language,
      names,
      selected,
      readOnly,
      select,
      choose,
      undo,
      redo,
      onMeasured,
      type,
    ],
  );
}
