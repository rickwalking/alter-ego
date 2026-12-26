import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";
import { slideRefusalSchema, type SlideRefusal } from "@/schemas/slide-editor";
import { REFUSAL_CODES } from "../constants";

/** Why the API refused a request; null for any other failure. */
export function refusalOf(error: unknown): SlideRefusal | null {
  if (!(error instanceof ApiError)) {
    return null;
  }
  const parsed = slideRefusalSchema.safeParse(error.detail);
  return parsed.success ? parsed.data : null;
}

/** The code a request was refused with; null for any other failure. */
export function refusalCode(error: unknown): string | null {
  const detail = error instanceof ApiError ? error.detail : null;
  return typeof detail === "string" ? detail : (refusalOf(error)?.code ?? null);
}

/** Whether someone else saved first, or the slides were rewritten. */
export function isDraftChanged(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === HTTP_STATUS.CONFLICT &&
    error.detail === REFUSAL_CODES.DRAFT_CHANGED
  );
}

/** Whether a run is changing the carousel, so nothing can be saved for now. */
export function isBusy(error: unknown): boolean {
  return (
    error instanceof ApiError &&
    error.status === HTTP_STATUS.CONFLICT &&
    !isDraftChanged(error)
  );
}
