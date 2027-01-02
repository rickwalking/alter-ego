import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";

/**
 * Turn a failed `POST /api/carousels` into one readable line
 * instead of "HTTP error! status: 422". FastAPI validation errors name the
 * field (`loc`) and the rule (`type`, `ctx`); each field is reported once.
 */

type Translate = (
  key: string,
  values?: Record<string, string | number>,
) => string;

interface ValidationIssue {
  loc?: unknown;
  type?: unknown;
  msg?: unknown;
  ctx?: { max_length?: unknown; min_length?: unknown } | null;
}

/** The texts of what the owner of the studio limits, by the API's code. */
const COMPANY_LIMITS: Readonly<Record<string, string>> = {
  company_daily_limit_reached: "errors.companyDailyLimit",
  company_monthly_limit_reached: "errors.companyMonthlyLimit",
  companies_limit_reached: "errors.companiesLimit",
};

/** Which limit of the company was reached, or null. */
function describeCompanyLimit(error: ApiError, t: Translate): string | null {
  const key =
    typeof error.detail === "string" ? COMPANY_LIMITS[error.detail] : undefined;
  return key === undefined ? null : t(key, { limit: error.limit ?? 0 });
}

const ISSUE_TOO_LONG = "string_too_long";
const ISSUE_TOO_SHORT = "string_too_short";
const ISSUE_MISSING = "missing";
/** The chosen saved cover was hidden or removed since the page loaded. */
const SAVED_COVER_NOT_FOUND = "saved_cover_not_found";
/** What the form offered and the studio no longer does, by the API's code. */
const NOT_OFFERED: Readonly<Record<string, string>> = {
  [SAVED_COVER_NOT_FOUND]: "errors.savedCoverGone",
  pictures_not_a_choice_in_this_studio: "errors.picturesNotAChoice",
  design_takes_no_pictures: "errors.designTakesNoPictures",
  cover_not_a_choice_in_this_studio: "errors.coverNotAChoice",
  rubric_not_found: "errors.rubricGone",
  cover_picture_gone: "errors.coverPhotoGone",
};
const ISSUE_SEPARATOR = " · ";

/** Request fields the form can name (create.errors.fields.*). */
const KNOWN_FIELDS: ReadonlySet<string> = new Set([
  "topic",
  "audience",
  "niche",
  "custom_visual_details",
  "pov_thesis",
  "pov_personal_proof",
  "hook_asset_id",
  "saved_cover_id",
]);

function fieldOf(issue: ValidationIssue): string {
  const loc: readonly unknown[] = Array.isArray(issue.loc) ? issue.loc : [];
  const last = loc[loc.length - 1];
  return typeof last === "string" ? last : "";
}

function describeIssue(issue: ValidationIssue, t: Translate): string {
  const field = fieldOf(issue);
  const label = KNOWN_FIELDS.has(field) ? t(`errors.fields.${field}`) : field;
  const max = issue.ctx?.max_length;
  if (issue.type === ISSUE_TOO_LONG && typeof max === "number") {
    return t("errors.tooLong", { field: label, max });
  }
  if (issue.type === ISSUE_TOO_SHORT || issue.type === ISSUE_MISSING) {
    return t("errors.required", { field: label });
  }
  const message = typeof issue.msg === "string" ? issue.msg : "";
  return t("errors.invalid", { field: label, message });
}

function describeValidation(detail: unknown, t: Translate): string | null {
  if (!Array.isArray(detail) || detail.length === 0) {
    return null;
  }
  const lines = (detail as ValidationIssue[]).map((issue) =>
    describeIssue(issue, t),
  );
  return [...new Set(lines)].join(ISSUE_SEPARATOR);
}

/** One readable, localized line for a create-carousel failure. */
export function createErrorMessage(error: unknown, t: Translate): string {
  if (!(error instanceof ApiError)) {
    return t("errors.createFailed");
  }
  const notOffered =
    typeof error.detail === "string" ? NOT_OFFERED[error.detail] : undefined;
  if (notOffered !== undefined) {
    return t(notOffered);
  }
  if (error.status === HTTP_STATUS.UNPROCESSABLE_ENTITY) {
    return describeValidation(error.detail, t) ?? t("errors.validation");
  }
  const limited = describeCompanyLimit(error, t);
  if (limited !== null) {
    return limited;
  }
  if (typeof error.detail === "string" && error.detail.trim()) {
    return t("errors.createFailedDetail", { detail: error.detail });
  }
  return t("errors.createFailed");
}
