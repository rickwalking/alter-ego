import { useTranslations } from "next-intl";
import { NeonActivityListSkeleton } from "@/components/organisms/neon-activity-list";
import type { ReactNode } from "react";
import {
  SkeletonLine,
  SkeletonRepeat,
} from "@/components/molecules/neon-loading";
import { NeonStatsGrid } from "@/components/organisms/neon-stats-grid";

const STAT_CARD_KEYS = ["1", "2", "3", "4"] as const;
/** The last card (quality) has a small line under its number. */
const CARD_WITH_DETAIL = "4";
const RECENT_POST_ROWS = 5;

/** The four numbers before they are known, with or without their icons. */
export function StatCardsSkeleton({
  icon,
}: Readonly<{ icon?: ReactNode }>): React.ReactElement {
  return (
    <NeonStatsGrid
      cards={STAT_CARD_KEYS.map((key) => ({
        label: key,
        value: "",
        icon,
        detail: key === CARD_WITH_DETAIL ? key : undefined,
        loading: true,
      }))}
    />
  );
}

/** The Instagram totals and the latest posts, before they are known. */
export function InsightsSkeleton({
  tiles,
}: Readonly<{ tiles: number }>): React.ReactElement {
  return (
    <>
      <div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <SkeletonRepeat count={tiles}>
          <div>
            <SkeletonLine height={16} width={72} />
            <SkeletonLine height={28} width={48} />
          </div>
        </SkeletonRepeat>
      </div>
      <div className="flex flex-col gap-2">
        <SkeletonRepeat count={RECENT_POST_ROWS}>
          <div className="flex justify-between gap-2">
            <SkeletonLine height={16} width="40%" className="flex-1" />
            <SkeletonLine height={16} width={140} />
          </div>
        </SkeletonRepeat>
      </div>
    </>
  );
}

const STATUS_ROWS = 3;
const SCHEDULE_ROWS = 2;

/** The two lists under the numbers; the numbers already say what loads. */
export function ActivitySkeleton(): React.ReactElement {
  const t = useTranslations("dashboard.overview");
  return (
    <div
      aria-hidden="true"
      className="grid grid-cols-1 gap-5 lg:grid-cols-2"
      data-testid="activity-skeleton"
    >
      <NeonActivityListSkeleton
        title={t("recentActivity.title")}
        rows={STATUS_ROWS}
      />
      <NeonActivityListSkeleton
        title={t("upcomingSchedule.title")}
        rows={SCHEDULE_ROWS}
      />
    </div>
  );
}
