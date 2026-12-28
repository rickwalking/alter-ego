"use client";

import { useLinkStatus } from "next/link";
import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";

const OPENING_KEY = "opening";

export interface LinkPendingProps {
  className?: string;
}

/** Inside a link: a small sign from the click until the page is there. */
export function LinkPending({
  className,
}: Readonly<LinkPendingProps>): React.ReactElement | null {
  const t = useTranslations("studioLoading");
  const { pending } = useLinkStatus();
  if (!pending) {
    return null;
  }
  return (
    <span role="status" className={cn("inline-flex", className)}>
      <NeonSpinner size="sm" aria-hidden="true" />
      <span className="sr-only">{t(OPENING_KEY)}</span>
    </span>
  );
}
