"use client";

import { useState } from "react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { NeonButton, neonButtonVariants } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { LoadProblem } from "@/components/molecules/load-problem";
import { ADMIN_COMPANIES_PATH } from "@/constants/admin-companies";
import { ALL_COMPANIES } from "../constants";
import { useCompanies, useSetLimits } from "../hooks/use-companies";
import type { CompanyLimitsProps, LimitsFormProps } from "../types";
import { LimitFields } from "./limit-fields";
import { PauseCompany } from "./pause-company";

const SKELETON_HEIGHT = 320;

/** The limits as they are changed, until they are saved. */
function LimitsForm({
  company,
}: Readonly<LimitsFormProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.limits");
  const together = company.key === ALL_COMPANIES;
  const [limits, setLimits] = useState(company.limits);
  const save = useSetLimits(company.key);
  return (
    <form
      method="post"
      onSubmit={(event) => {
        event.preventDefault();
        save.mutate({ ...limits, paused: company.limits.paused });
      }}
    >
      <LimitFields
        limits={limits}
        company={company}
        together={together}
        onChange={(next) => {
          save.reset();
          setLimits(next);
        }}
      />
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <NeonButton type="submit" loading={save.isPending}>
          {t("save")}
        </NeonButton>
        <Link
          href={ADMIN_COMPANIES_PATH}
          className={neonButtonVariants({ variant: "ghost" })}
        >
          {t("back")}
        </Link>
        <p role="status" className="text-sm text-text-muted">
          {save.isSuccess ? t("saved") : ""}
        </p>
      </div>
      {save.isError && (
        <p role="alert" className="mt-3 text-sm text-neon-red">
          {t("failed")}
        </p>
      )}
    </form>
  );
}

function LimitsOf({ company }: Readonly<LimitsFormProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.limits");
  const together = company.key === ALL_COMPANIES;
  return (
    <>
      <h1 className="text-2xl font-bold text-text-primary">
        {together ? t("titleTogether") : t("title", { name: company.name })}
      </h1>
      <p className="mt-1 mb-8 max-w-prose text-sm text-text-muted">
        {t(together ? "introTogether" : "intro")}
      </p>
      <div className="grid items-start gap-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <LimitsForm company={company} />
        <aside className="rounded-lg bg-bg-card p-6 text-sm">
          <h2 className="text-base font-semibold text-text-primary">
            {t("overTitle")}
          </h2>
          <p className="mt-2 text-text-muted">{t("overBody")}</p>
          <p className="mt-3 text-text-muted">{t("lowering")}</p>
          {!together && (
            <div className="mt-6">
              <PauseCompany company={company} />
            </div>
          )}
        </aside>
      </div>
    </>
  );
}

/** What one company may use, or all of them together. */
export function CompanyLimitsPage({
  companyKey,
}: Readonly<CompanyLimitsProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.limits");
  const { data, isPending, isFetching, refetch } = useCompanies();
  const company =
    companyKey === ALL_COMPANIES
      ? data?.together
      : data?.companies.find(({ key }) => key === companyKey);
  return (
    <div className="mx-auto max-w-5xl">
      {isPending && <NeonSkeleton height={SKELETON_HEIGHT} />}
      {company && <LimitsOf company={company} />}
      {data && !company && (
        <p>
          {t("unknown")}{" "}
          <Link
            href={ADMIN_COMPANIES_PATH}
            className="text-neon-cyan underline"
          >
            {t("back")}
          </Link>
        </p>
      )}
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
