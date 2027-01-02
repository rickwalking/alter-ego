"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSelect } from "@/components/atoms/neon-select";
import { NeonFormField } from "@/components/molecules/neon-form-field";
import { ANSWER_LENGTH } from "../constants";
import type { StudioFieldsProps } from "../types";
import { ColorField } from "./color-field";
import { InsuranceFields } from "./insurance-fields";
import { TextAnswer } from "./text-answer";

/** The questions that set a studio up, for a guest and for whoever changes them later. */
export function StudioFields({
  answers,
  asksAgain = false,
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
      <InsuranceFields
        insurance={answers.insurance}
        asksAgain={asksAgain}
        onChange={(insurance) => onChange({ ...answers, insurance })}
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
