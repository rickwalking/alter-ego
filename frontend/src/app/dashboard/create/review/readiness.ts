import { CONTENT_MODES } from "@/constants/create";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_STATUS,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";

const READY_PHASES: ReadonlySet<string> = new Set([
  EDITORIAL_PHASES.FINAL_REVIEW,
  EDITORIAL_PHASES.PUBLISHED,
]);

const RADAR_CONTENT_MODE = "news_analysis";
const POV_CONTENT_MODES: ReadonlySet<string> = new Set([
  CONTENT_MODES.POV,
  CONTENT_MODES.POV_NEWS,
]);

/**
 * The publish artifacts (PDF, slide images) and the actions that
 * rebuild or edit them exist only once the workflow reached the final review
 * (or was approved). A project with no editorial workflow state (legacy
 * pipeline) is ready when it has a PDF.
 */
export function isPublishReady(
  project: Pick<CarouselProjectResponse, "pdf_path">,
  workflow: EditorialWorkflowState | null,
): boolean {
  if (!workflow) {
    return Boolean(project.pdf_path);
  }
  return isApproved(workflow) || READY_PHASES.has(workflow.current_phase);
}

/** Whether the carousel is approved, so it may be published. */
export function isApproved(workflow: EditorialWorkflowState | null): boolean {
  return (
    workflow?.workflow_status === EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH
  );
}

/** Files that are not those of the present slides. */
export type WaitingFiles = "making" | "missing" | "owed";

const LAST_STEP_AT_REST: ReadonlySet<string> = new Set([
  WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
  WORKFLOW_PHASE_STATUS.APPROVED,
  WORKFLOW_PHASE_STATUS.FAILED,
]);

/**
 * What the carousel waits for before it can be approved or published; null when its
 * files are there. A carousel read before its last step does not know them yet.
 */
export function waitingFiles(
  project: Pick<CarouselProjectResponse, "files">,
  workflow: EditorialWorkflowState | null,
): WaitingFiles | null {
  if (
    !workflow ||
    !READY_PHASES.has(workflow.current_phase) ||
    !LAST_STEP_AT_REST.has(workflow.phase_status) ||
    project.files === "ready"
  ) {
    return null;
  }
  return project.files ?? "making";
}

/**
 * Whether somebody is making the files now. Files that are only owed are not being made,
 * as far as anyone knows, and a step that failed makes nothing.
 */
export function areFilesUnderWay(
  project: Pick<CarouselProjectResponse, "files">,
  workflow: EditorialWorkflowState | null,
): boolean {
  if (waitingFiles(project, workflow) === "making") {
    return true;
  }
  return (
    workflow?.phase_status === WORKFLOW_PHASE_STATUS.IN_PROGRESS &&
    READY_PHASES.has(workflow.current_phase) &&
    project.files !== "ready"
  );
}

const COVER_SLIDE = 1;

/** The slides to mark while they are made again: all of them, or the one with the cover. */
export function slidesBeingMade(
  numbers: readonly number[],
  { all, cover }: { all: boolean; cover: boolean },
): ReadonlySet<number> {
  if (all) {
    return new Set(numbers);
  }
  return new Set(cover ? [COVER_SLIDE] : []);
}

/** The Radar IA layout templates only fit Radar IA projects. */
export function offersRadarTemplates(
  project: Pick<CarouselProjectResponse, "content_mode">,
): boolean {
  return (project.content_mode ?? RADAR_CONTENT_MODE) === RADAR_CONTENT_MODE;
}

/** The slide-1 cover picker belongs to Ponto de Vista projects only. */
export function offersCoverPicker(
  project: Pick<CarouselProjectResponse, "content_mode">,
): boolean {
  return POV_CONTENT_MODES.has(project.content_mode ?? RADAR_CONTENT_MODE);
}
