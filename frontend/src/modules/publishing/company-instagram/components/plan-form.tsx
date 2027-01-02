"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { brasiliaToIso } from "@/modules/publishing/distribution/lib/schedule-time";
import type { PlanFormProps } from "../types";

/** A day and a time, in the time of Brasília. */
export function PlanForm({
  pending,
  onPlan,
  onClose,
}: Readonly<PlanFormProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.carousel");
  const [day, setDay] = useState("");
  const [time, setTime] = useState("");
  const at = brasiliaToIso(day, time);
  return (
    <form
      method="post"
      className="flex flex-col gap-3"
      onSubmit={(event) => {
        event.preventDefault();
        if (at) onPlan(at);
      }}
    >
      <div className="flex flex-wrap gap-3">
        <label className="flex flex-col gap-1 text-sm">
          {t("day")}
          <NeonInput
            type="date"
            className="h-11 w-44"
            value={day}
            onChange={(event) => setDay(event.target.value)}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          {t("time")}
          <NeonInput
            type="time"
            className="h-11 w-32"
            value={time}
            onChange={(event) => setTime(event.target.value)}
          />
        </label>
      </div>
      <p className="text-sm text-text-muted">{t("planHint")}</p>
      <div className="flex flex-wrap gap-3">
        <NeonButton
          type="submit"
          className="min-h-11"
          loading={pending}
          disabled={at === null}
        >
          {t("planConfirm")}
        </NeonButton>
        <NeonButton
          type="button"
          variant="ghost"
          className="min-h-11"
          onClick={onClose}
        >
          {t("close")}
        </NeonButton>
      </div>
    </form>
  );
}
