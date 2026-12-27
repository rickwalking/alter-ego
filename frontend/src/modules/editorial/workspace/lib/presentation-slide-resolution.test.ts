/** Gherkin: frontend/tests/features/content-review-manual-fixes-ae0414.feature */
import { describe, expect, it } from "vitest";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type {
  EditorialWorkflowState,
  LocalizedSlideReview,
} from "@/modules/editorial/workspace/types-ai";
import { resolveLocalizedSlides } from "./presentation-slide-resolution";

function localized(index: number, heading: string): LocalizedSlideReview {
  return {
    slide_index: index,
    slide_type: "content",
    presentation_pt: { slide_type: "content", heading, body: `Corpo ${index}` },
    presentation_en: { slide_type: "content", heading, body: `Body ${index}` },
  };
}

function draft(
  index: number,
  withPresentation: boolean,
): Record<string, unknown> {
  const base = {
    slide_index: index,
    slide_type: "content",
    title: `Draft ${index}`,
  };
  if (!withPresentation) {
    return base;
  }
  return {
    ...base,
    presentation_pt: { heading: `Rascunho ${index}`, body: "PT draft" },
    presentation_en: { heading: `Draft ${index}`, body: "EN draft" },
  };
}

function stateWith(
  localizedSlides: LocalizedSlideReview[] | undefined,
  drafts: Record<string, unknown>[],
): EditorialWorkflowState {
  return {
    project_id: "p1",
    current_phase: EDITORIAL_PHASES.CONTENT,
    phase_status: WORKFLOW_PHASE_STATUS.AWAITING_HUMAN,
    research_findings: [],
    outline: [],
    slide_drafts: drafts,
    status: "draft",
    localized_slides: localizedSlides,
  };
}

describe("resolveLocalizedSlides (AE-0414 B10)", () => {
  // Scenario: Every slide renders even when some drafts lack presentations
  it("keeps every slide when only some drafts carry presentations", () => {
    const indexes = [1, 2, 3, 4, 5, 6, 7];
    const state = stateWith(
      indexes.map((index) => localized(index, `Heading ${index}`)),
      indexes.map((index) => draft(index, [1, 2, 6, 7].includes(index))),
    );

    const slides = resolveLocalizedSlides(state);

    expect(slides.map((slide) => slide.slide_index)).toEqual(indexes);
  });

  // Scenario: The validated localized copy wins over the draft copy of the same slide
  it("prefers the localized copy of a slide over its draft presentation", () => {
    const state = stateWith([localized(2, "Validated")], [draft(2, true)]);

    const [slide] = resolveLocalizedSlides(state);

    expect(slide!.presentation_pt.heading).toBe("Validated");
    expect(slide!.presentation_en.body).toBe("Body 2");
  });

  // Scenario: A malformed localized slide falls back to its draft presentation
  it("falls back to the draft presentation for a malformed localized slide", () => {
    const malformed: LocalizedSlideReview = {
      ...localized(1, ""),
      presentation_pt: { heading: "", body: "{'pt': {'heading': 'x'}}" },
    };
    const state = stateWith([malformed, localized(2, "Ok")], [draft(1, true)]);

    const slides = resolveLocalizedSlides(state);

    expect(slides[0]!.presentation_pt.heading).toBe("Rascunho 1");
    expect(slides[1]!.presentation_pt.heading).toBe("Ok");
  });

  it("still shows a malformed localized slide that has no draft", () => {
    const malformed: LocalizedSlideReview = {
      ...localized(4, ""),
      presentation_pt: { heading: "", body: "{raw}" },
    };

    const slides = resolveLocalizedSlides(stateWith([malformed], []));

    expect(slides).toHaveLength(1);
    expect(slides[0]!.slide_index).toBe(4);
  });

  it("adds slides that exist only as drafts, in slide order", () => {
    const state = stateWith(
      [localized(3, "Three")],
      [draft(1, false), draft(2, true), draft(3, true)],
    );

    const slides = resolveLocalizedSlides(state);

    expect(slides.map((slide) => slide.slide_index)).toEqual([1, 2, 3]);
    expect(slides[0]!.presentation_pt.heading).toBe("Draft 1");
    expect(slides[1]!.presentation_en.heading).toBe("Draft 2");
    expect(slides[2]!.presentation_pt.heading).toBe("Three");
  });

  it("numbers drafts without a slide_index by position and reads legacy copy", () => {
    const state = stateWith(undefined, [
      { type: "intro", heading: "Hook", body: "Sub" },
      { draft_text: "Only text" },
    ]);

    const slides = resolveLocalizedSlides(state);

    expect(slides.map((slide) => slide.slide_index)).toEqual([1, 2]);
    expect(slides[0]!.slide_type).toBe("intro");
    expect(slides[0]!.presentation_en).toEqual({
      slide_type: "intro",
      heading: "Hook",
      body: "Sub",
    });
    expect(slides[1]!.slide_type).toBe("content");
    expect(slides[1]!.presentation_pt.body).toBe("Only text");
  });
});
