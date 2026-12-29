"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTextarea } from "@/components/atoms/neon-textarea";

/** The most the research reads of one page. */
const TEXT_MAX_CHARS = 10_000;

/** A link the app could not read, and a box for its text while it can be sent. */
export function UnreadLink({
  source,
  onPaste,
}: Readonly<{
  source: string;
  onPaste?: (text: string) => void;
}>): React.JSX.Element {
  const t = useTranslations("editorialWorkflow.review.unreadLink");
  const [text, setText] = useState("");
  const boxId = useId();
  const ready = text.trim();
  return (
    <div className="space-y-2">
      <p role="status" className="text-[var(--color-text)]">
        {t(onPaste ? "tellAndAsk" : "tell")}
      </p>
      {onPaste ? (
        <>
          <label htmlFor={boxId} className="block text-xs">
            {t("label", { source })}
          </label>
          <NeonTextarea
            id={boxId}
            value={text}
            maxLength={TEXT_MAX_CHARS}
            onChange={(event) => {
              setText(event.target.value);
            }}
          />
          <NeonButton
            size="sm"
            variant="outline"
            disabled={!ready}
            onClick={() => {
              onPaste(ready);
            }}
          >
            {t("send")}
          </NeonButton>
        </>
      ) : null}
    </div>
  );
}
