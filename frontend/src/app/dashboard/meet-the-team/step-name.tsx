"use client";

import { useTranslations } from "next-intl";
import {
  CREATE_STEP_IDS,
  type CreateStepId,
} from "@/app/dashboard/create/step-ids";
import { usePublicationAllowed } from "@/modules/business-profile";

/** A step as the create page calls it in this studio. */
export function StepName({
  stepId,
}: Readonly<{ stepId: CreateStepId }>): React.ReactElement {
  const t = useTranslations("create.steps");
  const publishes = usePublicationAllowed();
  const endsInFiles = stepId === CREATE_STEP_IDS.REVIEW && !publishes;
  return <>{t(endsInFiles ? "reviewFiles" : stepId)}</>;
}
