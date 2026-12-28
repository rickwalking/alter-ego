/** Why the server did not publish on Instagram: its code and the `publish.instagram` message. */
export const PUBLISH_REFUSAL_MESSAGE_KEYS: Readonly<Record<string, string>> = {
  autopilot_run_not_publishing: "refusedAtWork",
  instagram_publish_in_progress: "refusedInProgress",
  final_review_approve_refused: "refusedReview",
  workflow_not_approved_for_publish: "refusedNotApproved",
  carousel_not_completed: "refusedNoFiles",
  caption_not_saved: "refusedCaptionNotSaved",
  caption_missing: "refusedNoCaption",
  instagram_caption_empty: "refusedNoCaption",
  carousel_avatar_missing: "refusedNoAvatar",
};

/** The message for any other failure. */
export const PUBLISH_FAILED_KEY = "failed";
