"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonInput } from "@/components/atoms/neon-input";
import { NeonSelect } from "@/components/atoms/neon-select";
import { NeonFormField } from "@/components/molecules/neon-form-field";
import { ANSWER_LENGTH } from "../constants";
import type { StudioFieldsProps, TextAnswerProps } from "../types";
import { ColorField } from "./color-field";

/** One answer written in a line. */
function TextAnswer({
  id,
  label,
  value,
  length,
  hint,
  required = true,
  onChange,
}: Readonly<TextAnswerProps>): React.ReactElement {
  return (
    <NeonFormField required={false} label={label} name={id} hint={hint}>
      <NeonInput
        id={id}
        required={required}
        minLength={length.min}
        maxLength={length.max}
        value={value}
        onChange={({ target }) => onChange(target.value)}
      />
    </NeonFormField>
  );
}

/** The questions that set a studio up, for a guest and for whoever changes them later. */
export function StudioFields({
  answers,
  onChange,
}: Readonly<StudioFieldsProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.setup");
  const id = useId();
  const { name, handle, about, audience, speaker, colors } = answers;
  return (
    <>
      <TextAnswer
        id={`${id}-name`}
        label={t("name")}
        value={name}
        length={ANSWER_LENGTH.name}
        onChange={(next) => onChange({ ...answers, name: next })}
      />
      <TextAnswer
        id={`${id}-handle`}
        label={t("handle")}
        hint={t("handleHint")}
        value={handle ?? ""}
        length={ANSWER_LENGTH.handle}
        required={false}
        onChange={(next) =>
          onChange({ ...answers, handle: next.trim() || null })
        }
      />
      <TextAnswer
        id={`${id}-about`}
        label={t("about")}
        hint={t("aboutHint")}
        value={about}
        length={ANSWER_LENGTH.line}
        onChange={(next) => onChange({ ...answers, about: next })}
      />
      <TextAnswer
        id={`${id}-audience`}
        label={t("audience")}
        hint={t("audienceHint")}
        value={audience}
        length={ANSWER_LENGTH.line}
        onChange={(next) => onChange({ ...answers, audience: next })}
      />
      <NeonFormField
        required={false}
        label={t("speaker")}
        name={`${id}-speaker`}
      >
        <NeonSelect
          id={`${id}-speaker`}
          value={speaker}
          onChange={({ target }) =>
            onChange({
              ...answers,
              speaker: target.value === "person" ? "person" : "company",
            })
          }
        >
          <option value="company">{t("speakers.company")}</option>
          <option value="person">{t("speakers.person")}</option>
        </NeonSelect>
      </NeonFormField>
      <ColorField
        colors={colors}
        onChange={(next) => onChange({ ...answers, colors: next })}
      />
    </>
  );
}
