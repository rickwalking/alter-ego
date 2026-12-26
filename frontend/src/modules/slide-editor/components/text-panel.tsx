"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { toStored, toTyped } from "../lib/inline-text";
import { lengthOf } from "../lib/length";
import { slideAt } from "../lib/slides";
import type { TextPanelProps } from "../types";
import { LengthMeter } from "./length-meter";
import { SizeControl } from "./size-control";

/** One text beside the slide: its words, its size and its length. */
export function TextPanel({
  view,
  path,
  pixels,
}: Readonly<TextPanelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  const fieldId = useId();
  const { editing, slide, language } = view;
  const place = { slide: slide.index, language, path };
  const text = slide.texts[language]?.[path] ?? "";
  const locked = view.readOnly || slide.approved;
  const saved = slideAt(editing.server.slides, slide.index);
  const limit = saved?.limits[language]?.[path];
  return (
    <div className="flex flex-col gap-4 px-3 pb-4 pt-1">
      <div>
        <label htmlFor={fieldId} className="sr-only">
          {t("words")}
        </label>
        <NeonTextarea
          id={fieldId}
          value={toTyped(text)}
          readOnly={locked}
          lang={language}
          rows={4}
          className="text-base lg:text-sm"
          onChange={(event) =>
            editing.type(place, toStored(event.target.value, language))
          }
        />
      </div>
      <SizeControl
        step={slide.sizes[language]?.[path] ?? 0}
        pixels={pixels}
        disabled={locked}
        onStep={(step) => editing.resize(place, step)}
      />
      {limit ? (
        <LengthMeter length={lengthOf(text)} max={limit.max_characters} />
      ) : null}
    </div>
  );
}
