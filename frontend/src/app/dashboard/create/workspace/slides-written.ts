import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { CREATE_STEP_IDS, type CreateStepId } from "../step-ids";
import type { EditorialWorkflowState } from "@/modules/publishing";

const PHASES_WITH_SLIDES: ReadonlySet<string> = new Set([
  EDITORIAL_PHASES.CONTENT,
  EDITORIAL_PHASES.DESIGN,
  EDITORIAL_PHASES.IMAGES,
  EDITORIAL_PHASES.FINAL_REVIEW,
  EDITORIAL_PHASES.PUBLISHED,
]);

/** Whether there are slides to edit: not while their first texts are written. */
export function slidesAreWritten(
  state: EditorialWorkflowState | null,
): boolean {
  if (!state?.current_phase || !PHASES_WITH_SLIDES.has(state.current_phase)) {
    return false;
  }
  return (
    state.current_phase !== EDITORIAL_PHASES.CONTENT ||
    state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN ||
    (state.localized_slides?.length ?? 0) > 0
  );
}

/** Whether the step on the page is the editor of the slides. */
export function showsSlideEditor(
  stepId: CreateStepId,
  state: EditorialWorkflowState | null,
): boolean {
  return (
    stepId === CREATE_STEP_IDS.SLIDES &&
    slidesAreWritten(state) &&
    state?.phase_status !== WORKFLOW_PHASE_STATUS.FAILED
  );
}
