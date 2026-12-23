"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_STATUS,
  PERSONA_VOICE_MATCH_MIN_SCORE,
  type FinalReviewSendBackPhase,
} from "@/constants/editorial-workflow";
import type {
  EditorialWorkflowState,
  LocalizedSlideReview,
} from "@/modules/publishing";
import {
  hasBlockingPresentationViolations,
  localizedSlidesHaveBudgetViolations,
  resolveLocalizedSlides,
  slidesHaveCopyChanges,
  type useEditorialWorkflow,
  type WorkflowFeedback,
} from "@/modules/editorial";
import {
  CREATE_STEP_IDS,
  CREATE_STEP_TO_EDITORIAL_PHASE,
  EDITORIAL_PHASE_TO_STEP,
  isHistoricalCreateStep,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import { shouldShowLiveWorkflowControls } from "@/app/dashboard/create/workspace/create-workflow-live-controls";
import {
  personaScoreShortfalls,
  type PersonaScoreShortfall,
} from "@/app/dashboard/create/workspace/persona-score";
import {
  isPersonText,
  rewrittenSlides,
} from "@/app/dashboard/create/workspace/person-text";

export type CreateWorkflowApi = ReturnType<typeof useEditorialWorkflow>;
type WorkflowState = EditorialWorkflowState | null;

const PHASE_REVIEW_STEPS: ReadonlySet<CreateStepId> = new Set([
  CREATE_STEP_IDS.RESEARCH,
  CREATE_STEP_IDS.OUTLINE,
  CREATE_STEP_IDS.CONTENT,
  CREATE_STEP_IDS.REVIEW,
]);

/** The start input of an auto-started workflow. */
export interface WorkflowStartInput {
  topic: string;
  audience: string;
  brief: string;
  sources?: WorkflowStartSource[];
}

interface WorkflowStartSource {
  title: string;
  content: string;
  source_type?: string;
}

const NO_SOURCES: WorkflowStartSource[] = [];

/** Start the workflow once when asked to; report an approved publish. */
export function useWorkflowLifecycle(
  workflow: CreateWorkflowApi,
  { autoStart, input }: { autoStart?: boolean; input: WorkflowStartInput },
  onPublished: (() => void) | undefined,
): void {
  const startedRef = useRef(false);
  const { hasActiveWorkflow, start } = workflow;
  const { topic, audience, brief } = input;
  const sources = input.sources ?? NO_SOURCES;
  useEffect(() => {
    if (!autoStart || startedRef.current || hasActiveWorkflow) {
      return;
    }
    startedRef.current = true;
    void start({ topic, audience, brief, sources });
  }, [autoStart, hasActiveWorkflow, topic, audience, brief, sources, start]);

  const workflowStatus = workflow.state?.workflow_status;
  useEffect(() => {
    if (
      workflowStatus === EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH &&
      onPublished
    ) {
      onPublished();
    }
  }, [workflowStatus, onPublished]);
}

/**
 * Local content-slide edits, dropped when the upstream state advances.
 *
 * Any lock-version change (e.g. after an approval) drops the edits, once and
 * one way: an older version read back later does not restore them. Adjusted
 * during render, not in an effect.
 */
export function useContentEdits(state: WorkflowState): {
  contentSlides: LocalizedSlideReview[];
  contentHasEdits: boolean;
  /** The slides whose Portuguese words the person changed. */
  rewritten: ReadonlySet<number>;
  setEditedContentSlides: (slides: LocalizedSlideReview[]) => void;
} {
  const baseline = useMemo(
    () => (state ? resolveLocalizedSlides(state) : []),
    [state],
  );
  const lockVersion = state?.lock_version;
  const [edited, setEdited] = useState<LocalizedSlideReview[] | null>(null);
  const [seenLockVersion, setSeenLockVersion] = useState(lockVersion);
  if (seenLockVersion !== lockVersion) {
    setSeenLockVersion(lockVersion);
    setEdited(null);
  }
  const rewritten = useMemo(
    () => rewrittenSlides(baseline, edited ?? baseline),
    [baseline, edited],
  );
  return {
    rewritten,
    contentSlides: edited ?? baseline,
    contentHasEdits: edited !== null && slidesHaveCopyChanges(baseline, edited),
    setEditedContentSlides: setEdited,
  };
}

export function useWorkflowFeedback(
  state: WorkflowState,
  revise: CreateWorkflowApi["revise"],
): WorkflowFeedback {
  const t = useTranslations("editorialWorkflow");
  const [feedback, setFeedback] = useState("");
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [sendBackTarget, setSendBackTarget] =
    useState<FinalReviewSendBackPhase>(EDITORIAL_PHASES.CONTENT);

  const handleRevise = (): void => {
    const trimmed = feedback.trim();
    if (!trimmed) {
      setFeedbackError(t("feedback.required"));
      return;
    }
    setFeedbackError(null);
    const reviseOptions =
      state?.current_phase === EDITORIAL_PHASES.FINAL_REVIEW
        ? { targetPhase: sendBackTarget }
        : undefined;
    void Promise.resolve(revise(trimmed, reviseOptions)).then(() => {
      setFeedback("");
    });
  };

  return {
    feedback,
    setFeedback,
    feedbackError,
    setFeedbackError,
    sendBackTarget,
    setSendBackTarget,
    handleRevise,
  };
}

/** What the voice check needs to know about a company's content step. */
export interface PersonTextInput {
  /** The personal studio has no exception: every low score holds. */
  personal: boolean;
  rewritten: ReadonlySet<number>;
}

function goesAheadAsPersonText(
  item: PersonaScoreShortfall,
  scores: Record<string, unknown> | undefined,
  { personal, rewritten }: PersonTextInput,
): boolean {
  if (personal) {
    return false;
  }
  return (
    (item.slideNumber !== null && rewritten.has(item.slideNumber)) ||
    isPersonText(scores?.[item.key])
  );
}

/**
 * The slides below the persona bar, named, or null.
 *
 * Uses one 0-100 scale (a 0-10 answer reads x10) and ignores unscored slides,
 * as the backend gate does. On a company's carousel a text the person wrote is
 * not held; the note names those slides.
 */
export function usePersonaShortfallDetail(
  state: WorkflowState,
  input: PersonTextInput,
): {
  personaApproveBlocked: boolean;
  personaShortfallDetail: string | null;
  personTextNote: string | null;
} {
  const t = useTranslations("editorialWorkflow");
  const low =
    state?.current_phase === EDITORIAL_PHASES.CONTENT
      ? personaScoreShortfalls(state.persona_scores)
      : [];
  const ours = low.filter((item) =>
    goesAheadAsPersonText(item, state?.persona_scores, input),
  );
  const held = low.filter((item) => !ours.includes(item));
  const named = (items: PersonaScoreShortfall[]): string =>
    items
      .map((item) =>
        t("persona.slideScore", {
          slide: item.slideNumber ?? item.key,
          score: item.score,
        }),
      )
      .join(", ");
  const detail = t(
    input.personal
      ? "persona.belowThresholdSlides"
      : "persona.belowThresholdCompany",
    { slides: named(held), threshold: PERSONA_VOICE_MATCH_MIN_SCORE },
  );
  return {
    personaApproveBlocked: held.length > 0,
    personaShortfallDetail: held.length > 0 ? detail : null,
    personTextNote:
      ours.length > 0
        ? t("persona.personText", {
            slides: ours.map((item) => item.slideNumber ?? item.key).join(", "),
          })
        : null,
  };
}

export interface ApprovalGates {
  presentationApproveBlocked: boolean;
  editBudgetBlocked: boolean;
  designReviseBlocked: boolean;
  showPublishLink: boolean;
}

/**
 * Approval blockers that do not depend on the persona scores.
 *
 * A plain revise is disabled at the design gate while blocking content-level
 * violations exist: only direct edits or a content send-back resolve them, so a
 * revise there is a provable no-op.
 */
export function approvalGates(
  state: WorkflowState,
  content: { contentSlides: LocalizedSlideReview[]; contentHasEdits: boolean },
): ApprovalGates {
  const phase = state?.current_phase;
  return {
    presentationApproveBlocked: hasBlockingPresentationViolations(state),
    editBudgetBlocked:
      phase === EDITORIAL_PHASES.CONTENT &&
      content.contentHasEdits &&
      localizedSlidesHaveBudgetViolations(
        content.contentSlides,
        state?.presentation_policy_version,
      ),
    designReviseBlocked:
      phase === EDITORIAL_PHASES.DESIGN &&
      (hasBlockingPresentationViolations(state) ||
        Boolean(state?.design_recovery_hint)),
    showPublishLink:
      state?.workflow_status === EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH,
  };
}

/** Which step is viewed, and what the panel shows for it. */
export interface StepView {
  viewStepId: CreateStepId;
  workflowStepId: CreateStepId;
}

function isLiveStep(state: WorkflowState, step: StepView): boolean {
  const phase = state?.current_phase;
  return (
    CREATE_STEP_TO_EDITORIAL_PHASE[step.viewStepId] !== undefined &&
    phase !== undefined &&
    EDITORIAL_PHASE_TO_STEP[phase] === step.viewStepId &&
    step.viewStepId === step.workflowStepId
  );
}

function isContentPhase(state: WorkflowState): boolean {
  return state?.current_phase === EDITORIAL_PHASES.CONTENT;
}

function hasImagePromptsToShow(
  state: WorkflowState,
  viewStepId: CreateStepId,
): boolean {
  return (
    viewStepId === CREATE_STEP_IDS.IMAGES &&
    (state?.slide_image_prompts?.length ?? 0) > 0
  );
}

export interface StepVisibility {
  isHistoricalStep: boolean;
  isLiveStep: boolean;
  showLiveControls: boolean;
  contentEditable: boolean;
  showPhaseReview: boolean;
  showImagePromptReview: boolean;
}

/** The research and outline gates also show what is reviewed. */
export function stepVisibility(
  state: WorkflowState,
  step: StepView,
  awaitingHumanReview: boolean,
): StepVisibility {
  const live = isLiveStep(state, step);
  const historical = isHistoricalCreateStep(
    step.viewStepId,
    step.workflowStepId,
  );
  const showLiveControls = shouldShowLiveWorkflowControls({
    state,
    ...step,
    awaitingHumanReview,
  });
  return {
    isHistoricalStep: state !== null && historical,
    isLiveStep: live,
    showLiveControls,
    contentEditable: showLiveControls && isContentPhase(state),
    showPhaseReview:
      state !== null &&
      (live || historical) &&
      PHASE_REVIEW_STEPS.has(step.viewStepId),
    showImagePromptReview: hasImagePromptsToShow(state, step.viewStepId),
  };
}

/** Revise callbacks for the content manual fixes and the design recovery. */
export interface RevisionActions {
  actionsLocked: boolean;
  designRecovery: {
    onSubmitEditedSlides: (slides: LocalizedSlideReview[]) => void;
    onSendBackToContent: (feedback: string) => void;
    disabled: boolean;
  };
  contentManualFixes: {
    onSubmit: (slides: LocalizedSlideReview[]) => void;
    submitting: boolean;
  };
}

/**
 * Actions lock while a run executes, so nothing mutates the project mid-run.
 * Design-step recovery means direct edits or a content send-back. For content
 * manual fixes the edits are the input, so an edits-only revise saves and
 * re-validates them without approving the content step.
 */
export function revisionActions(
  workflow: CreateWorkflowApi,
  showLiveControls: boolean,
): RevisionActions {
  const { revise } = workflow;
  const actionsLocked =
    workflow.loading ||
    workflow.state?.phase_status === WORKFLOW_PHASE_STATUS.IN_PROGRESS;
  const submitEditedSlides = (slides: LocalizedSlideReview[]): void => {
    void revise("", { editedLocalizedSlides: slides });
  };
  return {
    actionsLocked,
    designRecovery: {
      onSubmitEditedSlides: submitEditedSlides,
      onSendBackToContent: (feedback: string): void => {
        void revise(feedback, { targetPhase: EDITORIAL_PHASES.CONTENT });
      },
      disabled: actionsLocked || !showLiveControls,
    },
    contentManualFixes: {
      onSubmit: submitEditedSlides,
      submitting: actionsLocked,
    },
  };
}
