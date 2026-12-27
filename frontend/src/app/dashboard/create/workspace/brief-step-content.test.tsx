/** Gherkin: tests/features/agent-status-ae0739.feature */
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { useEditorialWorkflow } from "@/modules/editorial";
import type { EditorialWorkflowState } from "@/modules/publishing";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import { BriefStepContent } from "./brief-step-content";

vi.mock("./create-draft-blog-preview", () => ({
  CreateDraftBlogPreview: () => null,
}));
vi.mock("./create-source-materials", () => ({
  CreateSourceMaterials: () => null,
}));
vi.mock("./create-materials-gate", () => ({
  CreateMaterialsGate: () => <button type="button">start</button>,
}));
vi.mock("./create-run-progress-banner", () => ({
  CreateRunProgressBanner: ({ state }: { state: EditorialWorkflowState }) => (
    <p>{state.run_phase}</p>
  ),
}));

function show(state: Partial<EditorialWorkflowState> | null): void {
  const workflow = {
    state,
    loading: state !== null,
    error: null,
    hasActiveWorkflow: state !== null,
    refreshState: vi.fn(),
  } as unknown as ReturnType<typeof useEditorialWorkflow>;
  render(
    <BriefStepContent
      project={{ topic: "Topic" } as CarouselProjectResponse}
      projectId="p1"
      sourceCount={0}
      workflowStarted={state !== null}
      onStartWorkflow={vi.fn()}
      onSourcesChange={vi.fn()}
      editorialWorkflow={workflow}
    />,
  );
}

describe("the first step of a carousel", () => {
  // Scenario: The box shows from the click on start
  it("shows who works while the research is made", () => {
    show({ phase_status: "in_progress", run_phase: "research" });
    expect(screen.getByText("research")).toBeInTheDocument();
    expect(screen.queryByText("start")).not.toBeInTheDocument();
  });

  it("offers to start when nothing runs", () => {
    show(null);
    expect(screen.getByText("start")).toBeInTheDocument();
  });
});
