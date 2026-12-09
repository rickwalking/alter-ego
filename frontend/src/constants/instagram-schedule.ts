/** Scheduling an Instagram publish from the publish page. */

/** The owner's zone: every picked time is Brasília time. */
export const SCHEDULE_TIME_ZONE = "America/Sao_Paulo";

/** The server's refusal codes (the 409/422 `detail`). */
export const SCHEDULE_ERROR_CODES = {
  TIME_PAST: "schedule_time_past",
  TIME_TOO_FAR: "schedule_time_too_far",
  NOT_ALLOWED: "schedule_not_allowed",
  APPROVE_REFUSED: "final_review_approve_refused",
  NOT_SCHEDULED: "not_scheduled",
} as const;

/** The `publish.schedule` message shown for each refusal code. */
export const SCHEDULE_ERROR_MESSAGE_KEYS: Readonly<Record<string, string>> = {
  [SCHEDULE_ERROR_CODES.TIME_PAST]: "errorPast",
  [SCHEDULE_ERROR_CODES.TIME_TOO_FAR]: "errorTooFar",
  [SCHEDULE_ERROR_CODES.NOT_ALLOWED]: "errorNotAllowed",
  [SCHEDULE_ERROR_CODES.APPROVE_REFUSED]: "errorApproveRefused",
  [SCHEDULE_ERROR_CODES.NOT_SCHEDULED]: "errorNotScheduled",
};

/** The message for an unknown refusal. */
export const SCHEDULE_ERROR_FALLBACK_KEY = "errorGeneric";
