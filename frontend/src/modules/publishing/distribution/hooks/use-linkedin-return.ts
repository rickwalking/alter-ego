"use client";

import { useQuery } from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import { refusedProblem } from "@/modules/publishing/distribution/lib/linkedin-problem";
import { linkedinConnectionSchema } from "@/schemas/linkedin";
import type { LinkedInReturnState } from "./types";

/**
 * Hand over what LinkedIn sent back. It works once, so it is a query that is never
 * asked again. The code leaves the address bar first.
 */
export function useLinkedInReturn(
  code: string | null,
  state: string | null,
): LinkedInReturnState {
  const { data, error } = useQuery({
    queryKey: ["linkedin-return", state, code],
    enabled: code !== null && state !== null,
    queryFn: () => {
      window.history.replaceState(null, "", window.location.pathname);
      return apiCall(
        API_ENDPOINTS.LINKEDIN_CONNECTION,
        linkedinConnectionSchema,
        {
          method: HTTP_METHODS.PUT,
          body: JSON.stringify({ code, state }),
        },
      );
    },
    retry: false,
    staleTime: Infinity,
    gcTime: Infinity,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
  return {
    name: data?.name ?? null,
    problem: error ? refusedProblem(error) : null,
  };
}
