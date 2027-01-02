import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS, HTTP_STATUS } from "@/constants/api";
import {
  ApiError,
  apiCall,
  apiCallNoContent,
  apiUpload,
} from "@/lib/api-client";
import {
  companyDocumentSchema,
  companyDocumentsSchema,
  type CompanyDocument,
} from "@/schemas/company-documents";
import type { NewCompanyDocument } from "./types";

const KEY = ["company-documents"] as const;

/**
 * The documents of the company at work. They are read again on the way back to the
 * window, because the page that sends them may be open in another one.
 */
export function useCompanyDocuments() {
  return useQuery({
    queryKey: KEY,
    queryFn: () =>
      apiCall(API_ENDPOINTS.COMPANY_DOCUMENTS, companyDocumentsSchema),
    staleTime: 0,
    refetchOnWindowFocus: true,
  });
}

/** Sends a document; the answer comes when its text was read. */
export function useSendCompanyDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      file,
      title,
    }: NewCompanyDocument): Promise<CompanyDocument> => {
      const form = new FormData();
      form.append("file", file);
      form.append("title", title);
      return apiUpload(
        API_ENDPOINTS.COMPANY_DOCUMENTS,
        companyDocumentSchema,
        form,
      );
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: KEY }),
  });
}

/** Removes a document; one that is gone already counts as removed. */
export function useRemoveCompanyDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string): Promise<void> => {
      try {
        await apiCallNoContent(API_ENDPOINTS.COMPANY_DOCUMENT(id), {
          method: HTTP_METHODS.DELETE,
        });
      } catch (error) {
        const isGone =
          error instanceof ApiError && error.status === HTTP_STATUS.NOT_FOUND;
        if (!isGone) throw error;
      }
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: KEY }),
  });
}
