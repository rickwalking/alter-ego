import type {
  EditorialWorkflowState,
  SlideValidationViolation,
} from "@/modules/publishing";
import {
  isWarningViolation,
  listContentReviewViolations,
} from "@/modules/editorial";
import { resolveRubricScores } from "@/app/dashboard/create/workspace/create-phase-review-helpers";
import {
  isNotScored,
  rubricScoresView,
  type RubricCriterionScore,
} from "./rubric-scores";

/** Something the reviewer found: a low score, a check, or that scoring failed. */
export type ReviewPoint = {
  id: string;
  /** The approval waits for it. */
  holds: boolean;
  /** The slides it is about, counted from 1. */
  slides: readonly number[];
} & (
  | { kind: "score"; row: RubricCriterionScore }
  | { kind: "check"; violation: SlideValidationViolation }
  | { kind: "notScored" }
);

function lowScores(
  scores: Record<string, unknown>,
  holds: boolean,
): ReviewPoint[] {
  if (isNotScored(scores)) {
    return holds
      ? [{ kind: "notScored", id: "not-scored", holds, slides: [] }]
      : [];
  }
  const rows = rubricScoresView(scores)?.criteria ?? [];
  return rows
    .filter((row) => !row.passed)
    .map((row) => ({
      kind: "score",
      id: `score-${row.id}`,
      holds,
      slides: row.slides,
      row,
    }));
}

function checkPoint(violation: SlideValidationViolation): ReviewPoint {
  const { code, field, locale, slide_index: slide } = violation;
  return {
    kind: "check",
    id: [code, slide, field, locale].join("-"),
    holds: !isWarningViolation(violation),
    slides: slide ? [slide] : [],
    violation,
  };
}

/**
 * What to look at before the approval, first what holds it. A low score holds a
 * company's carousel only.
 */
export function reviewPoints(
  state: EditorialWorkflowState,
  scoresHold: boolean,
): ReviewPoint[] {
  const points = [
    ...lowScores(resolveRubricScores(state), scoresHold),
    ...listContentReviewViolations(state).map(checkPoint),
  ];
  return [
    ...points.filter((point) => point.holds),
    ...points.filter((point) => !point.holds),
  ];
}

/** One line of the list: what was found, and every slide it was found on. */
export interface ReviewFinding {
  text: string;
  holds: boolean;
  slides: readonly number[];
}

/** Points that say the same become one finding, in the order they came. */
export function findingsOf(
  points: readonly ReviewPoint[],
  textOf: (point: ReviewPoint) => string,
): ReviewFinding[] {
  const findings = new Map<string, ReviewFinding>();
  for (const point of points) {
    const text = textOf(point);
    const known = findings.get(text);
    const slides = new Set([...(known?.slides ?? []), ...point.slides]);
    findings.set(text, {
      text,
      holds: point.holds || known?.holds === true,
      slides: [...slides].sort((one, other) => one - other),
    });
  }
  return [...findings.values()];
}

/** The slides that have a point. */
export function markedSlides(
  points: readonly ReviewPoint[],
): ReadonlySet<number> {
  return new Set(points.flatMap((point) => point.slides));
}
