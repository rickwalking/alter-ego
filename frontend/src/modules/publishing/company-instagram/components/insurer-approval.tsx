"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { API_ENDPOINTS } from "@/constants/api";
import { useInsurerApproval } from "../hooks/use-company-publication";
import { errorKey } from "../refusals";
import type { InsurerApprovalProps, RecordedProps } from "../types";
import { ApprovalForm } from "./approval-form";

/** The approval somebody recorded, and whether it still counts. */
function Recorded({
  projectId,
  insured,
}: Readonly<RecordedProps>): React.ReactElement | null {
  const t = useTranslations("companyInstagram.approval");
  const locale = useLocale();
  const { approval } = insured;
  if (approval === null) return null;
  const day = new Intl.DateTimeFormat(locale, {
    dateStyle: "long",
    timeZone: "UTC",
  }).format(new Date(approval.approved_on));
  return (
    <div className="flex flex-col gap-1 text-sm">
      <p>
        {t("given", {
          name: approval.approver_name,
          role: approval.approver_role,
          insurer: approval.insurer,
          day,
        })}
      </p>
      <p className="text-text-muted">
        {t("recordedBy", { name: approval.recorded_by })}
      </p>
      {approval.proof && (
        <a
          download
          href={API_ENDPOINTS.CAROUSEL_INSURER_PROOF(projectId, approval.id)}
          className="inline-flex min-h-11 items-center wrap-anywhere text-neon-cyan underline underline-offset-4"
        >
          {t("download", { name: approval.proof.name })}
        </a>
      )}
    </div>
  );
}

/** The insurer's approval of exactly this content: record it, see it, take it back. */
export function InsurerApproval({
  projectId,
  insured,
  unsaved,
  publishes,
}: Readonly<InsurerApprovalProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.approval");
  const problems = useTranslations("companyInstagram.problems");
  const change = useInsurerApproval(projectId);
  const isGiven = insured.approval?.current === true;
  return (
    <section
      aria-label={t("title")}
      className="flex flex-col gap-3 border-t border-[var(--color-border)] pt-4"
    >
      <h3 className="text-sm font-semibold">{t("title")}</h3>
      {isGiven ? (
        <>
          <Recorded projectId={projectId} insured={insured} />
          <div>
            <NeonButton
              variant="ghost"
              className="min-h-11"
              loading={change.isPending}
              onClick={() => change.mutate(null)}
            >
              {t("withdraw")}
            </NeonButton>
          </div>
        </>
      ) : (
        <>
          <Recorded projectId={projectId} insured={insured} />
          <ApprovalForm
            insured={insured}
            unsaved={unsaved}
            publishes={publishes}
            pending={change.isPending}
            onRecord={(given) => change.mutate(given)}
          />
        </>
      )}
      {change.error && (
        <p role="alert" className="text-sm text-neon-red">
          {problems(errorKey(change.error))}
        </p>
      )}
    </section>
  );
}
