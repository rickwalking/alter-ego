/** Sent for what a person does in a frame, whose events never reach the page. */
const EVENT_FRAME_ACTIVITY = "alter-ego:frame-activity";

const ACTIVITY_EVENTS = [
  "pointerdown",
  "keydown",
  "wheel",
  "touchstart",
  EVENT_FRAME_ACTIVITY,
] as const;

const LISTENING = { capture: true, passive: true } as const;

/** Tell the page that a person did something in a frame of it. */
export function reportFrameActivity(): void {
  window.dispatchEvent(new Event(EVENT_FRAME_ACTIVITY));
}

/** Call `handle` for everything a person does on the page; returns the stop. */
export function listenForActivity(handle: () => void): () => void {
  ACTIVITY_EVENTS.forEach((name) =>
    window.addEventListener(name, handle, LISTENING),
  );
  return () =>
    ACTIVITY_EVENTS.forEach((name) =>
      window.removeEventListener(name, handle, LISTENING),
    );
}
