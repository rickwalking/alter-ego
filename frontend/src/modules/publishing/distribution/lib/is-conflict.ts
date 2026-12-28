import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";

/** Whether the server refused because something else works on the carousel. */
export function isConflict(error: unknown): boolean {
  return error instanceof ApiError && error.status === HTTP_STATUS.CONFLICT;
}
