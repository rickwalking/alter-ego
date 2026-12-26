"use client";

import { useTranslations } from "next-intl";
import { WORKFLOW_PHASE_STATUS } from "@/constants/workflow";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { resolveRubricScores } from "../create-phase-review-helpers";
import {
  isNotScored,
  rubricScoresView,
  type RubricCriterionScore,
} from "./rubric-scores";

interface ScoreHoldProps {
  readonly state: EditorialWorkflowState;
}

interface LowScoreProps {
  readonly row: RubricCriterionScore;
}

function LowScore({ row }: LowScoreProps): React.JSX.Element {
  const t = useTranslations("editorialWorkflow.review.finalReview.scoreHold");
  const slides = t(row.slides.length === 1 ? "oneSlide" : "slides", {
    slides: row.slides.join(", "),
  });
  return (
    <li>
      <span className="font-medium">
        {t("row", {
          name: row.name,
          score: row.score,
          threshold: row.threshold,
        })}
        {row.slides.length > 0 && ` (${slides})`}
      </span>
      {row.feedback && <p>{row.feedback}</p>}
    </li>
  );
}

/** What the final approval of a company's carousel is waiting for, if anything. */
export function ScoreHold({ state }: ScoreHoldProps): React.JSX.Element | null {
  const t = useTranslations("editorialWorkflow.review.finalReview.scoreHold");
  const scores = resolveRubricScores(state);
  const low =
    rubricScoresView(scores)?.criteria.filter((row) => !row.passed) ?? [];
  const waits = state.phase_status === WORKFLOW_PHASE_STATUS.AWAITING_HUMAN;
  if (!waits || (low.length === 0 && !isNotScored(scores))) {
    return null;
  }
  return (
    <section
      role="status"
      className="space-y-2 rounded-md border border-destructive/40 bg-destructive/5 p-3"
    >
      {low.length === 0 ? (
        <p>{t("notScored")}</p>
      ) : (
        <>
          <p className="font-medium">{t("title")}</p>
          <ul className="space-y-2">
            {low.map((row) => (
              <LowScore key={row.id} row={row} />
            ))}
          </ul>
          <p>{t("how")}</p>
        </>
      )}
    </section>
  );
}
