"use client";

import { useTranslations } from "next-intl";
import { NeonCard } from "@/components/molecules/neon-card";
import { LoadingRegion } from "@/components/molecules/neon-loading";
import {
  NeonStatsGrid,
  type NeonStatsGridProps,
} from "@/components/organisms/neon-stats-grid";
import { NeonActivityList } from "@/components/organisms/neon-activity-list";
import { NEON_RED, TEXT, TEXT_MUTED } from "@/constants/neon";
import type { NeonBadgeVariant } from "@/schemas/neon-badge";
import {
  qualityScoreStat,
  type EditorialAnalyticsState,
  type EditorialAnalyticsSummary,
} from "@/modules/editorial-operations";
import { ActivitySkeleton, StatCardsSkeleton } from "./dashboard-skeletons";

const DOT_TO_BADGE: Record<string, NeonBadgeVariant> = {
  "rgb(var(--rgb-green))": "green",
  "rgb(var(--rgb-accent))": "cyan",
  "rgb(var(--rgb-amber))": "amber",
  "rgb(var(--rgb-magenta))": "magenta",
  "rgb(var(--rgb-teal))": "teal",
};

export interface DashboardAnalyticsProps {
  state: EditorialAnalyticsState;
}

/**
 * The editorial-analytics stats. A flag-off (404) or no-access (403)
 * route shows a "disabled" card and a failed load shows an inline message;
 * neither replaces the rest of the dashboard any more.
 */
export function DashboardAnalyticsStats({
  state,
}: Readonly<DashboardAnalyticsProps>): React.ReactElement {
  const tAnalytics = useTranslations("dashboard.analytics");

  if (state.loading) {
    return (
      <LoadingRegion what="dashboard">
        <StatCardsSkeleton icon={<StatIcon>{null}</StatIcon>} />
      </LoadingRegion>
    );
  }
  if (state.disabled) {
    return (
      <NeonCard padding="md" data-testid="analytics-disabled">
        <h2 className="text-sm font-semibold mb-1" style={{ color: TEXT }}>
          {tAnalytics("disabledTitle")}
        </h2>
        <p className="text-xs" style={{ color: TEXT_MUTED }}>
          {tAnalytics("disabledBody")}
        </p>
      </NeonCard>
    );
  }
  if (state.error || !state.data) {
    return (
      <p role="alert" className="text-center py-8" style={{ color: NEON_RED }}>
        {tAnalytics("loadFailed")}
      </p>
    );
  }
  return <NeonStatsGrid cards={statCardsFor(state.data.summary, tAnalytics)} />;
}

/** Statuses with a translated label under `dashboard.blogPosts.status`. */
const BLOG_POST_STATUSES: ReadonlySet<string> = new Set([
  "draft",
  "under_review",
  "approved",
  "published",
  "archived",
]);

/** The status breakdown and the drafts/velocity lists (only with data). */
export function DashboardAnalyticsActivity({
  state,
}: Readonly<DashboardAnalyticsProps>): React.ReactElement | null {
  const t = useTranslations("dashboard.overview");
  const tStatus = useTranslations("dashboard.blogPosts.status");
  if (state.loading) {
    return <ActivitySkeleton />;
  }
  if (!state.data) {
    return null;
  }
  const { summary } = state.data;
  const statusActivities = Object.entries(summary.status_breakdown).map(
    ([status, count], index) => ({
      id: `status-${index}`,
      title: BLOG_POST_STATUSES.has(status)
        ? tStatus(status)
        : status.replace(/_/g, " "),
      description: t("recentActivity.items", { count }),
      time: t("recentActivity.live"),
      badgeVariant: DOT_TO_BADGE["rgb(var(--rgb-accent))"] ?? "cyan",
    }),
  );

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <NeonActivityList
        title={t("recentActivity.title")}
        activities={statusActivities}
      />
      <NeonActivityList
        title={t("upcomingSchedule.title")}
        activities={[
          {
            id: "drafts",
            title: t("upcomingSchedule.drafts"),
            description: t("upcomingSchedule.inProgress", {
              count: summary.draft_count,
            }),
            time: t("upcomingSchedule.today"),
            badgeVariant: "amber",
          },
          {
            id: "velocity",
            title: t("upcomingSchedule.velocity"),
            description: t("upcomingSchedule.postsPerWeek", {
              count: summary.content_velocity_per_week,
            }),
            time: t("upcomingSchedule.trend"),
            badgeVariant: "teal",
          },
        ]}
      />
    </div>
  );
}

function StatIcon({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
    >
      {children}
    </svg>
  );
}

function statCardsFor(
  summary: EditorialAnalyticsSummary,
  tAnalytics: (key: string, values?: { count: number }) => string,
): NeonStatsGridProps["cards"] {
  return [
    {
      label: tAnalytics("totalPosts"),
      value: String(summary.total_posts),
      icon: (
        <StatIcon>
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        </StatIcon>
      ),
      iconBg: "rgb(var(--rgb-accent) / 0.12)",
    },
    {
      label: tAnalytics("publishedWeek"),
      value: String(summary.published_this_week),
      icon: (
        <StatIcon>
          <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
        </StatIcon>
      ),
      iconBg: "rgb(var(--rgb-green) / 0.12)",
    },
    {
      label: tAnalytics("pendingReview"),
      value: String(summary.pending_review),
      icon: (
        <StatIcon>
          <circle cx="12" cy="12" r="10" />
        </StatIcon>
      ),
      iconBg: "rgb(var(--rgb-amber) / 0.12)",
    },
    {
      label: tAnalytics("qualityScore"),
      ...qualityScoreStat(summary, tAnalytics),
      icon: (
        <StatIcon>
          <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
        </StatIcon>
      ),
      iconBg: "rgb(var(--rgb-magenta) / 0.12)",
    },
  ];
}
