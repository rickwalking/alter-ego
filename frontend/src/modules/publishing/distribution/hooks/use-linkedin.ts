"use client";

import { useState } from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
  type Query,
} from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { MS_PER_SECOND } from "@/constants/time";
import { apiCall, apiCallNoContent } from "@/lib/api-client";
import {
  refusedProblem,
  type LinkedInProblem,
} from "@/modules/publishing/distribution/lib/linkedin-problem";
import { goToLinkedIn } from "@/modules/publishing/distribution/lib/linkedin-return";
import type { ViewerLanguage } from "@/modules/publishing/distribution/types";
import {
  LINKEDIN_STATE,
  linkedinSchema,
  linkedinStartSchema,
  type LinkedInStanding,
} from "@/schemas/linkedin";
import type {
  LinkedInActions,
  LinkedInAsk,
  LinkedInCalls,
  LinkedInControls,
} from "./types";

const LOOK_AGAIN_SECONDS = 4;
const LOOK_AGAIN_MS = LOOK_AGAIN_SECONDS * MS_PER_SECOND;

/** Whether a post is on its way: the server works on it, or its time has come. */
export function isLinkedInUnderWay(post: LinkedInStanding["post"]): boolean {
  const { state, scheduled_at: at } = post;
  return (
    state === LINKEDIN_STATE.PUBLISHING ||
    (state === LINKEDIN_STATE.SCHEDULED &&
      at !== null &&
      new Date(at).getTime() <= Date.now())
  );
}

function lookAgain(query: Query<LinkedInStanding>): number | false {
  const { data } = query.state;
  return data && isLinkedInUnderWay(data.post) ? LOOK_AGAIN_MS : false;
}

/** What a person does about it, each a call to the server. */
function linkedinActions({
  path,
  url,
  language,
  run,
}: Readonly<LinkedInCalls>): LinkedInActions {
  return {
    publish: (ask: LinkedInAsk) =>
      run(() =>
        apiCall(path, linkedinSchema, {
          method: HTTP_METHODS.POST,
          body: JSON.stringify({ language, ...ask }),
        }),
      ),
    cancel: () =>
      run(() => apiCall(url, linkedinSchema, { method: HTTP_METHODS.DELETE })),
    connect: () =>
      run(async () => {
        const { address } = await apiCall(
          API_ENDPOINTS.LINKEDIN_CONNECTION_START,
          linkedinStartSchema,
          { method: HTTP_METHODS.POST },
        );
        goToLinkedIn(address);
      }),
    disconnect: () =>
      run(() =>
        apiCallNoContent(API_ENDPOINTS.LINKEDIN_CONNECTION, {
          method: HTTP_METHODS.DELETE,
        }),
      ),
  };
}

/** How the carousel stands on LinkedIn, and all a person does about it. */
export function useLinkedIn(
  projectId: string,
  language: ViewerLanguage,
): LinkedInControls {
  const client = useQueryClient();
  const [problem, setProblem] = useState<LinkedInProblem | null>(null);
  const path = API_ENDPOINTS.CAROUSEL_PUBLISH_LINKEDIN(projectId);
  const url = `${path}?${new URLSearchParams({ language }).toString()}`;
  const every = ["carousel", projectId, "linkedin"] as const;
  const { data: standing } = useQuery({
    queryKey: [...every, url],
    queryFn: () => apiCall(url, linkedinSchema),
    refetchInterval: lookAgain,
  });
  const { mutateAsync, isPending } = useMutation({
    mutationFn: (action: () => Promise<unknown>) => action(),
    onSettled: () => client.invalidateQueries({ queryKey: every }),
  });
  const run = async (action: () => Promise<unknown>): Promise<boolean> => {
    setProblem(null);
    try {
      await mutateAsync(action);
      return true;
    } catch (error) {
      setProblem(refusedProblem(error));
      return false;
    }
  };
  return {
    standing,
    pending: isPending,
    problem,
    ...linkedinActions({ path, url, language, run }),
  };
}
