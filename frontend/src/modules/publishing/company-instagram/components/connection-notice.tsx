"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTranslations } from "next-intl";
import { useDeployment } from "@/components/providers";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { attentionOf, daysLeft } from "../attention";
import { useCompanyInstagram } from "../hooks/use-company-instagram";
import { problemKey } from "../refusals";
import type { ConnectionProps } from "../types";

/** What is wrong with the connection, or what soon will be. */
export function ConnectionWarning({
  connection,
}: Readonly<ConnectionProps>): React.ReactElement | null {
  const t = useTranslations("companyInstagram.attention");
  const problems = useTranslations("companyInstagram.problems");
  const [now] = useState(() => Date.now());
  const attention = attentionOf(connection, now);
  if (attention === null) return null;
  const text =
    attention === "problem"
      ? problems(problemKey(connection.problem ?? ""))
      : t(attention, { days: daysLeft(connection, now) });
  return (
    <p
      role={attention === "problem" ? "alert" : "status"}
      className={`text-sm ${attention === "problem" ? "text-neon-red" : "text-neon-amber"}`}
    >
      {text}
    </p>
  );
}

/** The warning with its way to the connection, except where that already is. */
function CompanyNotice(): React.ReactElement | null {
  const t = useTranslations("companyInstagram.attention");
  const pathname = usePathname();
  const { data } = useCompanyInstagram();
  const [now] = useState(() => Date.now());
  const isThere = pathname === DASHBOARD_ROUTES.INSTAGRAM;
  if (!data || isThere || attentionOf(data, now) === null) return null;
  return (
    <aside
      aria-label={t("label")}
      className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-[var(--color-border)] py-3 pl-16 pr-4 lg:pl-8"
    >
      <ConnectionWarning connection={data} />
      <Link
        href={DASHBOARD_ROUTES.INSTAGRAM}
        className="inline-flex items-center text-sm text-neon-cyan underline underline-offset-4 [@media(pointer:coarse)]:min-h-11"
      >
        {t("open")}
      </Link>
    </aside>
  );
}

/** On every page of a company's studio, when its connection needs somebody. */
export function CompanyInstagramNotice(): React.ReactElement | null {
  return useDeployment().company === null ? null : <CompanyNotice />;
}
