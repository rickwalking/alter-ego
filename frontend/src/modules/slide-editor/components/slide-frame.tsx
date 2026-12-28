"use client";

import { ImageOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { type CSSProperties, useEffect } from "react";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import type { FrameBox } from "../hooks/types";
import { useSlideFrame } from "../hooks/use-slide-frame";
import { fitHandle } from "../lib/move-handle";
import type { SlideFrameProps } from "../types";

/** The drawing may be read and changed from this page, and runs no script of its own. */
const SANDBOX = "allow-same-origin";
const UNDRAWN: FrameBox = { left: 0, top: 0, width: 1080, height: 1350 };

/** Only the slide of the drawn page, scaled to `width`. */
function placed({ left, top, width: full }: FrameBox, width: number): string {
  return `scale(${width / full}) translate(${-left}px, ${-top}px)`;
}

function frameStyle(box: FrameBox | null, width: number): CSSProperties {
  return {
    transformOrigin: "0 0",
    transform: placed(box ?? UNDRAWN, width),
    visibility: box ? undefined : "hidden",
  };
}

/** What a small drawing is not: read aloud, reached by keyboard or clicked. */
const PICTURE = { tabIndex: -1, "aria-hidden": true, inert: true } as const;

/** How the slide a person works on is found. */
const LIVE = { "data-live-slide": "" } as const;

/** Said on the slide a person works on, and only marked on a small one. */
function PictureFailed({
  live,
}: Readonly<Pick<SlideFrameProps, "live">>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  return (
    <div
      className={cn(
        "pointer-events-none absolute inset-x-0 flex justify-center p-2",
        live ? "bottom-12" : "bottom-0",
      )}
    >
      <p
        role={live ? "alert" : undefined}
        className="flex items-center gap-2 rounded-md bg-bg-deep/90 p-1.5 text-sm text-neon-amber"
      >
        <ImageOff aria-hidden="true" className="size-4 shrink-0" />
        {live ? t("pictureFailed") : null}
      </p>
    </div>
  );
}

/** One slide as the final files show it, as large as `room` allows. */
export function SlideFrame({
  drawing,
  position,
  room,
  title,
  live,
  children,
}: Readonly<SlideFrameProps>): React.ReactElement {
  const { ref, box, pictureFailed, onLoad } = useSlideFrame(
    drawing,
    position,
    live,
  );
  const { width: full, height: tall } = box ?? UNDRAWN;
  const width = Math.min(room.width, (room.height * full) / tall);
  useEffect(() => {
    const page = ref.current?.contentDocument;
    if (page) {
      fitHandle(page);
    }
  }, [ref, width]);
  return (
    <div
      className="relative shrink-0 overflow-hidden"
      style={{ width, height: (width * tall) / full }}
    >
      <iframe
        ref={ref}
        title={title}
        sandbox={SANDBOX}
        srcDoc={drawing.shell}
        onLoad={onLoad}
        width={drawing.width}
        height={drawing.height}
        className="absolute left-0 top-0 max-w-none border-0"
        style={frameStyle(box, width)}
        {...(live ? LIVE : PICTURE)}
      />
      {box ? null : (
        <NeonSkeleton
          className={cn("absolute inset-0 h-full rounded-none", SKELETON_SHADE)}
        />
      )}
      {pictureFailed ? <PictureFailed live={live} /> : null}
      {children}
    </div>
  );
}
