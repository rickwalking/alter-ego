"use client";

import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import type { SlideWorkProps } from "./types";

/** Over the large slide while it is made again; its earlier picture stays in sight. */
export function LargeSlideWork({
  updating,
}: Readonly<SlideWorkProps>): React.ReactElement {
  const t = useTranslations("reviewPage.stage");
  return (
    <div
      role="status"
      className="pointer-events-none absolute inset-0 flex items-start justify-center p-4"
    >
      {updating ? (
        <>
          <span
            aria-hidden="true"
            className="absolute inset-0 animate-pulse rounded-xl border-2 border-neon-cyan"
          />
          <p className="flex items-center gap-2 rounded-full bg-bg-deep/90 px-3 py-1.5 text-sm font-semibold text-neon-cyan">
            <NeonSpinner size="sm" role="presentation" aria-hidden="true" />
            {t("updating")}
          </p>
        </>
      ) : null}
    </div>
  );
}

/** Over a small slide while it is made again. */
export function SmallSlideWork(): React.ReactElement {
  return (
    <span
      aria-hidden="true"
      className="absolute inset-0 flex items-center justify-center bg-bg-deep/50"
    >
      <NeonSpinner size="sm" role="presentation" aria-label={undefined} />
    </span>
  );
}
