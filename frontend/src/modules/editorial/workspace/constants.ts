import { BG_CARD, NEON_RED, TEXT, TEXT_DIM, withAlpha } from "@/constants/neon";

export const FAILED_CARD_STYLE = {
  background: BG_CARD,
  border: `1px solid ${withAlpha(NEON_RED, 0.267)}`,
  borderRadius: "8px",
  padding: "24px",
} as const;

export const FAILED_CARD_HEADER_STYLE = {
  display: "flex",
  alignItems: "center",
  gap: "8px",
  marginBottom: "12px",
} as const;

export const FAILED_CARD_DOT_STYLE = {
  width: "10px",
  height: "10px",
  borderRadius: "50%",
  background: NEON_RED,
  flexShrink: 0 as const,
} as const;

export const FAILED_CARD_PHASE_LABEL_KEY: Record<string, string> = {
  research: "sendBack.phases.research",
  outline: "sendBack.phases.outline",
  content: "sendBack.phases.content",
  design: "sendBack.phases.design",
  images: "sendBack.phases.images",
  final_review: "review.finalReview.title",
};

export const FAILED_CARD_COLORS = {
  NEON_RED,
  TEXT,
  TEXT_DIM,
} as const;

/**
 * Violation codes with a translated field-error message under
 * ``editorialWorkflow.review.fieldErrors.codes``. Any other code falls back to
 * the backend message. From ``assistant_chatter`` on, the list carries every
 * other presentation-validator code, so no backend English message reaches the
 * PT review.
 */
export const FIELD_ERROR_MESSAGE_CODES: ReadonlySet<string> = new Set([
  "body_too_long",
  "heading_too_long",
  "copy_too_many_lines",
  "dash_punctuation_forbidden",
  "heading_not_sentence_case_en",
  "heading_not_sentence_case_pt",
  "body_not_sentence_case_en",
  "body_not_sentence_case_pt",
  "emphasis_markup_invalid",
  "translation_shape_mismatch",
  "translation_not_english",
  "translation_missing",
  "translation_differs",
  "proper_noun_casing",
  "visible_emoji_forbidden",
  "drafting_scaffold_present",
  "heading_empty",
  "body_empty",
  "heading_repeated_in_body",
  "icon_name_not_allowlisted",
  "assistant_chatter",
  "body_too_short",
  "closing_actions_missing",
  "copy_truncated",
  "emphasis_unbalanced",
  "encoding_garbled",
  "markup_leak",
  "placeholder_text",
  "repeated_text",
  "slide_count_invalid",
  "slide_parse_failed",
  "slide_type_invalid",
  "structured_extra_missing",
  "structured_extra_shape_mismatch",
  "structured_item_split",
  "structured_payload_in_copy",
  "summary_points_missing",
  "points_count_false",
  "announced_count_false",
  "wrong_language",
  "claim_law_unsourced",
  "citation_missing",
  "first_person_missing",
  "hook_word_limit",
  "cta_website_count_invalid",
  "emphasis_markup_locale_mismatch",
  "slide_artwork_missing",
  "language_mixed",
  "portuguese_missing",
  "too_many_points",
  "picture_blank",
  "sources_without_details",
  "closing_other_person",
]);

/** Codes whose message needs the ``{limit}`` read from the backend. */
export const FIELD_ERROR_LIMIT_CODES: ReadonlySet<string> = new Set([
  "body_too_long",
  "heading_too_long",
  "copy_too_many_lines",
]);

/** The EN emphasis markup shown inside the emphasis field error. */
export const EMPHASIS_TAG_EXAMPLE = "<strong>…</strong>";

/** ``POST /repair`` status when nothing could be changed. */
export const REPAIR_STATUS_NOOP = "noop";
/** A company's held slides wait for the generation worker to rewrite them. */
export const REPAIR_STATUS_QUEUED = "queued";
