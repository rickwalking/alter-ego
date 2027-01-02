"use client";

import { useTranslations } from "next-intl";
import { useDeployment } from "@/components/providers";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { isCreatedCompany } from "@/lib/deployment";
import { ChannelLink } from "@/modules/publishing/distribution/components/review/channel-block";
import {
  FACTS,
  INSURANCE_AGAIN,
  problemKey,
  STUDIO_PROBLEMS,
} from "../refusals";
import type { CompanyRefusalProps } from "../types";

/** Why the company does not publish, what is missing, and where it is answered. */
export function CompanyRefusal({
  code,
  missing,
}: Readonly<CompanyRefusalProps>): React.ReactElement {
  const t = useTranslations("companyInstagram");
  const { company } = useDeployment();
  const facts = FACTS.filter((fact) => missing.includes(fact));
  return (
    <>
      <div role="note" className="max-w-[65ch] text-sm">
        <p>{t(`problems.${problemKey(code)}`)}</p>
        {facts.length > 0 && (
          <ul className="mt-2 list-disc pl-5">
            {facts.map((fact) => (
              <li key={fact}>{t(`facts.${fact}`)}</li>
            ))}
          </ul>
        )}
      </div>
      {STUDIO_PROBLEMS.has(code) && isCreatedCompany(company) && (
        <ChannelLink
          href={
            code === INSURANCE_AGAIN
              ? DASHBOARD_ROUTES.STUDIO_INSURANCE
              : DASHBOARD_ROUTES.STUDIO
          }
          external={false}
        >
          {t("carousel.studio")}
        </ChannelLink>
      )}
    </>
  );
}
