"use client";

import { CreateWorkspaceSidebar } from "@/app/dashboard/create/create-workspace-sidebar";
import { SlidesStep } from "@/app/dashboard/create/workspace/slides-step";
import { SlidesStepTools } from "@/app/dashboard/create/workspace/slides-step-tools";
import { showsSlideEditor } from "@/app/dashboard/create/workspace/slides-written";
import {
  WorkspaceStepContent,
  type LoadedProject,
} from "./create-workspace-parts";
import { useWorkspaceRecovery } from "./create-workspace-recovery";
import { drawingFont } from "./drawing-font";
import type { WorkspaceRecovery } from "./types";
import type { CreateWorkspace } from "./use-create-workspace";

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
