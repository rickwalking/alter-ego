"use client";

import { useTranslations } from "next-intl";
import type { EditorialWorkflowState } from "@/modules/publishing";
import { resolveRubricScores } from "@/app/dashboard/create/workspace/create-phase-review-helpers";
import { cn } from "@/lib/utils";
import { isNotScored, rubricScoresView } from "./rubric-scores";

interface ReviewScoresProps {
  state: EditorialWorkflowState;
}

interface ScoreRow {
  id: string;
  name: string;
  score: number;
  low: boolean;
  feedback: string;
}

/** The scores of the rubric, or the plain numbers of a carousel without one. */
function scoreRows(scores: Record<string, unknown>): ScoreRow[] {
  const view = rubricScoresView(scores);
  if (view) {
    return view.criteria.map((row) => ({ ...row, low: !row.passed }));
  }
  if (isNotScored(scores)) {
    return [];
  }
  return Object.entries(scores).flatMap(([id, score]) =>
    typeof score === "number"
      ? [{ id, name: id.replaceAll("_", " "), score, low: false, feedback: "" }]
      : [],
  );
}

/** Each score, and what the reviewer wrote about it; nothing without scores. */
export function ReviewScores({
  state,
}: Readonly<ReviewScoresProps>): React.JSX.Element | null {
  const t = useTranslations("reviewPage.scores");
  const scores = resolveRubricScores(state);
  const rows = scoreRows(scores);
  if (rows.length === 0) {
    return null;
  }
  const notes = rows.filter((row) => row.feedback);
  const view = rubricScoresView(scores);
  return (
    <section aria-label={t("title")} className="space-y-2">
      <h3 className="font-semibold">{t("title")}</h3>
      <dl className="space-y-1 text-sm">
        {rows.map((row) => (
          <div key={row.id} className="flex justify-between gap-4">
            <dt className="first-letter:uppercase">{row.name}</dt>
            <dd
              className={cn(
                "font-semibold tabular-nums",
                row.low && "text-neon-red",
              )}
            >
              {row.score}
            </dd>
          </div>
        ))}
      </dl>
      {view && notes.length > 0 ? (
        <details className="text-sm">
          <summary className="cursor-pointer text-text-muted">
            {t("why")}
          </summary>
          <p className="mt-2">
            {t("overall", { name: view.rubricName, score: view.overallScore })}
          </p>
          <ul className="mt-2 space-y-2">
            {notes.map((row) => (
              <li key={row.id}>
                <span className="font-semibold">{row.name}:</span>{" "}
                {row.feedback}
              </li>
            ))}
          </ul>
          {view.feedback ? <p className="mt-2">{view.feedback}</p> : null}
        </details>
      ) : null}
    </section>
  );
}
