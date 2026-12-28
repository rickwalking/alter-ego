import type { SlideWork } from "@/schemas/slide-editor";
import { STAGE } from "../constants";
import type { EditorView, SlideEditing } from "../types";
import type { CarouselWork, SlideWorkKind } from "../types-work";
import { pictureOf } from "./pictures";
import { changedSlides, slideAt } from "./slides";

export const MAKING = "making";

const numbersOf = (slides: readonly SlideWork[]): number[] =>
  slides.map(({ index }) => index);

/** The slides that differ from their files, saved or not. */
function changedOnes({ server, slides }: SlideEditing): number[] {
  const unsaved = numbersOf(changedSlides(server.slides, slides));
  return numbersOf(slides).filter(
    (index) =>
      unsaved.includes(index) || slideAt(server.slides, index)?.changed,
  );
}

/**
 * The slides being written or made into files again. Those that changed when that is
 * known, otherwise all of them. Files that are only owed are not being made.
 */
export function slidesUpdating(
  editing: SlideEditing,
  { running, finishing, files }: CarouselWork,
): number[] {
  const every = numbersOf(editing.slides);
  if (running || files === MAKING) {
    return every;
  }
  if (!finishing || editing.server.stage !== STAGE.FINISHED) {
    return [];
  }
  const changed = changedOnes(editing);
  return changed.length > 0 ? changed : every;
}

/**
 * What the page says over the look a slide still has; null when nothing is done to it,
 * when it has no picture yet and says so itself, or when an earlier version is seen.
 */
export function workOn(view: EditorView, slide: number): SlideWorkKind | null {
  const { version, work } = view;
  const place = pictureOf(view, slide);
  if (version !== null || place === "drawing" || place === "queued") {
    return null;
  }
  if (work.redrawn.includes(slide)) {
    return "redrawing";
  }
  return work.updating.includes(slide) ? "updating" : null;
}
