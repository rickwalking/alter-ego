import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useDeployment } from "@/components/providers";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall, apiCallNoContent } from "@/lib/api-client";
import {
  companyInstagramSchema,
  instagramAccountSchema,
  type CompanyInstagram,
} from "@/schemas/company-instagram";
import type { SentToken } from "../types";

const KEY = "company-instagram";

/** The connection of the company at work; the owner's own studio has none. */
export function useCompanyInstagram() {
  const { company } = useDeployment();
  return useQuery({
    queryKey: [KEY, company],
    queryFn: () =>
      apiCall(API_ENDPOINTS.COMPANY_INSTAGRAM, companyInstagramSchema),
    enabled: company !== null,
  });
}

/** Keeps what the server says now, and reads what depends on it again. */
function useStored() {
  const queries = useQueryClient();
  const { company } = useDeployment();
  return (connection: CompanyInstagram): void => {
    queries.setQueryData([KEY, company], connection);
  };
}

/** Asks which account a token is for. Nothing is stored. */
export function useCheckToken() {
  return useMutation({
    gcTime: 0,
    mutationFn: (token: string) =>
      apiCall(API_ENDPOINTS.COMPANY_INSTAGRAM_CHECK, instagramAccountSchema, {
        method: HTTP_METHODS.POST,
        body: JSON.stringify({ token }),
      }),
  });
}

/** Connects the account that was shown, over the one before. */
export function useConnectInstagram() {
  const store = useStored();
  return useMutation({
    gcTime: 0,
    mutationFn: ({ token, accountId }: SentToken) =>
      apiCall(API_ENDPOINTS.COMPANY_INSTAGRAM, companyInstagramSchema, {
        method: HTTP_METHODS.PUT,
        body: JSON.stringify({ token, account_id: accountId }),
      }),
    onSuccess: store,
  });
}

/** Turns publishing after the approval on or off. */
export function useAutomaticPublishing() {
  const store = useStored();
  return useMutation({
    mutationFn: (automatic: boolean) =>
      apiCall(
        API_ENDPOINTS.COMPANY_INSTAGRAM_AUTOMATIC,
        companyInstagramSchema,
        { method: HTTP_METHODS.PUT, body: JSON.stringify({ automatic }) },
      ),
    onSuccess: store,
  });
}

/** Removes the connection with its token. */
export function useDisconnectInstagram() {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiCallNoContent(API_ENDPOINTS.COMPANY_INSTAGRAM, {
        method: HTTP_METHODS.DELETE,
      }),
    onSuccess: () => queries.invalidateQueries({ queryKey: [KEY] }),
  });
}
