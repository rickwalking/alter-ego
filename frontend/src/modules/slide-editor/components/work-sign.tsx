"use client";

import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import type { WorkSignProps } from "../types-work";

/** Over the slide on the page: what is being done to it. The slide stays in sight. */
export function StageWorkSign({
  kind,
}: Readonly<WorkSignProps>): React.ReactElement {
  const t = useTranslations("slideEditor.stage");
  return (
    <div
      role="status"
      className="pointer-events-none absolute inset-0 flex items-end justify-center p-3"
    >
      {kind === null ? null : (
        <>
          <span
            aria-hidden="true"
            className="absolute inset-0 animate-pulse border-2 border-neon-cyan"
          />
          <p className="flex items-center gap-2 rounded-full bg-bg-deep/90 px-3 py-1.5 text-sm font-semibold text-neon-cyan">
            <NeonSpinner size="sm" role="presentation" aria-hidden="true" />
            {t(kind)}
          </p>
        </>
      )}
    </div>
  );
}

/** Over a small slide; its words stand below it. */
export function ThumbWorkSign(): React.ReactElement {
  return (
    <span className="absolute inset-0 flex items-center justify-center bg-bg-deep/50">
      <NeonSpinner size="sm" role="presentation" aria-hidden="true" />
    </span>
  );
}
