import type { SseEventData } from "@/lib/sse-event-data";
import { callTimesSchema, type Message } from "@/schemas/chat";

type MessagesUpdate = (messages: Message[]) => Message[];

/** Adds to the trailing reply; without one the messages stay as they are. */
function onReply(extra: Partial<Message>): MessagesUpdate {
  return (messages) => {
    const last = messages.at(-1);
    return last?.role === "assistant"
      ? [...messages.slice(0, -1), { ...last, ...extra }]
      : messages;
  };
}

/** The sources of the reply; the backend sends them in `sources` or `content`. */
export function withSources(data: SseEventData): MessagesUpdate {
  return onReply({ sources: data.sources ?? data.content ?? [] });
}

/** The open call times of the reply. Malformed times are left out. */
export function withCallTimes(data: SseEventData): MessagesUpdate {
  const { data: callTimes } = callTimesSchema.safeParse(data);
  return callTimes ? onReply({ callTimes }) : (messages) => messages;
}
