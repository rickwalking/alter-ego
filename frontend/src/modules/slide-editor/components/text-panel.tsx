"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonTextarea } from "@/components/atoms/neon-textarea";
import { useFieldSelection } from "../hooks/use-field-selection";
import { toStored, toTyped } from "../lib/inline-text";
import { lengthOf } from "../lib/length";
import { partOf } from "../lib/moves";
import { placeKey, slideAt } from "../lib/slides";
import type { TextInPlaceProps, TextPanelProps } from "../types";
import { AskWriter } from "./ask-writer";
import { LengthMeter } from "./length-meter";
import { MoveControls } from "./move-controls";
import { SizeControl } from "./size-control";
import { StyleControls } from "./style-controls";

function RoomLeft({
  view: { editing, slide },
  place: { language, path },
}: Readonly<TextInPlaceProps>): React.ReactElement | null {
  const saved = slideAt(editing.server.slides, slide.index);
  const limit = saved?.limits[language]?.[path];
  const text = slide.texts[language]?.[path] ?? "";
  return limit ? (
    <LengthMeter length={lengthOf(text)} max={limit.max_characters} />
  ) : null;
}

/** One text beside the slide: its words, size and length, and who can rewrite it. */
export function TextPanel({
  view,
  path,
  pixels,
}: Readonly<TextPanelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.text");
  const fieldId = useId();
  const field = useFieldSelection((range) => view.choose(path, range));
  const { editing, slide, language } = view;
  const place = { slide: slide.index, language, path };
  const text = slide.texts[language]?.[path] ?? "";
  const { readOnly: locked, textsLocked } = view;
  return (
    <div className="flex flex-col gap-4 px-3 pb-4 pt-1">
      <div>
        <label htmlFor={fieldId} className="sr-only">
          {t("words")}
        </label>
        <NeonTextarea
          id={fieldId}
          ref={field}
          value={toTyped(text)}
          readOnly={textsLocked}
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
      <RoomLeft view={view} place={place} />
      <StyleControls view={view} place={place} />
      <MoveControls view={view} part={partOf(path)} />
      {textsLocked || lengthOf(text) === 0 ? null : (
        <AskWriter key={placeKey(place)} view={view} place={place} />
      )}
    </div>
  );
}
