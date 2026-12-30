"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonSwitch } from "@/components/atoms/neon-switch";
import { AMOUNT_FIELDS, FIRST_LIMITS } from "../constants";
import type { SeenCompany } from "@/schemas/studio-companies";
import type { AmountField, LimitFieldsProps } from "../types";
import { AmountInput } from "./amount-input";

const ROW_CLASS =
  "flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-t border-[rgb(var(--rgb-fg)/0.1)] py-4";

/** What was used of a limit so far. */
function usedOf(field: AmountField, { used, people }: SeenCompany): number {
  const now: Record<AmountField, number> = {
    carousels_per_day: used.carousels,
    carousels_per_month: used.carousels_in_month,
    images_per_day: used.images,
    requests_per_day: used.requests,
    people,
  };
  return now[field];
}

/** Every limit of a company, or those that all companies share. */
export function LimitFields({
  limits,
  onChange,
  company,
  together = false,
}: Readonly<LimitFieldsProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.limits");
  const id = useId();
  const fields = AMOUNT_FIELDS.filter(
    (field) => !together || field !== "people",
  );
  return (
    <div className="border-b border-[rgb(var(--rgb-fg)/0.1)]">
      {fields.map((field) => (
        <div key={field} className={ROW_CLASS}>
          <div className="min-w-0 flex-1 basis-56">
            <h2 className="text-base font-semibold text-text-primary">
              {t(`fields.${field}.name`)}
            </h2>
            <p className="mt-0.5 max-w-[46ch] text-sm text-text-muted">
              {t(`fields.${field}.about`)}{" "}
              {company &&
                t(`fields.${field}.now`, { used: usedOf(field, company) })}
            </p>
          </div>
          <AmountInput
            id={`${id}-${field}`}
            label={t(`fields.${field}.name`)}
            value={limits[field]}
            first={FIRST_LIMITS[field] ?? 0}
            onChange={(value) => onChange({ ...limits, [field]: value })}
          />
        </div>
      ))}
      {!together && (
        <div className={ROW_CLASS}>
          <div className="min-w-0 flex-1 basis-56">
            <h2 className="text-base font-semibold text-text-primary">
              {t("autopilot.name")}
            </h2>
            <p
              id={`${id}-autopilot`}
              className="mt-0.5 max-w-[46ch] text-sm text-text-muted"
            >
              {t("autopilot.about")}
            </p>
          </div>
          <NeonSwitch
            aria-label={t("autopilot.name")}
            aria-describedby={`${id}-autopilot`}
            checked={limits.autopilot}
            onChange={(autopilot) => onChange({ ...limits, autopilot })}
          />
        </div>
      )}
    </div>
  );
}
