"use client";

import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import { STAGE } from "../constants";
import { toFix } from "../lib/issues";
import type { EditorPartProps, SlideThumbProps } from "../types";
import { SlideFrame } from "./slide-frame";

type SlideState = Pick<SlideThumbProps, "slide" | "toFix" | "pictureMissing">;

const THUMB_ROOM = { width: 96, height: 120 };

function stateColor({
  slide: { approved },
  toFix: open,
  pictureMissing,
}: Readonly<SlideState>): string {
  if (pictureMissing) {
    return "text-neon-amber";
  }
  if (approved) {
    return "text-neon-green";
  }
  return open > 0 ? "text-neon-amber" : "text-text-muted";
}

function stateOf({
  slide: { approved },
  toFix: open,
  pictureMissing,
}: Readonly<SlideState>): string {
  if (pictureMissing) {
    return "noPicture";
  }
  if (approved) {
    return "approved";
  }
  return open > 0 ? "toFix" : "draft";
}

function SlideThumb({
  slide,
  toFix: open,
  drawing,
  pictureMissing,
  position,
  current,
  onShow,
}: Readonly<SlideThumbProps>): React.ReactElement {
  const t = useTranslations("slideEditor.rail");
  const known = { slide, toFix: open, pictureMissing };
  const state = t(stateOf(known), { count: open });
  return (
    <button
      type="button"
      aria-current={current ? "true" : undefined}
      aria-label={t("slide", { number: slide.index, state })}
      onClick={onShow}
      className="flex shrink-0 gap-2 rounded-md p-1.5 text-left"
    >
      <span
        aria-hidden="true"
        className="w-4 text-xs text-text-muted max-lg:w-2"
      >
        {slide.index}
      </span>
      <span aria-hidden="true" className="block">
        <span
          className={cn(
            "block h-[60px] w-12 overflow-hidden bg-bg-elevated outline-2 outline-offset-2 lg:h-[120px] lg:w-24",
            current ? "outline outline-neon-cyan" : "outline-transparent",
          )}
        >
          {drawing ? (
            <span className="block origin-top-left max-lg:scale-50">
              <SlideFrame
                drawing={drawing}
                position={position}
                room={THUMB_ROOM}
                title={t("drawing", { number: slide.index })}
              />
            </span>
          ) : null}
        </span>
        <span
          className={cn(
            "mt-1.5 block text-xs font-semibold max-lg:h-1 max-lg:overflow-hidden max-lg:rounded-sm max-lg:bg-current",
            stateColor(known),
          )}
        >
          {state}
        </span>
      </span>
    </button>
  );
}

/** All slides, to go to one and see which are approved. */
export function SlideRail({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.rail");
  const missing =
    view.editing.server.stage === STAGE.REVIEW
      ? []
      : (view.drawing?.withoutPicture ?? []);
  return (
    <nav
      aria-label={t("label")}
      className="flex shrink-0 gap-1 overflow-x-auto border-t border-[var(--color-neon-card-border)] bg-bg-card p-2 max-lg:order-last lg:w-[148px] lg:flex-col lg:gap-2 lg:overflow-y-auto lg:overflow-x-hidden lg:border-r lg:border-t-0"
    >
      {view.slides.map((slide, position) => (
        <SlideThumb
          key={slide.index}
          slide={slide}
          toFix={view.version ? 0 : toFix(view.editing, slide.index)}
          drawing={view.drawing}
          pictureMissing={missing.includes(slide.index)}
          position={position}
          current={slide.index === view.current}
          onShow={() => view.show(slide.index)}
        />
      ))}
    </nav>
  );
}
