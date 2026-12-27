"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import type { InstagramPublishControls, InstagramPublishResult } from "./types";
import { usePublishInstagram } from "./use-publish";

/** Publish (or queue) the caption and the slides on Instagram, and say how it went. */
export function useInstagramPublish(
  projectId: string,
  onPublished: () => Promise<unknown>,
): InstagramPublishControls {
  const t = useTranslations("publish.instagram");
  const { mutateAsync, isPending } = usePublishInstagram();
  const [result, setResult] = useState<InstagramPublishResult>({
    status: "idle",
  });
  const publish = async (caption: string): Promise<void> => {
    setResult({ status: "idle" });
    try {
      const answer = await mutateAsync({ projectId, caption });
      if (answer.status === "failed") {
        setResult({
          status: "error",
          message: answer.error_message ?? t("failed"),
        });
        return;
      }
      setResult({ status: "success", message: t(answer.status) });
      void onPublished();
    } catch (error) {
      setResult({
        status: "error",
        message: error instanceof Error ? error.message : t("failed"),
      });
    }
  };
  return { result, isPublishing: isPending, publish };
}
