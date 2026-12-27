"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";
import { WaitingEditsNotice } from "@/modules/slide-editor";
import { CarouselReady, FeedbackFields } from "./create-workflow-control-parts";
import { ApproveWithReason } from "./phase-review/approve-with-reason";
import { slidesAreWritten } from "./slides-written";

/** The final review's "save or discard the caption / LinkedIn edit" note. */
function CopyBlockedNotice({
  shown,
}: Readonly<{ shown: boolean }>): React.JSX.Element | null {
  const t = useTranslations("editorialWorkflow");
  if (!shown) {
    return null;
  }
  return (
    <p className="text-[var(--color-text-muted)] text-xs">
      {t("review.finalReview.copyBlocked")}
    </p>
  );
}

/** The changes of the slide editor that this decision would leave out. */
function EditorChanges({
  state,
  showLiveControls,
}: Readonly<
  Pick<CreateWorkflowControlsProps, "state" | "showLiveControls">
>): React.JSX.Element | null {
  if (!state || !showLiveControls || !slidesAreWritten(state)) {
    return null;
  }
  return (
    <WaitingEditsNotice
      projectId={state.project_id}
      step={`${state.current_phase}:${String(state.lock_version ?? "")}`}
    />
  );
}

/** Approve, or ask for another version, with why one of them is closed. */
function Decisions({
  state,
  showLiveControls,
  loading,
  handleRevise,
  approve,
  presentationApproveBlocked,
  copyBlocked = false,
}: Readonly<CreateWorkflowControlsProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  const closed = loading || !showLiveControls || copyBlocked;
  const approveClosed = closed || presentationApproveBlocked;
  return (
    <div className="flex flex-col gap-2">
      {loading && (
        <p
          className="text-xs"
          role="status"
          style={{ color: "rgb(var(--rgb-fg) / var(--alpha-muted))" }}
        >
          {t("actions.processing")}
        </p>
      )}
      <div className="flex gap-2">
        <NeonButton
          size="sm"
          disabled={approveClosed}
          onClick={() => {
            approve();
          }}
        >
          {t("actions.approve")}
        </NeonButton>
        <NeonButton
          size="sm"
          variant="outline"
          disabled={closed}
          onClick={handleRevise}
        >
          {t("actions.requestRevision")}
        </NeonButton>
      </div>
      <ApproveWithReason
        state={state}
        disabled={approveClosed}
        onApprove={(approvalReason) => {
          approve({ approvalReason });
        }}
      />
      <CopyBlockedNotice shown={copyBlocked} />
      {presentationApproveBlocked && (
        <p className="text-destructive text-xs">
          {t("presentation.blockedApproval")}
        </p>
      )}
    </div>
  );
}

function ReviewControls(
  props: Readonly<CreateWorkflowControlsProps>,
): React.JSX.Element {
  const { state, showLiveControls } = props;
  return (
    <div className="space-y-2 text-sm">
      {showLiveControls && (
        <FeedbackFields
          {...props}
          isFinalReviewGate={
            state?.current_phase === EDITORIAL_PHASES.FINAL_REVIEW
          }
        />
      )}
      <EditorChanges state={state} showLiveControls={showLiveControls} />
      <Decisions {...props} />
    </div>
  );
}

/** What a person decides at a step, or the way to the files once all are done. */
export function CreateWorkflowControls(
  props: Readonly<CreateWorkflowControlsProps>,
): React.JSX.Element {
  const { state, showPublishLink, showLiveControls, loading } = props;
  if (state && showPublishLink && !showLiveControls && !loading) {
    return <CarouselReady projectId={state.project_id} />;
  }
  return <ReviewControls {...props} />;
}
