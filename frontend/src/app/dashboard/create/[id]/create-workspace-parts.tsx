"use client";

import { useTranslations } from "next-intl";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { BG_CARD, TEXT_DIM } from "@/constants/neon";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import { WorkflowFailedCard } from "@/modules/editorial";
import { BriefStepContent } from "@/app/dashboard/create/workspace/brief-step-content";
import { slidesWithoutPicture } from "@/app/dashboard/create/workspace/create-workflow-progress";
import { WorkflowStepContent } from "@/app/dashboard/create/workspace/workflow-step-content";
import { useWorkspaceRecovery } from "./create-workspace-recovery";
import type { WorkspaceRecovery } from "./types";
import type { CreateWorkspace } from "./use-create-workspace";

const briefCardStyle = {
  background: BG_CARD,
  border: "1px solid rgb(var(--rgb-fg) / 0.06)",
  borderRadius: "8px",
  padding: "20px",
};

const goToPublishButtonStyle = {
  marginTop: "16px",
  padding: "10px 16px",
  borderRadius: "6px",
  border: "none",
  background:
    "linear-gradient(135deg, rgb(var(--rgb-accent)) 0%, rgb(var(--rgb-accent-end)) 100%)",
  color: "rgb(var(--rgb-ground))",
  fontWeight: 700,
  fontSize: "13px",
  cursor: "pointer",
};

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

function PublishStepCard({
  onGoToPublish,
}: Readonly<{
  onGoToPublish: () => void;
}>): React.ReactElement {
  const t = useTranslations("create");
  return (
    <div style={briefCardStyle}>
      <p style={{ fontSize: "13px", color: TEXT_DIM, marginTop: 0 }}>
        {t("publishStep.hint")}
      </p>
      <button
        type="button"
        onClick={onGoToPublish}
        style={goToPublishButtonStyle}
      >
        {t("publishStep.goToPublish")}
      </button>
    </div>
  );
}

type LoadedProject = NonNullable<CreateWorkspace["projectQuery"]["data"]>;

/** The active step's body: failed card, publish hand-off, brief or a phase. */
function WorkspaceStepContent({
  workspace,
  project,
  recovery,
}: Readonly<{
  workspace: CreateWorkspace;
  project: LoadedProject;
  recovery: WorkspaceRecovery;
}>): React.ReactElement {
  const { editorialWorkflow, activeStepId, projectId, starter } = workspace;
  const { reprocessControl, retryControl, retryPending, startOverLabel } =
    recovery;
  const state = editorialWorkflow.state;
  if (state?.phase_status === WORKFLOW_PHASE_STATUS.FAILED) {
    return (
      <>
        {reprocessControl}
        <WorkflowFailedCard
          currentPhase={state.current_phase}
          errorMessage={state.error_message}
          onRetry={() => {
            void starter.handleRetryWorkflow();
          }}
          isRetrying={starter.retrying}
          recoveryAction={retryControl}
          restartLabel={startOverLabel}
          restartDisabled={retryPending}
          slidesWithoutPicture={slidesWithoutPicture(state)}
        />
      </>
    );
  }
  if (activeStepId === CREATE_STEP_IDS.PUBLISH) {
    return (
      <>
        {reprocessControl}
        {retryControl}
        <PublishStepCard onGoToPublish={workspace.navigation.goToPublish} />
      </>
    );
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

/** The step body, and a Retry toast that outlives the Retry button. */
export function WorkspaceStepBody({
  workspace,
  project,
}: Readonly<{
  workspace: CreateWorkspace;
  project: LoadedProject;
}>): React.ReactElement {
  const recovery = useWorkspaceRecovery(workspace);
  return (
    <>
      <WorkspaceStepContent
        workspace={workspace}
        project={project}
        recovery={recovery}
      />
      {recovery.retryToast}
    </>
  );
}
