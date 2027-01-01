"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { SlideLook } from "@/schemas/slide-look";
import { hasBackground, withParts } from "../lib/look";
import type { EditorPartProps } from "../types";
import { BackdropControls } from "./backdrop-controls";
import { LabelControls } from "./label-controls";
import { PartColors } from "./part-colors";
import { PhotoPlace } from "./photo-place";
import { ShadeControls } from "./shade-controls";

const TEMPLATE = {
  backdrop: null,
  shade: null,
  label: null,
  colors: null,
  parts: {},
};

/** The background, shade and label of the slide on the page. */
export function LookPanel({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  const hints = useTranslations("slideEditor.text");
  const { slide, editing, language } = view;
  const { look } = slide;
  const hasPicture = view.drawing?.backgrounds ?? true;
  const change = (part: Partial<SlideLook>, control?: string): void =>
    editing.restyle({
      slide: slide.index,
      change: (before) => withParts(before, part),
      control,
    });
  return (
    <section aria-label={t("title")}>
      {view.readOnly ? (
        <p className="mb-3 text-sm text-text-muted">{hints("hintLocked")}</p>
      ) : null}
      <fieldset
        disabled={view.readOnly}
        className="flex min-w-0 flex-col gap-5"
      >
        {hasPicture ? (
          <>
            <BackdropControls view={view} look={look} onChange={change} />
            <ShadeControls look={look} onChange={change} />
            <LabelControls look={look} language={language} onChange={change} />
          </>
        ) : (
          <PhotoPlace view={view} look={look} onChange={change} />
        )}
        <PartColors look={look} hasPicture={hasPicture} onChange={change} />
        <div className="flex flex-col gap-2 border-t border-[var(--color-neon-card-border)] pt-4">
          <NeonButton
            variant="outline"
            className="h-11 lg:h-9"
            onClick={() => editing.restyleAll(slide, hasPicture)}
          >
            {t("useOnAll")}
          </NeonButton>
          <p className="text-sm text-text-muted">
            {t(hasPicture ? "useOnAllHint" : "colorsOnAllHint")}
          </p>
          <NeonButton
            variant="ghost"
            className="h-11 lg:h-9"
            disabled={!hasBackground(look)}
            onClick={() => change(TEMPLATE)}
          >
            {t("reset")}
          </NeonButton>
        </div>
      </fieldset>
    </section>
  );
}
