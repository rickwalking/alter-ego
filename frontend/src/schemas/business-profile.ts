import { z } from "zod";
import { CONTENT_MODE_VALUES } from "@/schemas/carousel";

/** `GET /api/business-profile`: the profile the studio works with. */
export const businessProfileSchema = z.object({
  key: z.string(),
  display_name: z.string(),
  status: z.enum(["draft", "beta", "active"]),
  modes: z.array(z.enum(CONTENT_MODE_VALUES)),
  default_mode: z.enum(CONTENT_MODE_VALUES),
  voice_mode: z.enum(["personal", "institutional"]),
  persona_name: z.string(),
  audience: z.string().nullable(),
  source_domains: z.array(z.string()),
  citation_required: z.boolean(),
  compliance: z.string(),
  blocks_slop: z.boolean(),
  template: z.string(),
  fonts: z.array(z.string()),
  publication_enabled: z.boolean(),
});

export type BusinessProfile = z.infer<typeof businessProfileSchema>;

/** `GET /api/business-profile/choices`: the installation's own profile first. */
export const companyChoicesSchema = z.array(
  z.object({ key: z.string(), display_name: z.string() }),
);

export type CompanyChoice = z.infer<typeof companyChoicesSchema>[number];
