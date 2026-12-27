"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import { ApiError, apiCall, apiCallNoContent } from "@/lib/api-client";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { POST_STATE } from "@/modules/publishing/distribution/constants";
import type {
  InstagramPost,
  InstagramScheduleControls,
  ScheduleSlotDay,
} from "./types";

const statusSchema = z.object({
  state: z.string().optional(),
  permalink: z.string().nullable().optional(),
  error: z.string().nullable().optional(),
  scheduled_at: z.string().nullable().optional(),
});

const slotsSchema = z.object({
  days: z.array(
    z.object({
      day: z.string(),
      label: z.string(),
      starred: z.boolean(),
      times: z.array(
        z.object({ at: z.string(), time: z.string(), reason: z.string() }),
      ),
    }),
  ),
});

const scheduledSchema = z.object({ scheduled_at: z.string() });

/** Query keys of a carousel's Instagram schedule. */
export const instagramScheduleKeys = {
  status: (projectId: string) =>
    ["carousel", projectId, "instagram-schedule"] as const,
  slots: (projectId: string) =>
    ["carousel", projectId, "instagram-schedule", "slots"] as const,
};

/** The server's refusal code, or null for any other failure. */
function refusalCode(error: unknown): string | null {
  if (error instanceof ApiError && typeof error.detail === "string") {
    return error.detail;
  }
  return error instanceof ApiError ? error.message : null;
}

/**
 * How the Instagram post stands. ``failed`` is also the state of an autopilot run
 * that never came to publish; only a failed post comes with an error.
 */
function postOf(
  status: z.infer<typeof statusSchema> | undefined,
): InstagramPost {
  const { state, permalink = null, error } = status ?? {};
  if (state === POST_STATE.PUBLISHED || state === POST_STATE.PUBLISHING) {
    return { state, permalink };
  }
  return { state: error ? POST_STATE.FAILED : POST_STATE.NONE, permalink };
}

function useScheduleStatus(projectId: string): {
  scheduledAt: string | null;
  post: InstagramPost;
} {
  const query = useQuery({
    queryKey: instagramScheduleKeys.status(projectId),
    queryFn: () =>
      apiCall(
        API_ENDPOINTS.CAROUSEL_PUBLISH_INSTAGRAM_STATUS(projectId),
        statusSchema,
      ),
  });
  return {
    scheduledAt: query.data?.scheduled_at ?? null,
    post: postOf(query.data),
  };
}

function useScheduleSlots(
  projectId: string,
  enabled: boolean,
): { days: readonly ScheduleSlotDay[]; loading: boolean } {
  const query = useQuery({
    queryKey: instagramScheduleKeys.slots(projectId),
    queryFn: () =>
      apiCall(
        API_ENDPOINTS.CAROUSEL_PUBLISH_INSTAGRAM_SLOTS(projectId),
        slotsSchema,
      ),
    enabled,
  });
  return { days: query.data?.days ?? [], loading: query.isFetching };
}

function useScheduleMutations(projectId: string) {
  const queryClient = useQueryClient();
  const refresh = (): Promise<void> =>
    queryClient.invalidateQueries({
      queryKey: instagramScheduleKeys.status(projectId),
    });
  const url = API_ENDPOINTS.CAROUSEL_PUBLISH_INSTAGRAM_SCHEDULE(projectId);
  const schedule = useMutation({
    mutationFn: (at: string) =>
      apiCall(url, scheduledSchema, {
        method: HTTP_METHODS.PUT,
        body: JSON.stringify({ scheduled_at: at }),
      }),
    onSuccess: refresh,
  });
  const unschedule = useMutation({
    mutationFn: () => apiCallNoContent(url, { method: HTTP_METHODS.DELETE }),
    onSettled: refresh,
  });
  return { schedule, unschedule };
}

/**
 * Schedule, move or cancel the carousel's Instagram publish. The picker's days
 * load only once the picker opens; every action refreshes the scheduled time.
 */
export function useInstagramSchedule(
  projectId: string,
): InstagramScheduleControls {
  const [pickerOpen, setPickerOpen] = useState(false);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const { scheduledAt, post } = useScheduleStatus(projectId);
  const slots = useScheduleSlots(projectId, pickerOpen);
  const { schedule, unschedule } = useScheduleMutations(projectId);
  return {
    scheduledAt,
    post,
    days: slots.days,
    loadingDays: slots.loading,
    pending: schedule.isPending || unschedule.isPending,
    errorCode,
    openPicker: () => setPickerOpen(true),
    schedule: async (at: string): Promise<boolean> => {
      setErrorCode(null);
      try {
        await schedule.mutateAsync(at);
        return true;
      } catch (error) {
        setErrorCode(refusalCode(error) ?? "");
        return false;
      }
    },
    unschedule: async (): Promise<void> => {
      setErrorCode(null);
      try {
        await unschedule.mutateAsync();
      } catch (error) {
        setErrorCode(refusalCode(error) ?? "");
      }
    },
  };
}
