import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";

/** Why a file was refused, by the API's code: a key of `knowledge.company.refused`. */
const BY_CODE: Readonly<Record<string, string>> = {
  company_document_limit_reached: "full",
  company_document_too_large: "tooLarge",
  company_document_kind_not_accepted: "kind",
  company_document_too_long: "tooLong",
  company_document_unreadable: "unreadable",
  company_document_without_text: "noText",
  only_a_company_has_these_rubrics: "otherStudio",
};
/** The same where the answer comes from before the API, without a code. */
const BY_STATUS: Readonly<Record<number, string>> = {
  [HTTP_STATUS.PAYLOAD_TOO_LARGE]: "tooLarge",
  [HTTP_STATUS.TOO_MANY_REQUESTS]: "tooOften",
};
const UNKNOWN = "unknown";

export function refusalKey(error: unknown): string {
  if (!(error instanceof ApiError)) return UNKNOWN;
  return BY_CODE[error.code ?? ""] ?? BY_STATUS[error.status] ?? UNKNOWN;
}
