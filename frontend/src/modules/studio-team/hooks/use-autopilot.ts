import { useEffect } from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
  type QueryKey,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";
import { useDeployment } from "@/components/providers";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { apiCall } from "@/lib/api-client";
import {
  autopilotSwitchSchema,
  carouselAutopilotSchema,
  type AutopilotSwitchValue,
  type CarouselAutopilot,
} from "@/schemas/autopilot";
import { AUTOPILOT_IDLE_REFRESH_MS, AUTOPILOT_REFRESH_MS } from "../constants";
import type { AutopilotCarousel } from "../types";

const CAROUSEL_AUTOPILOT_KEY = "carousel-autopilot";
const AUTOPILOT_DEFAULT_KEY = "autopilot-default";

function turnedTo(isOn: boolean): RequestInit {
  return { method: HTTP_METHODS.PUT, body: JSON.stringify({ is_on: isOn }) };
}

function carouselKey(id: string): QueryKey {
  return [CAROUSEL_AUTOPILOT_KEY, id];
}

/**
 * What the autopilot of a carousel does. Read again at every step, and every few
 * seconds while it may still decide the step that waits. It is read slowly while it is
 * off, and when the page is looked at again, since it can be turned on elsewhere. The autopilot moves a
 * carousel without the page asking for it, so each answer also tells whether the
 * page is behind.
 */
export function useCarouselAutopilot(
  carousel: AutopilotCarousel,
): UseQueryResult<CarouselAutopilot> {
  const { id, phase, phaseStatus, onBehind } = carousel;
  const query = useQuery({
    queryKey: [...carouselKey(id), phase, phaseStatus],
    queryFn: () =>
      apiCall<CarouselAutopilot>(
        API_ENDPOINTS.CAROUSEL_AUTOPILOT(id),
        carouselAutopilotSchema,
      ),
    placeholderData: (before) => before,
    refetchInterval: ({ state }) =>
      state.data?.state === "on"
        ? AUTOPILOT_REFRESH_MS
        : AUTOPILOT_IDLE_REFRESH_MS,
    refetchOnWindowFocus: "always",
  });
  const { data, dataUpdatedAt, isPlaceholderData } = query;
  const isBehind =
    phase !== undefined &&
    data !== undefined &&
    !isPlaceholderData &&
    (data.phase !== phase || data.phase_status !== phaseStatus);
  useEffect(() => {
    if (isBehind) {
      void onBehind();
    }
  }, [isBehind, dataUpdatedAt, onBehind]);
  return query;
}

/** Turn the autopilot of a carousel on or off. */
export function useTurnCarouselAutopilot(
  id: string,
): UseMutationResult<CarouselAutopilot, Error, boolean> {
  const queryClient = useQueryClient();
  const queryKey = carouselKey(id);
  return useMutation({
    mutationFn: (isOn) =>
      apiCall<CarouselAutopilot>(
        API_ENDPOINTS.CAROUSEL_AUTOPILOT(id),
        carouselAutopilotSchema,
        turnedTo(isOn),
      ),
    onSuccess: async (saved) => {
      await queryClient.cancelQueries({ queryKey });
      queryClient.setQueriesData<CarouselAutopilot>({ queryKey }, saved);
    },
  });
}

/** The key holds the company, so one studio never shows the choice of another. */
function useDefaultKey(): QueryKey {
  return [AUTOPILOT_DEFAULT_KEY, useDeployment().company];
}

/** Whether new carousels of the studio start with the autopilot on. */
export function useAutopilotDefault(): UseQueryResult<AutopilotSwitchValue> {
  return useQuery({
    queryKey: useDefaultKey(),
    queryFn: () =>
      apiCall<AutopilotSwitchValue>(
        API_ENDPOINTS.STUDIO_AUTOPILOT_DEFAULT,
        autopilotSwitchSchema,
      ),
  });
}

/** Choose it for the carousels made from now on. */
export function useTurnAutopilotDefault(): UseMutationResult<
  AutopilotSwitchValue,
  Error,
  boolean
> {
  const queryClient = useQueryClient();
  const queryKey = useDefaultKey();
  return useMutation({
    mutationFn: (isOn) =>
      apiCall<AutopilotSwitchValue>(
        API_ENDPOINTS.STUDIO_AUTOPILOT_DEFAULT,
        autopilotSwitchSchema,
        turnedTo(isOn),
      ),
    onSuccess: async (saved) => {
      await queryClient.cancelQueries({ queryKey });
      queryClient.setQueryData<AutopilotSwitchValue>(queryKey, saved);
    },
  });
}
