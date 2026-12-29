import type {
  EditorialWorkflowState,
  SlideValidationViolation,
  ViolationSeverity,
} from "@/modules/editorial/workspace/types-ai";

/** Warning-tier casing violations render distinctly from blockers. */
export const VIOLATION_SEVERITY_WARNING: ViolationSeverity = "warning";

export function isWarningViolation(
  violation: SlideValidationViolation,
): boolean {
  return violation.severity === VIOLATION_SEVERITY_WARNING;
}

export function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object"
    ? (value as Record<string, unknown>)
    : {};
}

export function presentationHeading(
  presentation: Record<string, unknown>,
  fallback: string,
): string {
  const heading = presentation.heading;
  return typeof heading === "string" && heading.trim() ? heading : fallback;
}

export function presentationBody(
  presentation: Record<string, unknown>,
): string {
  const body = presentation.body;
  return typeof body === "string" ? body : "";
}

export function hasBlockingPresentationViolations(
  state: EditorialWorkflowState | null | undefined,
): boolean {
  return state?.presentation_validation?.blocking === true;
}

export function listPresentationViolations(
  state: EditorialWorkflowState | null | undefined,
): SlideValidationViolation[] {
  return state?.presentation_validation?.violations ?? [];
}

export function listContentGateViolations(
  state: EditorialWorkflowState | null | undefined,
): SlideValidationViolation[] {
  return state?.content_gate_validation?.violations ?? [];
}

function violationKey(violation: SlideValidationViolation): string {
  return [
    violation.code,
    violation.slide_index ?? "all",
    violation.locale ?? "locale",
    violation.field ?? "field",
  ].join("-");
}

/**
 * Presentation violations merged with the ones arriving in the content
 * interrupt/gate payload and those of the final review, de-duplicated for a
 * single review list.
 */
export function listContentReviewViolations(
  state: EditorialWorkflowState | null | undefined,
): SlideValidationViolation[] {
  const seen = new Set<string>();
  const merged: SlideValidationViolation[] = [];
  for (const violation of [
    ...listPresentationViolations(state),
    ...listContentGateViolations(state),
    ...(state?.final_review?.points ?? []),
  ]) {
    const key = violationKey(violation);
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    merged.push(violation);
  }
  return merged;
}

const LIMIT_PATTERN = /max (\d+)/i;

/** The ``max N`` limit the backend message carries, when present. */
export function violationLimit(
  violation: SlideValidationViolation,
): number | null {
  const match = LIMIT_PATTERN.exec(violation.message);
  return match ? Number(match[1]) : null;
}

const ADDED_TEXTS = "added";
/** An item inside a list of the slide: ``summary_points[1].title``. */
const ITEM_PATH = /^(\w+)\[(\d+)\]\.(\w+)$/;

/** Which text of a slide a violation is about. */
export interface FieldPlace {
  field: string;
  /** Its place in a list, counted from 0; null outside of one. */
  item: number | null;
  added: boolean;
}

/** Reads the place from the path, or from the item the violation names. */
export function fieldPlace(violation: SlideValidationViolation): FieldPlace {
  const { item_field: itemField, item_index: itemIndex } = violation;
  const path = violation.field ?? "";
  const inList = ITEM_PATH.exec(path);
  if (inList) {
    const [, list, index, field = path] = inList;
    return { field, item: Number(index), added: list === ADDED_TEXTS };
  }
  return { field: itemField ?? path, item: itemIndex ?? null, added: false };
}
