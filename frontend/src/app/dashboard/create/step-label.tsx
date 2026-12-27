"use client";

import { useLocale, useTranslations } from "next-intl";
import {
  CREATE_STEP_IDS,
  CREATE_STEP_TO_ROLES,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import { TEXT_DIM } from "@/constants/neon";
import { usePublicationAllowed } from "@/modules/business-profile";
import { useAgentName } from "@/modules/studio-team";

export interface StepLabelProps {
  stepId: CreateStepId;
}

/** The step, and under it the names of who does it. */
export function StepLabel({
  stepId,
}: Readonly<StepLabelProps>): React.ReactElement {
  const t = useTranslations("create.steps");
  const publishes = usePublicationAllowed();
  const nameOf = useAgentName();
  const locale = useLocale();
  const names = (CREATE_STEP_TO_ROLES[stepId] ?? [])
    .map(nameOf)
    .filter((name) => typeof name === "string");
  const endsInFiles = stepId === CREATE_STEP_IDS.REVIEW && !publishes;
  const name = new Intl.ListFormat(locale).format(names);
  return (
    <span className="flex min-w-0 flex-col">
      <span>{t(endsInFiles ? "reviewFiles" : stepId)}</span>
      {name && (
        <span
          className="max-w-32 truncate text-[11px]"
          style={{ color: TEXT_DIM }}
        >
          {name}
        </span>
      )}
    </span>
  );
}
