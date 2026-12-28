"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { neonButtonVariants } from "@/components/atoms/neon-button";
import { cn } from "@/lib/utils";
import type { ViewerLanguage } from "@/modules/publishing/distribution/types";
import { SlidePicture, StageThumbs } from "./slide-pictures";
import { LargeSlideWork } from "./slide-work";
import type { SlideStageProps, StageBarProps, StageStepProps } from "./types";

const LANGUAGES: readonly ViewerLanguage[] = ["pt", "en"];
const BIG_SIZES = "(min-width: 768px) 600px, 100vw";

/** Which slide it is, the language, and the way to the editor. */
function StageBar({
  position,
  total,
  language,
  onLanguage,
  editorHref,
}: Readonly<StageBarProps>): React.ReactElement {
  const t = useTranslations("reviewPage.stage");
  return (
    <div className="mb-3.5 flex flex-wrap items-center gap-3">
      <p className="flex-1 text-text-muted" aria-live="polite">
        {t("position", { position, total })}
      </p>
      <div
        role="group"
        aria-label={t("language")}
        className="flex overflow-hidden rounded-lg border border-[var(--color-neon-input-border)]"
      >
        {LANGUAGES.map((each) => (
          <button
            key={each}
            type="button"
            aria-pressed={each === language}
            onClick={() => onLanguage(each)}
            className={cn(
              "px-3.5 py-1.5 text-sm uppercase [@media(pointer:coarse)]:min-h-11",
              each === language
                ? "bg-neon-cyan-dim text-text-primary"
                : "text-text-muted",
            )}
          >
            {each}
          </button>
        ))}
      </div>
      {editorHref ? (
        <Link
          href={editorHref}
          className={cn(
            neonButtonVariants({ variant: "outline" }),
            "w-full sm:w-auto",
          )}
        >
          {t("openEditor")}
        </Link>
      ) : null}
    </div>
  );
}

/** The slide before or after, on the large one. */
function StageStep({
  direction,
  target,
  onSelect,
}: Readonly<StageStepProps>): React.ReactElement | null {
  const t = useTranslations("reviewPage.stage");
  if (!target) {
    return null;
  }
  const Icon = direction === "previous" ? ChevronLeft : ChevronRight;
  return (
    <button
      type="button"
      aria-label={t(direction)}
      onClick={() => onSelect(target.number)}
      className={cn(
        "absolute top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-bg-deep/70 text-text-primary hover:bg-bg-deep",
        direction === "previous" ? "left-2" : "right-2",
      )}
    >
      <Icon aria-hidden="true" className="h-5 w-5" />
    </button>
  );
}

/** The slides of the carousel: one large, the others beside it. */
export function SlideStage({
  slides,
  title,
  language,
  onLanguage,
  selected,
  onSelect,
  marked,
  updating,
  editorHref,
  children,
}: Readonly<SlideStageProps>): React.ReactElement | null {
  const t = useTranslations("reviewPage.stage");
  const index = Math.max(
    0,
    slides.findIndex((slide) => slide.number === selected),
  );
  const slide = slides[index];
  if (!slide) {
    return null;
  }
  return (
    <section
      aria-label={t("slides")}
      className="grid grid-cols-1 gap-5 md:grid-cols-[92px_minmax(0,1fr)]"
    >
      <StageThumbs
        slides={slides}
        selected={slide.number}
        onSelect={onSelect}
        marked={marked}
        updating={updating}
      />
      <div className="mx-auto w-full max-w-[600px]">
        <StageBar
          position={index + 1}
          total={slides.length}
          language={language}
          onLanguage={onLanguage}
          editorHref={editorHref}
        />
        <div className="relative aspect-[4/5] overflow-hidden rounded-xl">
          <SlidePicture
            key={slide.url}
            slide={slide}
            alt={t("alt", { title, number: slide.number })}
            sizes={BIG_SIZES}
            first
            updating={updating.has(slide.number)}
          />
          <LargeSlideWork updating={updating.has(slide.number)} />
          <StageStep
            direction="previous"
            target={slides[index - 1]}
            onSelect={onSelect}
          />
          <StageStep
            direction="next"
            target={slides[index + 1]}
            onSelect={onSelect}
          />
        </div>
        {children}
      </div>
    </section>
  );
}
