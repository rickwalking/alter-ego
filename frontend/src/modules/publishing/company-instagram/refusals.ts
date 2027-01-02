import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";

/** The codes of the API that `companyInstagram.problems` has a text for. */
const TOLD: ReadonlySet<string> = new Set([
  "instagram_token_of_another_kind",
  "instagram_token_expired_or_invalid",
  "instagram_permission_missing",
  "instagram_account_is_personal",
  "instagram_not_answering",
  "instagram_refused",
  "instagram_account_is_not_the_one_shown",
  "instagram_account_of_another_studio",
  "company_channels_not_available",
  "instagram_not_connected",
  "carousel_not_approved",
  "carousel_files_not_ready",
  "carousel_without_caption",
  "instagram_slide_count",
  "already_published",
  "being_published",
  "nothing_waits_to_be_published",
  "publish_time_past",
  "publish_time_too_far",
  "instagram_daily_limit",
  "instagram_refused_the_pictures",
  "perhaps_published",
  "company_closed",
  "company_claims_need_a_check",
  "carousel_made_before_publishing",
]);
const TOO_OFTEN = "tooOften";
const UNKNOWN = "unknown";

/** What only a new token solves. */
export const TOKEN_PROBLEMS: ReadonlySet<string> = new Set([
  "instagram_token_expired_or_invalid",
  "instagram_permission_missing",
]);
export const NOT_CONNECTED = "instagram_not_connected";
/** The post may be out, so asking again is not offered. */
export const PERHAPS_PUBLISHED = "perhaps_published";

/** The key in `companyInstagram.problems` for a code. */
export function problemKey(code: string): string {
  return TOLD.has(code) ? code : UNKNOWN;
}

/** The same for a call that failed. */
export function errorKey(error: unknown): string {
  if (!(error instanceof ApiError)) return UNKNOWN;
  if (error.status === HTTP_STATUS.TOO_MANY_REQUESTS) return TOO_OFTEN;
  return problemKey(error.code ?? "");
}
