"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { NeonCard } from "@/components/molecules/neon-card";
import { QUICK_ACTIONS } from "./constants";
import { usePersonalDeployment } from "@/components/providers";
import { isCompanyPage } from "@/lib/company-routes";
import { TEXT } from "@/constants/neon";
import { useEditorialAnalytics } from "@/modules/editorial-operations";
import {
  DashboardAnalyticsActivity,
  DashboardAnalyticsStats,
} from "./dashboard-analytics";
import { InstagramInsightsCard } from "./instagram-insights-card";
import { MeetTheTeamLink } from "./meet-the-team/meet-the-team-link";

const PAGE_FONT_FAMILY = "Inter, system-ui, sans-serif";

/** The dashboard overview: stats, Instagram insights, quick actions and activity. */
export function DashboardHome(): React.ReactElement {
  const t = useTranslations("dashboard.overview");
  const analytics = useEditorialAnalytics();
  const personal = usePersonalDeployment();
  const actions = QUICK_ACTIONS.filter(
    (action) => personal || isCompanyPage(action.href),
  );

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: PAGE_FONT_FAMILY }}
    >
      <NeonTopBar
        title={t("title")}
        breadcrumb={[{ label: t("breadcrumb") }]}
      />

      <div className="p-4 md:p-7">
        <div className="mb-5">
          <MeetTheTeamLink />
        </div>
        <div className="mb-7">
          <DashboardAnalyticsStats state={analytics} />
        </div>

        {personal && (
          <div className="mb-7">
            <InstagramInsightsCard />
          </div>
        )}

        <div className="mb-7">
          <h2
            className="font-extrabold tracking-tight mb-4"
            style={{ fontSize: 18, color: TEXT }}
          >
            {t("quickActions.title")}
          </h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {actions.map((action) => (
              <Link
                key={action.key}
                href={action.href}
                className="block no-underline"
              >
                <NeonCard hover padding="md" className="text-center">
                  <div
                    className="flex items-center justify-center mx-auto mb-3"
                    style={{
                      width: 44,
                      height: 44,
                      borderRadius: 10,
                      background: action.iconBg,
                      color: action.iconColor,
                    }}
                  >
                    <svg
                      width="22"
                      height="22"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      {action.icon}
                    </svg>
                  </div>
                  <h3
                    className="text-sm font-semibold mb-1"
                    style={{ color: TEXT }}
                  >
                    {t(`quickActions.${action.key}.title`)}
                  </h3>
                  <p className="text-xs text-text-dim">
                    {t(`quickActions.${action.key}.description`)}
                  </p>
                </NeonCard>
              </Link>
            ))}
          </div>
        </div>

        <DashboardAnalyticsActivity state={analytics} />
      </div>
    </div>
  );
}
