/** Gherkin: frontend/tests/features/beta-rehearsal-ae0659.feature */
import { describe, expect, it } from "vitest";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/editorial";
import { mergeWorkflowState } from "./use-editorial-workflow-utils";
import { isWorkflowReady } from "./workflow-readiness";

const IMAGES_GATE: EditorialWorkflowState = {
  project_id: "project-1",
  current_phase: "images",
  phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
  research_findings: [],
  outline: [],
  slide_drafts: [],
  image_assets: [],
  status: "draft",
};

describe("the images gate", () => {
  /** Scenario: The pictures are drawn by the template */
  it("is ready without images when the template draws them", () => {
    expect(isWorkflowReady({ ...IMAGES_GATE, takes_artwork: false })).toBe(
      true,
    );
  });

  /** Scenario: The pictures are drawn by the template */
  it("stays ready after a live update that does not repeat the flag", () => {
    const previous: EditorialWorkflowState = {
      ...IMAGES_GATE,
      current_phase: "design",
      takes_artwork: false,
    };
    const merged = mergeWorkflowState("project-1", previous, {
      phase: "images",
      phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    });
    expect(isWorkflowReady(merged)).toBe(true);
  });

  /** Scenario: The pictures are generated */
  it.each([true, undefined])("waits for an image otherwise (%s)", (flag) => {
    const state = { ...IMAGES_GATE, takes_artwork: flag };
    expect(isWorkflowReady(state)).toBe(false);
    expect(isWorkflowReady({ ...state, image_assets: ["/1.png"] })).toBe(true);
  });
});
