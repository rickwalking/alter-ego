import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { StudioRole } from "@/schemas/studio-team";

/** Tab identifiers for the neon create workspace (6 steps). */
export const CREATE_STEP_IDS = {
  BRIEF: "brief",
  RESEARCH: "research",
  OUTLINE: "outline",
  SLIDES: "slides",
  REVIEW: "review",
  PUBLISH: "publish",
} as const;

export type CreateStepId =
  (typeof CREATE_STEP_IDS)[keyof typeof CREATE_STEP_IDS];

export const CREATE_STEP_ORDER: readonly CreateStepId[] = [
  CREATE_STEP_IDS.BRIEF,
  CREATE_STEP_IDS.RESEARCH,
  CREATE_STEP_IDS.OUTLINE,
  CREATE_STEP_IDS.SLIDES,
  CREATE_STEP_IDS.REVIEW,
  CREATE_STEP_IDS.PUBLISH,
];

/** Maps workflow phase → create tab (texts and pictures are made in one tab). */
export const EDITORIAL_PHASE_TO_STEP: Record<string, CreateStepId> = {
  [EDITORIAL_PHASES.RESEARCH]: CREATE_STEP_IDS.RESEARCH,
  [EDITORIAL_PHASES.OUTLINE]: CREATE_STEP_IDS.OUTLINE,
  [EDITORIAL_PHASES.CONTENT]: CREATE_STEP_IDS.SLIDES,
  [EDITORIAL_PHASES.DESIGN]: CREATE_STEP_IDS.SLIDES,
  [EDITORIAL_PHASES.IMAGES]: CREATE_STEP_IDS.SLIDES,
  [EDITORIAL_PHASES.FINAL_REVIEW]: CREATE_STEP_IDS.REVIEW,
  [EDITORIAL_PHASES.PUBLISHED]: CREATE_STEP_IDS.PUBLISH,
};

export const CREATE_STEP_TO_EDITORIAL_PHASE: Partial<
  Record<CreateStepId, string>
> = {
  [CREATE_STEP_IDS.RESEARCH]: EDITORIAL_PHASES.RESEARCH,
  [CREATE_STEP_IDS.OUTLINE]: EDITORIAL_PHASES.OUTLINE,
  [CREATE_STEP_IDS.SLIDES]: EDITORIAL_PHASES.CONTENT,
  [CREATE_STEP_IDS.REVIEW]: EDITORIAL_PHASES.FINAL_REVIEW,
};

/** Who of the team does each tab; the brief and publishing are the user's. */
export const CREATE_STEP_TO_ROLES: Partial<
  Record<CreateStepId, readonly StudioRole[]>
> = {
  [CREATE_STEP_IDS.RESEARCH]: ["research"],
  [CREATE_STEP_IDS.OUTLINE]: ["story"],
  [CREATE_STEP_IDS.SLIDES]: ["writing", "design"],
  [CREATE_STEP_IDS.REVIEW]: ["review"],
};

/** The names links used while texts and pictures were two tabs, and the step between. */
const EARLIER_STEP_IDS: ReadonlyMap<string, CreateStepId> = new Map([
  ["content", CREATE_STEP_IDS.SLIDES],
  ["design", CREATE_STEP_IDS.SLIDES],
  ["images", CREATE_STEP_IDS.SLIDES],
]);

export function isCreateStepId(value: string): value is CreateStepId {
  return (CREATE_STEP_ORDER as readonly string[]).includes(value);
}

export function parseCreateStepId(
  value: string | null | undefined,
): CreateStepId {
  if (value && isCreateStepId(value)) {
    return value;
  }
  return EARLIER_STEP_IDS.get(value ?? "") ?? CREATE_STEP_IDS.BRIEF;
}

export function stepIndex(stepId: CreateStepId): number {
  return CREATE_STEP_ORDER.indexOf(stepId);
}

export function resolveStepFromWorkflowPhase(
  currentPhase: string | undefined,
): CreateStepId {
  if (!currentPhase) {
    return CREATE_STEP_IDS.BRIEF;
  }
  return EDITORIAL_PHASE_TO_STEP[currentPhase] ?? CREATE_STEP_IDS.BRIEF;
}

export function completedStepsBefore(
  activeStepId: CreateStepId,
): CreateStepId[] {
  const index = stepIndex(activeStepId);
  if (index <= 0) {
    return [];
  }
  return CREATE_STEP_ORDER.slice(0, index);
}

/** True when the viewed tab is strictly before the workflow's current tab. */
export function isHistoricalCreateStep(
  viewStepId: CreateStepId,
  workflowStepId: CreateStepId,
): boolean {
  return stepIndex(viewStepId) < stepIndex(workflowStepId);
}

/** True when the viewed tab is ahead of the workflow's current tab. */
export function isFutureCreateStep(
  viewStepId: CreateStepId,
  workflowStepId: CreateStepId,
): boolean {
  return stepIndex(viewStepId) > stepIndex(workflowStepId);
}
