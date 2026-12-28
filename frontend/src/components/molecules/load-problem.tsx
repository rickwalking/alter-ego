"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { cn } from "@/lib/utils";

export interface LoadProblemProps {
  /** What could not be loaded: a key of the `loadProblem` texts. */
  what: string;
  onRetry: () => unknown;
  /** The new try is running. */
  retrying?: boolean;
  className?: string;
}

/** Says what could not be loaded, and offers to try again. */
export function LoadProblem({
  what,
  onRetry,
  retrying = false,
  className,
}: Readonly<LoadProblemProps>): React.ReactElement {
  const t = useTranslations("loadProblem");
  return (
    <div className={cn("flex flex-col items-start gap-2 text-sm", className)}>
      <p role="alert" className="text-text-primary">
        {t(what)}
      </p>
      <NeonButton
        type="button"
        size="sm"
        variant="outline"
        loading={retrying}
        onClick={() => {
          onRetry();
        }}
      >
        {t("retry")}
      </NeonButton>
    </div>
  );
}
