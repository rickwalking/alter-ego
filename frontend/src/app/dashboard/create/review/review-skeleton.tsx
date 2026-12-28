"use client";

import { useTranslations } from "next-intl";
import {
  NeonSkeleton,
  type NeonSkeletonProps,
} from "@/components/atoms/neon-skeleton";
import { SKELETON_SHADE, STILL_WHEN_ASKED } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";

const THUMBS = 6;
const LINES = 4;

function Shape({
  className,
  ...rest
}: Readonly<NeonSkeletonProps>): React.ReactElement {
  return <NeonSkeleton className={cn(SKELETON_SHADE, className)} {...rest} />;
}

/** The slides: small ones beside a large one, as `SlideStage` lays them out. */
function StageSkeleton(): React.JSX.Element {
  return (
    <div className="grid grid-cols-1 gap-5 md:grid-cols-[92px_minmax(0,1fr)]">
      <div className="order-2 flex gap-2.5 overflow-hidden p-1 md:order-none md:flex-col">
        {Array.from({ length: THUMBS }, (_none, at) => (
          <Shape
            key={at}
            className="aspect-[4/5] h-auto w-14 shrink-0 md:w-[76px]"
          />
        ))}
      </div>
      <div className="mx-auto w-full max-w-[600px]">
        <div className="mb-3.5 flex items-center gap-3">
          <Shape className="h-5 w-28" />
          <Shape className="ml-auto h-10 w-40" />
        </div>
        <Shape className="aspect-[4/5] h-auto rounded-xl" />
      </div>
    </div>
  );
}

/** The shape of the review page while it is not known how the carousel is. */
export function ReviewSkeleton(): React.JSX.Element {
  const t = useTranslations("reviewPage");
  return (
    <div
      role="status"
      className={cn("mx-auto max-w-[1360px] space-y-9", STILL_WHEN_ASKED)}
    >
      <span className="sr-only">{t("loading")}</span>
      <div className="grid grid-cols-1 gap-9 lg:grid-cols-[minmax(0,1fr)_400px]">
        <StageSkeleton />
        <div className="space-y-6">
          <Shape className="h-7 w-48" />
          <Shape count={LINES} />
          <Shape className="h-24" />
          <Shape className="h-12" />
        </div>
      </div>
      <div className="space-y-4">
        <Shape className="h-10 w-64" />
        <Shape count={LINES} />
      </div>
    </div>
  );
}
