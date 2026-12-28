import type { ReactNode } from "react";
import { NeonBadge } from "@/components/atoms/neon-badge";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonCard } from "@/components/molecules/neon-card";
import {
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { TEXT, TEXT_MUTED } from "@/constants/neon";
import type { NeonBadgeVariant } from "@/schemas/neon-badge";

export interface ActivityItem {
  id: string;
  title: string;
  description: string;
  time: string;
  badge?: string;
  badgeVariant?: NeonBadgeVariant;
}

export interface NeonActivityListProps {
  title: string;
  activities: ActivityItem[];
}

/** The card with its title, around its rows. */
function ActivityFrame({
  title,
  children,
}: Readonly<{ title: string; children: ReactNode }>): React.ReactElement {
  return (
    <NeonCard padding="md" className="overflow-hidden">
      <h2
        className="font-extrabold tracking-tight mb-4"
        style={{ fontSize: 18, color: TEXT }}
      >
        {title}
      </h2>
      {children}
    </NeonCard>
  );
}

/** The list before its rows are known, with its real title. */
export function NeonActivityListSkeleton({
  title,
  rows,
}: Readonly<{ title: string; rows: number }>): React.ReactElement {
  return (
    <ActivityFrame title={title}>
      <SkeletonRepeat count={rows}>
        <div className="flex items-start gap-3 py-3">
          <NeonSkeleton className="mt-1 h-3 w-3 shrink-0 rounded-full" />
          <div className="min-w-0 flex-1">
            <SkeletonLine height={20} width="45%" />
            <SkeletonLine height={16} width="30%" className="mt-0.5" />
          </div>
          <SkeletonLine height={15} width={40} />
        </div>
      </SkeletonRepeat>
    </ActivityFrame>
  );
}

export function NeonActivityList({
  title,
  activities,
}: Readonly<NeonActivityListProps>): React.ReactElement {
  return (
    <ActivityFrame title={title}>
      <div className="space-y-0">
        {activities.map((activity, index) => (
          <div
            key={activity.id}
            className="flex items-start gap-3 py-3"
            style={{
              borderBottom:
                index < activities.length - 1
                  ? "1px solid rgb(var(--rgb-fg) / 0.04)"
                  : undefined,
            }}
          >
            <NeonBadge
              variant={activity.badgeVariant ?? "cyan"}
              dot
              size="sm"
            />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold" style={{ color: TEXT }}>
                {activity.title}
              </p>
              <p className="text-xs mt-0.5" style={{ color: TEXT_MUTED }}>
                {activity.description}
              </p>
            </div>
            <span
              className="text-[10px] shrink-0"
              style={{
                fontFamily: "var(--font-code)",
                color: TEXT_MUTED,
              }}
            >
              {activity.time}
            </span>
          </div>
        ))}
      </div>
    </ActivityFrame>
  );
}
