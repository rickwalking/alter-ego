"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { CYAN_GRADIENT } from "@/constants/neon";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import {
  FINAL_REVIEW_SEND_BACK_PHASES,
  type FinalReviewSendBackPhase,
} from "@/constants/editorial-workflow";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";

export type FeedbackFieldsProps = Pick<
  CreateWorkflowControlsProps,
  | "feedback"
  | "setFeedback"
  | "feedbackError"
  | "setFeedbackError"
  | "sendBackTarget"
  | "setSendBackTarget"
> & { isFinalReviewGate: boolean };

/** Reviewer feedback (and, at final review, the phase to send back to). */
export function FeedbackFields({
  feedback,
  setFeedback,
  feedbackError,
  setFeedbackError,
  sendBackTarget,
  setSendBackTarget,
  isFinalReviewGate,
}: FeedbackFieldsProps): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  return (
    <div className="space-y-2">
      {isFinalReviewGate && (
        <div className="space-y-1">
          <label
            className="block font-medium"
            htmlFor="editorial-send-back-phase"
          >
            {t("sendBack.label")}
          </label>
          <select
            id="editorial-send-back-phase"
            className="w-full rounded-md border px-3 py-2 text-sm"
            style={{
              border: "1px solid rgb(var(--rgb-fg) / 0.08)",
              background: "rgb(var(--rgb-ground) / 0.45)",
              color: "rgb(var(--rgb-fg) / 0.88)",
            }}
            value={sendBackTarget}
            onChange={(event) => {
              setSendBackTarget(event.target.value as FinalReviewSendBackPhase);
            }}
          >
            {FINAL_REVIEW_SEND_BACK_PHASES.map((phase) => (
              <option key={phase} value={phase}>
                {t(`sendBack.phases.${phase}`)}
              </option>
            ))}
          </select>
        </div>
      )}
      <label className="block font-medium" htmlFor="editorial-feedback">
        {t("feedback.label")}
      </label>
      <NeonTextarea
        id="editorial-feedback"
        value={feedback}
        onChange={(event) => {
          setFeedback(event.target.value);
          if (feedbackError && event.target.value.trim()) {
            setFeedbackError(null);
          }
        }}
        placeholder={t("feedback.placeholder")}
        rows={3}
      />
      {feedbackError && (
        <p className="text-destructive text-xs">{feedbackError}</p>
      )}
    </div>
  );
}

export type ControlNoticesProps = Pick<
  CreateWorkflowControlsProps,
  | "designReviseBlocked"
  | "personaApproveBlocked"
  | "personaShortfallDetail"
  | "personTextNote"
  | "presentationApproveBlocked"
  | "editBudgetBlocked"
  | "contentHasEdits"
>;

/** The slides the voice check holds, and those a person rewrote. */
function VoiceNotices({
  blocked,
  detail,
  personText,
}: Readonly<{
  blocked: boolean;
  detail: string | null | undefined;
  personText: string | null | undefined;
}>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  return (
    <>
      {blocked && (
        <p className="text-destructive text-xs">
          {detail ?? t("persona.belowThreshold")}
        </p>
      )}
      {personText && (
        <p className="text-[var(--color-text-muted)] text-xs">{personText}</p>
      )}
    </>
  );
}

/** Why approve/revise is blocked, and unsaved edits. */
export function ControlNotices({
  designReviseBlocked,
  personaApproveBlocked,
  personaShortfallDetail,
  personTextNote,
  presentationApproveBlocked,
  editBudgetBlocked,
  contentHasEdits,
}: Readonly<ControlNoticesProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  return (
    <>
      {designReviseBlocked && (
        <p className="text-[var(--color-text-muted)] text-xs">
          {t("presentation.designReviseDisabled")}
        </p>
      )}
      <VoiceNotices
        blocked={personaApproveBlocked}
        detail={personaShortfallDetail}
        personText={personTextNote}
      />
      {presentationApproveBlocked && (
        <p className="text-destructive text-xs">
          {t("presentation.blockedApproval")}
        </p>
      )}
      {editBudgetBlocked && (
        <p className="text-destructive text-xs">
          {t("presentation.editBudgetBlocked")}
        </p>
      )}
      {contentHasEdits && !editBudgetBlocked && (
        <p className="text-[var(--color-text-muted)] text-xs">
          {t("presentation.unsavedEdits")}
        </p>
      )}
    </>
  );
}

/** The end of the workflow: nothing is left to approve, the files are there. */
export function CarouselReady({
  projectId,
}: Readonly<{ projectId: string }>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  const tCreate = useTranslations("create");
  return (
    <div className="space-y-3" role="status">
      <p className="text-sm">{t("publishReady")}</p>
      <Link
        href={DASHBOARD_ROUTES.CREATE_PUBLISH(projectId)}
        className="inline-block rounded-md px-4 py-2 text-sm font-bold"
        style={{
          background: CYAN_GRADIENT,
          color: "rgb(var(--rgb-ground))",
        }}
      >
        {tCreate("publishCta")}
      </Link>
    </div>
  );
}
