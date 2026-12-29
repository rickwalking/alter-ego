"use client";

import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { ResearchPhaseReview } from "./phase-review/research-phase-review";
import { OutlinePhaseReview } from "./phase-review/outline-phase-review";

import { RoundAnswerLine } from "./round-answer-line";

interface EditorialPhaseReviewProps {
  projectId: string;
  state: EditorialWorkflowState;
  /** Take out a source of the research, counted from 1. */
  onRemoveSource?: (position: number) => void;
  onPasteText?: (position: number, text: string) => void;
}

/** What is reviewed at a step; the slides have the editor, the end its own page. */
export function CreatePhaseReview({
  projectId,
  state,
  onRemoveSource,
  onPasteText,
}: Readonly<EditorialPhaseReviewProps>): React.JSX.Element | null {
  switch (state.current_phase) {
    case EDITORIAL_PHASES.RESEARCH:
      return (
        <ResearchPhaseReview
          state={state}
          onRemoveSource={onRemoveSource}
          onPasteText={onPasteText}
        />
      );
    case EDITORIAL_PHASES.OUTLINE:
      return (
        <div className="space-y-3">
          <RoundAnswerLine state={state} phase={EDITORIAL_PHASES.OUTLINE} />
          <OutlinePhaseReview state={state} projectId={projectId} />
        </div>
      );
    default:
      return null;
  }
}
