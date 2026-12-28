"use client";

import { useTranslations } from "next-intl";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { carouselDisplayTitle } from "@/lib/carousel-display-title";
import { CreateProgressSteps } from "@/app/dashboard/create/create-progress-steps";
import {
  CREATE_STEP_IDS,
  completedStepsBefore,
} from "@/app/dashboard/create/step-ids";
import { useCreateWorkspace } from "./use-create-workspace";
import { WorkspaceUnavailable, isMissing } from "./create-workspace-parts";
import {
  WorkspaceBodySkeleton,
  WorkspacePageSkeleton,
} from "./workspace-skeleton";
import { WorkspaceBody } from "./workspace-body";
import { BoardSequenceNavigation } from "./board-sequence-navigation";

export default function CreateWorkspacePage(): React.ReactElement {
  const t = useTranslations("create");
  const workspace = useCreateWorkspace();
  const { projectQuery, editorialWorkflow, activeStepId, workflowStepId } =
    workspace;
  const project = projectQuery.data;

  if (projectQuery.isLoading || editorialWorkflow.settling) {
    return <WorkspacePageSkeleton />;
  }
  if (!project || isMissing(projectQuery.error)) {
    return (
      <WorkspaceUnavailable
        error={projectQuery.error}
        onRetry={projectQuery.refetch}
      />
    );
  }

  const { hasActiveWorkflow } = editorialWorkflow;
  const progressActiveStep =
    hasActiveWorkflow && activeStepId === CREATE_STEP_IDS.BRIEF
      ? workflowStepId
      : activeStepId;

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: "Inter, system-ui, sans-serif" }}
    >
      <NeonTopBar
        title={t("topBar.title")}
        breadcrumb={[
          { label: t("topBar.projects"), href: DASHBOARD_ROUTES.WORKFLOW },
          { label: carouselDisplayTitle(project) },
        ]}
        actions={<BoardSequenceNavigation projectId={workspace.projectId} />}
      />

      <div className="p-7">
        <CreateProgressSteps
          activeStepId={progressActiveStep}
          onStepChange={workspace.navigation.pushStep}
          completedStepIds={
            hasActiveWorkflow ? completedStepsBefore(workflowStepId) : undefined
          }
        />

        {hasActiveWorkflow && progressActiveStep !== activeStepId ? (
          <WorkspaceBodySkeleton />
        ) : (
          <WorkspaceBody workspace={workspace} project={project} />
        )}
      </div>
    </div>
  );
}
