"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import {
  PUBLISH_FAILED_KEY,
  PUBLISH_REFUSAL_MESSAGE_KEYS,
} from "@/constants/instagram-publish";
import { refusalCode } from "@/modules/publishing/distribution/lib/refusal-code";
import type { InstagramPublishControls, InstagramPublishResult } from "./types";
import { usePublishInstagram } from "./use-publish";

/** The message that says why the server did not publish. */
function failureKey(error: unknown): string {
  const code = refusalCode(error) ?? "";
  return PUBLISH_REFUSAL_MESSAGE_KEYS[code] ?? PUBLISH_FAILED_KEY;
}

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
          message: answer.error_message ?? t(PUBLISH_FAILED_KEY),
        });
        return;
      }
      setResult({ status: "success", message: t(answer.status) });
      void onPublished();
    } catch (error) {
      setResult({ status: "error", message: t(failureKey(error)) });
    }
  };
  return { result, isPublishing: isPending, publish };
}
