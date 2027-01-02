import { useCallback, useEffect, useMemo, useState } from "react";
import type { SlideVersionSlides, SlideWork } from "@/schemas/slide-editor";
import { NO_LOOK } from "@/schemas/slide-look";
import { LANGUAGE_PT } from "../constants";
import { toTyped } from "../lib/inline-text";
import { undoOnKey } from "../lib/live-texts";
import { areComing } from "../lib/pictures";
import { wholeWords } from "../lib/selection";
import { slideAt } from "../lib/slides";
import type {
  EditorView,
  PlaceSeen,
  SlideEditing,
  TextPart,
  TextRange,
} from "../types";
import { useDrawing } from "./use-slide-queries";
import { useSlidesWork } from "./use-slides-work";
import type { EditorViewInput } from "./types";

const NO_SLIDE: SlideWork = {
  index: 1,
  texts: {},
  sizes: {},
  approved: false,
  look: NO_LOOK,
  lists: {},
};

type Steps = Pick<EditorView, "undo" | "redo">;
type Place = Pick<EditorView, "current" | "language" | "selected" | "version"> &
  Pick<EditorView, "show" | "setLanguage" | "select" | "seeVersion">;

/** Where to open: where the person was, as far as it still exists, or the start. */
function firstPlace(
  { server: { languages }, slides }: SlideEditing,
  start: PlaceSeen | null,
): PlaceSeen {
  const known = slides.find(({ index }) => index === start?.slide) ?? slides[0];
  const same = languages.find((each) => each === start?.language);
  return {
    slide: known?.index ?? 1,
    language: same ?? languages[0] ?? LANGUAGE_PT,
  };
}

/** The slide, language, text and version a person looks at. */
function usePlace(editing: SlideEditing, start: PlaceSeen | null): Place {
  const [first] = useState(() => firstPlace(editing, start));
  const [current, setCurrent] = useState(first.slide);
  const [language, setLanguage] = useState(first.language);
  const [selected, select] = useState<string | null>(null);
  const [version, setVersion] = useState<SlideVersionSlides | null>(null);
  const show = useCallback((slide: number): void => {
    setCurrent(slide);
    select(null);
  }, []);
  const seeVersion = useCallback((next: SlideVersionSlides | null): void => {
    setVersion(next);
    select(null);
  }, []);
  return {
    current,
    language,
    selected,
    version,
    show,
    setLanguage,
    select,
    seeVersion,
  };
}

type Part = Pick<EditorView, "part" | "choose">;

/** The words selected in the open text, forgotten once it is another text. */
function usePart(place: Place, slide: SlideWork): Part {
  const { language, selected } = place;
  const [chosen, setChosen] = useState<TextPart | null>(null);
  const texts = slide.texts[language];
  const { index } = slide;
  const choose = useCallback(
    (path: string, range: TextRange | null): void => {
      const text = toTyped(texts?.[path] ?? "");
      const words = range && wholeWords(text, range);
      setChosen(words && { slide: index, language, path, text, ...words });
    },
    [texts, index, language],
  );
  const known =
    chosen?.slide === index &&
    chosen.language === language &&
    chosen.path === selected &&
    chosen.text === toTyped(texts?.[chosen.path] ?? "");
  return { part: known ? chosen : null, choose };
}

/** Undo and redo, by button and keyboard; the slide they change is shown. */
function useSteps(
  { undo, redo }: SlideEditing,
  locked: boolean,
  reveal: (slide: number) => void,
): Steps {
  const go = useCallback(
    (move: () => number | null): void => {
      const slide = locked ? null : move();
      if (slide !== null) {
        reveal(slide);
      }
    },
    [locked, reveal],
  );
  const back = useCallback(() => go(undo), [go, undo]);
  const on = useCallback(() => go(redo), [go, redo]);
  useEffect(() => {
    const onKey = (event: KeyboardEvent): void =>
      undoOnKey(event, { undo: back, redo: on });
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [back, on]);
  return { undo: back, redo: on };
}

/** What is on the page, and how to go somewhere else in it. */
export function useEditorView(input: EditorViewInput): EditorView {
  const { projectId, editing, readOnly, pictures, beingDrawn } = input;
  const place = usePlace(editing, input.start);
  const { current, version, show } = place;
  const locked = readOnly || version !== null;
  const reveal = useCallback(
    (slide: number): void => {
      if (slide !== current) {
        show(slide);
      }
    },
    [current, show],
  );
  const steps = useSteps(editing, locked, reveal);
  const drawn = useDrawing({
    projectId,
    language: place.language,
    revision: editing.server.revision,
    basedOn: editing.server.based_on,
    version: version?.number ?? null,
    coming: areComing(pictures),
  });
  const work = useSlidesWork(input, drawn.drawing);
  const slides = version?.slides ?? editing.slides;
  const slide = useMemo(
    () => slideAt(slides, current) ?? slides[0] ?? NO_SLIDE,
    [slides, current],
  );
  return {
    projectId,
    ...place,
    ...usePart(place, slide),
    ...steps,
    editing,
    slides,
    slide,
    readOnly: locked,
    textsLocked:
      locked || (editing.server.texts_final && place.language === LANGUAGE_PT),
    pictures,
    beingDrawn,
    work,
    drawing: drawn.drawing,
    drawingFailed: drawn.failed,
    retryDrawing: drawn.retry,
  };
}
