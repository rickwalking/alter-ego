"use client";

import { useTranslations } from "next-intl";
import {
  CREATE_STEP_TO_ROLE,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import { TEXT_DIM } from "@/constants/neon";
import { useAgentName } from "@/modules/studio-team";

export interface StepLabelProps {
  stepId: CreateStepId;
}

/** The step, and under it the name of who does it. */
export function StepLabel({
  stepId,
}: Readonly<StepLabelProps>): React.ReactElement {
  const t = useTranslations("create.steps");
  const nameOf = useAgentName();
  const role = CREATE_STEP_TO_ROLE[stepId];
  const name = role && nameOf(role);
  return (
    <span className="flex min-w-0 flex-col">
      <span>{t(stepId)}</span>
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
