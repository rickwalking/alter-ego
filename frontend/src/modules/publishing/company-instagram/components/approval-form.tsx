"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import type { ApprovalFormProps } from "../types";
import { ProofField } from "./proof-field";

/** Who has to approve, the day, the proof, and a tick that it is this content. */
export function ApprovalForm({
  insured,
  unsaved,
  publishes,
  pending,
  onRecord,
}: Readonly<ApprovalFormProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.approval");
  const [day, setDay] = useState("");
  const [proof, setProof] = useState<File | null>(null);
  const [sure, setSure] = useState(false);
  return (
    <form
      method="post"
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (proof === null) return;
        setSure(false);
        onRecord({ content: insured.content, approvedOn: day, proof });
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
      <ProofField file={proof} onChange={setProof} />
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
      {publishes && <p className="text-sm text-neon-amber">{t("publishes")}</p>}
      <div>
        <NeonButton
          type="submit"
          className="min-h-11"
          loading={pending}
          disabled={!sure || day === "" || proof === null || unsaved}
        >
          {t("record")}
        </NeonButton>
      </div>
    </form>
  );
}
