/** Gherkin: tests/features/beta-rehearsal-ae0659.feature */
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi } from "vitest";
import type { ComponentProps } from "react";
import { DeploymentProvider } from "@/components/providers";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { BriefStepContent } from "./brief-step-content";
import { CreateFinalReviewTabs } from "./create-final-review-tabs";
import { ContentPhaseReview } from "./phase-review/content-phase-review";
import { ResearchPhaseReview } from "./phase-review/research-phase-review";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("./create-draft-blog-preview", () => ({
  CreateDraftBlogPreview: () => <p>blog draft</p>,
}));
vi.mock("./create-source-materials", () => ({
  CreateSourceMaterials: () => null,
}));

const POLICY = "educational_v1";
const state = {
  project_id: "p",
  current_phase: "final_review",
  phase_status: "awaiting_human",
  presentation_policy_version: POLICY,
  research_findings: [
    { source: "Lei", key_points: ["1", "2", "3", "4", "5", "sexto artigo"] },
    { source: "Curta", key_points: ["um só"] },
  ],
  slide_drafts: [
    {
      slide_index: 1,
      slide_type: "summary",
      presentation_pt: {
        slide_type: "summary",
        heading: "O **prazo**",
        body: "",
        summary_points: [{ title: "**Avisar**", body: "a seguradora" }],
      },
      presentation_en: {
        slide_type: "summary",
        heading: "The <strong>deadline</strong>",
        body: "",
        summary_points: [],
      },
    },
  ],
} as unknown as EditorialWorkflowState;

function show(ui: React.ReactElement, personal: boolean): void {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DeploymentProvider personal={personal}>{ui}</DeploymentProvider>
    </QueryClientProvider>,
  );
}

const review = (
  <CreateFinalReviewTabs
    projectId="p"
    state={state}
    onCopySaved={() => Promise.resolve()}
  />
);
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
  it("has no blog or linkedin tab and no blog draft", () => {
    show(
      <>
        {review}
        {brief}
      </>,
      false,
    );
    const tabs = screen.getAllByRole("tab").map((tab) => tab.textContent);
    expect(tabs).toEqual(["Carousel", "Caption", "Quality"]);
    expect(screen.queryByText("blog draft")).not.toBeInTheDocument();
  });

  // Scenario: A company reads finished text
  it("shows emphasis in bold and the slide type in words", () => {
    show(<ContentPhaseReview state={state} />, false);
    for (const bold of ["prazo", "deadline", "Avisar"]) {
      expect(screen.getByText(bold).tagName).toBe("STRONG");
    }
    expect(document.body.textContent).not.toMatch(/\*\*|<strong>/);
    expect(screen.getByText("Summary")).toBeVisible();
    expect(screen.queryByText(new RegExp(POLICY))).not.toBeInTheDocument();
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
  // Scenario: A carousel that is never scored has no quality tab (AE-0735)
  it("keeps its tabs, the blog draft, the stored text and the open list", () => {
    show(
      <>
        {review}
        {brief}
        <ResearchPhaseReview state={state} />
      </>,
      true,
    );
    const tabs = screen.getAllByRole("tab").map((tab) => tab.textContent);
    expect(tabs).toEqual(["Carousel", "Blog", "Caption", "LinkedIn"]);
    expect(screen.getByText("blog draft")).toBeVisible();
    expect(screen.getByText("O **prazo**")).toBeVisible();
    expect(screen.getByText("The <strong>deadline</strong>")).toBeVisible();
    expect(screen.getByText("**Avisar**")).toBeVisible();
    expect(screen.getByText("summary")).toBeVisible();
    expect(screen.getByText(new RegExp(POLICY))).toBeVisible();
    expect(screen.getByText("sexto artigo")).toBeVisible();
  });
});
