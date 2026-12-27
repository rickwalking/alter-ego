"""Names and limits of the slide editor."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum


class VersionKind(StrEnum):
    """Why a version of the draft was kept."""

    START = "start"
    EDIT = "edit"
    FINISH = "finish"


class EditorStage(StrEnum):
    """What can be done with the slides now."""

    REVIEW = "review"
    PICTURES = "pictures"
    FINISHED = "finished"


class PictureState(StrEnum):
    """Where the pictures of the slides are, before the final review."""

    ASKED = "asked"
    HELD = "held"
    STARTING = "starting"
    MAKING = "making"
    READY = "ready"
    FAILED = "failed"


class Wish(StrEnum):
    """What a person asks of the writer; ``OTHER`` is in their own words."""

    SHORTER = "shorter"
    SIMPLER = "simpler"
    MORE_DIRECT = "more_direct"
    OTHER = "other"


MAX_VERSIONS = 50
"""The newest versions kept for one carousel."""

SAME_VERSION_WINDOW = timedelta(minutes=5)
"""Saves of one person this close together are one version."""

TEXT_MAX_CHARS = 4000
MAX_TEXTS_PER_LANGUAGE = 60

FEEDBACK_MAX_CHARS = 500

REWORD_ATTEMPTS = 3
"""How many answers of the writer are checked before giving up."""

REWORD_MODEL_SECONDS = 25.0
"""How long one model may take before it is given up."""

REWORD_PATIENCE_SECONDS = 8.0
"""How long the first model is alone; after that the second one is asked as well."""

REWORD_TOTAL_SECONDS = 90.0

CODE_TEXT_TOO_LARGE = "text_too_large_for_slide"
CODE_TEXT_UNREADABLE = "text_unreadable"
CODE_SLIDE_LOCKED = "slide_locked"
CODE_SLIDES_HELD = "slides_held"
CODE_SLIDES_NOT_APPROVED = "slides_not_approved"
CODE_SLIDES_NOT_READY = "slides_not_ready"
CODE_WAITING_FOR_PICTURES = "waiting_for_pictures"
CODE_PICTURE_GONE = "picture_gone"
CODE_PICTURES_STARTED = "pictures_already_started"
CODE_VOICE_TOO_LOW = "voice_score_too_low"
CODE_NOTHING_TO_FINISH = "nothing_to_finish"
CODE_UNKNOWN_TEXT = "unknown_text"
CODE_PHOTO_MISSING = "slide_photo_missing"
CODE_WORDS_CHANGED = "words_changed"
CODE_NO_WORDS = "no_words_selected"
CODE_NO_SUGGESTION = "no_suggestion"
CODE_WRITER_UNAVAILABLE = "writer_unavailable"

__all__ = [
    "CODE_NOTHING_TO_FINISH",
    "CODE_NO_SUGGESTION",
    "CODE_NO_WORDS",
    "CODE_PHOTO_MISSING",
    "CODE_PICTURES_STARTED",
    "CODE_PICTURE_GONE",
    "CODE_SLIDES_HELD",
    "CODE_SLIDES_NOT_APPROVED",
    "CODE_SLIDES_NOT_READY",
    "CODE_SLIDE_LOCKED",
    "CODE_TEXT_TOO_LARGE",
    "CODE_TEXT_UNREADABLE",
    "CODE_UNKNOWN_TEXT",
    "CODE_VOICE_TOO_LOW",
    "CODE_WAITING_FOR_PICTURES",
    "CODE_WORDS_CHANGED",
    "CODE_WRITER_UNAVAILABLE",
    "FEEDBACK_MAX_CHARS",
    "MAX_TEXTS_PER_LANGUAGE",
    "MAX_VERSIONS",
    "REWORD_ATTEMPTS",
    "REWORD_MODEL_SECONDS",
    "REWORD_PATIENCE_SECONDS",
    "REWORD_TOTAL_SECONDS",
    "SAME_VERSION_WINDOW",
    "TEXT_MAX_CHARS",
    "EditorStage",
    "PictureState",
    "VersionKind",
    "Wish",
]
