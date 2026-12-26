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


MAX_VERSIONS = 50
"""The newest versions kept for one carousel."""

SAME_VERSION_WINDOW = timedelta(minutes=5)
"""Saves of one person this close together are one version."""

TEXT_MAX_CHARS = 4000
MAX_TEXTS_PER_LANGUAGE = 60

CODE_TEXT_TOO_LARGE = "text_too_large_for_slide"
CODE_SLIDE_LOCKED = "slide_locked"
CODE_SLIDES_HELD = "slides_held"
CODE_SLIDES_NOT_APPROVED = "slides_not_approved"
CODE_SLIDES_NOT_READY = "slides_not_ready"
CODE_WAITING_FOR_PICTURES = "waiting_for_pictures"
CODE_NOTHING_TO_FINISH = "nothing_to_finish"
CODE_UNKNOWN_TEXT = "unknown_text"
CODE_PHOTO_MISSING = "slide_photo_missing"

__all__ = [
    "CODE_NOTHING_TO_FINISH",
    "CODE_PHOTO_MISSING",
    "CODE_SLIDES_HELD",
    "CODE_SLIDES_NOT_APPROVED",
    "CODE_SLIDES_NOT_READY",
    "CODE_SLIDE_LOCKED",
    "CODE_TEXT_TOO_LARGE",
    "CODE_UNKNOWN_TEXT",
    "CODE_WAITING_FOR_PICTURES",
    "MAX_TEXTS_PER_LANGUAGE",
    "MAX_VERSIONS",
    "SAME_VERSION_WINDOW",
    "TEXT_MAX_CHARS",
    "EditorStage",
    "VersionKind",
]
