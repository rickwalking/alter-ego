"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { neonButtonVariants } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { LoadProblem } from "@/components/molecules/load-problem";
import { ADMIN_INVITE_PATH } from "@/constants/admin-companies";
import { useCompanies } from "../hooks/use-companies";
import type { CompaniesListProps, CompaniesPageProps } from "../types";
import { COMPANY_ROW_CLASS, CompanyRow } from "./company-row";
import { WaitingRow } from "./waiting-row";

const SKELETON_ROWS = [0, 1, 2] as const;
const SKELETON_HEIGHT = 36;

/** The names of the columns, on a wide screen; a phone names each number. */
function ColumnNames(): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  return (
    <div
      aria-hidden="true"
      className={`${COMPANY_ROW_CLASS} hidden !border-0 !py-0 !pb-3 !text-xs text-text-muted lg:grid`}
    >
      <span>{t("company")}</span>
      <span>{t("carousels")}</span>
      <span>{t("images")}</span>
      <span>{t("requests")}</span>
    </div>
  );
}

function CompaniesList({
  seen,
  studioAddress,
}: Readonly<CompaniesListProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  const { companies, waiting, together } = seen;
  if (companies.length + waiting.length === 0) {
    return <p className="max-w-prose text-text-muted">{t("empty")}</p>;
  }
  return (
    <>
      <ColumnNames />
      <ul>
        {companies.map((company) => (
          <CompanyRow key={company.key} company={company} />
        ))}
        {waiting.map((each) => (
          <WaitingRow
            key={each.key}
            waiting={each}
            studioAddress={studioAddress}
          />
        ))}
        <CompanyRow company={together} together />
      </ul>
    </>
  );
}

function Skeleton(): React.ReactElement {
  return (
    <div aria-hidden="true" className="flex flex-col gap-6">
      {SKELETON_ROWS.map((row) => (
        <NeonSkeleton key={row} height={SKELETON_HEIGHT} />
      ))}
    </div>
  );
}

/** Every company with what it used today; from here the owner invites and sets limits. */
export function CompaniesPage({
  studioAddress,
}: Readonly<CompaniesPageProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  const { data, isPending, isFetching, refetch } = useCompanies();
  return (
    <div className="mx-auto max-w-5xl">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text-primary">{t("title")}</h1>
          <p className="mt-1 max-w-prose text-sm text-text-muted">
            {t("intro")}
          </p>
        </div>
        <Link href={ADMIN_INVITE_PATH} className={neonButtonVariants()}>
          {t("invite")}
        </Link>
      </div>
      {isPending && <Skeleton />}
      {data && <CompaniesList seen={data} studioAddress={studioAddress} />}
      {!data && !isPending && (
        <LoadProblem
          what="companies"
          retrying={isFetching}
          onRetry={() => void refetch()}
        />
      )}
    </div>
  );
}
