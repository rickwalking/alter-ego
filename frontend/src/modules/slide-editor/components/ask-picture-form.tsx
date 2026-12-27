"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSelect } from "@/components/atoms/neon-select";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { FEW_LEFT, PICTURE_STYLES, WISH_LENGTH } from "../look-constants";
import type { AskPictureFormProps } from "../types-picture";

/** What the picture should show, and in which style. */
export function AskPictureForm({
  name,
  wish,
  style,
  left,
  sending,
  onAsk,
  onCancel,
}: Readonly<AskPictureFormProps>): React.ReactElement {
  const t = useTranslations("slideEditor.askPicture");
  const id = useId();
  const [words, setWords] = useState(wish);
  const [chosen, setChosen] = useState(style);
  const tooShort = words.trim().length < WISH_LENGTH.min;
  return (
    <div className="flex flex-col gap-3 text-sm">
      <div className="flex flex-col gap-1.5">
        <label htmlFor={`${id}-wish`} className="font-semibold">
          {t("wish")}
        </label>
        <NeonTextarea
          id={`${id}-wish`}
          aria-describedby={`${id}-hint`}
          rows={3}
          maxLength={WISH_LENGTH.max}
          className="text-base lg:text-sm"
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
        <p id={`${id}-hint`} className="text-text-muted">
          {t("hint")}
        </p>
      </div>
      <div className="flex flex-col gap-1.5">
        <label htmlFor={`${id}-style`} className="font-semibold">
          {t("style")}
        </label>
        <NeonSelect
          id={`${id}-style`}
          className="h-11 text-base lg:h-9 lg:py-1 lg:text-sm"
          value={chosen}
          onChange={(event) => setChosen(event.target.value)}
        >
          {PICTURE_STYLES.map((value) => (
            <option key={value} value={value}>
              {t(`styles.${value}`)}
            </option>
          ))}
        </NeonSelect>
      </div>
      {left <= FEW_LEFT ? <p>{t("few", { left })}</p> : null}
      <div className="flex gap-2">
        <NeonButton
          variant="outline"
          className="h-11 flex-1 lg:h-9"
          loading={sending}
          disabled={sending || tooShort || left === 0}
          onClick={() => onAsk(words.trim(), chosen)}
        >
          {sending ? t("sending") : t("send", { name })}
        </NeonButton>
        <NeonButton variant="ghost" className="h-11 lg:h-9" onClick={onCancel}>
          {t("cancel")}
        </NeonButton>
      </div>
    </div>
  );
}
