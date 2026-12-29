"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { AgentFace } from "@/modules/studio-team";
import { STUDIO_ROLE_VALUES } from "@/schemas/studio-team";

/** One quiet line that leads a beginner to the page about the agents. */
export function MeetTheTeamLink(): React.ReactElement {
  const t = useTranslations("meetTheTeam");
  const role = useTranslations("studioTeam.roles");
  return (
    <Link
      href={DASHBOARD_ROUTES.MEET_THE_TEAM}
      className="group inline-flex max-w-full items-center gap-3 rounded-md text-sm text-text-muted no-underline transition-colors hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neon-cyan focus-visible:ring-offset-4 focus-visible:ring-offset-bg-deep [@media(pointer:coarse)]:min-h-11"
    >
      <span className="flex shrink-0 -space-x-2">
        {STUDIO_ROLE_VALUES.map((one) => (
          <AgentFace key={one} role={one} name={role(one)} size="small" />
        ))}
      </span>
      <span className="min-w-0 underline decoration-[color:var(--color-neon-cyan-border-30)] underline-offset-4 group-hover:decoration-current">
        {t("link")}
      </span>
    </Link>
  );
}
