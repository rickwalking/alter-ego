import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { authenticatedFetch } from "@/lib/authenticated-fetch";

let running: AbortController | null = null;
let holds = 0;

/**
 * Ask for a fresh session cookie; whether there is one. Nothing is asked while the
 * session itself is being ended or replaced (see `withoutRenewals`).
 */
export async function renewSignIn(): Promise<boolean> {
  if (holds > 0) {
    return false;
  }
  const mine = new AbortController();
  running = mine;
  try {
    const response = await authenticatedFetch(API_ENDPOINTS.AUTH_RENEW, {
      method: HTTP_METHODS.POST,
      signal: mine.signal,
    });
    return response.ok;
  } catch {
    return false;
  }
}

/**
 * Do something that ends or replaces the session. A renewal under way is dropped
 * and none starts meanwhile: its late cookie would sign a person in again after
 * they signed out, or put the token of the old password over the new one.
 */
export async function withoutRenewals<Result>(
  change: () => Promise<Result>,
): Promise<Result> {
  holds += 1;
  running?.abort();
  try {
    return await change();
  } finally {
    holds -= 1;
  }
}
