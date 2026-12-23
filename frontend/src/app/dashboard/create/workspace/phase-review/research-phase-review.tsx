"use client";

import { useTranslations } from "next-intl";
import { usePersonalDeployment } from "@/components/providers";
import { asString } from "../create-phase-review-helpers";
import type { EditorialWorkflowState } from "@/modules/publishing";

/** A company's source is a whole law: past this many points the list is folded. */
const OPEN_POINTS = 5;

function FindingPoints({
  points,
}: Readonly<{ points: readonly string[] }>): React.ReactElement | null {
  const t = useTranslations("editorialWorkflow.review");
  const personal = usePersonalDeployment();
  if (points.length === 0) {
    return null;
  }
  const list = (
    <ul className="list-disc space-y-0.5 pl-4 text-[var(--color-text-muted)]">
      {points.map((point) => (
        <li key={point}>{point}</li>
      ))}
    </ul>
  );
  if (personal || points.length <= OPEN_POINTS) {
    return list;
  }
  return (
    <details>
      <summary className="cursor-pointer text-[var(--color-text-muted)]">
        {t("findingPoints", { count: points.length })}
      </summary>
      {list}
    </details>
  );
}

export interface ResearchPhaseReviewProps {
  state: EditorialWorkflowState;
}

export function ResearchPhaseReview({
  state,
}: Readonly<ResearchPhaseReviewProps>): React.ReactElement | null {
  const t = useTranslations("editorialWorkflow.review");

  if (state.research_findings.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2 rounded-md border border-[var(--color-border)] bg-[var(--color-background)] p-3 text-sm">
      <p className="font-medium">{t("researchTitle")}</p>
      <ul className="space-y-2">
        {state.research_findings.map((finding, index) => {
          const source =
            asString(finding.source) ||
            t("findingFallback", { index: index + 1 });
          const points = Array.isArray(finding.key_points)
            ? finding.key_points.filter(
                (p): p is string => typeof p === "string",
              )
            : [];
          return (
            <li key={source} className="space-y-1">
              <p className="font-medium text-[var(--color-text)]">{source}</p>
              <FindingPoints points={points} />
            </li>
          );
        })}
      </ul>
    </div>
  );
}
