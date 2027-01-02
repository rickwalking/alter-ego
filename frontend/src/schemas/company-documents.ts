import { z } from "zod";

/** One document of the company; the text itself is never sent back. */
export const companyDocumentSchema = z.object({
  id: z.string(),
  title: z.string(),
  kind: z.string(),
  pages: z.number().nullable(),
  characters: z.number(),
  state: z.literal("ready"),
  created_at: z.string(),
});

/** `GET /api/business-profile/documents`: the newest first, and what fits. */
export const companyDocumentsSchema = z.object({
  items: z.array(companyDocumentSchema),
  total: z.number(),
  limits: z.object({
    documents: z.number(),
    megabytes: z.number(),
    pages: z.number(),
  }),
});

export type CompanyDocument = z.infer<typeof companyDocumentSchema>;
export type CompanyDocuments = z.infer<typeof companyDocumentsSchema>;
