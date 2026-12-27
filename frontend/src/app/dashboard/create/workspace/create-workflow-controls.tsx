"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";
import { WaitingEditsNotice } from "@/modules/slide-editor";
import { FeedbackFields } from "./create-workflow-control-parts";
import { slidesAreWritten } from "./slides-written";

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
  showLiveControls,
  loading,
  handleRevise,
  approve,
  presentationApproveBlocked,
}: Readonly<CreateWorkflowControlsProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  const closed = loading || !showLiveControls;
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
      {presentationApproveBlocked && (
        <p className="text-destructive text-xs">
          {t("presentation.blockedApproval")}
        </p>
      )}
    </div>
  );
}

/** What a person decides at a step. */
export function CreateWorkflowControls(
  props: Readonly<CreateWorkflowControlsProps>,
): React.JSX.Element {
  const { state, showLiveControls } = props;
  return (
    <div className="space-y-2 text-sm">
      {showLiveControls && <FeedbackFields {...props} />}
      <EditorChanges state={state} showLiveControls={showLiveControls} />
      <Decisions {...props} />
    </div>
  );
}
