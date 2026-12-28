"use client";

import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { STAGE } from "../constants";
import { useLiveDrawing } from "../hooks/use-live-drawing";
import { useRoom } from "../hooks/use-room";
import { pictureOf } from "../lib/pictures";
import { workOn } from "../lib/slide-work";
import type { EditorPartProps, SlideStageProps } from "../types";
import { SlideFrame } from "./slide-frame";
import { StageWorkSign } from "./work-sign";

/** Where the picture will be, while it is on the way. */
function PictureSign({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.stage");
  const place = pictureOf(view, view.slide.index);
  if (place !== "drawing" && place !== "queued") {
    return null;
  }
  return (
    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center text-sm font-semibold text-neon-purple">
      {place === "drawing" ? (
        <NeonSpinner aria-hidden="true" role="presentation" />
      ) : null}
      <p>{t(place === "drawing" ? "pictureComes" : "pictureQueued")}</p>
    </div>
  );
}

/** Approve the slide on the page; a finished carousel is only saved. */
function ApproveButton({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.stage");
  const { slide, editing } = view;
  if (view.readOnly || editing.server.stage === STAGE.FINISHED) {
    return null;
  }
  if (slide.approved) {
    return (
      <p className="px-3 text-sm font-semibold text-neon-green">
        {t("approved")}
      </p>
    );
  }
  const noPicture = pictureOf(view, slide.index) !== null;
  return (
    <NeonButton
      className="h-11 lg:h-10"
      disabled={noPicture}
      title={noPicture ? t("approveLater") : undefined}
      onClick={() => editing.approve(slide.index)}
    >
      {t("approve")}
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
  status,
  onMeasured,
}: Readonly<SlideStageProps>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  const { ref, room } = useRoom();
  const live = useLiveDrawing(view, onMeasured);
  const { drawing, slide, slides } = view;
  return (
    <section
      aria-label={t("label")}
      className={cn(
        "flex min-w-0 flex-col gap-2 p-2 max-lg:shrink-0 lg:flex-1 lg:gap-4 lg:p-5",
        status === undefined ? "max-lg:h-[42dvh]" : "max-lg:h-[64dvh]",
      )}
    >
      {status}
      <div
        ref={ref}
        className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden"
      >
        {drawing ? (
          <SlideFrame
            drawing={drawing}
            position={slides.indexOf(slide)}
            room={room}
            title={t("drawing", { number: slide.index })}
            live={live}
          >
            <StageWorkSign kind={workOn(view, slide.index)} />
          </SlideFrame>
        ) : null}
        {drawing ? <PictureSign view={view} /> : null}
        {!drawing && !view.drawingFailed ? (
          <NeonSkeleton
            className={cn(
              "aspect-[4/5] h-full w-auto max-w-full rounded-none",
              SKELETON_SHADE,
            )}
          />
        ) : null}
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
