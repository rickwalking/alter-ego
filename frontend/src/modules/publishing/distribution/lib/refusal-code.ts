import { ApiError } from "@/lib/api-client";

/** The server's refusal code, or null for any other failure. */
export function refusalCode(error: unknown): string | null {
  if (error instanceof ApiError && typeof error.detail === "string") {
    return error.detail;
  }
  return error instanceof ApiError ? error.message : null;
}
