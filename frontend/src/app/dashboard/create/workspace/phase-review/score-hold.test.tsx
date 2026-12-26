import { describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { DeploymentProvider } from "@/components/providers";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { CreateFinalReviewTabs } from "../create-final-review-tabs";
import { QualityTab } from "./final-review-quality-tab";
import { ScoreHold } from "./score-hold";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("./content-phase-review", () => ({ ContentPhaseReview: () => null }));

/** Gherkin: tests/features/final-score-hold-ae0705.feature. */

function state(
  scores: Record<string, unknown>,
  phaseStatus = "awaiting_human",
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: "final_review",
    phase_status: phaseStatus,
    rubric_scores: scores,
  } as EditorialWorkflowState;
}

function scored(clarity: Record<string, unknown>): Record<string, unknown> {
  return {
    rubric_name: "QA",
    overall_score: 70,
    criteria: [
      { id: "proof", name: "Prova", score: 90, threshold: 80, passed: true },
      { id: "clarity", name: "Clareza", threshold: 70, ...clarity },
    ],
  };
}

const LOW = { score: 60, passed: false, feedback: "Encurte.", slides: [2, 5] };

describe("ScoreHold", () => {
  /** Scenario: A low score is named with its slides */
  it.each([
    [[2, 5], "Clareza: 60 out of 100, minimum 70 (slides 2, 5)"],
    [[3, "x"], "Clareza: 60 out of 100, minimum 70 (slide 3)"],
    [undefined, "Clareza: 60 out of 100, minimum 70"],
  ])("names the score and slides %j", (slides, text) => {
    render(<ScoreHold state={state(scored({ ...LOW, slides }))} />);
    const [row, ...others] = screen.getAllByRole("listitem");
    expect(row).toHaveTextContent(`${text}Encurte.`);
    expect(others).toEqual([]);
    expect(screen.getByRole("status")).toHaveTextContent("approve again");
  });

  /** Scenario: A carousel that could not be scored says so */
  it("says that the scoring failed", () => {
    const failed = state({ not_scored: true });
    render(<ScoreHold state={failed} />);
    expect(screen.getByRole("status")).toHaveTextContent("could not be scored");
    render(<QualityTab state={failed} emptyText="no scores" />);
    expect(screen.getByText("no scores")).toBeInTheDocument();
  });

  /** Scenario: Nothing is said when nothing holds the approval */
  it.each([
    ["the scores pass", state(scored({ score: 80, passed: true }))],
    ["there are no scores", state({})],
    ["it is approved", state(scored(LOW), "approved")],
  ])("is silent when %s", (_case, given) => {
    render(<ScoreHold state={given} />);
    expect(screen.queryByRole("status")).toBeNull();
  });

  /** Scenario: The personal studio has no hold */
  it.each([
    [true, 0],
    [false, 1],
  ])("on the page of a personal studio (%s) shows %i", (personal, shown) => {
    render(
      <QueryClientProvider client={new QueryClient()}>
        <DeploymentProvider personal={personal}>
          <CreateFinalReviewTabs
            projectId="p1"
            state={state(scored(LOW))}
            onCopySaved={() => Promise.resolve()}
          />
        </DeploymentProvider>
      </QueryClientProvider>,
    );
    expect(screen.queryAllByText(/^Clareza: 60 out of 100/)).toHaveLength(
      shown,
    );
  });
});
