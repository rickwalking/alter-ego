import { z } from "zod";

const amount = z.number().int().min(0).nullable();

/** What a company, or all of them together, may use; null is no limit. */
export const companyLimitsSchema = z.object({
  carousels_per_day: amount,
  carousels_per_month: amount,
  images_per_day: amount,
  requests_per_day: amount,
  people: amount,
  autopilot: z.boolean(),
  paused: z.boolean(),
});

const usedSchema = z.object({
  carousels: z.number(),
  carousels_in_month: z.number(),
  images: z.number(),
  requests: z.number(),
});

const seenCompanySchema = z.object({
  key: z.string(),
  name: z.string(),
  limits: companyLimitsSchema,
  used: usedSchema,
  people: z.number(),
  since: z.string().nullable(),
  palette: z.array(z.string()),
});

const waitingCompanySchema = z.object({
  key: z.string(),
  name: z.string(),
  email: z.string(),
  limits: companyLimitsSchema,
  created_at: z.string(),
  expires_at: z.string(),
});

/** `GET /api/admin/companies`. */
export const companiesSchema = z.object({
  companies: z.array(seenCompanySchema),
  together: seenCompanySchema,
  waiting: z.array(waitingCompanySchema),
});

/** The answer to a new invitation; its token is shown this once. */
export const invitationLinkSchema = z.object({
  key: z.string(),
  token: z.string(),
  expires_at: z.string(),
});

/** `POST /api/invitations/read`. */
export const invitationSchema = z.object({
  name: z.string(),
  email: z.string(),
  invited_by: z.string(),
  expires_at: z.string(),
});

export const acceptedInvitationSchema = z.object({ email: z.string() });

/** Whether the studio sells insurance, and the facts that needs. */
const insuranceAnswersSchema = z.object({
  sells: z.boolean(),
  /** The no was repeated after the plain second question. */
  asked_again: z.boolean(),
  registration: z.string().nullable(),
  insurer: z.string().nullable(),
  approver_name: z.string().nullable(),
  approver_role: z.string().nullable(),
});

/** `GET /api/business-profile/answers`: what a studio is set up with. */
export const studioAnswersSchema = z.object({
  name: z.string(),
  handle: z.string().nullable(),
  about: z.string(),
  audience: z.string(),
  speaker: z.enum(["company", "person"]),
  colors: z.object({ main: z.string(), accent: z.string() }),
  /** Null in a studio from before the question. */
  insurance: insuranceAnswersSchema.nullable(),
});

export type CompanyLimits = z.infer<typeof companyLimitsSchema>;
export type SeenCompany = z.infer<typeof seenCompanySchema>;
export type WaitingCompany = z.infer<typeof waitingCompanySchema>;
export type Companies = z.infer<typeof companiesSchema>;
export type InvitationLink = z.infer<typeof invitationLinkSchema>;
export type Invitation = z.infer<typeof invitationSchema>;
export type AcceptedInvitation = z.infer<typeof acceptedInvitationSchema>;
export type InsuranceAnswers = z.infer<typeof insuranceAnswersSchema>;
export type StudioAnswers = z.infer<typeof studioAnswersSchema>;
