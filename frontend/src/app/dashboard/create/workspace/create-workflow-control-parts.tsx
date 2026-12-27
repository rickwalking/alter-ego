"use client";

import { useTranslations } from "next-intl";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import type { CreateWorkflowControlsProps } from "@/modules/editorial";

export type FeedbackFieldsProps = Pick<
  CreateWorkflowControlsProps,
  "feedback" | "setFeedback" | "feedbackError" | "setFeedbackError"
>;

/** Reviewer feedback. */
export function FeedbackFields({
  feedback,
  setFeedback,
  feedbackError,
  setFeedbackError,
}: Readonly<FeedbackFieldsProps>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow");
  return (
    <div className="space-y-2">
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
