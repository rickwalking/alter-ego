"use client";

import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { StudioTeamCard } from "@/modules/studio-team";
import { CreateWorkspaceSidebar } from "@/app/dashboard/create/create-workspace-sidebar";
import { CreateGenerationLog } from "@/app/dashboard/create/workspace/create-generation-log";
import { SlidesStep } from "@/app/dashboard/create/workspace/slides-step";
import { SlidesStepTools } from "@/app/dashboard/create/workspace/slides-step-tools";
import { showsSlideEditor } from "@/app/dashboard/create/workspace/slides-written";
import { isPublishReady } from "@/app/dashboard/create/review/readiness";
import { ReviewPage } from "@/app/dashboard/create/review/review-page";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import {
  FailedRun,
  WorkspaceStepContent,
  type LoadedProject,
} from "./create-workspace-parts";
import { useWorkspaceRecovery } from "./create-workspace-recovery";
import { drawingFont } from "./drawing-font";
import type { WorkspaceRecovery } from "./types";
import type { CreateWorkspace } from "./use-create-workspace";

interface BodyProps {
  workspace: CreateWorkspace;
  project: LoadedProject;
  recovery: WorkspaceRecovery;
}

const LAYOUT_GRID_CLASS =
  "grid grid-cols-1 gap-6 md:grid-cols-[minmax(0,1fr)_360px]";

/** The editor over the full width, with the rest of the page below it. */
function SlidesBody({
  workspace,
  recovery,
  children,
}: Readonly<{
  workspace: CreateWorkspace;
  recovery: WorkspaceRecovery;
  children: React.ReactNode;
}>): React.ReactElement {
  const { projectId, editorialWorkflow, activeStepId } = workspace;
  return (
    <div {...tabPanel(activeStepId)} className="space-y-6">
      {recovery.reprocessControl}
      {recovery.retryControl}
      <SlidesStep
        projectId={projectId}
        workflow={editorialWorkflow}
        fontClassName={drawingFont.className}
      />
      <div className={LAYOUT_GRID_CLASS}>
        <SlidesStepTools
          projectId={projectId}
          workflow={editorialWorkflow}
          live={workspace.workflowStepId === activeStepId}
        />
        {children}
      </div>
    </div>
  );
}

function tabPanel(
  stepId: string,
): Pick<React.ComponentProps<"div">, "role" | "id" | "aria-labelledby"> {
  return {
    role: "tabpanel",
    id: `create-step-${stepId}`,
    "aria-labelledby": `create-tab-${stepId}`,
  };
}

/** The review over the full width, with who made the carousel below it. */
function ReviewBody({
  workspace,
  project,
  recovery,
}: Readonly<BodyProps>): React.ReactElement {
  const { editorialWorkflow, projectId, generationLog } = workspace;
  const { state, refreshState } = editorialWorkflow;
  const failed = state?.phase_status === WORKFLOW_PHASE_STATUS.FAILED;
  return (
    <div {...tabPanel(CREATE_STEP_IDS.REVIEW)} className="space-y-10">
      {failed ? null : recovery.reprocessControl}
      {failed ? null : recovery.retryControl}
      <ReviewPage
        project={project}
        workflow={editorialWorkflow}
        refetchProject={workspace.projectQuery.refetch}
        failedCard={<FailedRun workspace={workspace} recovery={recovery} />}
      />
      <div className="mx-auto grid max-w-[1360px] items-start gap-6 md:grid-cols-2">
        <StudioTeamCard
          carousel={{
            id: projectId,
            phase: state?.current_phase,
            phaseStatus: state?.phase_status,
            onBehind: refreshState,
          }}
        />
        <CreateGenerationLog query={generationLog} />
      </div>
    </div>
  );
}

/** The step with what stands beside it, and a Retry toast that outlives its button. */
export function WorkspaceBody({
  workspace,
  project,
}: Readonly<{
  workspace: CreateWorkspace;
  project: LoadedProject;
}>): React.ReactElement {
  const recovery = useWorkspaceRecovery(workspace);
  const { activeStepId, editorialWorkflow } = workspace;
  if (
    activeStepId === CREATE_STEP_IDS.REVIEW &&
    isPublishReady(project, editorialWorkflow.state)
  ) {
    return (
      <>
        <ReviewBody
          workspace={workspace}
          project={project}
          recovery={recovery}
        />
        {recovery.retryToast}
      </>
    );
  }
  const sidebar = (
    <CreateWorkspaceSidebar
      project={project}
      workflowState={editorialWorkflow.state}
      activeStepId={activeStepId}
      projectId={workspace.projectId}
      generationLog={workspace.generationLog}
      onStepBehind={editorialWorkflow.refreshState}
    />
  );
  return (
    <>
      {showsSlideEditor(activeStepId, editorialWorkflow.state) ? (
        <SlidesBody workspace={workspace} recovery={recovery}>
          {sidebar}
        </SlidesBody>
      ) : (
        <div className={LAYOUT_GRID_CLASS}>
          <div {...tabPanel(activeStepId)}>
            <WorkspaceStepContent
              workspace={workspace}
              project={project}
              recovery={recovery}
            />
          </div>
          {sidebar}
        </div>
      )}
      {recovery.retryToast}
    </>
  );
}
