"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { BG_CARD, CYAN_GRADIENT, TEXT_DIM } from "@/constants/neon";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import {
  EDITORIAL_PHASES,
  EDITORIAL_WORKFLOW_STATUS,
} from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { OpenEditorLink } from "@/modules/slide-editor";
import { StudioTeamCard } from "@/modules/studio-team";
import type { GenerationLogView } from "@/modules/editorial";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import { CreateWorkflowArtifacts } from "@/app/dashboard/create/workspace/create-workflow-artifacts";
import { CreateGenerationLog } from "@/app/dashboard/create/workspace/create-generation-log";
import { ProjectSummaryCard } from "@/app/dashboard/create/workspace/project-summary-card";
import { WorkflowStatusBadge } from "@/app/dashboard/create/workspace/workflow-status-badge";
import { usePhaseLabel } from "@/app/dashboard/create/workspace/editorial-phase-labels";

const sidebarCardStyle = {
  background: BG_CARD,
  border: "1px solid rgb(var(--rgb-fg) / 0.06)",
  borderRadius: "8px",
  padding: "20px",
};

/** Beside a long step the pinned column scrolls by itself, so its end is reachable. */
const OWN_SCROLL_CLASS =
  "md:max-h-[calc(100dvh-100px)] md:overflow-y-auto md:overscroll-contain";

export interface CreateWorkspaceSidebarProps {
  project: CarouselProjectResponse;
  workflowState: EditorialWorkflowState | null;
  activeStepId: string;
  projectId: string;
  generationLog?: GenerationLogView;
  /** Reads the workflow again when it moved without this page. */
  onStepBehind: () => Promise<unknown>;
}

/** The phase fields the summary card shows (all null before a workflow). */
function summaryPhase(state: EditorialWorkflowState | null): {
  currentPhase: string | null;
  workflowStatus: string | null;
  phaseStatus: string | null;
} {
  return {
    currentPhase: state?.current_phase ?? null,
    workflowStatus: state?.workflow_status ?? null,
    phaseStatus: state?.phase_status ?? null,
  };
}

const PHASES_WITH_SLIDES: ReadonlySet<string> = new Set([
  EDITORIAL_PHASES.CONTENT,
  EDITORIAL_PHASES.DESIGN,
  EDITORIAL_PHASES.IMAGES,
  EDITORIAL_PHASES.FINAL_REVIEW,
  EDITORIAL_PHASES.PUBLISHED,
]);

/** Whether there are slides to edit: not while their first texts are written. */
function slidesAreWritten(state: EditorialWorkflowState | null): boolean {
  if (!state?.current_phase || !PHASES_WITH_SLIDES.has(state.current_phase)) {
    return false;
  }
  return (
    state.current_phase !== EDITORIAL_PHASES.CONTENT ||
    state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN
  );
}

/** The running phase with its status badge, once a workflow has a phase. */
function ActivePhaseCard({
  workflowState,
}: Readonly<{
  workflowState: EditorialWorkflowState | null;
}>): React.ReactElement | null {
  const t = useTranslations("create");
  const phaseLabel = usePhaseLabel();
  if (!workflowState?.current_phase) {
    return null;
  }
  return (
    <div style={sidebarCardStyle}>
      <h3 style={{ fontSize: "14px", fontWeight: 700, marginBottom: "8px" }}>
        {t("workspace.workflowTitle")}
      </h3>
      <div className="flex items-center gap-2">
        <span style={{ fontSize: "12px", color: TEXT_DIM }}>
          {t("workspace.activePhase")}
        </span>
        <WorkflowStatusBadge
          status={workflowState.phase_status}
          label={phaseLabel(workflowState.current_phase)}
        />
      </div>
    </div>
  );
}

export function CreateWorkspaceSidebar({
  project,
  workflowState,
  activeStepId,
  projectId,
  generationLog,
  onStepBehind,
}: Readonly<CreateWorkspaceSidebarProps>): React.ReactElement {
  const t = useTranslations("create");

  const showPublishCta =
    workflowState?.workflow_status ===
      EDITORIAL_WORKFLOW_STATUS.APPROVED_FOR_PUBLISH ||
    activeStepId === CREATE_STEP_IDS.PUBLISH;

  return (
    <div
      className={OWN_SCROLL_CLASS}
      style={{
        position: "sticky",
        top: "84px",
        alignSelf: "start",
        display: "flex",
        flexDirection: "column",
        gap: "16px",
      }}
    >
      <ProjectSummaryCard
        topic={project.topic}
        audience={project.audience}
        niche={project.niche}
        {...summaryPhase(workflowState)}
      />

      {showPublishCta && (
        <Link
          href={DASHBOARD_ROUTES.CREATE_PUBLISH(projectId)}
          style={{
            display: "block",
            width: "100%",
            padding: "12px",
            borderRadius: "6px",
            border: "none",
            background: CYAN_GRADIENT,
            color: "rgb(var(--rgb-ground))",
            fontSize: "13px",
            fontWeight: 700,
            textAlign: "center",
            textDecoration: "none",
          }}
        >
          {t("publishCta")}
        </Link>
      )}

      <ActivePhaseCard workflowState={workflowState} />

      <OpenEditorLink
        projectId={projectId}
        ready={slidesAreWritten(workflowState)}
      />

      <StudioTeamCard
        carousel={{
          id: projectId,
          phase: workflowState?.current_phase,
          phaseStatus: workflowState?.phase_status,
          onBehind: onStepBehind,
        }}
      />

      <CreateGenerationLog query={generationLog} />

      <CreateWorkflowArtifacts state={workflowState} />
    </div>
  );
}
