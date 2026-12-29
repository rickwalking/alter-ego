"use client";

import type { ComponentProps } from "react";
import { CreateWorkflowArtifacts } from "@/app/dashboard/create/workspace/create-workflow-artifacts";
import { CreatePhaseReview } from "@/app/dashboard/create/workspace/create-phase-review";
import { CreateWorkflowProgress } from "@/app/dashboard/create/workspace/create-workflow-progress";
import { CreateWorkflowControls } from "@/app/dashboard/create/workspace/create-workflow-controls";
import type { CreateStepId } from "@/app/dashboard/create/step-ids";
import {
  approvalGates,
  stepVisibility,
  useWorkflowFeedback,
  useWorkflowLifecycle,
  type CreateWorkflowApi,
} from "./create-workflow-panel-state";
import {
  HistoricalStepView,
  PhaseEventBadges,
  WorkflowPanelFrame,
  WorkflowErrorAlert,
  WorkflowPanelHeader,
  WorkflowRunNotices,
} from "./create-workflow-panel-parts";

interface CreateWorkflowPanelProps {
  projectId: string;
  topic: string;
  audience: string;
  brief: string;
  sources?: { title: string; content: string; source_type?: string }[];
  autoStart?: boolean;
  onPublished?: () => void;
  workflow: CreateWorkflowApi;
  viewStepId: CreateStepId;
  workflowStepId: CreateStepId;
}

/** What a person changes in the sources at the research review, sent at once. */
function sourceChanges(
  revise: CreateWorkflowApi["revise"],
): Pick<
  ComponentProps<typeof CreatePhaseReview>,
  "onRemoveSource" | "onPasteText"
> {
  return {
    onRemoveSource: (position) => {
      void revise("", { removedSources: [position] });
    },
    onPasteText: (position, text) => {
      void revise("", { pastedTexts: [{ position, text }] });
    },
  };
}

export function CreateWorkflowPanel({
  projectId,
  topic,
  audience,
  brief,
  sources,
  autoStart,
  onPublished,
  workflow,
  viewStepId,
  workflowStepId,
}: Readonly<CreateWorkflowPanelProps>): React.JSX.Element {
  const { state, phaseEvents, loading, error, revise } = workflow;
  useWorkflowLifecycle(
    workflow,
    { autoStart, input: { topic, audience, brief, sources } },
    onPublished,
  );
  const feedback = useWorkflowFeedback(state, revise);
  const gates = approvalGates(state);
  const view = stepVisibility(
    state,
    { viewStepId, workflowStepId },
    workflow.awaitingHumanReview,
  );

  if (view.isHistoricalStep && state) {
    return (
      <HistoricalStepView
        workflow={workflow}
        viewStepId={viewStepId}
        state={state}
      />
    );
  }

  return (
    <WorkflowPanelFrame>
      <WorkflowPanelHeader workflow={workflow} />
      <WorkflowRunNotices workflow={workflow} />

      <WorkflowErrorAlert error={error} />

      {view.isLiveStep ? <CreateWorkflowProgress state={state} /> : null}

      <CreateWorkflowArtifacts state={state} />

      {state && view.showPhaseReview && (
        <CreatePhaseReview
          projectId={projectId}
          state={state}
          {...(view.showLiveControls && !loading
            ? sourceChanges(revise)
            : undefined)}
        />
      )}

      {state && (
        <CreateWorkflowControls
          state={state}
          showLiveControls={view.showLiveControls}
          loading={loading}
          {...feedback}
          approve={(options) => {
            void workflow.approve(options);
          }}
          {...gates}
        />
      )}

      <PhaseEventBadges
        phaseEvents={phaseEvents}
        currentPhase={state?.current_phase}
      />
    </WorkflowPanelFrame>
  );
}
