import { ApiError } from "@/lib/api-client";

/** The problems of LinkedIn that `reviewPage.linkedin.problems` explains. */
const PROBLEMS = [
  "not_set_up",
  "not_connected",
  "connection_ended",
  "connection_ends_before",
  "permission_missing",
  "state_invalid",
  "not_approved",
  "not_ready",
  "may_not_publish",
  "text_missing",
  "text_too_long",
  "text_not_saved",
  "pdf_missing",
  "time_past",
  "time_too_far",
  "already_sent",
  "not_scheduled",
  "look_first",
  "too_many",
  "refused",
  "unreachable",
  "document_failed",
  "interrupted",
] as const;

export type LinkedInProblem = (typeof PROBLEMS)[number] | "other";

/** The known problem of that name, else "other". */
export function linkedinProblem(code: unknown): LinkedInProblem {
  return PROBLEMS.find((known) => known === code) ?? "other";
}

/** Why the server refused. */
export function refusedProblem(error: unknown): LinkedInProblem {
  return linkedinProblem(
    error instanceof ApiError ? (error.detail ?? error.message) : null,
  );
}
