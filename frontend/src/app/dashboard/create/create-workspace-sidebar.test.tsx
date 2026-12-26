import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CreateWorkspaceSidebar } from "./create-workspace-sidebar";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import { NEON_CYAN, NEON_MAGENTA, NEON_RED } from "@/constants/neon";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import type { StudioTeamCardProps } from "@/modules/studio-team/types";
import type { EditorialWorkflowState } from "@/modules/publishing";

vi.mock("@/modules/studio-team", () => ({
  StudioTeamCard: ({ carousel }: StudioTeamCardProps) => (
    <div>
      team of {carousel?.id} at {carousel?.phase} {carousel?.phaseStatus}
    </div>
  ),
}));

/**
 * The active-phase status badge renders the phase name ("Content",
 * the translated name, not the raw id) as its label; its accessible name is
 * "Content, <status>" so it is uniquely identifiable.
 */
function phaseBadge(): HTMLElement | undefined {
  return screen
    .getAllByText("Content")
    .find((el) => el.getAttribute("aria-label")?.startsWith("Content,"));
}

const project = {
  topic: "AI safety",
  audience: "Engineers",
  niche: "Security",
} as unknown as CarouselProjectResponse;

const baseState: EditorialWorkflowState = {
  project_id: "p1",
  current_phase: "content",
  phase_status: WORKFLOW_PHASE_STATUS.IN_PROGRESS,
  research_findings: [],
  outline: [],
  slide_drafts: [],
  status: "draft",
};

describe("CreateWorkspaceSidebar", () => {
  /**
   * Given the editorial workflow has phase_status "failed"
   * When the sidebar renders
   * Then the active-phase status badge uses the red (error) variant
   */
  // Scenario: Sidebar shows failure via the red status badge (AE-0284 v2)
  it("shows the current phase as a red (failed) status badge when failed", () => {
    render(
      <CreateWorkspaceSidebar
        project={project}
        workflowState={{
          ...baseState,
          phase_status: WORKFLOW_PHASE_STATUS.FAILED,
        }}
        activeStepId="outline"
        projectId="p1"
        onStepBehind={() => Promise.resolve()}
      />,
    );

    const badge = phaseBadge();
    expect(badge).toBeDefined();
    expect(badge).toHaveStyle({ color: NEON_RED });
    expect(screen.getByText("team of p1 at content failed")).toBeVisible();
  });

  /**
   * Given the editorial workflow is in "in_progress"
   * When the sidebar renders
   * Then the active-phase status badge uses the cyan (live) variant
   */
  // Scenario: Non-failed workflow shows the live (cyan) state, not the error red
  it("shows the in-progress phase as a cyan (live) badge, not red", () => {
    render(
      <CreateWorkspaceSidebar
        project={project}
        workflowState={baseState}
        activeStepId="outline"
        projectId="p1"
        onStepBehind={() => Promise.resolve()}
      />,
    );

    const badge = phaseBadge();
    expect(badge).toBeDefined();
    expect(badge).toHaveStyle({ color: NEON_CYAN });
  });

  // Scenario: awaiting human review draws attention (magenta), not red/cyan
  it("shows an awaiting-human phase as a magenta badge", () => {
    render(
      <CreateWorkspaceSidebar
        project={project}
        workflowState={{
          ...baseState,
          phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
        }}
        activeStepId="outline"
        projectId="p1"
        onStepBehind={() => Promise.resolve()}
      />,
    );

    const badge = phaseBadge();
    expect(badge).toBeDefined();
    expect(badge).toHaveStyle({ color: NEON_MAGENTA });
  });

  // Scenario: The way to the editor
  it.each([
    ["outline", WORKFLOW_PHASE_STATUS.AWAITING_HUMAN, false],
    ["content", WORKFLOW_PHASE_STATUS.IN_PROGRESS, false],
    ["content", WORKFLOW_PHASE_STATUS.AWAITING_HUMAN, true],
    ["images", WORKFLOW_PHASE_STATUS.IN_PROGRESS, true],
    ["final_review", WORKFLOW_PHASE_STATUS.APPROVED, true],
  ])("offers to edit the slides at %s, %s: %s", (phase, status, offered) => {
    render(
      <CreateWorkspaceSidebar
        project={project}
        workflowState={{
          ...baseState,
          current_phase: phase,
          phase_status: status,
        }}
        activeStepId="outline"
        projectId="p1"
        onStepBehind={() => Promise.resolve()}
      />,
    );
    const link = screen.queryByRole("link", { name: /Edit the slides/ });
    expect(link !== null).toBe(offered);
  });
});
