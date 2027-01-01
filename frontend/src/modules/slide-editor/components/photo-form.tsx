"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { PHOTO_NAME } from "../look-constants";
import type { PhotoFormProps } from "../types-picture";

/** The name of who or what to look for; a form around the dialog stays unsent. */
export function PhotoForm({
  onSearch,
}: Readonly<PhotoFormProps>): React.ReactElement {
  const t = useTranslations("slideEditor.pictureChoice.library");
  const [name, setName] = useState("");
  const inputId = useId();
  const hintId = useId();
  const wanted = name.trim();
  return (
    <form
      role="search"
      className="flex flex-col gap-1.5 text-sm"
      onSubmit={(event) => {
        event.preventDefault();
        event.stopPropagation();
        if (wanted.length >= PHOTO_NAME.min) {
          onSearch(wanted);
        }
      }}
    >
      <label htmlFor={inputId}>{t("label")}</label>
      <div className="flex gap-2">
        <NeonInput
          id={inputId}
          type="search"
          value={name}
          maxLength={PHOTO_NAME.max}
          aria-describedby={hintId}
          className="h-11 lg:h-9"
          onChange={({ target }) => setName(target.value)}
        />
        <NeonButton
          type="submit"
          variant="outline"
          className="h-11 lg:h-9"
          disabled={wanted.length < PHOTO_NAME.min}
        >
          {t("search")}
        </NeonButton>
      </div>
      <p id={hintId} className="text-text-muted">
        {t("hint")}
      </p>
    </form>
  );
}
