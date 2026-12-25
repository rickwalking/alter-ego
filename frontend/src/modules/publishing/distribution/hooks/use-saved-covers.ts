import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import { z } from "zod";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall, apiCallNoContent } from "@/lib/api-client";
import type { CoverHiddenInput } from "./types";

/**
 * The covers generated for earlier carousels of the company the studio works
 * as, least used first. A hidden cover leaves the list; carousels that use it
 * keep it.
 */
const savedCoverSchema = z.object({
  asset_id: z.string(),
  uses: z.number(),
  created_at: z.string(),
});

const savedCoversSchema = z.object({ items: z.array(savedCoverSchema) });

export type SavedCover = z.infer<typeof savedCoverSchema>;

export const savedCoverKeys = { all: ["saved-covers"] as const };

export function useSavedCovers(): UseQueryResult<SavedCover[]> {
  return useQuery({
    queryKey: savedCoverKeys.all,
    queryFn: async () => {
      const data = await apiCall(API_ENDPOINTS.SAVED_COVERS, savedCoversSchema);
      return data.items;
    },
  });
}

/** Hide a cover from every choice, or offer it again. */
export function useHideSavedCover(): UseMutationResult<
  void,
  Error,
  CoverHiddenInput
> {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ assetId, hidden }: CoverHiddenInput) =>
      apiCallNoContent(API_ENDPOINTS.SAVED_COVER(assetId), {
        method: HTTP_METHODS.PATCH,
        body: JSON.stringify({ hidden }),
      }),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: savedCoverKeys.all }),
  });
}
