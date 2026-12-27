import { z } from "zod";

/** Where the post of a carousel in one language is. */
export const LINKEDIN_STATE = {
  NONE: "none",
  SCHEDULED: "scheduled",
  PUBLISHING: "publishing",
  PUBLISHED: "published",
  FAILED: "failed",
  UNKNOWN: "unknown",
} as const;

/** The connected profile. Its token never leaves the server. */
export const linkedinConnectionSchema = z.object({
  name: z.string(),
  ends_at: z.string(),
  ended: z.boolean(),
  ends_soon: z.boolean(),
});

export const linkedinSchema = z.object({
  /** False where LinkedIn is not set up. */
  offered: z.boolean(),
  connection: linkedinConnectionSchema.nullable(),
  post: z.object({
    state: z.enum(LINKEDIN_STATE),
    scheduled_at: z.string().nullable(),
    address: z.string().nullable(),
    problem: z.string().nullable(),
  }),
});

export const linkedinStartSchema = z.object({ address: z.url() });

export type LinkedInConnection = z.infer<typeof linkedinConnectionSchema>;
export type LinkedInStanding = z.infer<typeof linkedinSchema>;
