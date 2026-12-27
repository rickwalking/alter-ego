import { asRecord } from "@/modules/editorial";

/** One criterion's 0-100 score against its threshold. */
export interface RubricCriterionScore {
  id: string;
  name: string;
  score: number;
  threshold: number;
  passed: boolean;
  feedback: string;
  /** The slides that lower the score, when the reviewer named them. */
  slides: number[];
}

/** The carousel's rubric evaluation, as the final review shows it. */
export interface RubricScoresView {
  rubricName: string;
  overallScore: number;
  passed: boolean;
  feedback: string;
  criteria: RubricCriterionScore[];
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function numberOr(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function criterion(raw: unknown): RubricCriterionScore | null {
  const row = asRecord(raw);
  if (typeof row.score !== "number") {
    return null;
  }
  return {
    id: text(row.id),
    name: text(row.name) || text(row.id),
    score: row.score,
    threshold: numberOr(row.threshold, 0),
    passed: row.passed === true,
    feedback: text(row.feedback),
    slides: Array.isArray(row.slides)
      ? row.slides.filter((each): each is number => typeof each === "number")
      : [],
  };
}

/** Whether the final text could not be scored. */
export function isNotScored(scores: Record<string, unknown>): boolean {
  return scores.not_scored === true;
}

/** Two reviews in a row failed, so a person may approve and say why. */
export function personMayApprove(scores: Record<string, unknown>): boolean {
  return (
    scores.person_may_approve === true &&
    rubricScoresView(scores)?.passed === false
  );
}

/** Why a person approved below the minimum, once somebody did. */
export function approvalReason(scores: Record<string, unknown>): string {
  return text(asRecord(scores.approved_with).reason);
}

/**
 * The rubric evaluation in ``rubric_scores`` (rubric name, overall score and a
 * ``criteria`` list), or ``null`` for any other shape. Without a numeric
 * overall score there is no evaluation to show (never a made-up 0/100).
 */
export function rubricScoresView(
  scores: Record<string, unknown>,
): RubricScoresView | null {
  if (
    !Array.isArray(scores.criteria) ||
    typeof scores.overall_score !== "number"
  ) {
    return null;
  }
  const criteria = scores.criteria
    .map(criterion)
    .filter((row): row is RubricCriterionScore => row !== null);
  return {
    rubricName: text(scores.rubric_name),
    overallScore: scores.overall_score,
    passed: scores.passed === true,
    feedback: text(scores.feedback),
    criteria,
  };
}
