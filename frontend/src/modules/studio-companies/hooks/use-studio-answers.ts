import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import { useDeployment } from "@/components/providers";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  studioAnswersSchema,
  type StudioAnswers,
} from "@/schemas/studio-companies";

const ANSWERS_KEY = "studio-answers";

/** What the studio was set up with. */
export function useStudioAnswers(): UseQueryResult<StudioAnswers> {
  const { company } = useDeployment();
  return useQuery({
    queryKey: [ANSWERS_KEY, company],
    queryFn: () =>
      apiCall<StudioAnswers>(
        API_ENDPOINTS.BUSINESS_PROFILE_ANSWERS,
        studioAnswersSchema,
      ),
  });
}

/** Set the studio up again. Its profile comes from the answers, so all is read again. */
export function useSaveStudioAnswers(): UseMutationResult<
  StudioAnswers,
  Error,
  StudioAnswers
> {
  const queries = useQueryClient();
  return useMutation({
    mutationFn: (answers) =>
      apiCall<StudioAnswers>(
        API_ENDPOINTS.BUSINESS_PROFILE_ANSWERS,
        studioAnswersSchema,
        { method: HTTP_METHODS.PUT, body: JSON.stringify(answers) },
      ),
    onSuccess: () => queries.invalidateQueries(),
  });
}
