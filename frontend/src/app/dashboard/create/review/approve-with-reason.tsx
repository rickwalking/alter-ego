"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { EDITORIAL_PHASES } from "@/constants/editorial-workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { resolveRubricScores } from "@/app/dashboard/create/workspace/create-phase-review-helpers";
import { personMayApprove } from "./rubric-scores";

const REASON_MIN = 10;
const REASON_MAX = 1000;
const FIELD_ID = "approval-reason";

interface ApproveWithReasonProps {
  readonly state: EditorialWorkflowState | null;
  readonly disabled: boolean;
  /** The approval is on its way. */
  readonly sending: boolean;
  readonly onApprove: (reason: string) => void;
}

/** The way out of a review that failed twice: a person approves and says why. */
export function ApproveWithReason({
  state,
  disabled,
  sending,
  onApprove,
}: ApproveWithReasonProps): React.JSX.Element | null {
  const t = useTranslations("editorialWorkflow.review.finalReview.withReason");
  const [reason, setReason] = useState("");
  const written = reason.trim();
  if (
    state?.current_phase !== EDITORIAL_PHASES.FINAL_REVIEW ||
    !personMayApprove(resolveRubricScores(state))
  ) {
    return null;
  }
  return (
    <section
      aria-label={t("title")}
      className="space-y-2 rounded-md border border-[var(--color-border)] p-3"
    >
      <p className="font-medium">{t("title")}</p>
      <p>{t("explain")}</p>
      <label className="block font-medium" htmlFor={FIELD_ID}>
        {t("label")}
      </label>
      <NeonTextarea
        id={FIELD_ID}
        value={reason}
        maxLength={REASON_MAX}
        rows={3}
        onChange={(event) => {
          setReason(event.target.value);
        }}
      />
      <NeonButton
        size="sm"
        variant="outline"
        loading={sending}
        disabled={disabled || written.length < REASON_MIN}
        onClick={() => {
          onApprove(written);
        }}
      >
        {t("approve")}
      </NeonButton>
    </section>
  );
}
