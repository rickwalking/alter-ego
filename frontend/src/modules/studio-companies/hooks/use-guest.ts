import { useSyncExternalStore } from "react";
import {
  useMutation,
  useQuery,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { apiCall, apiCallNoContent, type ApiError } from "@/lib/api-client";
import { storeCompany } from "@/lib/company-choice";
import {
  acceptedInvitationSchema,
  invitationSchema,
  type AcceptedInvitation,
  type Invitation,
} from "@/schemas/studio-companies";
import type { Setup } from "../types";

function onHashChange(changed: () => void): () => void {
  window.addEventListener("hashchange", changed);
  return () => window.removeEventListener("hashchange", changed);
}

/** The token of the link; null until the browser has the page. */
export function useInvitationToken(): string | null {
  return useSyncExternalStore(
    onHashChange,
    () => window.location.hash.slice(1),
    () => null,
  );
}

/**
 * What is asked of an invitation goes without the session of whoever is signed in on
 * this browser: a guest has none, and another person's must not count.
 */
function asGuest(body: object): RequestInit {
  return {
    method: HTTP_METHODS.POST,
    body: JSON.stringify(body),
    credentials: "omit",
  };
}

/** Who invites. A link that does not work is not asked about again. */
export function useInvitation(
  token: string | null,
): UseQueryResult<Invitation, ApiError> {
  return useQuery({
    queryKey: ["invitation", token],
    queryFn: () =>
      apiCall<Invitation>(
        API_ENDPOINTS.INVITATION_READ,
        invitationSchema,
        asGuest({ token }),
      ),
    enabled: token !== null && token !== "",
    retry: false,
    staleTime: Infinity,
  });
}

/** Sign in with the password just chosen; the sign-in page when that does not work. */
async function enter(email: string, password: string): Promise<void> {
  storeCompany(null);
  const page = await apiCallNoContent(API_ENDPOINTS.AUTH_LOGIN, {
    method: HTTP_METHODS.POST,
    body: JSON.stringify({ email, password }),
  }).then(
    () => DASHBOARD_ROUTES.CREATE,
    () => PUBLIC_ROUTE_PATHS.LOGIN,
  );
  window.location.assign(page);
}

/** Set the studio up and go in. */
export function useSetUp(
  token: string,
): UseMutationResult<AcceptedInvitation, Error, Setup> {
  return useMutation({
    mutationFn: ({ answers, password }) =>
      apiCall<AcceptedInvitation>(
        API_ENDPOINTS.INVITATION_ACCEPT,
        acceptedInvitationSchema,
        asGuest({ token, answers, password }),
      ),
    onSuccess: ({ email }, { password }) => enter(email, password),
  });
}
