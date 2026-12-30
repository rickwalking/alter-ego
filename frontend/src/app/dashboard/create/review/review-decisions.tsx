"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import {
  FINAL_REVIEW_SEND_BACK_PHASES,
  type FinalReviewSendBackPhase,
} from "@/constants/editorial-workflow";
import type { WorkflowFeedback } from "@/modules/editorial";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { WaitingEditsNotice } from "@/modules/slide-editor";
import {
  approvalGates,
  useWorkflowFeedback,
  type CreateWorkflowApi,
} from "@/app/dashboard/create/workspace/create-workflow-panel-state";
import { ApproveWithReason } from "./approve-with-reason";

const WISH_ID = "review-wish";
const STEP_ID = "review-wish-step";

interface ReviewDecisionsProps {
  state: EditorialWorkflowState;
  workflow: CreateWorkflowApi;
  /** A text of the page is not saved yet, or is being saved. */
  textsWait: boolean;
  /** The files are not those of the present slides. */
  filesWait: boolean;
  /** A score holds the approval of a company's carousel. */
  scoresHold: boolean;
  /** The person approved; the answer is still to come. */
  onApproved: () => void;
}

type Waits = Pick<
  ReviewDecisionsProps,
  "textsWait" | "filesWait" | "scoresHold"
>;

/** Which of the three buttons was pressed last. */
type Decision = "wish" | "approve" | "reason";

interface WishFormProps {
  form: WorkflowFeedback;
  sending: boolean;
  onSend: () => void;
  closed: boolean;
}

/** A wish in words, and the step that answers it. */
function WishForm({
  form,
  sending,
  onSend,
  closed,
}: Readonly<WishFormProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.decisions");
  return (
    <form
      className="space-y-2.5"
      onSubmit={(event) => {
        event.preventDefault();
        onSend();
        form.handleRevise();
      }}
    >
      <label className="block font-semibold" htmlFor={WISH_ID}>
        {t("wish")}
      </label>
      <NeonTextarea
        id={WISH_ID}
        value={form.feedback}
        rows={3}
        placeholder={t("wishExample")}
        aria-invalid={form.feedbackError ? true : undefined}
        onChange={(event) => {
          form.setFeedback(event.target.value);
          form.setFeedbackError(null);
        }}
      />
      {form.feedbackError ? (
        <p role="alert" className="text-sm text-neon-red">
          {form.feedbackError}
        </p>
      ) : null}
      <div className="flex items-center gap-2 text-sm text-text-muted">
        <label htmlFor={STEP_ID}>{t("step")}</label>
        <select
          id={STEP_ID}
          value={form.sendBackTarget}
          onChange={(event) =>
            form.setSendBackTarget(
              event.target.value as FinalReviewSendBackPhase,
            )
          }
          className="min-w-0 flex-1 rounded-md border border-[var(--color-neon-input-border)] bg-neon-input-bg px-2 py-1.5 text-text-primary [@media(pointer:coarse)]:min-h-11"
        >
          {FINAL_REVIEW_SEND_BACK_PHASES.map((phase) => (
            <option key={phase} value={phase}>
              {t(`steps.${phase}`)}
            </option>
          ))}
        </select>
      </div>
      <NeonButton
        type="submit"
        variant="outline"
        fullWidth
        loading={sending}
        disabled={closed}
      >
        {t("send")}
      </NeonButton>
    </form>
  );
}

/** Why the approval is closed, or what it does. */
function approvalHint(
  { textsWait, filesWait, scoresHold }: Waits,
  blocked: boolean,
): "textsWait" | "filesWait" | "blocked" | "scoresHold" | "approveHint" {
  if (textsWait) {
    return "textsWait";
  }
  if (filesWait) {
    return "filesWait";
  }
  if (blocked) {
    return "blocked";
  }
  return scoresHold ? "scoresHold" : "approveHint";
}

/** Ask for changes, or approve. */
export function ReviewDecisions({
  state,
  workflow,
  onApproved,
  ...waits
}: Readonly<ReviewDecisionsProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.decisions");
  const form = useWorkflowFeedback(state, workflow.revise);
  const [last, setLast] = useState<Decision>("approve");
  const isOnItsWay = (each: Decision): boolean =>
    workflow.loading && last === each;
  const blocked = approvalGates(state).presentationApproveBlocked;
  const closed = workflow.loading || waits.textsWait;
  /** A refusal is shown by the page through the error of the workflow. */
  const approve = (
    decision: Decision,
    options?: Parameters<CreateWorkflowApi["approve"]>[0],
  ): void => {
    setLast(decision);
    onApproved();
    workflow.approve(options).catch(() => undefined);
  };
  const held = closed || blocked || waits.filesWait;
  return (
    <section aria-label={t("title")} className="space-y-3">
      <WishForm
        form={form}
        closed={closed}
        sending={isOnItsWay("wish")}
        onSend={() => setLast("wish")}
      />
      <WaitingEditsNotice
        projectId={state.project_id}
        step={`${state.current_phase}:${String(state.lock_version ?? "")}`}
      />
      <NeonButton
        size="lg"
        fullWidth
        disabled={held}
        loading={isOnItsWay("approve")}
        onClick={() => approve("approve")}
      >
        {t("approve")}
      </NeonButton>
      <p className="text-sm text-text-muted">
        {t(approvalHint(waits, blocked))}
      </p>
      <ApproveWithReason
        state={state}
        disabled={held}
        sending={isOnItsWay("reason")}
        onApprove={(approvalReason) => approve("reason", { approvalReason })}
      />
    </section>
  );
}
