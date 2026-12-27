import type {
  EditorialWorkflowState,
  LocalizedSlideReview,
} from "@/modules/editorial/workspace/types-ai";
import {
  presentationBody,
  presentationHeading,
} from "./presentation-review-utils";

function localizedSlideLooksMalformed(slide: LocalizedSlideReview): boolean {
  const body = presentationBody(slide.presentation_pt);
  const heading = presentationHeading(slide.presentation_pt, "");
  return (
    body.trim().startsWith("{") || (body.includes("'pt'") && !heading.trim())
  );
}

function hasStructuredPresentation(
  value: unknown,
): value is Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }
  const record = value as Record<string, unknown>;
  return (
    typeof record.heading === "string" ||
    typeof record.body === "string" ||
    Array.isArray(record.summary_points) ||
    Array.isArray(record.features) ||
    Array.isArray(record.actions)
  );
}

type SlideDraft = EditorialWorkflowState["slide_drafts"][number];

function draftSlideIndex(slide: SlideDraft, position: number): number {
  return typeof slide.slide_index === "number"
    ? slide.slide_index
    : position + 1;
}

function draftSlideType(slide: SlideDraft): string {
  if (typeof slide.slide_type === "string") {
    return slide.slide_type;
  }
  return typeof slide.type === "string" ? slide.type : "content";
}

function firstString(...values: unknown[]): string {
  const found = values.find((value) => typeof value === "string");
  return typeof found === "string" ? found : "";
}

/** A draft's legacy flat copy (``heading``/``title`` + ``body``/``draft_text``). */
function legacyDraftPresentation(
  slide: SlideDraft,
  slideType: string,
): Record<string, unknown> {
  return {
    slide_type: slideType,
    heading: firstString(slide.heading, slide.title),
    body: firstString(slide.body, slide.draft_text),
  };
}

function slideFromDraft(
  slide: SlideDraft,
  position: number,
): LocalizedSlideReview {
  const slideType = draftSlideType(slide);
  const legacy = legacyDraftPresentation(slide, slideType);
  return {
    slide_index: draftSlideIndex(slide, position),
    slide_type: slideType,
    presentation_pt: hasStructuredPresentation(slide.presentation_pt)
      ? slide.presentation_pt
      : legacy,
    presentation_en: hasStructuredPresentation(slide.presentation_en)
      ? slide.presentation_en
      : legacy,
  };
}

/**
 * Every slide of the deck, resolved PER SLIDE INDEX.
 *
 * ``state.localized_slides`` is the copy the validator checks (violations point
 * at it), the repair endpoint rewrites and manual edits merge into, so it wins
 * for each slide it carries in good shape. A slide missing from it, or whose
 * localized copy is malformed (raw JSON body), falls back to its draft
 * (structured ``presentation_*`` per locale, else the legacy flat copy). A
 * draft without presentations no longer drops its slide from the editor. A
 * malformed localized slide only yields to a draft that exists; it is still
 * shown (never dropped) when it is the slide's only source. Slides listed in
 * ``state.checklist_slide_indexes`` are marked ``checklist``.
 */
export function resolveLocalizedSlides(
  state: EditorialWorkflowState,
): LocalizedSlideReview[] {
  const bySlide = new Map<number, LocalizedSlideReview>();
  state.slide_drafts.forEach((slide, position) => {
    const resolved = slideFromDraft(slide, position);
    bySlide.set(resolved.slide_index, resolved);
  });
  for (const slide of state.localized_slides ?? []) {
    if (
      !localizedSlideLooksMalformed(slide) ||
      !bySlide.has(slide.slide_index)
    ) {
      bySlide.set(slide.slide_index, slide);
    }
  }
  const checklist = new Set(state.checklist_slide_indexes ?? []);
  return [...bySlide.values()]
    .map((slide) =>
      checklist.has(slide.slide_index) ? { ...slide, checklist: true } : slide,
    )
    .sort((left, right) => left.slide_index - right.slide_index);
}
