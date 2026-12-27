"use client";

import { useState } from "react";
import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";
import { useRepairCarousel } from "@/modules/editorial";
import type { RefreshFiles, RefreshFilesDeps } from "./types";
import { useRepublishCarousel } from "./use-republish-carousel";

const REPAIR_QUEUED = "queued";

function isBusy(error: unknown): boolean {
  return error instanceof ApiError && error.status === HTTP_STATUS.CONFLICT;
}

/**
 * Makes the pictures and PDFs again from the saved texts, after the texts went
 * through the automatic correction. A running step stops it before anything is made;
 * a correction that failed for another reason does not.
 */
export function useRefreshFiles({
  projectId,
  onRebuilt,
  onStale,
}: RefreshFilesDeps): RefreshFiles {
  const repair = useRepairCarousel();
  const republish = useRepublishCarousel();
  const [outcome, setOutcome] = useState<RefreshFiles["outcome"]>("idle");

  const correct = async (): Promise<"running" | "queued" | null> => {
    try {
      const answer = await repair.mutateAsync({ projectId });
      return answer.status === REPAIR_QUEUED ? "queued" : null;
    } catch (error) {
      return isBusy(error) ? "running" : null;
    }
  };

  const refresh = async (): Promise<void> => {
    setOutcome("idle");
    const stopped = await correct();
    if (stopped) {
      setOutcome(stopped);
      onStale();
      return;
    }
    try {
      const made = await republish.mutateAsync({ projectId });
      setOutcome("done");
      onRebuilt(made.artifact_version ?? null);
    } catch (error) {
      setOutcome(isBusy(error) ? "running" : "failed");
    }
  };

  return {
    refresh,
    pending: repair.isPending || republish.isPending,
    outcome,
  };
}
