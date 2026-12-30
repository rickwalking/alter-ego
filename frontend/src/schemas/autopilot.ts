import { z } from "zod";

/** What the switch of a carousel shows. */
export const AUTOPILOT_STATES = [
  "off",
  "on",
  "stopped",
  "final_review",
  "finished",
  "owner",
] as const;

/** Why the autopilot stopped before the final review. */
export const AUTOPILOT_STOP_REASONS = [
  "research",
  "off_topic",
  "outline",
  "voice_score",
  "voice_not_scored",
  "blocked_phrase",
  "quality",
  "design",
  "images",
  "step_failed",
  "came_back",
  "other_reviewer",
  "rejected",
  "unapplied_edit",
  "check_failed",
] as const;

/** `GET /api/carousels/{id}/autopilot`. */
export const carouselAutopilotSchema = z.object({
  state: z.enum(AUTOPILOT_STATES),
  reason: z.enum(AUTOPILOT_STOP_REASONS).nullable(),
  detail: z.string(),
  phase: z.string(),
  phase_status: z.string(),
});

/** `GET /api/studio-team/autopilot/default`. */
export const autopilotSwitchSchema = z.object({
  is_on: z.boolean(),
  /** False where the owner did not allow the company the autopilot. */
  is_allowed: z.boolean(),
});

export type AutopilotState = (typeof AUTOPILOT_STATES)[number];
export type CarouselAutopilot = z.infer<typeof carouselAutopilotSchema>;
export type AutopilotSwitchValue = z.infer<typeof autopilotSwitchSchema>;
