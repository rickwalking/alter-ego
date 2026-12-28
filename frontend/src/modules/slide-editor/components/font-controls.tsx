"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSelect } from "@/components/atoms/neon-select";
import { fontChange, fontOf, weightsOf } from "../lib/fonts";
import { textStyle, withTextStyle } from "../lib/look";
import type { TextInPlaceProps } from "../types";
import type { StyleSelectProps, TextChange } from "../types-look";

function StyleSelect({
  label,
  value,
  options,
  onChoose,
}: Readonly<StyleSelectProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  const id = useId();
  return (
    <div className="flex items-center justify-between gap-3">
      <label htmlFor={id} className="text-sm">
        {label}
      </label>
      <NeonSelect
        id={id}
        className="h-11 w-40 lg:h-9 lg:py-1"
        value={value}
        onChange={({ target }) => onChoose(target.value)}
      >
        <option value="">{t("asTemplate")}</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </NeonSelect>
    </div>
  );
}

/** The family of a text and, where the template allows it, its weight. */
export function FontControls({
  view,
  place,
}: Readonly<TextInPlaceProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  const { restyle, fontOnAll, server } = view.editing;
  const style = textStyle(view.slide.look, place);
  const font = fontOf(view, place);
  const change = (text: TextChange): void =>
    restyle({
      slide: place.slide,
      change: (before) => withTextStyle(before, place, text),
    });
  return (
    <>
      <StyleSelect
        label={t("font")}
        value={style.family ?? ""}
        options={server.fonts.map(({ name }) => ({ value: name, label: name }))}
        onChoose={(name) => {
          const chosen = server.fonts.find((each) => each.name === name);
          change(fontChange(style, chosen));
        }}
      />
      <NeonButton
        variant="outline"
        className="h-11 lg:h-9"
        onClick={() => fontOnAll(place.slide, font)}
      >
        {t("fontOnAll")}
      </NeonButton>
      {view.drawing?.backgrounds ? (
        <StyleSelect
          label={t("weight")}
          value={String(style.weight ?? "")}
          options={weightsOf(font).map((weight) => ({
            value: weight,
            label: t(`weights.${weight}`),
          }))}
          onChoose={(weight) => change({ weight: Number(weight) || null })}
        />
      ) : null}
    </>
  );
}
