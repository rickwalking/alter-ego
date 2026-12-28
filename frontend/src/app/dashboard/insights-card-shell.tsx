"use client";

import type { ReactNode } from "react";
import { NeonCard } from "@/components/molecules/neon-card";
import { LoadingRegion } from "@/components/molecules/neon-loading";
import { NEON_RED, TEXT, TEXT_MUTED } from "@/constants/neon";
import { InsightsSkeleton } from "./dashboard-skeletons";

/**
 * The shared chrome of the Instagram insights surfaces (the dashboard card
 * and the analytics-page section): title, subtitle, loading and error
 * states around the fetched body.
 */
export function InsightsCardShell({
  title,
  subtitle,
  loadFailed,
  isLoading,
  isError,
  tiles,
  children,
}: Readonly<{
  title: string;
  subtitle: string;
  loadFailed: string;
  isLoading: boolean;
  isError: boolean;
  /** How many totals the card shows, for the shapes of its first load. */
  tiles: number;
  children: ReactNode;
}>): React.ReactElement {
  return (
    <NeonCard padding="md">
      <h2
        className="font-extrabold tracking-tight mb-1"
        style={{ fontSize: 18, color: TEXT }}
      >
        {title}
      </h2>
      <p className="text-xs mb-4" style={{ color: TEXT_MUTED }}>
        {subtitle}
      </p>
      {isLoading && (
        <LoadingRegion what="insights">
          <InsightsSkeleton tiles={tiles} />
        </LoadingRegion>
      )}
      {isError && (
        <p role="alert" className="text-sm" style={{ color: NEON_RED }}>
          {loadFailed}
        </p>
      )}
      {children}
    </NeonCard>
  );
}
