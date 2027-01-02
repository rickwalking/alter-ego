/** The size steps the API accepts. */
export const MIN_SIZE_STEP = -3;
export const MAX_SIZE_STEP = 8;

/** How long the page waits after the last change before it saves. */
export const AUTOSAVE_DELAY_MS = 700;

/** "Saving…" shows at least this long, however short the save was. */
export const SAVING_SHOWS_MS = 600;

/** Typing in one text without such a pause is undone at once. */
export const TYPING_PAUSE_MS = 1500;

/** How many changes can be undone. */
export const MAX_UNDO_STEPS = 200;

/** How often a carousel that is being made is asked about. */
export const RUNNING_POLL_MS = 5000;

export const LANGUAGE_PT = "pt";
export const LANGUAGE_EN = "en";

export const SAVE_STATUS = {
  SAVED: "saved",
  SAVING: "saving",
  FAILED: "failed",
  CONFLICT: "conflict",
  WITHOUT_FONT: "withoutFont",
} as const;

/** The ends of a save that leave changes on this page alone. */
export const NOT_SAVED: ReadonlySet<string> = new Set([
  SAVE_STATUS.FAILED,
  SAVE_STATUS.CONFLICT,
  SAVE_STATUS.WITHOUT_FONT,
]);

/** What the API answers when it refuses a request. */
export const REFUSAL_CODES = {
  HELD: "slides_held",
  NOT_READY: "slides_not_ready",
  DRAFT_CHANGED: "slide_draft_changed",
  FONTS_UNREACHABLE: "fonts_unreachable",
} as const;

/** What can be asked of the writer, as the API names it. */
export const WISHES = {
  SHORTER: "shorter",
  SIMPLER: "simpler",
  MORE_DIRECT: "more_direct",
  OTHER: "other",
} as const;

/** The requests that need no words of the person. */
export const READY_WISHES = [
  WISHES.SHORTER,
  WISHES.SIMPLER,
  WISHES.MORE_DIRECT,
] as const;

export const MAX_FEEDBACK_LENGTH = 500;

/** Why no suggestion came, as keys of `slideEditor.ask.problems`. */
export const ASK_PROBLEMS = {
  WORDS_CHANGED: "words_changed",
  TOO_OFTEN: "tooOften",
  FAILED: "failed",
} as const;

/** The refusals `slideEditor.ask.problems` explains. */
export const ASK_REFUSALS: ReadonlySet<string> = new Set([
  ASK_PROBLEMS.WORDS_CHANGED,
  "slide_locked",
  "no_words_selected",
  "no_suggestion",
  "writer_unavailable",
  "company_request_limit_reached",
  "companies_limit_reached",
]);

/** As many points as every template draws. */
export const MOST_POINTS = 4;
/** As few complete points as a summary or closing slide may have. */
export const FEWEST_POINTS = 3;
/** The checks that count the points of a list, the same ones in every language. */
export const POINTS_MISSING: ReadonlySet<string> = new Set([
  "closing_actions_missing",
  "summary_points_missing",
]);
/** The texts a person puts on a slide beside those of its template. */
export const ADDED_LIST = "added";

/** The last sentence of the carousel, which its studio has words for. */
export const CLOSING_LINE = "closing_line";
/** The name of the source a slide draws under its text. */
export const SOURCE_LINE = "source_line";
export const MOST_ADDED = 6;
/** The icon of the first point of an empty list. */
export const NEW_POINT_ICON = "circle-check";

/** The attribute the drawing puts on each text, with its path. */
export const EDIT_ATTRIBUTE = "data-edit";

/** The families a drawing asks for that the page serves itself. */
export const DRAWING_FONT_FAMILIES = ["Inter", "JetBrains Mono"] as const;

/** What can be done with the slides, as the API names it. */
export const STAGE = {
  REVIEW: "review",
  PICTURES: "pictures",
  FINISHED: "finished",
} as const;

/** Where the pictures are, as the API names it. */
export const PICTURES = {
  ASKED: "asked",
  HELD: "held",
  STARTING: "starting",
  MAKING: "making",
  READY: "ready",
  FAILED: "failed",
} as const;

/** The reasons `slideEditor.pictures.reasons` explains; any other is a check. */
export const HELD_REASONS: ReadonlySet<string> = new Set([
  "voice_score",
  "voice_not_scored",
  "blocked_phrase",
  "quality",
  "design",
  "came_back",
  "other_reviewer",
]);
export const HELD_BY_A_CHECK = "check_failed";

/** The refusals to start the pictures that `slideEditor.pictures` explains. */
export const PICTURE_REFUSALS: ReadonlySet<string> = new Set([
  "voice_score_too_low",
  "slide_draft_changed",
  "slides_held",
]);
export const PICTURES_STARTED = "pictures_already_started";
export const PICTURES_FAILED = "failed";

/** Any other failure to finish, as a key of `slideEditor.finish`. */
export const FINISH_FAILED = "failed";

/** How often a waiting approval looks for changes made in another window. */
export const WAITING_EDITS_POLL_MS = 15_000;

/** The refusals to finish that `slideEditor.finish` explains. */
export const FINISH_REFUSALS: ReadonlySet<string> = new Set([
  "slides_held",
  "slides_not_approved",
  "slide_photo_missing",
  "nothing_to_finish",
  "waiting_for_pictures",
  "persona_score_too_low",
  "rubric_score_too_low",
  "presentation_validation_blocked",
  "not_assigned_reviewer",
  "text_too_large_for_slide",
  "text_unreadable",
  "text_in_the_way",
  "fonts_unreachable",
  "carousel_published",
  "review_not_reopened",
]);

/** The checks `slideEditor.issues` explains; the others have their own texts. */
export const OWN_ISSUE_CODES: ReadonlySet<string> = new Set([
  ...POINTS_MISSING,
  "slop_cliche",
  "slop_stock_phrase",
  "slop_contrast",
  "slop_triad",
  "slop_generic_heading",
  "slop_heading_off_topic",
  "text_too_large_for_slide",
  "text_unreadable",
  "text_in_the_way",
  "fonts_unreachable",
  "point_empty",
  "closing_line_empty",
  "source_line_empty",
  "source_line_too_long",
  "label_too_long",
  "too_many_points",
  "signature_name_missing",
  "signature_handle_missing",
  "hook_word_limit",
  "first_person_missing",
  "citation_missing",
  "claim_guarantee",
  "claim_price",
  "claim_urgency",
  "claim_comparison",
  "claim_advice",
  "claim_testimonial",
  "claim_statistic_unsourced",
  "claim_article_not_in_source",
  "claim_law_unsourced",
  "claim_forbidden_phrase",
  "own_banned_phrase",
  "phrase_not_translated",
]);

/** What the panel beside the slide shows. */
export const SIDE_TABS = { TEXTS: "texts", LOOK: "look" } as const;

/** What finishing did, as the API names it. */
export const FINISH_OUTCOMES = {
  FILES_MADE: "files_made",
  APPROVAL_NEEDED: "approval_needed",
  REVIEW_CONTINUES: "review_continues",
} as const;
