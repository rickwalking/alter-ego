"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSelect } from "@/components/atoms/neon-select";
import { withoutBold } from "../lib/inline-text";
import {
  isBold,
  textStyle,
  withTextStyle,
  withWordStyle,
  wordStyle,
} from "../lib/look";
import { ALIGNMENTS, WEIGHTS } from "../look-constants";
import type { TextInPlaceProps } from "../types";
import type {
  ItalicToggleProps,
  LetterColorProps,
  TextChange,
  ToggleProps,
  WordChange,
  WordControlsProps,
} from "../types-look";
import { Choice } from "./choice";
import { ColorField } from "./color-field";

/** On or off for a style that a text has not by itself. */
function Toggle({
  label,
  className,
  pressed,
  onToggle,
}: Readonly<ToggleProps>): React.ReactElement {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      className={`min-h-11 rounded-md border px-3 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan disabled:opacity-50 lg:min-h-9 ${className} ${pressed ? "border-neon-cyan bg-neon-cyan-dim" : "border-[var(--color-neon-card-border)] hover:bg-neon-cyan-dim"}`}
      onClick={() => onToggle(!pressed)}
    >
      {label}
    </button>
  );
}

function ItalicToggle({
  italic,
  onChange,
}: Readonly<ItalicToggleProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  return (
    <Toggle
      label={t("italic")}
      className="italic"
      pressed={italic === true}
      onToggle={(on) => onChange({ italic: on || null })}
    />
  );
}

function LetterColor({
  color,
  control,
  onChange,
}: Readonly<LetterColorProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  return (
    <ColorField
      label={t("color")}
      value={color}
      onChange={(chosen) => onChange({ color: chosen }, control)}
      onClear={() => onChange({ color: null })}
    />
  );
}

/** Bold, slant and colour of the words that are selected. */
function WordControls({
  view,
  part,
}: Readonly<WordControlsProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  const { look, index } = view.slide;
  const style = wordStyle(look, part);
  const change = (words: WordChange, control?: string): void =>
    view.editing.restyle({
      slide: index,
      change: (before) => withWordStyle(before, part, words),
      control,
    });
  return (
    <>
      <p className="break-words text-sm">
        {t("only")}{" "}
        <mark className="bg-neon-cyan-dim text-text-primary">
          {withoutBold(part.text.slice(part.start, part.end))}
        </mark>
      </p>
      <div className="flex gap-1.5">
        {view.drawing?.backgrounds ? (
          <Toggle
            label={t("bold")}
            className="font-bold"
            pressed={isBold(style, part)}
            onToggle={(bold) => change({ bold })}
          />
        ) : null}
        <ItalicToggle italic={style.italic} onChange={change} />
      </div>
      <LetterColor
        color={style.color}
        control={`words ${style.words}`}
        onChange={change}
      />
    </>
  );
}

/** Weight, slant, side and colour of a whole text. */
function WholeTextControls({
  view,
  place,
}: Readonly<TextInPlaceProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  const id = useId();
  const style = textStyle(view.slide.look, place);
  const change = (text: TextChange, control?: string): void =>
    view.editing.restyle({
      slide: place.slide,
      change: (before) => withTextStyle(before, place, text),
      control,
    });
  return (
    <>
      {view.drawing?.backgrounds ? (
        <div className="flex items-center justify-between gap-3">
          <label htmlFor={id} className="text-sm">
            {t("weight")}
          </label>
          <NeonSelect
            id={id}
            className="h-11 w-40 lg:h-9 lg:py-1"
            value={style.weight ?? ""}
            onChange={({ target }) =>
              change({ weight: Number(target.value) || null })
            }
          >
            <option value="">{t("asTemplate")}</option>
            {WEIGHTS.map((weight) => (
              <option key={weight} value={weight}>
                {t(`weights.${weight}`)}
              </option>
            ))}
          </NeonSelect>
        </div>
      ) : null}
      <div className="flex flex-wrap items-end gap-3">
        <Choice
          label={t("align")}
          value={style.align}
          options={ALIGNMENTS.map((value) => ({
            value,
            label: t(`alignments.${value}`),
          }))}
          onChoose={(align) =>
            change({ align: align === style.align ? null : align })
          }
        />
        <ItalicToggle italic={style.italic} onChange={change} />
      </div>
      <LetterColor
        color={style.color}
        control={`text ${place.path}`}
        onChange={change}
      />
      <p className="text-sm text-text-muted">{t("selectWords")}</p>
    </>
  );
}

/** How the open text looks, or only the words selected in it. */
export function StyleControls({
  view,
  place,
}: Readonly<TextInPlaceProps>): React.ReactElement {
  const t = useTranslations("slideEditor.style");
  const { part } = view;
  return (
    <fieldset
      aria-label={t("title")}
      disabled={view.readOnly || view.slide.approved}
      className="flex min-w-0 flex-col gap-3"
    >
      {part?.path === place.path ? (
        <WordControls view={view} part={part} />
      ) : (
        <WholeTextControls view={view} place={place} />
      )}
    </fieldset>
  );
}
