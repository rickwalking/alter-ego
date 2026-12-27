import { describe, expect, it } from "vitest";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/editorial";
import {
  hasBlockingPresentationViolations,
  isWarningViolation,
  listPresentationViolations,
  violationLimit,
} from "./presentation-review-utils";
import { resolveLocalizedSlides } from "./presentation-slide-resolution";

const baseState: EditorialWorkflowState = {
  project_id: "project-1",
  current_phase: EDITORIAL_PHASES.CONTENT,
  phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
  research_findings: [],
  outline: [],
  slide_drafts: [],
  status: "draft",
};

describe("presentation review utils", () => {
  // Scenario: Invalid copy remains invalid after repair and blocks approval
  it("detects blocking presentation violations", () => {
    const state: EditorialWorkflowState = {
      ...baseState,
      presentation_validation: {
        validation_status: "invalid",
        validated_at: "2026-06-09T00:00:00.000Z",
        blocking: true,
        violations: [
          {
            code: "visible_emoji_forbidden",
            message: "Visible text must not contain decorative emoji",
            slide_index: 1,
            locale: "pt",
            field: "heading",
          },
        ],
      },
    };

    expect(hasBlockingPresentationViolations(state)).toBe(true);
    expect(listPresentationViolations(state)).toHaveLength(1);
  });

  it("prefers structured presentation fields on slide drafts over malformed localized slides", () => {
    const state: EditorialWorkflowState = {
      ...baseState,
      localized_slides: [
        {
          slide_index: 1,
          slide_type: "intro",
          presentation_pt: {
            slide_type: "intro",
            heading: "",
            body: "{'pt': {'heading': 'Bad'}}",
          },
          presentation_en: {
            slide_type: "intro",
            heading: "slide",
            body: "bad",
          },
        },
      ],
      slide_drafts: [
        {
          slide_index: 1,
          slide_type: "intro",
          presentation_pt: {
            slide_type: "intro",
            heading: "Good PT",
            body: "Subtitle PT",
          },
          presentation_en: {
            slide_type: "intro",
            heading: "Good EN",
            body: "Subtitle EN",
          },
        },
      ],
    };

    const localized = resolveLocalizedSlides(state);

    expect(localized[0]?.presentation_pt.heading).toBe("Good PT");
    expect(localized[0]?.presentation_en.heading).toBe("Good EN");
  });

  it("falls back to slide drafts when localized slides are absent", () => {
    const state: EditorialWorkflowState = {
      ...baseState,
      slide_drafts: [
        {
          slide_index: 1,
          slide_type: "intro",
          title: "Hook",
          draft_text: "Subtitle",
        },
      ],
    };

    const localized = resolveLocalizedSlides(state);

    expect(localized).toHaveLength(1);
    expect(localized[0]?.presentation_pt.heading).toBe("Hook");
    expect(localized[0]?.presentation_pt.body).toBe("Subtitle");
  });
});

/** Gherkin: tests/features/carousel_pt_casing_severity.feature (warning-tier violations render distinctly from blockers). */
describe("violation severity styling (AE-0312)", () => {
  it("classifies warning-severity casing violations as warnings", () => {
    expect(
      isWarningViolation({
        code: "heading_not_sentence_case_pt",
        message: "warn",
        severity: "warning",
      }),
    ).toBe(true);
  });

  it("treats a blocker and an absent severity as non-warning", () => {
    expect(
      isWarningViolation({
        code: "heading_empty",
        message: "x",
        severity: "blocker",
      }),
    ).toBe(false);
    expect(isWarningViolation({ code: "heading_empty", message: "x" })).toBe(
      false,
    );
  });
});

describe("violationLimit", () => {
  // Scenario: A length violation names its limit
  it("reads the limit the message carries, and nothing where it carries none", () => {
    expect(
      violationLimit({
        code: "body_too_long",
        message: "body exceeds max 220 characters (got 300)",
      }),
    ).toBe(220);
    expect(
      violationLimit({ code: "body_too_long", message: "too long" }),
    ).toBeNull();
  });
});
