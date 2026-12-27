"use client";

import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { ResearchPhaseReview } from "./phase-review/research-phase-review";
import { OutlinePhaseReview } from "./phase-review/outline-phase-review";
import { FinalReviewPhaseReview } from "./phase-review/final-review-phase-review";

interface EditorialPhaseReviewProps {
  projectId: string;
  state: EditorialWorkflowState;
  /** Refetch the workflow state after a final-review caption / LinkedIn save. */
  onCopySaved?: () => Promise<unknown>;
  /** Told whether a final-review caption / LinkedIn edit is unsaved or saving. */
  onCopyBusyChange?: (busy: boolean) => void;
}

/** What is reviewed at a step; the slides are reviewed in the editor. */
export function CreatePhaseReview({
  projectId,
  state,
  onCopySaved,
  onCopyBusyChange,
}: Readonly<EditorialPhaseReviewProps>): React.JSX.Element | null {
  switch (state.current_phase) {
    case EDITORIAL_PHASES.RESEARCH:
      return <ResearchPhaseReview state={state} />;
    case EDITORIAL_PHASES.OUTLINE:
      return <OutlinePhaseReview state={state} projectId={projectId} />;
    case EDITORIAL_PHASES.FINAL_REVIEW:
      return (
        <FinalReviewPhaseReview
          projectId={projectId}
          state={state}
          onCopySaved={onCopySaved}
          onCopyBusyChange={onCopyBusyChange}
        />
      );
    default:
      return null;
  }
}
