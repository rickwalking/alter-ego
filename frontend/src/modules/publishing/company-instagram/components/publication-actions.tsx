"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import {
  useCancelPublication,
  usePlanPublication,
  usePublishNow,
} from "../hooks/use-company-publication";
import { errorKey } from "../refusals";
import type { PublicationActionsProps } from "../types";
import { PlanForm } from "./plan-form";
import { PublicationButtons } from "./publication-buttons";

/** Publish now or at a time, move what waits, or take it back. */
export function PublicationActions({
  projectId,
  publication,
  unsaved,
}: Readonly<PublicationActionsProps>): React.ReactElement {
  const problems = useTranslations("companyInstagram.problems");
  const [plans, setPlans] = useState(false);
  const now = usePublishNow(projectId);
  const plan = usePlanPublication(projectId);
  const cancel = useCancelPublication(projectId);
  const error = now.error ?? plan.error ?? cancel.error;
  const cancels = cancel.isPending ? "cancel" : null;
  const start = (): void => {
    for (const each of [now, plan, cancel]) each.reset();
  };
  return (
    <div className="flex flex-col gap-3">
      {plans ? (
        <PlanForm
          pending={plan.isPending}
          onClose={() => setPlans(false)}
          onPlan={(at) => {
            start();
            plan.mutate(at, { onSuccess: () => setPlans(false) });
          }}
        />
      ) : (
        <PublicationButtons
          publication={publication}
          unsaved={unsaved}
          pending={now.isPending ? "now" : cancels}
          onNow={() => {
            start();
            now.mutate(undefined);
          }}
          onPlan={() => setPlans(true)}
          onCancel={() => {
            start();
            cancel.mutate(undefined);
          }}
        />
      )}
      {error && (
        <p role="alert" className="text-sm text-neon-red">
          {problems(errorKey(error))}
        </p>
      )}
    </div>
  );
}
