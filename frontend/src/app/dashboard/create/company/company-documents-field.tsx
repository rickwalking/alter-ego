"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSwitch } from "@/components/atoms";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useCompanyDocuments } from "@/modules/knowledge";

/** Whether the carousel uses the company's documents; nothing while it has none. */
export function CompanyDocumentsField({
  value,
  onChange,
}: Readonly<{
  value: boolean;
  onChange: (isUsed: boolean) => void;
}>): React.ReactElement | null {
  const t = useTranslations("companyCreate.documents");
  const id = useId();
  const { data } = useCompanyDocuments();
  if (!data || data.items.length === 0) {
    return null;
  }
  return (
    <div>
      <div className="flex items-start gap-4">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">{t("label")}</p>
          <p id={id} className="mt-1 text-sm text-text-muted">
            {t(value ? "on" : "off", { count: data.items.length })}
          </p>
        </div>
        <NeonSwitch
          aria-label={t("label")}
          aria-describedby={id}
          checked={value}
          onChange={onChange}
        />
      </div>
      <a
        href={DASHBOARD_ROUTES.KNOWLEDGE}
        target="_blank"
        rel="noreferrer"
        className="mt-1 inline-flex min-h-11 items-center text-sm text-neon-cyan underline underline-offset-4"
      >
        {t("link")}
      </a>
    </div>
  );
}
