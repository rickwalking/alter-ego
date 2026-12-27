import { describe, it, expect } from "vitest";
import {
  CREATE_STEP_IDS,
  EDITORIAL_PHASE_TO_STEP,
  isFutureCreateStep,
  isHistoricalCreateStep,
  parseCreateStepId,
  resolveStepFromWorkflowPhase,
} from "@/app/dashboard/create/step-ids";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";

/** Gherkin: tests/features/slides-step-ae0742.feature */
describe("create step ids", () => {
  // Scenario: Texts and pictures are one step
  it.each([
    EDITORIAL_PHASES.CONTENT,
    EDITORIAL_PHASES.DESIGN,
    EDITORIAL_PHASES.IMAGES,
  ])("maps the %s phase to the slides", (phase) => {
    expect(resolveStepFromWorkflowPhase(phase)).toBe(CREATE_STEP_IDS.SLIDES);
  });

  // Scenario: A link to one of the two earlier steps opens the slides
  it.each([
    ["content", CREATE_STEP_IDS.SLIDES],
    ["design", CREATE_STEP_IDS.SLIDES],
    ["images", CREATE_STEP_IDS.SLIDES],
    ["slides", CREATE_STEP_IDS.SLIDES],
    // Scenario: The old addresses open the page
    ["publish", CREATE_STEP_IDS.REVIEW],
    ["toString", CREATE_STEP_IDS.BRIEF],
    [null, CREATE_STEP_IDS.BRIEF],
  ])("reads %s from a link as %s", (value, step) => {
    expect(parseCreateStepId(value)).toBe(step);
  });

  it("maps the published phase to the last tab", () => {
    expect(resolveStepFromWorkflowPhase(EDITORIAL_PHASES.PUBLISHED)).toBe(
      CREATE_STEP_IDS.REVIEW,
    );
    expect(EDITORIAL_PHASE_TO_STEP[EDITORIAL_PHASES.PUBLISHED]).toBe(
      CREATE_STEP_IDS.REVIEW,
    );
  });

  it("isHistoricalCreateStep when view is before workflow step", () => {
    expect(
      isHistoricalCreateStep(CREATE_STEP_IDS.OUTLINE, CREATE_STEP_IDS.SLIDES),
    ).toBe(true);
    expect(
      isHistoricalCreateStep(CREATE_STEP_IDS.SLIDES, CREATE_STEP_IDS.OUTLINE),
    ).toBe(false);
  });

  it("isFutureCreateStep when view is after workflow step", () => {
    expect(
      isFutureCreateStep(CREATE_STEP_IDS.REVIEW, CREATE_STEP_IDS.SLIDES),
    ).toBe(true);
    expect(
      isFutureCreateStep(CREATE_STEP_IDS.OUTLINE, CREATE_STEP_IDS.SLIDES),
    ).toBe(false);
  });
});
