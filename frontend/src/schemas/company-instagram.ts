import { z } from "zod";

/** `POST /api/business-profile/instagram/check`: the account a token is for. */
export const instagramAccountSchema = z.object({
  account_id: z.string(),
  account_name: z.string(),
});

/** `GET /api/business-profile/instagram`; the token is never sent back. */
export const companyInstagramSchema = z.object({
  connected: z.boolean(),
  account_name: z.string().nullable(),
  connected_by: z.string().nullable(),
  connected_at: z.string().nullable(),
  expires_at: z.string().nullable(),
  automatic: z.boolean(),
  problem: z.string().nullable(),
  renewal_problem: z.string().nullable(),
  refusal: z.string().nullable(),
  missing: z.array(z.string()),
});

const refusedTextSchema = z.object({
  code: z.string(),
  slide: z.number().nullable(),
  language: z.string().nullable(),
  field: z.string().nullable(),
  words: z.string(),
});

const insurerApprovalSchema = z.object({
  id: z.string(),
  /** The file that shows it; null when it cannot be read any more. */
  proof: z.object({ name: z.string(), size: z.number() }).nullable(),
  insurer: z.string(),
  approver_name: z.string(),
  approver_role: z.string(),
  approved_on: z.string(),
  recorded_by: z.string(),
  recorded_at: z.string(),
  current: z.boolean(),
});

/** What was checked of an insurance company's carousel, and who has to approve it. */
const insuredSchema = z.object({
  content: z.string(),
  insurer: z.string().nullable(),
  approver_name: z.string().nullable(),
  approver_role: z.string().nullable(),
  refused: z.array(refusedTextSchema),
  approval: insurerApprovalSchema.nullable(),
});

/** `GET /api/carousels/{id}/company-instagram`. */
export const companyPublicationSchema = z.object({
  account_name: z.string().nullable(),
  automatic: z.boolean(),
  refusal: z.string().nullable(),
  missing: z.array(z.string()),
  insured: insuredSchema.nullable(),
  state: z
    .enum(["waiting", "publishing", "published", "failed", "left_out"])
    .nullable(),
  scheduled: z.boolean(),
  due_at: z.string().nullable(),
  problem: z.string().nullable(),
  permalink: z.string().nullable(),
  published_at: z.string().nullable(),
});

export type RefusedText = z.infer<typeof refusedTextSchema>;
export type Insured = z.infer<typeof insuredSchema>;
export type InstagramAccount = z.infer<typeof instagramAccountSchema>;
export type CompanyInstagram = z.infer<typeof companyInstagramSchema>;
export type CompanyPublication = z.infer<typeof companyPublicationSchema>;
