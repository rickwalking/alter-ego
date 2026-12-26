import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { authenticatedFetch } from "@/lib/authenticated-fetch";

const SESSION_CHANNEL = "alter-ego:session";

let running: AbortController | null = null;
let holds = 0;

function drop(): void {
  running?.abort();
  running = null;
}

/** Drop the renewals of the other open pages: they share the session cookie. */
function dropElsewhere(): void {
  const channel = new BroadcastChannel(SESSION_CHANNEL);
  channel.postMessage(null);
  channel.close();
}

/** Drop this page's renewal when another one ends or replaces the session. */
export function followOtherPages(): () => void {
  const channel = new BroadcastChannel(SESSION_CHANNEL);
  channel.addEventListener("message", drop);
  return () => channel.close();
}

/**
 * Ask for a fresh session cookie; whether there is one. Nothing is asked while the
 * session itself is being ended or replaced (see `withoutRenewals`). An earlier
 * request that never got its answer is dropped, so one at most is under way.
 */
export async function renewSignIn(): Promise<boolean> {
  if (holds > 0) {
    return false;
  }
  drop();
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
 * Do something that ends or replaces the session. Renewals under way, here or on
 * another open page, are dropped and none starts here meanwhile: its late cookie would sign a person in again after
 * they signed out, or put the token of the old password over the new one.
 */
export async function withoutRenewals<Result>(
  change: () => Promise<Result>,
): Promise<Result> {
  holds += 1;
  drop();
  dropElsewhere();
  try {
    return await change();
  } finally {
    dropElsewhere();
    holds -= 1;
  }
}
