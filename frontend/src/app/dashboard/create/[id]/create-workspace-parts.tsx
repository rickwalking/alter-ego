"use client";

import { useTranslations } from "next-intl";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import { WorkflowFailedCard } from "@/modules/editorial";
import { BriefStepContent } from "@/app/dashboard/create/workspace/brief-step-content";
import { slidesWithoutPicture } from "@/app/dashboard/create/workspace/live-pictures";
import { WorkflowStepContent } from "@/app/dashboard/create/workspace/workflow-step-content";
import type { WorkspaceRecovery } from "./types";
import type { CreateWorkspace } from "./use-create-workspace";

export function WorkspaceLoading(): React.ReactElement {
  return (
    <div
      className="flex flex-1 items-center justify-center text-white"
      style={{ minHeight: "40vh" }}
    >
      <NeonSpinner />
    </div>
  );
}

export function WorkspaceNotFound(): React.ReactElement {
  const t = useTranslations("create");
  return (
    <div className="flex flex-1 flex-col p-7 text-white">
      <NeonTopBar
        title={t("topBar.title")}
        breadcrumb={[{ label: t("topBar.project") }]}
      />
      <p className="mt-6 text-red-400">{t("errors.projectNotFound")}</p>
    </div>
  );
}

export type LoadedProject = NonNullable<
  CreateWorkspace["projectQuery"]["data"]
>;

interface FailedRunProps {
  workspace: CreateWorkspace;
  recovery: WorkspaceRecovery;
}

/** What broke, and how to try again. */
export function FailedRun({
  workspace,
  recovery,
}: Readonly<FailedRunProps>): React.ReactElement | null {
  const { editorialWorkflow, starter } = workspace;
  const { state } = editorialWorkflow;
  if (state?.phase_status !== WORKFLOW_PHASE_STATUS.FAILED) {
    return null;
  }
  return (
    <WorkflowFailedCard
      currentPhase={state.current_phase}
      errorMessage={state.error_message}
      onRetry={() => {
        void starter.handleRetryWorkflow();
      }}
      isRetrying={starter.retrying}
      recoveryAction={recovery.reprocessControl ?? recovery.retryControl}
      restartLabel={recovery.startOverLabel}
      restartDisabled={recovery.retryPending}
      checkingRecovery={recovery.checking}
      slidesWithoutPicture={slidesWithoutPicture(state)}
    />
  );
}

/** The active step's body: failed card, brief or a phase. */
export function WorkspaceStepContent({
  workspace,
  project,
  recovery,
}: Readonly<{
  workspace: CreateWorkspace;
  project: LoadedProject;
  recovery: WorkspaceRecovery;
}>): React.ReactElement {
  const { editorialWorkflow, activeStepId, projectId, starter } = workspace;
  const { reprocessControl, retryControl } = recovery;
  const state = editorialWorkflow.state;
  if (state?.phase_status === WORKFLOW_PHASE_STATUS.FAILED) {
    return <FailedRun workspace={workspace} recovery={recovery} />;
  }
  if (activeStepId === CREATE_STEP_IDS.BRIEF) {
    return (
      <BriefStepContent
        project={project}
        projectId={projectId}
        sourceCount={workspace.projectSources.length}
        workflowStarted={starter.workflowStarted}
        onStartWorkflow={starter.handleStartWorkflow}
        onSourcesChange={workspace.setProjectSources}
        editorialWorkflow={editorialWorkflow}
      />
    );
  }
  return (
    <>
      {reprocessControl}
      {retryControl}
      <WorkflowStepContent
        project={project}
        projectId={projectId}
        activeStepId={activeStepId}
        sources={workspace.sources}
        workflowStarted={starter.workflowStarted}
        editorialWorkflow={editorialWorkflow}
        publishedProject={workspace.publishedProject}
        onPublished={workspace.setPublishedProject}
      />
    </>
  );
}
