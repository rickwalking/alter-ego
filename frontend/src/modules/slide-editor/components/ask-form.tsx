import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { MAX_FEEDBACK_LENGTH, READY_WISHES, WISHES } from "../constants";
import type { AskFormProps } from "../types";
import { InlineText } from "./inline-text";

/** What to change, the whole text or some words, and how. */
export function AskForm({
  name,
  part,
  asking,
  feedback,
  feedbackRef,
  onFeedback,
  onAsk,
  onWholeText,
}: Readonly<AskFormProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  return (
    <>
      <div className="text-sm">
        {part ? (
          <>
            <p className="break-words">
              {t("only")}{" "}
              <mark className="bg-neon-cyan-dim text-text-primary">
                <InlineText text={part.text.slice(part.start, part.end)} />
              </mark>
            </p>
            <button
              type="button"
              className="min-h-11 text-neon-cyan underline-offset-4 hover:underline lg:min-h-8"
              onClick={onWholeText}
            >
              {t("wholeInstead")}
            </button>
          </>
        ) : (
          <p className="text-text-muted">{t("whole")}</p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        {READY_WISHES.map((wish) => (
          <NeonButton
            key={wish}
            variant="outline"
            className="h-11 px-3 lg:h-9"
            disabled={asking}
            onClick={() => onAsk(wish)}
          >
            {t(`wishes.${wish}`)}
          </NeonButton>
        ))}
      </div>
      <NeonTextarea
        ref={feedbackRef}
        aria-label={t("feedback")}
        placeholder={t("placeholder")}
        rows={2}
        maxLength={MAX_FEEDBACK_LENGTH}
        className="text-base lg:text-sm"
        value={feedback}
        onChange={(event) => onFeedback(event.target.value)}
      />
      <NeonButton
        variant="outline"
        className="h-11 lg:h-9"
        loading={asking}
        disabled={asking || feedback.trim() === ""}
        onClick={() => onAsk(WISHES.OTHER)}
      >
        {t(asking ? "asking" : "send", { name })}
      </NeonButton>
    </>
  );
}
