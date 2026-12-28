"use client";

import Image from "next/image";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE } from "@/constants/loading-signs";
import { PICTURE_WIDTHS } from "@/constants/pictures";
import { smallPicture } from "@/lib/carousel-media-url";
import { cn } from "@/lib/utils";
import { SmallSlideWork } from "./slide-work";
import type { SlidePictureProps, StageThumbsProps } from "./types";

const THUMB_SIZES = "76px";

type PictureState = "coming" | "there" | "missing";

/** A slide: its place while it downloads, or a word there when it is not drawn. */
export function SlidePicture({
  slide,
  alt,
  sizes,
  first = false,
  updating,
}: Readonly<SlidePictureProps>): React.ReactElement {
  const t = useTranslations("reviewPage.stage");
  const [picture, setPicture] = useState<PictureState>("coming");
  if (picture === "missing" && !updating) {
    return (
      <span className="flex h-full w-full items-center justify-center bg-bg-card p-2 text-center text-xs text-text-muted">
        {t("notDrawn")}
      </span>
    );
  }
  return (
    <>
      {picture === "there" ? null : (
        <NeonSkeleton
          className={cn("absolute inset-0 h-full rounded-none", SKELETON_SHADE)}
        />
      )}
      {picture === "missing" ? null : (
        <Image
          src={slide.url}
          alt={alt}
          fill
          sizes={sizes}
          unoptimized
          preload={first}
          className="object-cover"
          onLoad={() => setPicture("there")}
          onError={() => setPicture("missing")}
        />
      )}
    </>
  );
}

/** All slides, small; a dot marks those somebody has to look at. */
export function StageThumbs({
  slides,
  selected,
  onSelect,
  marked,
  updating,
}: Readonly<StageThumbsProps>): React.ReactElement {
  const t = useTranslations("reviewPage.stage");
  return (
    <div
      role="group"
      aria-label={t("slides")}
      className="order-2 flex gap-2.5 overflow-x-auto p-1 md:order-none md:flex-col md:overflow-visible"
    >
      {slides.map((slide) => {
        const current = slide.number === selected;
        const label = marked.has(slide.number) ? "showMarked" : "show";
        return (
          <button
            key={slide.number}
            type="button"
            aria-label={t(label, { number: slide.number })}
            aria-current={current ? "true" : undefined}
            onClick={() => onSelect(slide.number)}
            className={cn(
              "relative aspect-[4/5] w-14 shrink-0 overflow-hidden rounded-md border-2 transition-opacity md:w-[76px]",
              current
                ? "border-neon-cyan"
                : "border-transparent opacity-60 hover:opacity-100",
            )}
          >
            <SlidePicture
              key={slide.url}
              slide={{
                ...slide,
                url: smallPicture(slide.url, PICTURE_WIDTHS.THUMB),
              }}
              alt=""
              sizes={THUMB_SIZES}
              updating={updating.has(slide.number)}
            />
            {updating.has(slide.number) ? <SmallSlideWork /> : null}
            {marked.has(slide.number) ? (
              <span
                aria-hidden="true"
                className="absolute right-1.5 top-1.5 h-[11px] w-[11px] rounded-full border border-bg-deep bg-neon-amber"
              />
            ) : null}
          </button>
        );
      })}
    </div>
  );
}
