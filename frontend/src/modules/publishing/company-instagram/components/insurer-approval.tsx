"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { useInsurerApproval } from "../hooks/use-company-publication";
import { errorKey } from "../refusals";
import type { InsuredProps, InsurerApprovalProps } from "../types";

/** The approval somebody recorded, and whether it still counts. */
function Recorded({
  insured,
}: Readonly<InsuredProps>): React.ReactElement | null {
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
  const [day, setDay] = useState("");
  const [sure, setSure] = useState(false);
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
          <Recorded insured={insured} />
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
        <form
          method="post"
          className="flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            change.mutate(
              { content: insured.content, approved_on: day },
              { onSettled: () => setSure(false) },
            );
          }}
        >
          <p className="text-sm text-text-muted">{t("covers")}</p>
          <label className="flex flex-col gap-1 text-sm">
            {t("day")}
            <NeonInput
              type="date"
              required
              className="h-11 w-44"
              value={day}
              onChange={({ target }) => setDay(target.value)}
            />
          </label>
          <label className="flex min-h-11 cursor-pointer items-start gap-3 text-sm">
            <input
              type="checkbox"
              checked={sure}
              onChange={({ target }) => setSure(target.checked)}
              className="mt-0.5 h-4 w-4 shrink-0 accent-neon-cyan"
            />
            {t("sure", {
              name: insured.approver_name ?? "",
              role: insured.approver_role ?? "",
              insurer: insured.insurer ?? "",
            })}
          </label>
          {publishes && (
            <p className="text-sm text-neon-amber">{t("publishes")}</p>
          )}
          <div>
            <NeonButton
              type="submit"
              className="min-h-11"
              loading={change.isPending}
              disabled={!sure || day === "" || unsaved}
            >
              {t("record")}
            </NeonButton>
          </div>
        </form>
      )}
      {change.error && (
        <p role="alert" className="text-sm text-neon-red">
          {problems(errorKey(change.error))}
        </p>
      )}
    </section>
  );
}
