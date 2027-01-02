"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { PublicationButtonsProps } from "../types";

/** What can be done with a carousel that is not published yet. */
export function PublicationButtons({
  publication,
  unsaved,
  pending,
  onNow,
  onPlan,
  onCancel,
}: Readonly<PublicationButtonsProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.carousel");
  const waits = publication.state === "waiting";
  const busy = pending !== null;
  return (
    <div className="flex flex-wrap gap-3">
      <NeonButton
        className="min-h-11"
        loading={pending === "now"}
        disabled={unsaved || busy}
        onClick={onNow}
      >
        {t(publication.state === "failed" ? "again" : "now")}
      </NeonButton>
      <NeonButton
        variant="outline"
        className="min-h-11"
        disabled={unsaved || busy}
        onClick={onPlan}
      >
        {t(waits ? "move" : "plan")}
      </NeonButton>
      {waits && (
        <NeonButton
          variant="ghost"
          className="min-h-11"
          loading={pending === "cancel"}
          disabled={busy}
          onClick={onCancel}
        >
          {t("cancel")}
        </NeonButton>
      )}
    </div>
  );
}
