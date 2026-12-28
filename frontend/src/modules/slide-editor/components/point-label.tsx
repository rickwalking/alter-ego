"use client";

import { useEffect, useId, useRef } from "react";
import { useTranslations } from "next-intl";
import { NeonInput } from "@/components/atoms/neon-input";
import { slideAt } from "../lib/slides";
import type { PointLabelProps } from "../types-points";
import { LengthMeter } from "./length-meter";

/** What is written by hand on the label beside a point. */
export function PointLabel({
  view,
  path,
}: Readonly<PointLabelProps>): React.ReactElement {
  const t = useTranslations("slideEditor.points");
  const id = useId();
  const field = useRef<HTMLInputElement>(null);
  const { editing, slide, language, textsLocked } = view;
  const isOpen = view.selected === path;
  useEffect(() => {
    if (isOpen) {
      field.current?.focus();
    }
  }, [isOpen]);
  const text = slide.texts[language]?.[path] ?? "";
  const saved = slideAt(editing.server.slides, slide.index);
  const most = saved?.limits[language]?.[path]?.max_characters ?? 0;
  return (
    <div className="mt-2 flex flex-col gap-1">
      <label htmlFor={id} className="text-xs text-text-muted">
        {t("label", { most })}
      </label>
      <NeonInput
        id={id}
        ref={field}
        value={text}
        readOnly={textsLocked}
        lang={language}
        className="min-h-11 text-base lg:text-sm"
        onChange={(event) =>
          editing.type(
            { slide: slide.index, language, path },
            event.target.value,
          )
        }
      />
      {text.trim().length > most ? (
        <LengthMeter length={text.trim().length} max={most} />
      ) : null}
    </div>
  );
}
