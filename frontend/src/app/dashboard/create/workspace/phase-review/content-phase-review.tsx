"use client";

import { useMemo } from "react";
import { useTranslations } from "next-intl";

import type { EditorialWorkflowState } from "@/modules/publishing";
import {
  hasBlockingContentGateValidation,
  hasBlockingPresentationViolations,
  listContentReviewViolations,
  resolveLocalizedSlides,
  type DrawnSlide,
} from "@/modules/editorial";

import { ContentViolationList } from "./content-phase-violations";
import {
  ContentReviewHeader,
  ContentSlideRow,
} from "./content-phase-review-parts";

export interface ContentPhaseReviewProps {
  state: EditorialWorkflowState;
}

/** Whether the content gate, or any presentation check, blocks approval. */
function approvalBlocks(state: EditorialWorkflowState): {
  contentGateBlocked: boolean;
  approvalBlocked: boolean;
} {
  const contentGateBlocked = hasBlockingContentGateValidation(state);
  return {
    contentGateBlocked,
    approvalBlocked:
      contentGateBlocked || hasBlockingPresentationViolations(state),
  };
}

/** What the template writes on a slide besides its copy, on a company's carousel. */
function drawnSlide(
  state: EditorialWorkflowState,
  slideIndex: number,
): DrawnSlide | undefined {
  return state.drawn_slides?.find((each) => each.slide_index === slideIndex);
}

/**
 * The slides as they were written, to read at the final review.
 *
 * Violations arriving in the content gate payload are merged (de-duplicated) with the
 * presentation validation ones.
 */
export function ContentPhaseReview({
  state,
}: Readonly<ContentPhaseReviewProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.review");
  const slides = useMemo(() => resolveLocalizedSlides(state), [state]);
  const violations = useMemo(() => listContentReviewViolations(state), [state]);
  const { contentGateBlocked, approvalBlocked } = approvalBlocks(state);

  if (slides.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-[var(--color-border)] p-3 text-[var(--color-text-muted)] text-sm">
        {t("emptyPhase")}
      </div>
    );
  }

  return (
    <div className="space-y-3 rounded-md border border-[var(--color-border)] bg-[var(--color-background)] p-3 text-sm">
      <ContentReviewHeader
        policyVersion={state.presentation_policy_version}
        imagePrompts={state.slide_image_prompts}
        contentGateBlocked={contentGateBlocked}
        approvalBlocked={approvalBlocked}
      />

      <ContentViolationList violations={violations} />

      <div className="space-y-3">
        {slides.map((slide) => (
          <ContentSlideRow
            key={`${slide.slide_index}-${slide.slide_type}`}
            slide={slide}
            drawn={drawnSlide(state, slide.slide_index)}
            policyVersion={state.presentation_policy_version}
          />
        ))}
      </div>
    </div>
  );
}
