"""Constants for the rounds of a company carousel's final review.

A round is one scoring of the finished text. The workflow keeps what the last one said,
so the next one goes on from it, and counts the rounds that failed in a row.
"""

from __future__ import annotations

from typing import Final

STATE_FIELD_REVIEW_ROUNDS: Final = "final_review_rounds"
ROUNDS_RUBRIC_KEY: Final = "rubric"
ROUNDS_FAILED_KEY: Final = "failed"
ROUNDS_CONTENT_HASH_KEY: Final = "content_hash"
ROUNDS_SLIDES_KEY: Final = "slides"
ROUNDS_CRITERIA_KEY: Final = "criteria"

SCORES_FAILED_ROUNDS_KEY: Final = "failed_rounds"
SCORES_PERSON_MAY_APPROVE_KEY: Final = "person_may_approve"
SCORES_APPROVED_WITH_KEY: Final = "approved_with"

STRUCTURED_FEEDBACK_APPROVAL_REASON_KEY: Final = "approval_reason"
APPROVAL_GIVEN_KEY: Final = "approval_given"
APPROVAL_REASON_KEY: Final = "reason"
APPROVAL_REVIEWER_KEY: Final = "reviewer_id"
APPROVAL_AT_KEY: Final = "approved_at"
APPROVAL_CRITERIA_KEY: Final = "below_minimum"

FAILED_ROUNDS_BEFORE_REASON: Final = 2
APPROVAL_REASON_MIN_CHARS: Final = 10
APPROVAL_REASON_MAX_CHARS: Final = 1000

LOG_EVENT_APPROVED_WITH_REASON: Final = "carousel_final_approval_with_reason"
LOG_EVENT_NEW_POINTS_DROPPED: Final = "carousel_final_review_new_points_dropped"

__all__ = [
    "APPROVAL_AT_KEY",
    "APPROVAL_CRITERIA_KEY",
    "APPROVAL_GIVEN_KEY",
    "APPROVAL_REASON_KEY",
    "APPROVAL_REASON_MAX_CHARS",
    "APPROVAL_REASON_MIN_CHARS",
    "APPROVAL_REVIEWER_KEY",
    "FAILED_ROUNDS_BEFORE_REASON",
    "LOG_EVENT_APPROVED_WITH_REASON",
    "LOG_EVENT_NEW_POINTS_DROPPED",
    "ROUNDS_CONTENT_HASH_KEY",
    "ROUNDS_CRITERIA_KEY",
    "ROUNDS_FAILED_KEY",
    "ROUNDS_RUBRIC_KEY",
    "ROUNDS_SLIDES_KEY",
    "SCORES_APPROVED_WITH_KEY",
    "SCORES_FAILED_ROUNDS_KEY",
    "SCORES_PERSON_MAY_APPROVE_KEY",
    "STATE_FIELD_REVIEW_ROUNDS",
    "STRUCTURED_FEEDBACK_APPROVAL_REASON_KEY",
]
