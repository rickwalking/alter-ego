/** Gherkin: tests/features/slides-step-ae0742.feature */
import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "@/test/utils";
import { CreateProgressSteps } from "./create-progress-steps";
import { CREATE_STEP_IDS } from "./step-ids";

const TAB_WIDTH = 100;

afterEach(() => {
  vi.restoreAllMocks();
});

describe("CreateProgressSteps", () => {
  // Scenario: A phone shows the step that is open
  it("moves the list to the open step", () => {
    vi.spyOn(HTMLElement.prototype, "offsetLeft", "get").mockImplementation(
      function (this: HTMLElement) {
        const tabs = [...(this.parentElement?.children ?? [])];
        return this.getAttribute("role") === "tab"
          ? tabs.indexOf(this) * TAB_WIDTH
          : 0;
      },
    );
    renderWithProviders(
      <CreateProgressSteps
        activeStepId={CREATE_STEP_IDS.SLIDES}
        onStepChange={vi.fn()}
      />,
    );
    expect(screen.getByRole("tablist").scrollLeft).toBe(3 * TAB_WIDTH);
  });
});
