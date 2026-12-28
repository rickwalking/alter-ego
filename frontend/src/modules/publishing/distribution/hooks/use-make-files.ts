"use client";

import { useState } from "react";
import { isConflict } from "@/modules/publishing/distribution/lib/is-conflict";
import type { MakeFiles, RefreshFilesDeps } from "./types";
import { useRepublishCarousel } from "./use-republish-carousel";

/** Makes the pictures and PDFs from the saved slides, and changes no text. */
export function useMakeFiles({
  projectId,
  onRebuilt,
  onStale,
}: RefreshFilesDeps): MakeFiles {
  const { mutateAsync, isPending } = useRepublishCarousel();
  const [outcome, setOutcome] = useState<MakeFiles["outcome"]>("idle");
  const make = async (): Promise<void> => {
    setOutcome("idle");
    try {
      const made = await mutateAsync({ projectId });
      setOutcome("done");
      onRebuilt(made.artifact_version ?? null);
    } catch (error) {
      setOutcome(isConflict(error) ? "running" : "failed");
      onStale();
    }
  };
  return { make, pending: isPending, outcome };
}
