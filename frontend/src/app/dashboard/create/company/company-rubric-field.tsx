"use client";

import { useEffect } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useRubrics } from "@/modules/quality";
import { CompanyChoice } from "./company-choice";
import { STUDIO_RUBRIC } from "./company-form";

const GROUP = "rubric";
const FOCUS = "focus";

/**
 * The studio's rubric, or one the company made on its own page. That page opens in
 * another tab, so the list is read again on the way back.
 */
export function CompanyRubricField({
  value,
  onChange,
}: Readonly<{
  value: string;
  onChange: (rubric: string) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate.rubric");
  const { rubrics, error, refetch } = useRubrics("company");
  const own = rubrics.filter((rubric) => !rubric.is_default);

  useEffect(() => {
    const readAgain = (): void => void refetch();
    window.addEventListener(FOCUS, readAgain);
    return () => window.removeEventListener(FOCUS, readAgain);
  }, [refetch]);

  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("label")}</legend>
      <p className="mt-1 text-sm text-text-muted">{t("hint")}</p>
      <div className="-mx-3 mt-2 flex flex-col gap-1">
        <CompanyChoice
          group={GROUP}
          value={STUDIO_RUBRIC}
          name={t("studioName")}
          description={t("studioDescription")}
          checked={value === STUDIO_RUBRIC}
          onChoose={() => onChange(STUDIO_RUBRIC)}
        />
        {own.map((rubric) => (
          <CompanyChoice
            key={rubric.id}
            group={GROUP}
            value={rubric.id}
            name={rubric.name}
            description={
              rubric.description ??
              t("ownDescription", { count: rubric.criteria.length })
            }
            checked={value === rubric.id}
            onChoose={() => onChange(rubric.id)}
          />
        ))}
      </div>
      {error === null ? null : (
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <p role="status" className="text-sm text-text-muted">
            {t("failed")}
          </p>
          <NeonButton
            variant="ghost"
            className="min-h-11"
            onClick={() => void refetch()}
          >
            {t("retry")}
          </NeonButton>
        </div>
      )}
      <a
        href={DASHBOARD_ROUTES.RUBRICS}
        target="_blank"
        rel="noreferrer"
        className="mt-1 inline-flex min-h-11 items-center text-sm text-neon-cyan underline underline-offset-4"
      >
        {t("link")}
      </a>
    </fieldset>
  );
}
