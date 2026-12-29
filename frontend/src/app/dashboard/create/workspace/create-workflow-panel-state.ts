"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_STATUS,
  type FinalReviewSendBackPhase,
} from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import {
  hasBlockingPresentationViolations,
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
export type CreateWorkflowApi = ReturnType<typeof useEditorialWorkflow>;
type WorkflowState = EditorialWorkflowState | null;

const PHASE_REVIEW_STEPS: ReadonlySet<CreateStepId> = new Set([
  CREATE_STEP_IDS.RESEARCH,
  CREATE_STEP_IDS.OUTLINE,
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
 * The step a wish goes back to; the current one when nothing is named. At the design
 * step only new texts can answer it.
 */
function revisedPhase(
  phase: string | undefined,
  chosen: FinalReviewSendBackPhase,
): FinalReviewSendBackPhase | undefined {
  if (phase === EDITORIAL_PHASES.FINAL_REVIEW) {
    return chosen;
  }
  return phase === EDITORIAL_PHASES.DESIGN
    ? EDITORIAL_PHASES.CONTENT
    : undefined;
}

/**
 * The request typed in the box. It leaves the box once it is sent; what was written
 * meanwhile stays, and so does a request that failed (the panel shows the error).
 */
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
    const targetPhase = revisedPhase(state?.current_phase, sendBackTarget);
    revise(trimmed, targetPhase && { targetPhase }).then(
      () => setFeedback((written) => (written === feedback ? "" : written)),
      () => undefined,
    );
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

export interface ApprovalGates {
  presentationApproveBlocked: boolean;
}

export function approvalGates(state: WorkflowState): ApprovalGates {
  return {
    presentationApproveBlocked: hasBlockingPresentationViolations(state),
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

export interface StepVisibility {
  isHistoricalStep: boolean;
  isLiveStep: boolean;
  showLiveControls: boolean;
  showPhaseReview: boolean;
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
    showPhaseReview:
      state !== null &&
      (live || historical) &&
      PHASE_REVIEW_STEPS.has(step.viewStepId),
  };
}
