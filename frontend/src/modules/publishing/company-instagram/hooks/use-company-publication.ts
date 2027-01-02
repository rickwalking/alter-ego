import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { MS_PER_SECOND } from "@/constants/time";
import { apiCall, apiUpload } from "@/lib/api-client";
import {
  companyPublicationSchema,
  type CompanyPublication,
} from "@/schemas/company-instagram";
import type { GivenInsurerApproval } from "../types";

const KEY = "company-publication";
const LOOK_AGAIN_SECONDS = 5;
const LOOK_AGAIN_MS = LOOK_AGAIN_SECONDS * MS_PER_SECOND;

/** Whether it goes out any moment, so the page looks again by itself. */
export function isOnItsWay(
  publication: CompanyPublication | undefined,
): boolean {
  return (
    publication?.state === "publishing" ||
    (publication?.state === "waiting" && !publication.scheduled)
  );
}

/** Where a carousel is on the company's Instagram. */
export function useCompanyPublication(projectId: string) {
  return useQuery({
    queryKey: [KEY, projectId],
    queryFn: () =>
      apiCall(
        API_ENDPOINTS.CAROUSEL_COMPANY_INSTAGRAM(projectId),
        companyPublicationSchema,
      ),
    staleTime: 0,
    refetchOnWindowFocus: true,
    refetchInterval: ({ state }) =>
      isOnItsWay(state.data) ? LOOK_AGAIN_MS : false,
  });
}

/** A change of the publication; what the server says then is shown. */
function usePublicationChange(projectId: string, method: string) {
  const queries = useQueryClient();
  const queryKey = [KEY, projectId];
  return useMutation({
    mutationFn: (at?: string) =>
      apiCall(
        API_ENDPOINTS.CAROUSEL_COMPANY_INSTAGRAM(projectId),
        companyPublicationSchema,
        { method, body: at && JSON.stringify({ at }) },
      ),
    onSuccess: (publication) => queries.setQueryData(queryKey, publication),
    onError: () => queries.invalidateQueries({ queryKey }),
  });
}

/** Say that the insurer approved this content, or take that back with null. */
export function useInsurerApproval(projectId: string) {
  const queries = useQueryClient();
  const queryKey = [KEY, projectId];
  return useMutation({
    mutationFn: (given: GivenInsurerApproval | null) => {
      const url = API_ENDPOINTS.CAROUSEL_INSURER_APPROVAL(projectId);
      if (given === null)
        return apiCall(url, companyPublicationSchema, {
          method: HTTP_METHODS.DELETE,
        });
      const form = new FormData();
      form.append("content", given.content);
      form.append("approved_on", given.approvedOn);
      form.append("proof", given.proof);
      return apiUpload(url, companyPublicationSchema, form);
    },
    onSuccess: (publication) => queries.setQueryData(queryKey, publication),
    onError: () => queries.invalidateQueries({ queryKey }),
  });
}

/** Publish now. */
export function usePublishNow(projectId: string) {
  return usePublicationChange(projectId, HTTP_METHODS.POST);
}

/** Publish at a time, or move it there. */
export function usePlanPublication(projectId: string) {
  return usePublicationChange(projectId, HTTP_METHODS.PUT);
}

/** Take back what waits. */
export function useCancelPublication(projectId: string) {
  return usePublicationChange(projectId, HTTP_METHODS.DELETE);
}
