"use client";

import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { useLiveDrawing } from "../hooks/use-live-drawing";
import { useRoom } from "../hooks/use-room";
import { pictureOf } from "../lib/pictures";
import { workOn } from "../lib/slide-work";
import type { EditorPartProps, SlideStageProps } from "../types";
import { ApproveButton } from "./approve-button";
import { SlideFrame } from "./slide-frame";
import { StageWorkSign } from "./work-sign";

/** However much is said above it, the slide stays large enough to read. */
const ROOM_BESIDE_WORDS = "min-h-[44dvh] lg:min-h-80";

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

function StageControls({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  const { slides, slide } = view;
  const position = slides.indexOf(slide);
  const goTo = (at: number): void => view.show(slides[at]?.index ?? 1);
  return (
    <div className="flex flex-wrap items-center justify-center gap-2 lg:gap-x-4">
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
        "flex min-w-0 flex-col gap-2 p-2 max-lg:shrink-0 lg:flex-1 lg:gap-4 lg:overflow-y-auto lg:p-5",
        status === undefined ? "max-lg:h-[42dvh]" : "max-lg:min-h-[64dvh]",
      )}
    >
      {status === undefined ? null : (
        <div className="shrink-0 empty:hidden">{status}</div>
      )}
      <div
        ref={ref}
        className={cn(
          "relative flex grow basis-[0px] items-center justify-center overflow-hidden",
          status === undefined ? "min-h-0" : ROOM_BESIDE_WORDS,
        )}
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
