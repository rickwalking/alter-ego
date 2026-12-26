"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { useLiveDrawing } from "../hooks/use-live-drawing";
import { useRoom } from "../hooks/use-room";
import type { EditorPartProps, SlideStageProps } from "../types";
import { SlideFrame } from "./slide-frame";

/** Approve the slide on the page, or open it again. */
function ApproveButton({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.stage");
  const { slide, editing } = view;
  if (view.readOnly) {
    return null;
  }
  return (
    <NeonButton
      variant={slide.approved ? "outline" : "primary"}
      className="h-11 lg:h-10"
      onClick={() => editing.setApproved(slide.index, !slide.approved)}
    >
      {t(slide.approved ? "reopen" : "approve")}
    </NeonButton>
  );
}

function StageControls({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  const { slides, slide } = view;
  const position = slides.indexOf(slide);
  const goTo = (at: number): void => view.show(slides[at]?.index ?? 1);
  return (
    <div className="flex items-center justify-center gap-2 lg:gap-4">
      <NeonButton
        variant="ghost"
        size="icon"
        className="h-11 w-11"
        aria-label={t("previous")}
        disabled={position <= 0}
        onClick={() => goTo(position - 1)}
      >
        ←
      </NeonButton>
      <span aria-live="polite" className="text-sm tabular-nums">
        {t("position", { number: position + 1, count: slides.length })}
      </span>
      <NeonButton
        variant="ghost"
        size="icon"
        className="h-11 w-11"
        aria-label={t("next")}
        disabled={position >= slides.length - 1}
        onClick={() => goTo(position + 1)}
      >
        →
      </NeonButton>
      <ApproveButton view={view} />
    </div>
  );
}

/** The slide as it is published, large enough to type on. */
export function SlideStage({
  view,
  onMeasured,
}: Readonly<SlideStageProps>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  const { ref, room } = useRoom();
  const live = useLiveDrawing(view, onMeasured);
  const { drawing, slide, slides } = view;
  return (
    <section
      aria-label={t("label")}
      className="flex min-w-0 flex-col gap-2 p-2 max-lg:h-[42dvh] max-lg:shrink-0 lg:flex-1 lg:gap-4 lg:p-5"
    >
      <div
        ref={ref}
        className="flex min-h-0 flex-1 items-center justify-center overflow-hidden"
      >
        {drawing ? (
          <SlideFrame
            drawing={drawing}
            position={slides.indexOf(slide)}
            room={room}
            title={t("drawing", { number: slide.index })}
            live={live}
          />
        ) : null}
        {!drawing && !view.drawingFailed ? <NeonSpinner /> : null}
        {!drawing && view.drawingFailed ? (
          <div role="alert" className="text-center text-sm">
            <p>{t("failed")}</p>
            <NeonButton
              variant="outline"
              className="mt-3"
              onClick={view.retryDrawing}
            >
              {t("retry")}
            </NeonButton>
          </div>
        ) : null}
      </div>
      <StageControls view={view} />
    </section>
  );
}
