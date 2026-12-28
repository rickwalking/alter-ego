"use client";

import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";
import { STAGE } from "../constants";
import { withSmallPictures } from "../lib/drawing";
import { toFix } from "../lib/issues";
import { pictureOf } from "../lib/pictures";
import { workOn } from "../lib/slide-work";
import { slideAt } from "../lib/slides";
import type { EditorPartProps, EditorView, PicturePlace } from "../types";
import type { SlideThumbProps } from "../types-parts";
import type { SlideWorkKind } from "../types-work";
import { SlideFrame } from "./slide-frame";
import { ThumbWorkSign } from "./work-sign";

type SlideState = Pick<
  SlideThumbProps,
  "slide" | "toFix" | "picture" | "finished" | "work"
>;

/** What the slide says instead of its own state, and in which colour. */
const WITHOUT_PICTURE: Partial<
  Record<PicturePlace, { state: string; color: string }>
> = {
  drawing: { state: "drawing_now", color: "text-neon-purple" },
  queued: { state: "queued", color: "text-text-muted" },
  missing: { state: "noPicture", color: "text-neon-amber" },
};

const AT_WORK: Record<SlideWorkKind, { state: string; color: string }> = {
  redrawing: { state: "drawing_now", color: "text-neon-purple" },
  updating: { state: "updating", color: "text-neon-cyan" },
};

/** What is said before the slide's own state. */
function insteadOf({
  picture,
  work,
}: Readonly<Pick<SlideState, "picture" | "work">>):
  | { state: string; color: string }
  | null
  | undefined {
  return work ? AT_WORK[work] : picture && WITHOUT_PICTURE[picture];
}

const THUMB_ROOM = { width: 96, height: 120 };

function stateColor({
  slide: { approved },
  toFix: open,
  picture,
  work,
}: Readonly<SlideState>): string {
  const instead = insteadOf({ picture, work });
  if (instead) {
    return instead.color;
  }
  if (approved) {
    return "text-neon-green";
  }
  return open > 0 ? "text-neon-amber" : "text-text-muted";
}

function stateOf({
  slide: { approved },
  toFix: open,
  picture,
  work,
  finished,
}: Readonly<SlideState>): string {
  const instead = insteadOf({ picture, work });
  if (instead) {
    return instead.state;
  }
  if (approved) {
    return "approved";
  }
  if (open > 0) {
    return "toFix";
  }
  return finished ? "changed" : "draft";
}

/** Over a slide whose picture is being drawn. */
function DrawingSign(): React.ReactElement {
  return (
    <span className="absolute inset-0 flex items-center justify-center text-neon-purple">
      <NeonSpinner size="sm" aria-hidden="true" role="presentation" />
    </span>
  );
}

function SlideThumb({
  slide,
  toFix: open,
  drawing,
  reading,
  picture,
  work,
  finished,
  position,
  current,
  onShow,
}: Readonly<SlideThumbProps>): React.ReactElement {
  const t = useTranslations("slideEditor.rail");
  const known = { slide, toFix: open, picture, work, finished };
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
            "relative block h-[60px] w-12 overflow-hidden bg-bg-elevated outline-2 outline-offset-2 lg:h-[120px] lg:w-24",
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
          {reading ? (
            <NeonSkeleton
              className={cn("h-full rounded-none", SKELETON_SHADE)}
            />
          ) : null}
          {work ? <ThumbWorkSign /> : null}
          {picture === "drawing" ? <DrawingSign /> : null}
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

/** A finished carousel's slide its files do not show yet, saved as approved or not. */
function waitsForFiles(
  { editing, version }: EditorView,
  index: number,
): boolean {
  const { server } = editing;
  return (
    server.stage === STAGE.FINISHED &&
    version === null &&
    slideAt(server.slides, index)?.changed === true
  );
}

/** All slides, to go to one and see which are approved. */
export function SlideRail({
  view,
}: Readonly<EditorPartProps>): React.ReactElement {
  const t = useTranslations("slideEditor.rail");
  const drawing = view.drawing && withSmallPictures(view.drawing);
  return (
    <nav
      aria-label={t("label")}
      className="flex shrink-0 gap-1 overflow-x-auto border-t border-[var(--color-neon-card-border)] bg-bg-card p-2 max-lg:order-last lg:w-[148px] lg:flex-col lg:gap-2 lg:overflow-y-auto lg:overflow-x-hidden lg:border-r lg:border-t-0"
    >
      {view.slides.map((slide, position) => (
        <SlideThumb
          key={slide.index}
          slide={
            waitsForFiles(view, slide.index)
              ? { ...slide, approved: false }
              : slide
          }
          toFix={view.version ? 0 : toFix(view.editing, slide.index)}
          reading={view.drawing === null && !view.drawingFailed}
          drawing={drawing}
          picture={pictureOf(view, slide.index)}
          work={workOn(view, slide.index)}
          finished={view.editing.server.stage === STAGE.FINISHED}
          position={position}
          current={slide.index === view.current}
          onShow={() => view.show(slide.index)}
        />
      ))}
    </nav>
  );
}
