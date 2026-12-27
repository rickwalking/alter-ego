/** Gherkin: tests/features/beta-rehearsal-ae0659.feature */
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import type { ComponentProps } from "react";
import { DeploymentProvider } from "@/components/providers";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { BriefStepContent } from "./brief-step-content";
import { ResearchPhaseReview } from "./phase-review/research-phase-review";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("./create-draft-blog-preview", () => ({
  CreateDraftBlogPreview: () => <p>blog draft</p>,
}));
vi.mock("./create-source-materials", () => ({
  CreateSourceMaterials: () => null,
}));

const state = {
  project_id: "p",
  current_phase: "final_review",
  phase_status: "awaiting_human",
  research_findings: [
    { source: "Lei", key_points: ["1", "2", "3", "4", "5", "sexto artigo"] },
    { source: "Curta", key_points: ["um só"] },
  ],
  slide_drafts: [],
} as unknown as EditorialWorkflowState;

function show(ui: React.ReactElement, personal: boolean): void {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DeploymentProvider personal={personal}>{ui}</DeploymentProvider>
    </QueryClientProvider>,
  );
}

const brief = (
  <BriefStepContent
    {...({
      project: { topic: "t", audience: "a", niche: "n" },
      projectId: "p",
      sourceCount: 0,
      workflowStarted: true,
      editorialWorkflow: { loading: false, error: null },
    } as unknown as ComponentProps<typeof BriefStepContent>)}
  />
);

describe("a company's studio", () => {
  // Scenario: A company sees only what it uses
  it("has no blog draft", () => {
    show(brief, false);
    expect(screen.queryByText("blog draft")).not.toBeInTheDocument();
  });

  // Scenario: A long source is folded
  it("folds a long source and leaves a short one open", () => {
    show(<ResearchPhaseReview state={state} />, false);
    expect(screen.getByText("Show the 6 passages")).toBeVisible();
    expect(screen.getByText("sexto artigo")).not.toBeVisible();
    expect(screen.getByText("um só")).toBeVisible();
  });
});

describe("the personal studio", () => {
  // Scenario: The personal studio stays as it was
  it("keeps the blog draft and the open list", () => {
    show(
      <>
        {brief}
        <ResearchPhaseReview state={state} />
      </>,
      true,
    );
    expect(screen.getByText("blog draft")).toBeVisible();
    expect(screen.getByText("sexto artigo")).toBeVisible();
  });
});
