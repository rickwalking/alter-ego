import { type ReactNode } from "react";
import { NeonCard } from "@/components/molecules/neon-card";
import { SkeletonLine } from "@/components/molecules/neon-loading";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  NEON_CYAN_DIM,
  NEON_GREEN,
  NEON_RED,
  TEXT,
  TEXT_MUTED,
} from "@/constants/neon";
import type { StatCardTrend } from "@/schemas/neon-stat-card";

export interface NeonStatCardComponentProps {
  label: string;
  value: string | number;
  change?: { value: string; trend: StatCardTrend };
  /** A muted line under the value (e.g. how many items it is built from). */
  detail?: string;
  loading?: boolean;
  icon?: ReactNode;
  iconBg?: string;
}

/** The card before its number is known, as tall as the real one. */
function StatCardSkeleton({
  icon,
  detail,
}: Readonly<
  Pick<NeonStatCardComponentProps, "icon" | "detail">
>): React.ReactElement {
  return (
    <NeonCard padding="md">
      <div className="flex items-start gap-4">
        {icon && <NeonSkeleton className="h-10 w-10 shrink-0 rounded-lg" />}
        <div className="min-w-0 flex-1">
          <SkeletonLine height={20} width={96} />
          <SkeletonLine height={42} width={56} className="mt-1" />
          {detail && <SkeletonLine height={16} width={112} />}
        </div>
      </div>
    </NeonCard>
  );
}

export function NeonStatCard({
  label,
  value,
  change,
  detail,
  loading,
  icon,
  iconBg,
}: Readonly<NeonStatCardComponentProps>): React.ReactElement {
  if (loading) {
    return <StatCardSkeleton icon={icon} detail={detail} />;
  }

  const trendColor = change?.trend === "up" ? NEON_GREEN : NEON_RED;

  return (
    <NeonCard padding="md" hover>
      <div className="flex items-start gap-4">
        {icon && (
          <div
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg"
            style={{ background: iconBg ?? NEON_CYAN_DIM }}
          >
            {icon}
          </div>
        )}
        <div className="flex-1 min-w-0">
          <p className="text-[13px]" style={{ color: TEXT_MUTED }}>
            {label}
          </p>
          <p
            className="text-[28px] font-bold tracking-tight mt-1"
            style={{ color: TEXT }}
          >
            {value}
          </p>
          {change && (
            <span className="text-xs font-medium" style={{ color: trendColor }}>
              {change.value}
            </span>
          )}
          {detail && (
            <p className="text-xs" style={{ color: TEXT_MUTED }}>
              {detail}
            </p>
          )}
        </div>
      </div>
    </NeonCard>
  );
}
