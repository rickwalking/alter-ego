"use client";

import { useEffect, useState } from "react";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";

/** The checks the server runs, each with a name in the page's languages. */
export const REVIEW_CHECKS = [
  "texts",
  "pictures",
  "sources",
  "closing",
  "scores",
] as const;

export type ReviewCheck = (typeof REVIEW_CHECKS)[number];

/**
 * How far the check of the finished carousel is: ``later`` while a step runs,
 * ``unknown`` when the server was asked again and still did not say.
 */
export type CheckProgress = "later" | "checking" | "unknown" | "done";

export interface CarouselCheck {
  progress: CheckProgress;
  /** The checks that could not run. */
  notChecked: readonly string[];
}

export function isReviewCheck(name: string): name is ReviewCheck {
  return REVIEW_CHECKS.some((check) => check === name);
}

function waitsForApproval(state: EditorialWorkflowState | null): boolean {
  return (
    state?.current_phase === EDITORIAL_PHASES.FINAL_REVIEW &&
    state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN
  );
}

/** The live events do not carry the review: a state without it is asked again once. */
export function useCarouselCheck(
  state: EditorialWorkflowState | null,
  refreshState: () => Promise<unknown>,
): CarouselCheck {
  const [asked, setAsked] = useState(false);
  const review = state?.final_review;
  const waits = waitsForApproval(state);
  const missing = waits && !review;
  useEffect(() => {
    if (!missing) {
      return undefined;
    }
    let current = true;
    const answered = () => {
      if (current) {
        setAsked(true);
      }
    };
    refreshState().then(answered, answered);
    return () => {
      current = false;
      setAsked(false);
    };
  }, [missing, refreshState]);
  if (review) {
    return { progress: "done", notChecked: review.not_checked };
  }
  if (!waits) {
    return { progress: "later", notChecked: [] };
  }
  return { progress: asked ? "unknown" : "checking", notChecked: [] };
}
