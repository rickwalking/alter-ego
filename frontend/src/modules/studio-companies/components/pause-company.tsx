"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import { useSetLimits } from "../hooks/use-companies";
import type { PauseProps } from "../types";

/** Close the company's studio for its people, or open it again. */
export function PauseCompany({
  company,
}: Readonly<PauseProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.pause");
  const [asking, setAsking] = useState(false);
  const save = useSetLimits(company.key);
  const { paused } = company.limits;
  const turn = async (next: boolean): Promise<void> => {
    await save.mutateAsync({ ...company.limits, paused: next });
    setAsking(false);
  };
  return (
    <div>
      <NeonButton
        variant="outline"
        loading={save.isPending && !asking}
        onClick={() =>
          paused ? void turn(false).catch(() => null) : setAsking(true)
        }
      >
        {t(paused ? "resume" : "pause")}
      </NeonButton>
      <p className="mt-2 text-sm text-text-muted">
        {t(paused ? "isPaused" : "about")}
      </p>
      {save.isError && !asking && (
        <p role="alert" className="mt-2 text-sm text-neon-red">
          {t("failed")}
        </p>
      )}
      {asking && (
        <NeonConfirmDialog
          title={t("title", { name: company.name })}
          body={t("body")}
          confirmLabel={t("pause")}
          cancelLabel={t("cancel")}
          errorFallback={t("failed")}
          onConfirm={() => turn(true)}
          onClose={() => setAsking(false)}
        />
      )}
    </div>
  );
}
