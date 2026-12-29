import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall, apiCallNoContent } from "@/lib/api-client";
import {
  companiesSchema,
  companyLimitsSchema,
  invitationLinkSchema,
  type Companies,
  type CompanyLimits,
  type InvitationLink,
} from "@/schemas/studio-companies";
import type { NewInvitation } from "../types";

const COMPANIES_KEY = ["studio-companies"] as const;

/** Every company with what it used. It is read again each time the page opens. */
export function useCompanies(): UseQueryResult<Companies> {
  return useQuery({
    queryKey: COMPANIES_KEY,
    queryFn: () => apiCall<Companies>(API_ENDPOINTS.COMPANIES, companiesSchema),
    refetchOnMount: "always",
    refetchOnWindowFocus: "always",
  });
}

function useReadAgain(): () => Promise<void> {
  const queries = useQueryClient();
  return () => queries.invalidateQueries({ queryKey: COMPANIES_KEY });
}

/** Set what a company may use, or pause it. */
export function useSetLimits(
  key: string,
): UseMutationResult<CompanyLimits, Error, CompanyLimits> {
  return useMutation({
    mutationFn: (limits) =>
      apiCall<CompanyLimits>(
        API_ENDPOINTS.COMPANY_LIMITS(key),
        companyLimitsSchema,
        { method: HTTP_METHODS.PUT, body: JSON.stringify(limits) },
      ),
    onSuccess: useReadAgain(),
  });
}

/** Invite somebody; the answer holds the link this one time. */
export function useInvite(): UseMutationResult<
  InvitationLink,
  Error,
  NewInvitation
> {
  return useMutation({
    mutationFn: (invitation) =>
      apiCall<InvitationLink>(API_ENDPOINTS.COMPANIES, invitationLinkSchema, {
        method: HTTP_METHODS.POST,
        body: JSON.stringify(invitation),
      }),
    onSuccess: useReadAgain(),
  });
}

/** Another link for somebody who did not come in yet. */
export function useRenewInvitation(
  key: string,
): UseMutationResult<InvitationLink, Error, void> {
  return useMutation({
    mutationFn: () =>
      apiCall<InvitationLink>(
        API_ENDPOINTS.COMPANY_INVITATION(key),
        invitationLinkSchema,
        { method: HTTP_METHODS.POST },
      ),
    onSuccess: useReadAgain(),
  });
}

/** Take an invitation back; resolves when the list is current. */
export function useWithdrawInvitation(key: string): () => Promise<void> {
  const readAgain = useReadAgain();
  return async () => {
    await apiCallNoContent(API_ENDPOINTS.COMPANY_INVITATION(key), {
      method: HTTP_METHODS.DELETE,
    });
    await readAgain();
  };
}
