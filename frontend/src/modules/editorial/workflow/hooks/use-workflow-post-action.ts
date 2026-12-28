import { useRef, useState } from "react";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import type {
  WorkflowPostActionMessages,
  WorkflowPostActionResult,
} from "./types";

export function useWorkflowPostAction(
  messages: WorkflowPostActionMessages,
  onDone?: () => void | Promise<void>,
): WorkflowPostActionResult {
  const [submitting, setSubmitting] = useState(false);
  const running = useRef(false);
  const [message, setMessage] = useState<string | null>(null);

  const post = async (url: string, body: object) => {
    if (running.current) return;
    running.current = true;
    setSubmitting(true);
    setMessage(null);
    try {
      const response = await authenticatedFetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        throw new Error(messages.failed);
      }
      setMessage(messages.success);
      await onDone?.();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : messages.failed);
    } finally {
      running.current = false;
      setSubmitting(false);
    }
  };

  return { submitting, message, post };
}
