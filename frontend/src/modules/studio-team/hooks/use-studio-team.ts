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
  studioAgentSchema,
  studioTeamSchema,
  type StudioAgent,
  type StudioRole,
} from "@/schemas/studio-team";
import type { StudioAgentChange } from "../types";

const STUDIO_TEAM_KEY = "studio-team";

/** The key holds the company, so one studio never shows the team of another. */
function useTeamKey(): readonly [string, string | null] {
  return [STUDIO_TEAM_KEY, useDeployment().company];
}

/** The six members of the studio's team, in the order of the steps. */
export function useStudioTeam(): UseQueryResult<StudioAgent[]> {
  return useQuery({
    queryKey: useTeamKey(),
    queryFn: () =>
      apiCall<StudioAgent[]>(API_ENDPOINTS.STUDIO_TEAM, studioTeamSchema),
  });
}

/** Finds the name of who does a step; undefined until the team is known. */
export function useAgentName(): (role: StudioRole) => string | undefined {
  const { data } = useStudioTeam();
  return (role) => data?.find((agent) => agent.role === role)?.name;
}

/** Rename a member or tell them how to work, and show the stored result. */
export function useChangeStudioAgent(): UseMutationResult<
  StudioAgent,
  Error,
  StudioAgentChange
> {
  const queryClient = useQueryClient();
  const queryKey = useTeamKey();
  return useMutation({
    mutationFn: ({ role, name, wayOfWorking }) =>
      apiCall<StudioAgent>(
        API_ENDPOINTS.STUDIO_TEAM_ROLE(role),
        studioAgentSchema,
        {
          method: HTTP_METHODS.PUT,
          body: JSON.stringify({ name, way_of_working: wayOfWorking }),
        },
      ),
    onSuccess: async (saved) => {
      await queryClient.cancelQueries({ queryKey });
      queryClient.setQueryData<StudioAgent[]>(queryKey, (team) =>
        team?.map((agent) => (agent.role === saved.role ? saved : agent)),
      );
    },
  });
}
