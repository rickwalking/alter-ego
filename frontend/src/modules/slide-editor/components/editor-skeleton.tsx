"use client";

import { useTranslations } from "next-intl";
import {
  NeonSkeleton,
  type NeonSkeletonProps,
} from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE, STILL_WHEN_ASKED } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import type { EditorSkeletonProps } from "../types-work";

const THUMBS = 6;
const TEXTS = 4;

function Shape({
  className,
  ...rest
}: Readonly<NeonSkeletonProps>): React.ReactElement {
  return <NeonSkeleton className={cn(SKELETON_SHADE, className)} {...rest} />;
}

function BarSkeleton({
  isStep,
}: Readonly<EditorSkeletonProps>): React.ReactElement {
  return (
    <div className="flex min-h-14 items-center max-lg:min-h-28 max-lg:items-start gap-3 border-b border-[var(--color-neon-card-border)] bg-bg-card px-3 py-2 lg:px-5">
      <Shape
        className={cn("h-5 w-40 lg:w-64", isStep ? null : "max-lg:ml-10")}
      />
      <Shape className="h-5 w-24 max-lg:hidden" />
      <Shape className="ml-auto h-10 w-24 lg:w-44" />
    </div>
  );
}

function RailSkeleton(): React.ReactElement {
  return (
    <div className="flex shrink-0 gap-3 overflow-hidden border-t border-[var(--color-neon-card-border)] bg-bg-card p-3.5 max-lg:order-last lg:w-[148px] lg:flex-col lg:border-r lg:border-t-0">
      {Array.from({ length: THUMBS }, (_none, at) => (
        <Shape
          key={at}
          className="h-[60px] w-12 shrink-0 rounded-none lg:ml-6 lg:h-[120px] lg:w-24"
        />
      ))}
    </div>
  );
}

function PanelSkeleton(): React.ReactElement {
  return (
    <div className="flex flex-col gap-5 overflow-hidden border-[var(--color-neon-card-border)] bg-bg-card p-4 max-lg:min-h-0 max-lg:flex-1 max-lg:border-t lg:w-[316px] lg:shrink-0 lg:border-l lg:p-5">
      <Shape className="h-10" />
      {Array.from({ length: TEXTS }, (_none, at) => (
        <div key={at} className="space-y-2">
          <Shape className="h-3 w-20" />
          <Shape className="h-10" />
        </div>
      ))}
    </div>
  );
}

/** The shape of the editor while its slides are read: bar, slides, stage and panel. */
export function EditorSkeleton({
  isStep,
}: Readonly<EditorSkeletonProps>): React.ReactElement {
  const t = useTranslations("slideEditor.open");
  return (
    <div
      role="status"
      className={cn(
        "flex flex-col bg-bg-deep",
        isStep ? "min-h-0 flex-1" : "h-[100dvh]",
        STILL_WHEN_ASKED,
      )}
    >
      <span className="sr-only">{t("loading")}</span>
      <BarSkeleton isStep={isStep} />
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <RailSkeleton />
        <div
          className={cn(
            "flex min-w-0 items-center justify-center p-3 max-lg:shrink-0 lg:flex-1 lg:p-5",
            isStep ? "max-lg:h-[64dvh]" : "max-lg:h-[42dvh]",
          )}
        >
          <Shape className="aspect-[4/5] h-full w-auto max-w-full rounded-none lg:max-h-[80%]" />
        </div>
        <PanelSkeleton />
      </div>
    </div>
  );
}
