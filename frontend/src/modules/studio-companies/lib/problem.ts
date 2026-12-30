import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";
import { INVITATION_PROBLEMS } from "../constants";

/** The name of the text that says why something about an invitation did not work. */
export function problemOf(error: Error): string {
  if (!(error instanceof ApiError)) {
    return "failed";
  }
  if (error.code && INVITATION_PROBLEMS.has(error.code)) {
    return error.code;
  }
  if (error.status === HTTP_STATUS.TOO_MANY_REQUESTS) {
    return "tooOften";
  }
  return error.status === HTTP_STATUS.UNPROCESSABLE_ENTITY
    ? "wrongAnswer"
    : "failed";
}
