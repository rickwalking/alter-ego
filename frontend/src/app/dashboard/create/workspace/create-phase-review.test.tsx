/** Gherkin: tests/features/slides-step-ae0742.feature */
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { CreatePhaseReview } from "./create-phase-review";

vi.mock("./phase-review/research-phase-review", () => ({
  ResearchPhaseReview: () => <div>research</div>,
}));
vi.mock("./phase-review/outline-phase-review", () => ({
  OutlinePhaseReview: () => <div>outline</div>,
}));
vi.mock("./phase-review/final-review-phase-review", () => ({
  FinalReviewPhaseReview: () => <div>final</div>,
}));

const state = (phase: string): EditorialWorkflowState =>
  ({ current_phase: phase }) as EditorialWorkflowState;

describe("what a step shows to review", () => {
  it.each([
    [EDITORIAL_PHASES.RESEARCH, "research"],
    [EDITORIAL_PHASES.OUTLINE, "outline"],
    [EDITORIAL_PHASES.FINAL_REVIEW, "final"],
  ])("shows the %s", (phase, shown) => {
    render(<CreatePhaseReview projectId="p1" state={state(phase)} />);
    expect(screen.getByText(shown)).toBeInTheDocument();
  });

  // Scenario: Texts and pictures are one step
  it.each([
    EDITORIAL_PHASES.CONTENT,
    EDITORIAL_PHASES.DESIGN,
    EDITORIAL_PHASES.IMAGES,
  ])("leaves %s to the editor of the slides", (phase) => {
    const { container } = render(
      <CreatePhaseReview projectId="p1" state={state(phase)} />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
