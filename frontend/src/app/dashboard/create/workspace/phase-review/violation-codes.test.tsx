import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { DeploymentProvider } from "@/components/providers";
import { ContentViolationList } from "./content-phase-violations";

/** Gherkin: tests/features/review-labels-ae0715.feature. */

const CODE = "claim_law_unsourced";
const PROBLEM = {
  code: CODE,
  message: "Slide 2 names no source",
  slide_index: 2,
  locale: "pt",
  severity: "warning" as const,
};

function renderProblem(personal: boolean): void {
  render(
    <DeploymentProvider personal={personal}>
      <ContentViolationList violations={[PROBLEM]} />
    </DeploymentProvider>,
  );
}

describe("the code of a problem", () => {
  /** Scenario: A company reads problems without their code */
  it("is not shown to a company", () => {
    renderProblem(false);
    expect(screen.getAllByRole("listitem")).toHaveLength(1);
    expect(screen.getByText(/shows no source/)).toBeInTheDocument();
    expect(screen.queryByText(CODE)).toBeNull();
  });

  /** Scenario: The personal studio keeps the code */
  it("stays in the personal studio", () => {
    renderProblem(true);
    expect(screen.getAllByText(CODE)).toHaveLength(1);
  });
});
