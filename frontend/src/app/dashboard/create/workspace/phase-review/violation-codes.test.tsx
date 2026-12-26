import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { DeploymentProvider } from "@/components/providers";
import { ContentViolationList } from "./content-phase-violations";
import { ViolationList } from "./design-recovery-sections";

/** Gherkin: tests/features/review-labels-ae0715.feature. */

const CODE = "claim_law_unsourced";
const PROBLEM = {
  code: CODE,
  message: "Slide 2 names no source",
  slide_index: 2,
  locale: "pt",
  severity: "warning" as const,
};

function renderBoth(personal: boolean): void {
  render(
    <DeploymentProvider personal={personal}>
      <ContentViolationList violations={[PROBLEM]} />
      <ViolationList
        violations={[PROBLEM]}
        onSelect={vi.fn()}
        selectHint="open"
        slideLabel={(index) => `Slide ${index}`}
        severityLabel={() => "Warning"}
      />
    </DeploymentProvider>,
  );
}

describe("the code of a problem", () => {
  /** Scenario: A company reads problems without their code */
  it("is not shown to a company", () => {
    renderBoth(false);
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByText(/Slide 2 names no source/)).toBeInTheDocument();
    expect(screen.queryByText(CODE)).toBeNull();
  });

  /** Scenario: The personal studio keeps the code */
  it("stays in the personal studio", () => {
    renderBoth(true);
    expect(screen.getAllByText(CODE)).toHaveLength(2);
  });
});
