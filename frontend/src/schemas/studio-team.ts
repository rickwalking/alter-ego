import { z } from "zod";

/** The steps of a carousel that someone of the team does, in their order. */
export const STUDIO_ROLE_VALUES = [
  "research",
  "story",
  "writing",
  "design",
  "review",
  "autopilot",
] as const;

/** One member of `GET /api/studio-team`. */
export const studioAgentSchema = z.object({
  role: z.enum(STUDIO_ROLE_VALUES),
  name: z.string(),
  default_name: z.string(),
  way_of_working: z.string(),
  takes_instructions: z.boolean(),
});

export const studioTeamSchema = z.array(studioAgentSchema);

export type StudioRole = (typeof STUDIO_ROLE_VALUES)[number];
export type StudioAgent = z.infer<typeof studioAgentSchema>;
