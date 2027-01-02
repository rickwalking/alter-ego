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
  "company_claims_refused",
  "company_insurance_unanswered",
  "company_insurance_ask_again",
  "company_insurance_facts_missing",
  "carousel_made_without_insurance_rules",
  "insurer_approval_missing",
  "insurer_approval_outdated",
  "insurer_approval_of_other_content",
  "insurer_approval_date_in_future",
  "insurer_approval_too_many",
  "insurer_proof_missing",
  "insurer_proof_too_large",
  "insurer_proof_of_another_kind",
  "insurer_proof_unreadable",
  "carousel_made_before_publishing",
]);
const TOO_OFTEN = "tooOften";
const UNKNOWN = "unknown";

/** What the API takes as the proof of an approval. */
export const PROOF_KINDS = ["application/pdf", "image/png", "image/jpeg"];
const PROOF_MEGABYTES = 5;
const BYTES_PER_MEGABYTE = 1_048_576;

/** Why a file cannot be the proof, before it is sent; null when it may. */
export function proofProblem(file: File): string | null {
  if (file.size > PROOF_MEGABYTES * BYTES_PER_MEGABYTE)
    return "insurer_proof_too_large";
  return PROOF_KINDS.includes(file.type)
    ? null
    : "insurer_proof_of_another_kind";
}

/** What only a new token solves. */
export const TOKEN_PROBLEMS: ReadonlySet<string> = new Set([
  "instagram_token_expired_or_invalid",
  "instagram_permission_missing",
]);
/** What the company solves in the settings of its studio. */
export const STUDIO_PROBLEMS: ReadonlySet<string> = new Set([
  "company_insurance_unanswered",
  "company_insurance_ask_again",
  "company_insurance_facts_missing",
]);
export const INSURANCE_AGAIN = "company_insurance_ask_again";
export const NOT_CONNECTED = "instagram_not_connected";
/** The post may be out, so asking again is not offered. */
export const PERHAPS_PUBLISHED = "perhaps_published";

/** The facts of an insurance company that `companyInstagram.facts` has a name for. */
export const FACTS = [
  "registration",
  "insurer",
  "approver_name",
  "approver_role",
  "standard_texts",
] as const;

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
