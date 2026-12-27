import { BG_CARD, NEON_CYAN, NEON_CYAN_DIM } from "@/constants/neon";

export const CYAN = NEON_CYAN;
export const CYAN_DIM = NEON_CYAN_DIM;

export const SECTION_CARD_STYLE = {
  background: BG_CARD,
  border: "1px solid rgb(var(--rgb-fg) / 0.06)",
  borderRadius: "8px",
  padding: "24px",
} as const;

/** Why a cover panel photo upload failed: the file itself, a rate limit, the network or the server. */
export const UPLOAD_FAILURE = {
  INVALID: "invalid",
  RATE_LIMITED: "rateLimited",
  NETWORK: "network",
  SERVER: "server",
} as const;

/** The picker's refusal for an approved (or scheduled) or published carousel. */
export const COVER_SWITCH_REQUIRES_REVIEW = "cover_switch_requires_review";
export const COVER_REVIEW_NOT_REOPENED = "review_not_reopened";

/** How the Instagram post of a carousel stands. */
export const POST_STATE = {
  NONE: "none",
  PUBLISHING: "publishing",
  PUBLISHED: "published",
  FAILED: "failed",
} as const;
