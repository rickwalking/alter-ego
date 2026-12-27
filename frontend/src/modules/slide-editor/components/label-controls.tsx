"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonInput } from "@/components/atoms/neon-input";
import type { SlideLabel } from "@/schemas/slide-look";
import { LABEL_MAX_LENGTH, NEW_LABEL } from "../look-constants";
import { LANGUAGE_EN } from "../constants";
import type { LabelControlsProps } from "../types-look";
import { ColorField } from "./color-field";
import { LookSection } from "./look-section";

/** A few words in a coloured box above the title, in the language on the page. */
export function LabelControls({
  look,
  language,
  onChange,
}: Readonly<LabelControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const id = useId();
  const label = look.label ?? NEW_LABEL;
  const own = language === LANGUAGE_EN ? "en" : "pt";
  const other = own === "en" ? "pt" : "en";
  const change = (part: Partial<SlideLabel>, control: string): void =>
    onChange({ label: { ...label, ...part } }, `label ${control}`);
  return (
    <LookSection title={t("label")}>
      <div>
        <label htmlFor={id} className="mb-1.5 block text-sm">
          {t("labelWords", { language: own.toUpperCase() })}
        </label>
        <NeonInput
          id={id}
          value={label[own]}
          maxLength={LABEL_MAX_LENGTH}
          placeholder={t("labelPlaceholder")}
          className="h-11 text-base lg:h-10 lg:text-sm"
          onChange={(event) => change({ [own]: event.target.value }, own)}
        />
        {label[own].trim() && !label[other].trim() ? (
          <p className="mt-1.5 text-sm text-text-muted">
            {t("labelOnlyHere", { language: other.toUpperCase() })}
          </p>
        ) : null}
      </div>
      {label.pt || label.en ? (
        <ColorField
          label={t("labelColor")}
          value={label.color}
          onChange={(color) => change({ color }, "color")}
        />
      ) : null}
    </LookSection>
  );
}
