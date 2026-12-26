"""Domain-level constants for persona and voice management.

A stored persona overall in (0, 10] is a 0-10 answer and is read x10. A persona
judge call that errors, times out or answers no usable overall is retried once;
a second failure leaves the slide unscored. ``PERSON_TEXT_KEY`` holds, in a slide's
score entry, the fingerprint of the text a person wrote on a company's carousel.
"""

TONE_CONVERSATIONAL = 0.8
TONE_FORMAL = 0.3
TONE_HUMOROUS = 0.4

DEFAULT_TONE_ATTRIBUTES = {
    "formal": TONE_FORMAL,
    "conversational": TONE_CONVERSATIONAL,
    "humorous": TONE_HUMOROUS,
}

VOICE_MATCH_MIN_SCORE = 70.0

PERSONA_SCORE_TEN_POINT_MAX = 10.0
PERSONA_SCORE_TEN_TO_HUNDRED = 10.0

KEY_VOICE_SUGGESTIONS = "suggestions"
PERSON_TEXT_KEY = "person_text_sha256"
PERSONA_SCORE_PART_KEYS = (
    "tone_match",
    "sentence_structure_match",
    "opinion_strength",
    "originality",
    "human_authenticity",
)
"""The judge's part scores, beside its overall."""

PERSONA_JUDGE_CALLS = 2
PERSONA_JUDGE_TEMPERATURE = 0.0
LOG_EVALUATE_PROMPT_FALLBACK = "persona_evaluate_prompt_fallback"
PERSONA_JUDGE_TIMEOUT_SECONDS = 120.0
LOG_PERSONA_JUDGE_FAILED = "persona_judge_failed"
PERSONA_JUDGE_REASON_ERROR = "error"
PERSONA_JUDGE_REASON_NO_SCORE = "no_score"

ERR_PERSONA_NOT_FOUND = "persona_not_found"

__all__ = [
    "DEFAULT_TONE_ATTRIBUTES",
    "ERR_PERSONA_NOT_FOUND",
    "KEY_VOICE_SUGGESTIONS",
    "LOG_EVALUATE_PROMPT_FALLBACK",
    "LOG_PERSONA_JUDGE_FAILED",
    "PERSONA_JUDGE_CALLS",
    "PERSONA_JUDGE_REASON_ERROR",
    "PERSONA_JUDGE_REASON_NO_SCORE",
    "PERSONA_JUDGE_TEMPERATURE",
    "PERSONA_JUDGE_TIMEOUT_SECONDS",
    "PERSONA_SCORE_PART_KEYS",
    "PERSONA_SCORE_TEN_POINT_MAX",
    "PERSONA_SCORE_TEN_TO_HUNDRED",
    "PERSON_TEXT_KEY",
    "TONE_CONVERSATIONAL",
    "TONE_FORMAL",
    "TONE_HUMOROUS",
    "VOICE_MATCH_MIN_SCORE",
]
