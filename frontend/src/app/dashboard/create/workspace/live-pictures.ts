/**
 * The pictures of the slides, as the state tells them.
 *
 * ``phase_progress`` is untyped JSON and is never cleared when its step ends, so a
 * finished carousel still carries the list of its pictures. It is validated here, and
 * only counts as live work where pictures can really be in the making.
 */
import { z } from "zod";
import { SLIDE_GENERATION_STATUS } from "@/constants/create";
import {
  EDITORIAL_PHASES,
  PHASE_PROGRESS_TAG_TO_EDITORIAL_PHASE,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { carouselPhaseProgressSchema } from "@/schemas/carousel";
import type { SlideProgressItem } from "./slide-progress-grid";

/** Live progress may come without the tag of its phase. */
const progressSchema = carouselPhaseProgressSchema.extend({
  phase: z.string().optional(),
});

/** The pictures of the last try that `phase_progress` tells. */
function toldPictures(
  state: EditorialWorkflowState | null,
): SlideProgressItem[] {
  const parsed = progressSchema.safeParse(state?.phase_progress);
  if (!parsed.success) {
    return [];
  }
  const { phase, slides } = parsed.data;
  const isOfPictures =
    !phase ||
    (PHASE_PROGRESS_TAG_TO_EDITORIAL_PHASE[phase] ?? phase) ===
      EDITORIAL_PHASES.IMAGES;
  return isOfPictures ? (slides ?? []) : [];
}

function isUnfinished({ status }: SlideProgressItem): boolean {
  return (
    status === SLIDE_GENERATION_STATUS.PENDING ||
    status === SLIDE_GENERATION_STATUS.IN_FLIGHT
  );
}

function isRunning(state: EditorialWorkflowState): boolean {
  return (
    state.phase_status === WORKFLOW_PHASE_STATUS.IN_PROGRESS &&
    typeof state.waiting_ahead !== "number"
  );
}

/** The steps the workflow can name while pictures are drawn. */
const PICTURE_PHASES: ReadonlySet<string> = new Set([
  EDITORIAL_PHASES.DESIGN,
  EDITORIAL_PHASES.IMAGES,
]);

/**
 * The pictures being made now; empty when none is.
 *
 * After the design is approved the workflow still says "design" while they are drawn.
 * A list without an unfinished picture is the one of an earlier try.
 */
export function livePictures(
  state: EditorialWorkflowState | null,
): SlideProgressItem[] {
  if (!state || !isRunning(state) || !PICTURE_PHASES.has(state.current_phase)) {
    return [];
  }
  const pictures = toldPictures(state);
  return pictures.some(isUnfinished) ? pictures : [];
}

/** The slides whose picture failed in the last try of the pictures' step. */
export function slidesWithoutPicture(
  state: EditorialWorkflowState | null,
): number[] {
  if (state?.current_phase !== EDITORIAL_PHASES.IMAGES) {
    return [];
  }
  return toldPictures(state)
    .filter((slide) => slide.status === SLIDE_GENERATION_STATUS.FAILED)
    .map((slide) => slide.number);
}

/**
 * The slides that have a picture of their own. A carousel that was made before the
 * progress was kept only tells how many slides it has.
 */
export function pictureNumbers(state: EditorialWorkflowState | null): number[] {
  if (state?.takes_artwork === false) {
    return [];
  }
  const told = toldPictures(state).map(({ number }) => number);
  if (told.length > 0) {
    return told;
  }
  return (state?.localized_slides ?? []).map(({ slide_index }) => slide_index);
}
