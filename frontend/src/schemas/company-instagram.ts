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
});

/** `GET /api/carousels/{id}/company-instagram`. */
export const companyPublicationSchema = z.object({
  account_name: z.string().nullable(),
  automatic: z.boolean(),
  refusal: z.string().nullable(),
  state: z
    .enum(["waiting", "publishing", "published", "failed", "left_out"])
    .nullable(),
  scheduled: z.boolean(),
  due_at: z.string().nullable(),
  problem: z.string().nullable(),
  permalink: z.string().nullable(),
  published_at: z.string().nullable(),
});

export type InstagramAccount = z.infer<typeof instagramAccountSchema>;
export type CompanyInstagram = z.infer<typeof companyInstagramSchema>;
export type CompanyPublication = z.infer<typeof companyPublicationSchema>;
